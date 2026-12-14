import re
from datetime import date, datetime, time, timedelta, timezone

from app.db import agora

STATUS = ("em_andamento", "completa")


class CodigoInvalido(ValueError):
    pass


class NaoEncontrada(LookupError):
    pass


def normalizar(entrada: str) -> str:
    """0022202902-0 -> 22202902. Regra em docs/01_object/spec.md, seção codProduto."""
    s = (entrada or "").strip().replace(" ", "")
    s = re.sub(r"-\d$", "", s)
    s = s.lstrip("0")
    if not re.fullmatch(r"\d{8,10}", s):
        raise CodigoInvalido(f"codProduto inválido: {entrada!r} (o codProduto tem de 8 a 10 dígitos)")
    return s


def obter(con, cod: str):
    r = con.execute("SELECT * FROM referencia WHERE cod_produto=?", (cod,)).fetchone()
    if not r:
        raise NaoEncontrada(cod)
    return r


def criar_ou_obter(con, entrada: str, tem_piloto: bool, usuario):
    """Pelo celular. Também inicia a Digitalização (spec) e responde a peça piloto de uma recebida."""
    from app.modules.etapas import service as etapas
    cod = normalizar(entrada)
    r = con.execute("SELECT * FROM referencia WHERE cod_produto=?", (cod,)).fetchone()
    nova = r is None
    if nova:
        t = agora()
        con.execute(
            "INSERT INTO referencia (cod_produto, tem_piloto, status, criado_por, criado_em, atualizado_em) "
            "VALUES (?,?,?,?,?,?)", (cod, 1 if tem_piloto else 0, "em_andamento", usuario["id"], t, t))
    elif not r["piloto_definido"]:
        con.execute("UPDATE referencia SET tem_piloto=?, piloto_definido=1 WHERE cod_produto=?",
                    (1 if tem_piloto else 0, cod))
    etapas.iniciar_digitalizacao(con, cod, usuario)
    return obter(con, cod), nova


def criar_recebida(con, cod: str, usuario_id: int) -> bool:
    """Recebimento da AMC: a referência nasce sem fotos e com a peça piloto a responder. True se criou."""
    if con.execute("SELECT 1 FROM referencia WHERE cod_produto=?", (cod,)).fetchone():
        return False
    t = agora()
    con.execute(
        "INSERT INTO referencia (cod_produto, tem_piloto, status, criado_por, criado_em, atualizado_em, piloto_definido) "
        "VALUES (?,1,'em_andamento',?,?,?,0)", (cod, usuario_id, t, t))
    return True


def listar(con, busca: str = "", status: str = "", limite: int = 2000):
    sql = ("SELECT r.*, u.login AS criado_por_login, COUNT(f.id) AS fotos, "
           "COALESCE(SUM(f.tamanho_bytes),0) AS bytes, "
           # miniatura da lista (spec item 7): a Piloto frente; sem ela, a ficha técnica
           "(SELECT c.id FROM foto c WHERE c.cod_produto = r.cod_produto "
           "AND c.papel IN ('piloto-frente','ficha-tecnica') "
           "ORDER BY c.papel = 'piloto-frente' DESC, c.sequencia LIMIT 1) AS capa_id FROM referencia r "
           "LEFT JOIN foto f ON f.cod_produto = r.cod_produto "
           "LEFT JOIN usuario u ON u.id = r.criado_por WHERE 1=1")
    args: list = []
    digitos = re.sub(r"\D", "", busca or "").lstrip("0")
    if digitos:
        sql += " AND r.cod_produto LIKE ?"
        args.append(f"%{digitos}%")
    if status in STATUS:
        sql += " AND r.status = ?"
        args.append(status)
    sql += " GROUP BY r.cod_produto ORDER BY r.atualizado_em DESC LIMIT ?"
    args.append(limite)
    return [dict(r) for r in con.execute(sql, args)]


def tocar(con, cod: str) -> None:
    con.execute("UPDATE referencia SET atualizado_em=? WHERE cod_produto=?", (agora(), cod))


PAPEIS_PILOTO = ("piloto-frente", "piloto-costas", "piloto-detalhe")


