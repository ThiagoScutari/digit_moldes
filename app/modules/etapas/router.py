from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from app.modules.referencias import service as referencias
from app.modules.usuarios.router import exige

from . import service

router = APIRouter(prefix="/api")


class Movimento(BaseModel):
    para: str
    pessoa_id: int | None = None
    nf: str | None = None


class Recebimento(BaseModel):
    codigos: str


class Lote(BaseModel):
    codigos: str
    para: str
    nf: str | None = None
    data: str | None = None
    simular: bool = True


def _cod(con, entrada: str) -> str:
    try:
        c = referencias.normalizar(entrada)
        referencias.obter(con, c)
        return c
    except referencias.CodigoInvalido as e:
        raise HTTPException(422, str(e))
    except referencias.NaoEncontrada:
        raise HTTPException(404, "referência não encontrada")


@router.get("/etapas")
def definicoes(_=Depends(exige("quadro_ver", "referencias"))):
    return service.definicoes()


@router.get("/quadro")
def quadro(request: Request, faturadas_dias: int = 30, _=Depends(exige("quadro_ver"))):
    return service.quadro(request.app.state.con, faturadas_dias)


@router.post("/referencias/{cod}/mover")
def mover(cod: str, dados: Movimento, request: Request, u=Depends(exige("quadro_mover"))):
    con = request.app.state.con
    c = _cod(con, cod)
    try:
        service.mover(con, c, dados.para, u["id"], dados.pessoa_id, dados.nf)
    except service.Recusada as e:
        raise HTTPException(e.codigo_http, str(e))
    return service.descrever(con, c)


@router.post("/referencias/{cod}/etapas/{etapa}/concluir")
def concluir(cod: str, etapa: str, request: Request, u=Depends(exige("quadro_mover"))):
    con = request.app.state.con
    c = _cod(con, cod)
    try:
        service.concluir(con, c, etapa, u["id"])
    except service.Recusada as e:
        raise HTTPException(e.codigo_http, str(e))
    return service.descrever(con, c)


@router.post("/recebimentos")
def receber(dados: Recebimento, request: Request, u=Depends(exige("quadro_mover"))):
    r = service.receber(request.app.state.con, dados.codigos, u["id"])
    if not (r["novas"] or r["existentes"] or r["invalidos"]):
        raise HTTPException(422, "nenhum codProduto informado")
    return r


@router.post("/lotes")
def em_lote(dados: Lote, request: Request, u=Depends(exige("quadro_mover"))):
    try:
        r = service.lote(request.app.state.con, dados.codigos, dados.para, u["id"], dados.nf, dados.data, dados.simular)
    except service.Recusada as e:
        raise HTTPException(e.codigo_http, str(e))
    if not any(r[k] for k in ("aplicadas", "ja_estavam", "adiante", "nao_encontradas", "invalidos")):
        raise HTTPException(422, "nenhum codProduto informado")
    return r
