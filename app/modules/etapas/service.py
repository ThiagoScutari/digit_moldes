"""Etapas de cada referência (spec: seção Etapas). Sem linha em etapa_referencia = pendente."""
import re
from collections import namedtuple

from app.db import agora
from app.modules.cadastros import service as cadastros

Etapa = namedtuple("Etapa", "ordem codigo nome responsavel pode_pular")

ETAPAS = (
    Etapa(1, "recebido", "Recebido AMC", "registro", False),
    Etapa(2, "digitalizacao", "Digitalização", "interno", False),
    Etapa(3, "variante", "Variante", "interno ou externo", True),
    Etapa(4, "conferencia", "Conferência", "interno ou externo", True),
    Etapa(5, "conversao", "Conversão", "interno ou externo", False),
    Etapa(6, "graduacao", "Graduação", "interno ou externo", True),
    Etapa(7, "entregue", "Entregue AMC", "registro", False),
    Etapa(8, "faturado", "Faturado", "registro", False),
)
POR_CODIGO = {e.codigo: e for e in ETAPAS}
INDICE = {e.codigo: i for i, e in enumerate(ETAPAS)}
STATUS = ("pendente", "em_andamento", "concluida", "nao_se_aplica")
FEITAS = ("concluida", "nao_se_aplica")


def dias_entre(inicio: str | None, fim: str | None = None) -> int | None:
    """Dias corridos no calendário de Brasília, de `inicio` até `fim` (ou hoje). Mesmo dia = 0."""
    from datetime import datetime, timezone
    from app.modules.referencias.service import BRASILIA
    if not inicio:
        return None
    a = datetime.fromisoformat(inicio).astimezone(BRASILIA).date()
    b = (datetime.fromisoformat(fim) if fim else datetime.now(timezone.utc)).astimezone(BRASILIA).date()
    return (b - a).days


class Recusada(ValueError):
    def __init__(self, mensagem: str, codigo_http: int = 409):
        super().__init__(mensagem)
        self.codigo_http = codigo_http


def linhas(con, cod: str) -> dict:
    return {r["etapa"]: r for r in con.execute("SELECT * FROM etapa_referencia WHERE cod_produto=?", (cod,))}


def posicao(status_por_etapa: dict) -> str | None:
    """Etapa de maior ordem em andamento ou concluída (spec). status_por_etapa: {etapa: status}."""
    atual = None
    for e in ETAPAS:
        if status_por_etapa.get(e.codigo) in ("em_andamento", "concluida"):
            atual = e.codigo
    return atual


# Serviço entregue (spec: "Serviço"; pedido do Thiago, 18/12/2026). Sai das etapas, não é gravado (ADR-010).
SERVICOS = (("convertido", "Convertido"), ("conf_grad", "Conf. e Grad."))
SERVICO_NOMES = dict(SERVICOS)


def servico(status_por_etapa: dict) -> str | None:
    """Graduação concluída = Conf. e Grad.; senão Conversão concluída = Convertido; senão nada."""
    if status_por_etapa.get("graduacao") == "concluida":
        return "conf_grad"
    if status_por_etapa.get("conversao") == "concluida":
        return "convertido"
    return None


def servicos(con) -> dict:
    """{cod: servico} das referências que têm um, numa consulta."""
    por_ref: dict = {}
    for r in con.execute("SELECT cod_produto, etapa, status FROM etapa_referencia "
                         "WHERE etapa IN ('conversao','graduacao')"):
        por_ref.setdefault(r["cod_produto"], {})[r["etapa"]] = r["status"]
    return {cod: s for cod, st in por_ref.items() if (s := servico(st))}


def posicoes(con) -> dict:
    """{cod: (etapa, status)} de todas as referências, numa consulta."""
    por_ref: dict = {}
    for r in con.execute("SELECT cod_produto, etapa, status FROM etapa_referencia"):
        por_ref.setdefault(r["cod_produto"], {})[r["etapa"]] = r["status"]
    out = {}
    for cod, st in por_ref.items():
        p = posicao(st)
        if p:
            out[cod] = (p, st[p])
    return out


def _historico(con, cod, etapa, de, para, pessoa_id, nf, usuario_id, em):
    con.execute("INSERT INTO etapa_historico (cod_produto, etapa, de_status, para_status, pessoa_id, nf, usuario_id, em) "
                "VALUES (?,?,?,?,?,?,?,?)", (cod, etapa, de, para, pessoa_id, nf, usuario_id, em))


