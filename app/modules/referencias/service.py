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
    if not re.fullmatch(r"\d{6,12}", s):
        raise CodigoInvalido(f"codProduto inválido: {entrada!r} (esperado de 6 a 12 dígitos)")
    return s


def obter(con, cod: str):
    r = con.execute("SELECT * FROM referencia WHERE cod_produto=?", (cod,)).fetchone()
    if not r:
        raise NaoEncontrada(cod)
    return r


def criar_ou_obter(con, entrada: str, tem_piloto: bool, usuario_id: int):
    cod = normalizar(entrada)
    r = con.execute("SELECT * FROM referencia WHERE cod_produto=?", (cod,)).fetchone()
    if r:
        return r, False
    t = agora()
    con.execute(
        "INSERT INTO referencia (cod_produto, tem_piloto, status, criado_por, criado_em, atualizado_em) "
        "VALUES (?,?,?,?,?,?)", (cod, 1 if tem_piloto else 0, "em_andamento", usuario_id, t, t))
    return obter(con, cod), True


def listar(con, busca: str = "", status: str = "", limite: int = 200):
    sql = ("SELECT r.*, u.login AS criado_por_login, COUNT(f.id) AS fotos, "
           "COALESCE(SUM(f.tamanho_bytes),0) AS bytes FROM referencia r "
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


def recalcular_status(con, cod: str) -> None:
    """Completa que perdeu uma obrigatória volta a em_andamento."""
    from app.modules.fotos import service as fotos
    r = obter(con, cod)
    if r["status"] == "completa" and fotos.faltantes(con, cod):
        con.execute("UPDATE referencia SET status='em_andamento', concluido_por=NULL, concluido_em=NULL "
                    "WHERE cod_produto=?", (cod,))


def concluir(con, cod: str, usuario_id: int | None = None) -> list[str]:
    """Devolve a lista do que falta; vazia = concluiu. Quem conclui fica com a referência no Meu trabalho."""
    from app.modules.fotos import service as fotos
    obter(con, cod)
    falta = fotos.faltantes(con, cod)
    if not falta:
        t = agora()
        con.execute("UPDATE referencia SET status='completa', atualizado_em=?, concluido_por=?, concluido_em=? "
                    "WHERE cod_produto=?", (t, usuario_id, t, cod))
    return falta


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
            "SELECT r.cod_produto, MAX(MAX(COALESCE(f.enviado_em, ''), CASE WHEN r.criado_por=? THEN r.criado_em ELSE '' END)) "
            "AS quando FROM referencia r LEFT JOIN foto f ON f.cod_produto=r.cod_produto AND f.enviado_por=? "
            "WHERE r.status='em_andamento' AND (r.criado_por=? OR f.id IS NOT NULL) GROUP BY r.cod_produto",
            (usuario_id, usuario_id, usuario_id)):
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