def completa_por_paineis(con, r) -> bool:
    """Painéis informados e uma foto da piloto: completa (spec, funcionalidade 6, decisão de 10/12/2026)."""
    if r["paineis"] is None:
        return False
    return con.execute(f"SELECT 1 FROM foto WHERE cod_produto=? AND papel IN ({','.join('?' * len(PAPEIS_PILOTO))})",
                       (r["cod_produto"], *PAPEIS_PILOTO)).fetchone() is not None


def definir_status(con, cod: str, status: str, usuario_id: int) -> None:
    """Selo Fotos editado à mão no detalhe. Não mexe nas etapas."""
    if status not in STATUS:
        raise ValueError(f"status inválido: {status}")
    obter(con, cod)
    t = agora()
    if status == "completa":
        con.execute("UPDATE referencia SET status='completa', concluido_por=?, concluido_em=?, atualizado_em=? "
                    "WHERE cod_produto=?", (usuario_id, t, t, cod))
    else:
        con.execute("UPDATE referencia SET status='em_andamento', concluido_por=NULL, concluido_em=NULL, atualizado_em=? "
                    "WHERE cod_produto=?", (t, cod))


def recalcular_status(con, cod: str, usuario_id: int | None = None) -> None:
    """Completa que perdeu uma obrigatória (e não vale pelos painéis) volta a em_andamento;
    em andamento com painéis e foto da piloto vira completa."""
    from app.modules.fotos import service as fotos
    r = obter(con, cod)
    por_paineis = completa_por_paineis(con, r)
    if r["status"] == "em_andamento" and por_paineis:
        con.execute("UPDATE referencia SET status='completa', concluido_por=?, concluido_em=? WHERE cod_produto=?",
                    (usuario_id or r["criado_por"], agora(), cod))
        return
    if r["status"] == "completa" and not por_paineis and fotos.faltantes(con, cod):
        from app.modules.etapas import service as etapas
        con.execute("UPDATE referencia SET status='em_andamento', concluido_por=NULL, concluido_em=NULL "
                    "WHERE cod_produto=?", (cod,))
        etapas.reabrir_digitalizacao(con, cod, None)


def concluir(con, cod: str, usuario) -> list[str]:
    """Devolve a lista do que falta; vazia = concluiu. Quem conclui fica com a referência no Meu trabalho
    e a Digitalização é concluída (spec)."""
    from app.modules.etapas import service as etapas
    from app.modules.fotos import service as fotos
    obter(con, cod)
    falta = fotos.faltantes(con, cod)
    if not falta:
        t = agora()
        con.execute("UPDATE referencia SET status='completa', atualizado_em=?, concluido_por=?, concluido_em=? "
                    "WHERE cod_produto=?", (t, usuario["id"], t, cod))
        etapas.concluir_digitalizacao(con, cod, usuario)
    return falta


def excluir(con, storage, cod: str) -> list[str]:
    """Apaga a referência e tudo dela no banco (fotos, etapas, histórico); os arquivos vão para `lixeira/`
    no armazenamento (spec, funcionalidade 23). Primeiro o banco, depois os arquivos: se um arquivo faltar,
    a referência some do mesmo jeito e o problema volta na lista. Devolve as chaves que não deu para mover."""
    obter(con, cod)
    chaves = [k for f in con.execute("SELECT objeto, miniatura FROM foto WHERE cod_produto=?", (cod,))
              for k in (f["objeto"], f["miniatura"])]
    for tabela in ("foto", "etapa_referencia", "etapa_historico", "referencia"):
        con.execute(f"DELETE FROM {tabela} WHERE cod_produto=?", (cod,))
    falhas = []
    for k in chaves:
        try:
            storage.mover(k, f"lixeira/{k}")
        except Exception:
            falhas.append(k)
    return falhas


def definir_observacao(con, cod: str, texto: str) -> None:
    obter(con, cod)
    con.execute("UPDATE referencia SET observacao=?, atualizado_em=? WHERE cod_produto=?", (texto, agora(), cod))


# --- Meu trabalho -----------------------------------------------------------
BRASILIA = timezone(timedelta(hours=-3))  # sem horário de verão desde 2019 (spec)
SITUACOES = ("todas", "concluidas", "incompletas")


