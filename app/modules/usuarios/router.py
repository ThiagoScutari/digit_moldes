from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from . import service
from .permissoes import areas

router = APIRouter(prefix="/api")
COOKIE = "moldes_sessao"
SEM_ACESSO = "Seu perfil não tem acesso a esta área"


def _con(request: Request):
    return request.app.state.con


def usuario_atual(request: Request):
    u = service.usuario_da_sessao(_con(request), request.cookies.get(COOKIE))
    if not u:
        raise HTTPException(401, "faça login")
    return u


def exige(*permitidas: str):
    """Dependência de rota: passa quem tem pelo menos uma das áreas (matriz em permissoes.py)."""
    def _dep(u=Depends(usuario_atual)):
        if not set(permitidas) & set(areas(u["perfil"])):
            raise HTTPException(403, SEM_ACESSO)
        return u
    _dep.areas = permitidas  # o teste da matriz lê daqui
    return _dep


class Login(BaseModel):
    login: str
    senha: str


class NovoUsuario(BaseModel):
    login: str
    nome: str
    senha: str
    perfil: str


class Alteracao(BaseModel):
    nome: str | None = None
    perfil: str | None = None
    ativo: bool | None = None
    senha: str | None = None


class TrocaSenha(BaseModel):
    atual: str
    nova: str


def _recusa(e: service.Recusado):
    raise HTTPException(e.codigo_http, str(e))


@router.post("/login")
def login(dados: Login, request: Request, response: Response):
    con = _con(request)
    u = service.autenticar(con, dados.login, dados.senha)
    if not u:
        raise HTTPException(401, "usuário ou senha incorretos")
    token = service.criar_sessao(con, u["id"])
    response.set_cookie(COOKIE, token, max_age=service.DIAS_SESSAO * 86400, httponly=True,
                        samesite="lax", secure=request.app.state.config.cookie_secure)
    return service.descrever(u)


@router.post("/logout")
def logout(request: Request, response: Response):
    service.encerrar_sessao(_con(request), request.cookies.get(COOKIE))
    response.delete_cookie(COOKIE)
    return {"ok": True}


@router.get("/me")
def me(u=Depends(usuario_atual)):
    return service.descrever(u)


@router.post("/me/senha")
def trocar_senha(dados: TrocaSenha, request: Request, u=Depends(usuario_atual)):
    try:
        service.trocar_senha(_con(request), u, dados.atual, dados.nova, request.cookies.get(COOKIE))
    except service.Recusado as e:
        _recusa(e)
    return {"ok": True}


@router.get("/usuarios")
def listar(request: Request, _=Depends(exige("usuarios"))):
    return service.listar(_con(request))


@router.post("/usuarios", status_code=201)
def criar(dados: NovoUsuario, request: Request, _=Depends(exige("usuarios"))):
    try:
        uid = service.criar_usuario(_con(request), dados.login, dados.nome, dados.senha, dados.perfil)
    except service.Recusado as e:
        _recusa(e)
    return {"id": uid}


@router.put("/usuarios/{usuario_id}")
def alterar(usuario_id: int, dados: Alteracao, request: Request, u=Depends(exige("usuarios"))):
    con = _con(request)
    try:
        service.alterar(con, usuario_id, u["id"], request.cookies.get(COOKIE), nome=dados.nome,
                        perfil=dados.perfil, ativo=dados.ativo, senha=dados.senha or None)
    except service.Recusado as e:
        _recusa(e)
    return next(x for x in service.listar(con) if x["id"] == usuario_id)