def _gravar(con, cod, etapa, status, usuario_id, *, pessoa_id=None, nf=None, inicio=None, fim=None, agora_=None):
    t = agora_ or agora()
    atual = con.execute("SELECT * FROM etapa_referencia WHERE cod_produto=? AND etapa=?", (cod, etapa)).fetchone()
    de = atual["status"] if atual else "pendente"
    if atual:
        con.execute("UPDATE etapa_referencia SET status=?, pessoa_id=?, nf=?, inicio_em=?, fim_em=?, registrado_por=? "
                    "WHERE id=?", (status, pessoa_id, nf, inicio, fim, usuario_id, atual["id"]))
    else:
        con.execute("INSERT INTO etapa_referencia (cod_produto, etapa, status, pessoa_id, nf, inicio_em, fim_em, registrado_por) "
                    "VALUES (?,?,?,?,?,?,?,?)", (cod, etapa, status, pessoa_id, nf, inicio, fim, usuario_id))
    _historico(con, cod, etapa, de, status, pessoa_id, nf, usuario_id, t)


def _voltar_a_pendente(con, cod, etapa, usuario_id, t):
    atual = con.execute("SELECT status FROM etapa_referencia WHERE cod_produto=? AND etapa=?", (cod, etapa)).fetchone()
    if atual:
        con.execute("DELETE FROM etapa_referencia WHERE cod_produto=? AND etapa=?", (cod, etapa))
        _historico(con, cod, etapa, atual["status"], "pendente", None, None, usuario_id, t)


def _validar_pessoa(con, etapa: Etapa, pessoa_id):
    if etapa.responsavel == "registro":
        return None
    if pessoa_id is None:
        raise Recusada(f"{etapa.nome}: escolha o responsável", 422)
    p = cadastros.pessoa(con, pessoa_id)
    if not p or not p["ativo"]:
        raise Recusada("responsável não encontrado", 422)
    if etapa.responsavel == "interno" and p["tipo"] != "interno":
        raise Recusada(f"{etapa.nome} só aceita responsável interno", 422)
    return pessoa_id


def mover(con, cod: str, para: str, usuario_id: int, pessoa_id: int | None = None, nf: str | None = None) -> None:
    """Quadro e detalhe: leva a referência para a etapa `para` (regras na spec)."""
    if para not in POR_CODIGO:
        raise Recusada(f"etapa desconhecida: {para}", 422)
    destino = POR_CODIGO[para]
    nf = (nf or "").strip() or None
    if nf and para != "faturado":
        raise Recusada("a NF só vale no Faturado", 422)
    ls = linhas(con, cod)
    pos = posicao({k: v["status"] for k, v in ls.items()})
    p, t = (INDICE[pos] if pos else -1), INDICE[para]
    agora_ = agora()

    if t == p:
        r = ls[para]
        if r["status"] == "em_andamento" and pessoa_id and pessoa_id != r["pessoa_id"]:
            _gravar(con, cod, para, "em_andamento", usuario_id, pessoa_id=_validar_pessoa(con, destino, pessoa_id),
                    inicio=r["inicio_em"], agora_=agora_)
            return
        raise Recusada(f"a referência já está em {destino.nome}")

    if t > p:
        for i, e in enumerate(ETAPAS[:t]):  # sequência estrita: todas as anteriores feitas
            st = ls[e.codigo]["status"] if e.codigo in ls else "pendente"
            if i == p or st in FEITAS:
                continue
            if i < p or not e.pode_pular:
                raise Recusada(f"não dá para pular {e.nome}")
        pessoa_ok = _validar_pessoa(con, destino, pessoa_id)
        if p >= 0 and ls[ETAPAS[p].codigo]["status"] == "em_andamento":
            r = ls[ETAPAS[p].codigo]
            _gravar(con, cod, r["etapa"], "concluida", usuario_id, pessoa_id=r["pessoa_id"], nf=r["nf"],
                    inicio=r["inicio_em"] or agora_, fim=agora_, agora_=agora_)
        for e in ETAPAS[p + 1:t]:
            st = ls[e.codigo]["status"] if e.codigo in ls else "pendente"
            if st == "pendente" and e.pode_pular:
                _gravar(con, cod, e.codigo, "nao_se_aplica", usuario_id, agora_=agora_)
        if destino.responsavel == "registro":
            _gravar(con, cod, para, "concluida", usuario_id, nf=nf, inicio=agora_, fim=agora_, agora_=agora_)
        else:
            _gravar(con, cod, para, "em_andamento", usuario_id, pessoa_id=pessoa_ok, inicio=agora_, agora_=agora_)
        return

    # para trás: o destino reabre e as seguintes voltam a pendente
    for e in reversed(ETAPAS[t + 1:]):
        _voltar_a_pendente(con, cod, e.codigo, usuario_id, agora_)
    r = ls.get(para)
    if destino.responsavel == "registro":
        if not r:
            _gravar(con, cod, para, "concluida", usuario_id, nf=nf, inicio=agora_, fim=agora_, agora_=agora_)
        return
    pessoa_ok = _validar_pessoa(con, destino, pessoa_id or (r["pessoa_id"] if r else None))
    _gravar(con, cod, para, "em_andamento", usuario_id, pessoa_id=pessoa_ok,
            inicio=(r["inicio_em"] if r and r["inicio_em"] else agora_), agora_=agora_)


