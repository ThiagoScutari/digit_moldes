import re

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
        con.execute("UPDATE referencia SET status='em_andamento' WHERE cod_produto=?", (cod,))


def concluir(con, cod: str) -> list[str]:
    """Devolve a lista do que falta; vazia = concluiu."""
    from app.modules.fotos import service as fotos
    obter(con, cod)
    falta = fotos.faltantes(con, cod)
    if not falta:
        con.execute("UPDATE referencia SET status='completa', atualizado_em=? WHERE cod_produto=?", (agora(), cod))
    return falta


def definir_observacao(con, cod: str, texto: str) -> None:
    obter(con, cod)
    con.execute("UPDATE referencia SET observacao=?, atualizado_em=? WHERE cod_produto=?", (texto, agora(), cod))
