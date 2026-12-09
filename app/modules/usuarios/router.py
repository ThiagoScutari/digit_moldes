from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from . import service

router = APIRouter(prefix="/api")
COOKIE = "moldes_sessao"


def _con(request: Request):
    return request.app.state.con


def usuario_atual(request: Request):
    u = service.usuario_da_sessao(_con(request), request.cookies.get(COOKIE))
    if not u:
        raise HTTPException(401, "faça login")
    return u


def exige_envio(u=Depends(usuario_atual)):
    if u["perfil"] not in service.PERFIS_QUE_ENVIAM:
        raise HTTPException(403, "seu perfil só consulta")
    return u


def exige_admin(u=Depends(usuario_atual)):
    if u["perfil"] != "admin":
        raise HTTPException(403, "só administrador")
    return u


class Login(BaseModel):
    login: str
    senha: str


class NovoUsuario(BaseModel):
    login: str
    nome: str
    senha: str
    perfil: str


@router.post("/login")
def login(dados: Login, request: Request, response: Response):
    con = _con(request)
    u = service.autenticar(con, dados.login.strip(), dados.senha)
    if not u:
        raise HTTPException(401, "usuário ou senha incorretos")
    token = service.criar_sessao(con, u["id"])
    response.set_cookie(COOKIE, token, max_age=service.DIAS_SESSAO * 86400, httponly=True,
                        samesite="lax", secure=request.app.state.config.cookie_secure)
    return {"login": u["login"], "nome": u["nome"], "perfil": u["perfil"]}


@router.post("/logout")
def logout(request: Request, response: Response):
    service.encerrar_sessao(_con(request), request.cookies.get(COOKIE))
    response.delete_cookie(COOKIE)
    return {"ok": True}


@router.get("/me")
def me(u=Depends(usuario_atual)):
    return {"login": u["login"], "nome": u["nome"], "perfil": u["perfil"]}


@router.get("/usuarios")
def listar(request: Request, _=Depends(exige_admin)):
    return service.listar(_con(request))


@router.post("/usuarios", status_code=201)
def criar(dados: NovoUsuario, request: Request, _=Depends(exige_admin)):
    try:
        uid = service.criar_usuario(_con(request), dados.login.strip(), dados.nome, dados.senha, dados.perfil)
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception:
        raise HTTPException(409, "login já existe")
    return {"id": uid}