def concluir(con, cod: str, etapa: str, usuario_id: int) -> None:
    """Conclui a etapa em andamento sem mover (ex.: Graduação pronta, aguardando entrega)."""
    r = linhas(con, cod).get(etapa)
    if not r or r["status"] != "em_andamento":
        raise Recusada("só dá para concluir uma etapa em andamento")
    _gravar(con, cod, etapa, "concluida", usuario_id, pessoa_id=r["pessoa_id"], nf=r["nf"],
            inicio=r["inicio_em"], fim=agora())


# --- Digitalização automática (spec) ---------------------------------------
def iniciar_digitalizacao(con, cod: str, usuario) -> None:
    """Celular abriu a referência. Sem Recebido AMC, registra agora (decisão do Thiago, 09/12): a ordem fica garantida."""
    ls = linhas(con, cod)
    if ls.get("digitalizacao"):
        return
    t = agora()
    if "recebido" not in ls:
        _gravar(con, cod, "recebido", "concluida", usuario["id"], inicio=t, fim=t, agora_=t)
    _gravar(con, cod, "digitalizacao", "em_andamento", usuario["id"],
            pessoa_id=cadastros.pessoa_do_usuario(con, usuario["nome"]), inicio=t, agora_=t)


def concluir_digitalizacao(con, cod: str, usuario) -> None:
    r = linhas(con, cod).get("digitalizacao")
    if r and r["status"] == "concluida":
        return
    t = agora()
    pessoa_id = (r["pessoa_id"] if r and r["pessoa_id"] else cadastros.pessoa_do_usuario(con, usuario["nome"]))
    _gravar(con, cod, "digitalizacao", "concluida", usuario["id"], pessoa_id=pessoa_id,
            inicio=(r["inicio_em"] if r and r["inicio_em"] else t), fim=t, agora_=t)


def reabrir_digitalizacao(con, cod: str, usuario_id: int | None) -> None:
    """Referência voltou a em_andamento (foto obrigatória apagada): só mexe se ninguém avançou ainda."""
    ls = linhas(con, cod)
    r = ls.get("digitalizacao")
    if r and r["status"] == "concluida" and posicao({k: v["status"] for k, v in ls.items()}) == "digitalizacao":
        _gravar(con, cod, "digitalizacao", "em_andamento", usuario_id, pessoa_id=r["pessoa_id"], inicio=r["inicio_em"])


# --- Recebimento -------------------------------------------------------------
def receber(con, texto: str, usuario_id: int) -> dict:
    from app.modules.referencias import service as referencias
    novas, existentes, invalidos = [], [], []
    vistos = set()
    for bruto in [x for x in re.split(r"[\s,;]+", texto or "") if x]:
        try:
            cod = referencias.normalizar(bruto)
        except referencias.CodigoInvalido:
            invalidos.append(bruto)
            continue
        if cod in vistos:
            continue
        vistos.add(cod)
        criada = referencias.criar_recebida(con, cod, usuario_id)
        if "recebido" not in linhas(con, cod):
            t = agora()
            _gravar(con, cod, "recebido", "concluida", usuario_id, inicio=t, fim=t, agora_=t)
        (novas if criada else existentes).append(cod)
    return {"novas": novas, "existentes": existentes, "invalidos": invalidos}


# --- Em lote (spec: "Em lote") ---------------------------------------------
LOTE_DESTINOS = ("entregue", "faturado")
_HORA = re.compile(r"^\d{1,2}:\d{2}(:\d{2})?$")  # Excel cola "2026-10-21 00:00:00"
_DATA = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$|^(\d{4})-(\d{2})-(\d{2})$")


