from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from app.modules.usuarios.router import exige, usuario_atual

from . import service

router = APIRouter(prefix="/api")


class Codigo(BaseModel):
    codigo: str
    nome: str


class Pessoa(BaseModel):
    nome: str
    tipo: str
    ativo: bool = True


class Limites(BaseModel):
    basico: int
    medio: int


def _con(request: Request):
    return request.app.state.con


def _recusa(e: service.Recusado):
    raise HTTPException(e.codigo_http, str(e))


@router.get("/catalogo")
def catalogo(request: Request, _=Depends(usuario_atual)):
    """Nomes de tipos, marcas, pessoas e limites: filtros e janelas de todas as telas."""
    return service.catalogo(_con(request))


def _rotas_de_codigo(caminho: str, tabela: str):
    @router.put(f"/cadastros/{caminho}")
    def salvar(dados: Codigo, request: Request, _=Depends(exige("cadastros"))):
        try:
            service.salvar_codigo(_con(request), tabela, dados.codigo, dados.nome)
        except service.Recusado as e:
            _recusa(e)
        return service.catalogo(_con(request))

    @router.delete(f"/cadastros/{caminho}/{{codigo}}")
    def apagar(codigo: str, request: Request, _=Depends(exige("cadastros"))):
        try:
            service.apagar_codigo(_con(request), tabela, codigo)
        except service.Recusado as e:
            _recusa(e)
        return service.catalogo(_con(request))
    salvar.__name__ = f"salvar_{caminho}"
    apagar.__name__ = f"apagar_{caminho}"


_rotas_de_codigo("tipos", "tipo_peca")
_rotas_de_codigo("marcas", "marca")


@router.post("/cadastros/pessoas", status_code=201)
def criar_pessoa(dados: Pessoa, request: Request, _=Depends(exige("cadastros"))):
    try:
        return {"id": service.salvar_pessoa(_con(request), None, dados.nome, dados.tipo, dados.ativo)}
    except service.Recusado as e:
        _recusa(e)


@router.put("/cadastros/pessoas/{pessoa_id}")
def alterar_pessoa(pessoa_id: int, dados: Pessoa, request: Request, _=Depends(exige("cadastros"))):
    try:
        service.salvar_pessoa(_con(request), pessoa_id, dados.nome, dados.tipo, dados.ativo)
    except service.Recusado as e:
        _recusa(e)
    return service.catalogo(_con(request))


@router.put("/cadastros/limites")
def limites(dados: Limites, request: Request, _=Depends(exige("cadastros"))):
    try:
        service.salvar_limites(_con(request), dados.basico, dados.medio)
    except service.Recusado as e:
        _recusa(e)
    return service.catalogo(_con(request))