def _dia(texto: str, padrao: date) -> date:
    if not texto:
        return padrao
    try:
        return date.fromisoformat(texto)
    except ValueError:
        raise ValueError(f"data inválida: {texto!r} (use AAAA-MM-DD)")


def _utc(d: date) -> str:
    return datetime.combine(d, time(0), BRASILIA).astimezone(timezone.utc).isoformat(timespec="seconds")


def _local(iso: str) -> datetime:
    return datetime.fromisoformat(iso).astimezone(BRASILIA)


def trabalho_de(con, usuario_id: int, de: str = "", ate: str = "", situacao: str = "todas", busca: str = "") -> dict:
    """O que a pessoa fez no período (dias de Brasília, inclusive). Spec: funcionalidade 11."""
    from app.modules.fotos import service as fotos
    hoje = datetime.now(BRASILIA).date()
    d0, d1 = _dia(de, hoje), _dia(ate, hoje)
    if d1 < d0:
        raise ValueError("a data final é anterior à inicial")
    if situacao not in SITUACOES:
        raise ValueError(f"situação inválida: {situacao}")
    ini, fim = _utc(d0), _utc(d1 + timedelta(days=1))

    itens = []
    for r in con.execute(
            "SELECT cod_produto, concluido_em FROM referencia WHERE status='completa' AND concluido_por=? "
            "AND concluido_em >= ? AND concluido_em < ?", (usuario_id, ini, fim)):
        itens.append({"cod_produto": r["cod_produto"], "situacao": "concluida", "quando": r["concluido_em"]})
    for r in con.execute(
            "SELECT r.cod_produto, MAX(MAX(COALESCE(f.enviado_em, ''), COALESCE(e.inicio_em, ''))) AS quando "
            "FROM referencia r LEFT JOIN foto f ON f.cod_produto=r.cod_produto AND f.enviado_por=? "
            "LEFT JOIN etapa_referencia e ON e.cod_produto=r.cod_produto AND e.etapa='digitalizacao' AND e.registrado_por=? "
            "WHERE r.status='em_andamento' AND (e.id IS NOT NULL OR f.id IS NOT NULL) GROUP BY r.cod_produto",
            (usuario_id, usuario_id)):
        if ini <= r["quando"] < fim:
            itens.append({"cod_produto": r["cod_produto"], "situacao": "incompleta", "quando": r["quando"]})

    resumo = {"concluidas": sum(i["situacao"] == "concluida" for i in itens),
              "incompletas": sum(i["situacao"] == "incompleta" for i in itens),
              "fotos": con.execute("SELECT COUNT(*) FROM foto WHERE enviado_por=? AND enviado_em >= ? AND enviado_em < ?",
                                   (usuario_id, ini, fim)).fetchone()[0]}

    digitos = re.sub(r"\D", "", busca or "").lstrip("0")
    if situacao != "todas":
        itens = [i for i in itens if i["situacao"] == situacao[:-1]]
    if digitos:
        itens = [i for i in itens if digitos in i["cod_produto"]]

    dias: dict[str, dict] = {}
    for i in sorted(itens, key=lambda i: i["quando"], reverse=True):
        local = _local(i["quando"])
        fotos_total, fotos_minhas = con.execute(
            "SELECT COUNT(*), COALESCE(SUM(enviado_por=?),0) FROM foto WHERE cod_produto=?",
            (usuario_id, i["cod_produto"])).fetchone()
        i.update(hora=local.strftime("%H:%M"), fotos=fotos_total, fotos_minhas=fotos_minhas,
                 faltantes=len(fotos.faltantes(con, i["cod_produto"])) if i["situacao"] == "incompleta" else 0)
        dia = dias.setdefault(local.date().isoformat(), {"data": local.date().isoformat(), "concluidas": 0, "itens": []})
        dia["concluidas"] += i["situacao"] == "concluida"
        dia["itens"].append(i)
    return {"de": d0.isoformat(), "ate": d1.isoformat(), "hoje": hoje.isoformat(), "resumo": resumo,
            "dias": list(dias.values())}