def _data_lote(texto: str):
    """'21/10/2026' ou '2026-10-21' -> meio-dia de Brasília em UTC. None se não for data."""
    from datetime import date, datetime, time, timezone
    from app.modules.referencias.service import BRASILIA
    m = _DATA.match(texto or "")
    if not m:
        return None
    d, mes, a = (m.group(1), m.group(2), m.group(3)) if m.group(1) else (m.group(6), m.group(5), m.group(4))
    try:
        dia = date(int(a), int(mes), int(d))
    except ValueError:
        return None
    return datetime.combine(dia, time(12), BRASILIA).astimezone(timezone.utc).isoformat(timespec="seconds")


def lote(con, texto: str, para: str, usuario_id: int, nf: str | None = None, data: str | None = None,
         simular: bool = False) -> dict:
    """Leva várias referências para Entregue AMC ou Faturado, fechando as etapas anteriores.

    Cada linha do texto pode trazer a própria data (colada do Excel: "21/10/2026  22202903");
    sem data na linha vale `data`; sem nenhuma, agora. Referência que não existe não é criada.
    """
    from app.modules.referencias import service as referencias
    if para not in LOTE_DESTINOS:
        raise Recusada("em lote, só Entregue AMC ou Faturado", 422)
    nf = (nf or "").strip() or None
    if nf and para != "faturado":
        raise Recusada("a NF só vale no Faturado", 422)
    padrao = None
    if data:
        padrao = _data_lote(data.strip())
        if not padrao:
            raise Recusada(f"data inválida: {data}", 422)
    agora_ = agora()
    out = {"aplicadas": [], "ja_estavam": [], "adiante": [], "nao_encontradas": [], "repetidas": [], "invalidos": [],
           "simulado": simular}
    vistos = set()
    t_destino = INDICE[para]
    for linha in (texto or "").splitlines():
        toks = [x for x in re.split(r"[\s,;]+", linha) if x]
        quando = next((d for d in map(_data_lote, toks) if d), None) or padrao
        for bruto in toks:
            if _data_lote(bruto) or _HORA.match(bruto):
                continue
            try:
                cod = referencias.normalizar(bruto)
            except referencias.CodigoInvalido:
                out["invalidos"].append(bruto)
                continue
            if cod in vistos:
                out["repetidas"].append(cod)
                continue
            vistos.add(cod)
            if not con.execute("SELECT 1 FROM referencia WHERE cod_produto=?", (cod,)).fetchone():
                out["nao_encontradas"].append(cod)
                continue
            t = quando or agora_
            if t > agora_:
                out["invalidos"].append(f"{bruto} (data no futuro)")
                continue
            ls = linhas(con, cod)
            pos = posicao({k: v["status"] for k, v in ls.items()})
            p = INDICE[pos] if pos else -1
            if p > t_destino:
                out["adiante"].append({"cod": cod, "etapa": POR_CODIGO[pos].nome})
                continue
            if p == t_destino:
                out["ja_estavam"].append(cod)
                continue
            out["aplicadas"].append({"cod": cod, "em": t, "de": POR_CODIGO[pos].nome if pos else "sem etapa"})
            if simular:
                continue
            for e in ETAPAS[:t_destino]:
                r = ls.get(e.codigo)
                st = r["status"] if r else "pendente"
                if st == "em_andamento":
                    fim = max(r["inicio_em"], t) if r["inicio_em"] else None
                    _gravar(con, cod, e.codigo, "concluida", usuario_id, pessoa_id=r["pessoa_id"], nf=r["nf"],
                            inicio=r["inicio_em"], fim=fim, agora_=agora_)
                elif st == "pendente":
                    _gravar(con, cod, e.codigo, "nao_se_aplica" if e.pode_pular else "concluida", usuario_id,
                            agora_=agora_)
            _gravar(con, cod, para, "concluida", usuario_id, nf=nf if para == "faturado" else None,
                    inicio=t, fim=t, agora_=agora_)
    return out


