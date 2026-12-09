"""Carga única do acervo antigo (spec: seção "Carga do acervo"). Só acrescenta; datas ficam vazias."""
import hashlib
import os
import re
import unicodedata
from dataclasses import dataclass, field

from app.db import agora
from app.modules.etapas import service as etapas
from app.modules.referencias import service as referencias

DIFICULDADE = {"BASICO": "basico", "MEDIO": "medio", "DIFICIL": "complexo"}

# Situação na planilha -> (concluídas, não se aplica). A ordem segue ETAPAS.
SITUACOES = {
    "conferidos e graduados": (("recebido", "digitalizacao", "conferencia", "conversao", "graduacao", "entregue"),
                               ("variante",)),
    "digitalizados e convertidos": (("recebido", "digitalizacao", "conversao", "entregue"),
                                    ("variante", "conferencia", "graduacao")),
    "digitalizado - sem informacoes": (("recebido", "digitalizacao", "entregue"),
                                       ("variante", "conferencia", "conversao", "graduacao")),
}
PARA_FAZER = "modelagem para fazer"


def _chave(t) -> str:
    t = unicodedata.normalize("NFD", str(t or "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", t).strip().lower()


@dataclass
class Item:
    cod: str
    situacao: str
    dificuldade: str | None = None
    conferente: str | None = None  # nome da pessoa no cadastro
    origem: str = ""


@dataclass
class Plano:
    itens: list = field(default_factory=list)
    invalidos: list = field(default_factory=list)  # (texto, motivo)


def ler_planilha(caminho: str) -> list[dict]:
    """Aba "controle": coluna A/B = Modelagem para Fazer e quem; E = entregue; F = classificação; G = situação; H = Mana."""
    import openpyxl
    ws = openpyxl.load_workbook(caminho, data_only=True)["controle"]
    linhas = []
    for n, r in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        r = list(r) + [None] * 9
        if r[0] not in (None, ""):
            linhas.append({"linha": n, "cod": str(r[0]), "situacao": PARA_FAZER, "quem": r[1]})
        if r[4] not in (None, ""):
            linhas.append({"linha": n, "cod": str(r[4]), "situacao": _chave(r[6]), "classificacao": r[5],
                           "quem": r[7]})
    return linhas


def conferentes_por_pasta(raiz: str) -> dict:
    """{cod: nome} pelas pastas CONFERIDOS DÉBORA / CONFERIDOS MANA do acervo."""
    out = {}
    if not raiz or not os.path.isdir(raiz):
        return out
    for pasta in os.listdir(raiz):
        k = _chave(pasta)
        nome = "Debora" if k == "conferidos debora" else "Mana" if k == "conferidos mana" else None
        if not nome:
            continue
        for sub in os.listdir(os.path.join(raiz, pasta)):
            m = re.match(r"(\d+)", sub)
            if m:
                out[m.group(1)] = nome
    return out


def planejar(linhas: list[dict], conferentes: dict) -> Plano:
    plano, vistos = Plano(), {}
    for l in linhas:
        try:
            cod = referencias.normalizar(l["cod"])
        except referencias.CodigoInvalido as e:
            plano.invalidos.append((l["cod"], str(e)))
            continue
        sit = l["situacao"]
        if sit != PARA_FAZER and sit not in SITUACOES:
            plano.invalidos.append((cod, f"situação desconhecida na linha {l['linha']}: {sit!r}"))
            continue
        if cod in vistos:
            if vistos[cod].situacao != sit:
                plano.invalidos.append((cod, f"aparece duas vezes com situações diferentes (linha {l['linha']})"))
            continue
        item = Item(cod, sit, DIFICULDADE.get(_chave(l.get("classificacao")).upper()), origem=f"linha {l['linha']}")
        if sit != PARA_FAZER and "conferencia" in SITUACOES[sit][0]:
            item.conferente = conferentes.get(cod) or ("Mana" if _chave(l.get("quem")) == "mana" else None)
        vistos[cod] = item
        plano.itens.append(item)
    return plano


def _pessoa_id(con, nome: str | None):
    if not nome:
        return None
    for r in con.execute("SELECT id, nome FROM pessoa WHERE ativo=1 ORDER BY id"):
        if _chave(r["nome"]) == _chave(nome):
            return r["id"]
    return None


def aplicar(con, plano: Plano, usuario_id: int, simular: bool = False) -> dict:
    """Cria as referências do plano com as etapas da tabela da spec. Existentes ficam como estão."""
    novas, existentes = [], []
    for it in plano.itens:
        if con.execute("SELECT 1 FROM referencia WHERE cod_produto=?", (it.cod,)).fetchone():
            existentes.append(it.cod)
            continue
        novas.append(it.cod)
        if simular:
            continue
        referencias.criar_recebida(con, it.cod, usuario_id)
        t = agora()
        if it.dificuldade:
            con.execute("UPDATE referencia SET dificuldade=?, dificuldade_manual=1, classificado_por=?, classificado_em=? "
                        "WHERE cod_produto=?", (it.dificuldade, usuario_id, t, it.cod))
        if it.situacao == PARA_FAZER:
            etapas._gravar(con, it.cod, "recebido", "concluida", usuario_id, agora_=t)
            etapas._gravar(con, it.cod, "digitalizacao", "em_andamento", usuario_id, agora_=t)
            continue
        concluidas, nao_aplica = SITUACOES[it.situacao]
        conferente = _pessoa_id(con, it.conferente)
        for e in etapas.ETAPAS:
            if e.codigo in concluidas:
                etapas._gravar(con, it.cod, e.codigo, "concluida", usuario_id, agora_=t,
                               pessoa_id=conferente if e.codigo == "conferencia" else None)
            elif e.codigo in nao_aplica:
                etapas._gravar(con, it.cod, e.codigo, "nao_se_aplica", usuario_id, agora_=t)
    por_situacao: dict = {}
    for it in plano.itens:
        if it.cod in novas:
            por_situacao[it.situacao] = por_situacao.get(it.situacao, 0) + 1
    return {"novas": novas, "existentes": existentes, "invalidos": plano.invalidos, "por_situacao": por_situacao,
            "simulado": simular}


# --- Fotos (spec: Carga do acervo, tabela "Nome do arquivo | Papel") ----------
CAMERA = re.compile(r"^\d{8}_\d{6}\.jpg( \(\d+\))?(\.jpeg)?$", re.I)
IMAGEM = re.compile(r"\.(jpe?g|png)$", re.I)


def papel_do_arquivo(nome: str) -> str:
    if CAMERA.match(nome):
        return "quadro-moldes"
    k = _chave(os.path.splitext(nome)[0])
    palavras = set(re.findall(r"[a-z]+", k))
    if "ficha" in k:
        return "ficha-tecnica"
    if "tag" in palavras:
        return "tag-frente"
    if palavras & {"peca", "frt"}:
        return "piloto-frente"
    if "cts" in palavras:
        return "piloto-costas"
    return "a-classificar"


def sem_fotos(con, plano: Plano) -> list[str]:
    """Referências do plano que ainda não têm nenhuma foto no app (as que recebem as fotos da carga)."""
    com = {r[0] for r in con.execute("SELECT DISTINCT cod_produto FROM foto")}
    return [it.cod for it in plano.itens if it.cod not in com]


def fotos_por_referencia(raiz: str, codigos) -> dict:
    """{cod: [caminho, ...]} das pastas cujo nome começa pelo codProduto (em qualquer nível), em ordem de nome."""
    codigos, out = set(codigos), {}
    for pasta, subpastas, arquivos in os.walk(raiz):
        subpastas.sort()
        cod = None
        for parte in os.path.relpath(pasta, raiz).split(os.sep):
            m = re.match(r"(\d+)", parte)
            if m:
                cod = m.group(1)
        if cod not in codigos:
            continue
        out.setdefault(cod, []).extend(os.path.join(pasta, a) for a in sorted(arquivos) if IMAGEM.search(a))
    return out


def carregar_fotos(con, storage, fotos: dict, usuario_id: int, simular: bool = False) -> dict:
    """Envia pelo mesmo caminho do celular (original intacto, miniatura sem EXIF). Excesso vai para a-classificar."""
    from app.modules.fotos import service as fotos_service
    from app.modules.fotos.papeis import POR_CODIGO
    por_papel, repetidas, erros, piloto = {}, 0, [], set()
    for cod, caminhos in sorted(fotos.items()):
        contagem, vistos = {}, set()
        for c in caminhos:
            papel = papel_do_arquivo(os.path.basename(c))
            if contagem.get(papel, 0) >= POR_CODIGO[papel].maximo:
                papel = "a-classificar"
            with open(c, "rb") as f:
                dados = f.read()
            sha = hashlib.sha256(dados).hexdigest()
            if sha in vistos:
                repetidas += 1
                continue
            vistos.add(sha)
            if papel.startswith("piloto-") and cod not in piloto:
                piloto.add(cod)
                if not simular:
                    con.execute("UPDATE referencia SET tem_piloto=1, piloto_definido=1 WHERE cod_produto=?", (cod,))
            if not simular:
                try:
                    fotos_service.enviar(con, storage, cod, papel, dados, usuario_id)
                except fotos_service.Recusada as e:
                    if e.codigo_http == 409 and "já foi enviada" in str(e):
                        repetidas += 1
                        continue
                    erros.append((c, str(e)))
                    continue
            contagem[papel] = contagem.get(papel, 0) + 1
            por_papel[papel] = por_papel.get(papel, 0) + 1
    return {"por_papel": por_papel, "repetidas": repetidas, "erros": erros, "com_piloto": len(piloto),
            "referencias": len(fotos)}
