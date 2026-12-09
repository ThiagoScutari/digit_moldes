import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from app.db import agora

PERFIS = ("fotografa", "consulta", "admin")
PERFIS_QUE_ENVIAM = ("fotografa", "admin")
ITERACOES = 200_000
DIAS_SESSAO = 30


def hash_senha(senha: str) -> str:
    sal = secrets.token_hex(16)
    dig = hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(sal), ITERACOES).hex()
    return f"pbkdf2_sha256${ITERACOES}${sal}${dig}"


def conferir_senha(senha: str, guardado: str) -> bool:
    try:
        _, it, sal, dig = guardado.split("$")
    except ValueError:
        return False
    calc = hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(sal), int(it)).hex()
    return hmac.compare_digest(calc, dig)


def criar_usuario(con, login: str, nome: str, senha: str, perfil: str) -> int:
    if perfil not in PERFIS:
        raise ValueError(f"perfil inválido: {perfil}")
    cur = con.execute(
        "INSERT INTO usuario (login, nome, senha_hash, perfil, criado_em) VALUES (?,?,?,?,?)",
        (login, nome, hash_senha(senha), perfil, agora()),
    )
    return cur.lastrowid


def garantir_admin(con, login: str, senha: str) -> None:
    if not senha:
        return
    if con.execute("SELECT 1 FROM usuario WHERE login=?", (login,)).fetchone():
        return
    criar_usuario(con, login, "Administrador", senha, "admin")


def autenticar(con, login: str, senha: str):
    u = con.execute("SELECT * FROM usuario WHERE login=?", (login,)).fetchone()
    if u and conferir_senha(senha, u["senha_hash"]):
        return u
    return None


def criar_sessao(con, usuario_id: int) -> str:
    token = secrets.token_hex(32)
    expira = (datetime.now(timezone.utc) + timedelta(days=DIAS_SESSAO)).isoformat(timespec="seconds")
    con.execute("INSERT INTO sessao (token, usuario_id, expira_em) VALUES (?,?,?)", (token, usuario_id, expira))
    return token


def usuario_da_sessao(con, token: str | None):
    if not token:
        return None
    row = con.execute(
        "SELECT u.* FROM sessao s JOIN usuario u ON u.id = s.usuario_id WHERE s.token=? AND s.expira_em > ?",
        (token, agora()),
    ).fetchone()
    return row


def encerrar_sessao(con, token: str | None) -> None:
    if token:
        con.execute("DELETE FROM sessao WHERE token=?", (token,))


def listar(con):
    return [dict(id=r["id"], login=r["login"], nome=r["nome"], perfil=r["perfil"])
            for r in con.execute("SELECT * FROM usuario ORDER BY login")]