# --- Leitura -----------------------------------------------------------------
def descrever(con, cod: str) -> dict:
    ls = linhas(con, cod)
    pessoas = {r["id"]: r for r in con.execute("SELECT id, nome, tipo FROM pessoa")}
    etapas = []
    for e in ETAPAS:
        r = ls.get(e.codigo)
        p = pessoas.get(r["pessoa_id"]) if r and r["pessoa_id"] else None
        etapas.append({"codigo": e.codigo, "nome": e.nome, "ordem": e.ordem, "responsavel": e.responsavel,
                       "pode_pular": e.pode_pular, "status": r["status"] if r else "pendente",
                       "pessoa_id": p["id"] if p else None, "pessoa": p["nome"] if p else None,
                       "pessoa_tipo": p["tipo"] if p else None,
                       "inicio_em": r["inicio_em"] if r else None, "fim_em": r["fim_em"] if r else None,
                       "nf": r["nf"] if r else None,
                       "dias": dias_entre(r["inicio_em"], r["fim_em"]) if r and e.responsavel != "registro" else None})
    usuarios = dict(con.execute("SELECT id, nome FROM usuario"))
    historico = [{"etapa": h["etapa"], "etapa_nome": POR_CODIGO[h["etapa"]].nome, "de": h["de_status"],
                  "para": h["para_status"], "pessoa": pessoas[h["pessoa_id"]]["nome"] if h["pessoa_id"] in pessoas else None,
                  "nf": h["nf"], "usuario": usuarios.get(h["usuario_id"]), "em": h["em"]}
                 for h in con.execute("SELECT * FROM etapa_historico WHERE cod_produto=? ORDER BY id DESC", (cod,))]
    def fim(cod_etapa):
        r = ls.get(cod_etapa)
        return r["fim_em"] if r and r["status"] == "concluida" else None
    recebido, entregue, faturado = fim("recebido"), fim("entregue"), fim("faturado")
    ciclo = {"recebido_em": recebido, "entregue_em": entregue, "faturado_em": faturado,
             "dias_ate_entrega": dias_entre(recebido, entregue),  # sem entrega: até hoje
             "entregue": bool(entregue), "dias_ate_faturar": dias_entre(entregue, faturado)}
    st = {k: v["status"] for k, v in ls.items()}
    sv = servico(st)
    return {"posicao": posicao(st), "etapas": etapas, "historico": historico, "ciclo": ciclo,
            "servico": sv, "servico_nome": SERVICO_NOMES.get(sv)}


def definicoes() -> list[dict]:
    return [e._asdict() for e in ETAPAS]


def quadro(con, faturadas_dias: int = 30) -> list[dict]:
    """Colunas do quadro com os cartões. Faturadas há mais de `faturadas_dias` saem do quadro."""
    from datetime import datetime, timedelta, timezone
    from app.modules.cadastros import service as cad
    from app.modules.classificacao import service as cl
    tipos, marcas = cad.nomes(con)
    pessoas = dict(con.execute("SELECT id, nome FROM pessoa"))
    refs = {r["cod_produto"]: r for r in con.execute("SELECT cod_produto, dificuldade, status FROM referencia")}
    por_ref: dict = {}
    for r in con.execute("SELECT * FROM etapa_referencia"):
        por_ref.setdefault(r["cod_produto"], {})[r["etapa"]] = r
    limite = (datetime.now(timezone.utc) - timedelta(days=faturadas_dias)).isoformat(timespec="seconds")
    agora_dt = datetime.now(timezone.utc)
    colunas = {e.codigo: [] for e in ETAPAS}
    for cod, ls in por_ref.items():
        if cod not in refs:
            continue
        pos = posicao({k: v["status"] for k, v in ls.items()})
        if not pos:
            continue
        r = ls[pos]
        if pos == "faturado" and (r["fim_em"] or "") < limite:
            continue
        desde = r["inicio_em"] if r["status"] == "em_andamento" else (r["fim_em"] or r["inicio_em"])
        dias = (agora_dt - datetime.fromisoformat(desde)).days if desde else None
        sv = servico({k: v["status"] for k, v in ls.items()})
        colunas[pos].append({"cod_produto": cod, **cad.descrever_codigo(cod, tipos, marcas),
                             "servico": sv, "servico_nome": SERVICO_NOMES.get(sv),
                             "dificuldade": refs[cod]["dificuldade"], "dificuldade_nome": cl.NOMES.get(refs[cod]["dificuldade"]),
                             "fotos_status": refs[cod]["status"], "status": r["status"],
                             "pessoa_id": r["pessoa_id"], "pessoa": pessoas.get(r["pessoa_id"]), "nf": r["nf"],
                             "desde": desde, "dias": dias})
    for cartoes in colunas.values():
        cartoes.sort(key=lambda c: c["desde"] or "")
    return [{**e._asdict(), "cartoes": colunas[e.codigo]} for e in ETAPAS]
