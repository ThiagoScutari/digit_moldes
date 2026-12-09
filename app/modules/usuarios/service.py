import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from app.db import agora

from .permissoes import NOMES, PERFIS, areas, inicio

ITERACOES = 200_000
DIAS_SESSAO = 30
SENHA_MINIMA = 8


class Recusado(ValueError):
    """Regra de usuário violada. codigo_http diz como a API responde."""

    def __init__(self, mensagem: str, codigo_http: int):
        super().__init__(mensagem)
        self.codigo_http = codigo_http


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


def _validar_senha(senha: str) -> None:
    if len(senha or "") < SENHA_MINIMA:
        raise Recusado(f"a senha precisa ter pelo menos {SENHA_MINIMA} caracteres", 422)


def _validar_perfil(perfil: str) -> None:
    if perfil not in PERFIS:
        raise Recusado(f"perfil inválido: {perfil}", 422)


def criar_usuario(con, login: str, nome: str, senha: str, perfil: str) -> int:
    login, nome = (login or "").strip().lower(), (nome or "").strip()
    if not login or not nome:
        raise Recusado("informe nome e login", 422)
    _validar_perfil(perfil)
    _validar_senha(senha)
    if con.execute("SELECT 1 FROM usuario WHERE login=?", (login,)).fetchone():
        raise Recusado(f"o login {login} já existe", 409)
    cur = con.execute(
        "INSERT INTO usuario (login, nome, senha_hash, perfil, criado_em, ativo) VALUES (?,?,?,?,?,1)",
        (login, nome, hash_senha(senha), perfil, agora()),
    )
    return cur.lastrowid


def garantir_admin(con, login: str, senha: str) -> None:
    """Cria o admin do .env só se o login ainda não existe (desativado continua desativado)."""
    if not senha:
        return
    if con.execute("SELECT 1 FROM usuario WHERE login=?", (login,)).fetchone():
        return
    con.execute(
        "INSERT INTO usuario (login, nome, senha_hash, perfil, criado_em, ativo) VALUES (?,?,?,?,?,1)",
        (login, "Administrador", hash_senha(senha), "admin", agora()),
    )


def autenticar(con, login: str, senha: str):
    u = con.execute("SELECT * FROM usuario WHERE login=? AND ativo=1", ((login or "").strip().lower(),)).fetchone()
    if u and conferir_senha(senha, u["senha_hash"]):
        con.execute("UPDATE usuario SET ultimo_acesso=? WHERE id=?", (agora(), u["id"]))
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
    return con.execute(
        "SELECT u.* FROM sessao s JOIN usuario u ON u.id = s.usuario_id "
        "WHERE s.token=? AND s.expira_em > ? AND u.ativo=1",
        (token, agora()),
    ).fetchone()


def encerrar_sessao(con, token: str | None) -> None:
    if token:
        con.execute("DELETE FROM sessao WHERE token=?", (token,))


def encerrar_sessoes(con, usuario_id: int, exceto: str | None = None) -> None:
    con.execute("DELETE FROM sessao WHERE usuario_id=? AND token IS NOT ?", (usuario_id, exceto))


def descrever(u) -> dict:
    """O que as telas precisam saber de quem está logado."""
    return {"login": u["login"], "nome": u["nome"], "perfil": u["perfil"], "perfil_nome": NOMES[u["perfil"]],
            "areas": list(areas(u["perfil"])), "inicio": inicio(u["perfil"])}


def listar(con):
    return [dict(id=r["id"], login=r["login"], nome=r["nome"], perfil=r["perfil"], perfil_nome=NOMES[r["perfil"]],
                 ativo=bool(r["ativo"]), ultimo_acesso=r["ultimo_acesso"])
            for r in con.execute("SELECT * FROM usuario ORDER BY ativo DESC, nome")]


def alterar(con, usuario_id: int, quem_altera: int, token_atual: str | None, *, nome=None, perfil=None,
            ativo=None, senha=None) -> None:
    u = con.execute("SELECT * FROM usuario WHERE id=?", (usuario_id,)).fetchone()
    if not u:
        raise Recusado("usuário não encontrado", 404)
    proprio = usuario_id == quem_altera
    if proprio and ativo is False:
        raise Recusado("você não pode desativar a si mesmo", 409)
    if proprio and perfil is not None and perfil != "admin":
        raise Recusado("você não pode tirar o seu próprio perfil de administrador", 409)
    if perfil is not None:
        _validar_perfil(perfil)
    if senha:
        _validar_senha(senha)
    if nome is not None and not nome.strip():
        raise Recusado("o nome não pode ficar vazio", 422)
    if nome is not None:
        con.execute("UPDATE usuario SET nome=? WHERE id=?", (nome.strip(), usuario_id))
    if perfil is not None:
        con.execute("UPDATE usuario SET perfil=? WHERE id=?", (perfil, usuario_id))
    if ativo is not None:
        con.execute("UPDATE usuario SET ativo=? WHERE id=?", (1 if ativo else 0, usuario_id))
        if not ativo:
            encerrar_sessoes(con, usuario_id)
    if senha:
        con.execute("UPDATE usuario SET senha_hash=? WHERE id=?", (hash_senha(senha), usuario_id))
        encerrar_sessoes(con, usuario_id, exceto=token_atual if proprio else None)


def trocar_senha(con, u, atual: str, nova: str, token_atual: str | None) -> None:
    if not conferir_senha(atual or "", u["senha_hash"]):
        raise Recusado("a senha atual não confere", 422)
    _validar_senha(nova)
    con.execute("UPDATE usuario SET senha_hash=? WHERE id=?", (hash_senha(nova), u["id"]))
    encerrar_sessoes(con, u["id"], exceto=token_atual)
