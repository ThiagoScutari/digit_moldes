from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from app.modules.fotos import service as fotos
from app.modules.fotos.papeis import papeis_da_referencia
from app.modules.usuarios.router import exige

from . import service

router = APIRouter(prefix="/api")


class NovaReferencia(BaseModel):
    cod_produto: str
    tem_piloto: bool


class Observacao(BaseModel):
    observacao: str


def _con(request: Request):
    return request.app.state.con


def _cod(entrada: str) -> str:
    try:
        return service.normalizar(entrada)
    except service.CodigoInvalido as e:
        raise HTTPException(422, str(e))


def detalhe(con, cod: str) -> dict:
    try:
        r = service.obter(con, cod)
    except service.NaoEncontrada:
        raise HTTPException(404, f"referência {cod} não encontrada")
    lista = fotos.listar(con, cod)
    return {
        "cod_produto": r["cod_produto"], "tem_piloto": bool(r["tem_piloto"]), "status": r["status"],
        "observacao": r["observacao"] or "", "criado_em": r["criado_em"], "atualizado_em": r["atualizado_em"],
        "fotos": lista, "faltantes": fotos.faltantes(con, cod),
        "bytes": sum(f["tamanho_bytes"] for f in lista),
        "papeis": [p.codigo for p in papeis_da_referencia(bool(r["tem_piloto"]))],
    }


@router.get("/referencias/normalizar")
def normalizar(cod: str, request: Request, _=Depends(exige("digitalizar", "referencias"))):
    c = _cod(cod)
    existe = _con(request).execute("SELECT 1 FROM referencia WHERE cod_produto=?", (c,)).fetchone()
    return {"cod_produto": c, "existe": bool(existe)}


@router.get("/referencias")
def listar(request: Request, q: str = "", status: str = "", _=Depends(exige("referencias"))):
    return service.listar(_con(request), q, status)


@router.post("/referencias")
def criar(dados: NovaReferencia, request: Request, u=Depends(exige("digitalizar"))):
    con = _con(request)
    try:
        r, nova = service.criar_ou_obter(con, dados.cod_produto, dados.tem_piloto, u["id"])
    except service.CodigoInvalido as e:
        raise HTTPException(422, str(e))
    return {"nova": nova, **detalhe(con, r["cod_produto"])}


@router.get("/referencias/{cod}")
def ver(cod: str, request: Request, _=Depends(exige("digitalizar", "referencias"))):
    return detalhe(_con(request), _cod(cod))


@router.post("/referencias/{cod}/concluir")
def concluir(cod: str, request: Request, u=Depends(exige("digitalizar"))):
    con = _con(request)
    c = _cod(cod)
    try:
        falta = service.concluir(con, c, u["id"])
    except service.NaoEncontrada:
        raise HTTPException(404, f"referência {c} não encontrada")
    if falta:
        raise HTTPException(409, {"mensagem": "faltam fotos obrigatórias", "faltantes": falta})
    return detalhe(con, c)


@router.put("/referencias/{cod}/observacao")
def observar(cod: str, dados: Observacao, request: Request, _=Depends(exige("referencias"))):
    con = _con(request)
    c = _cod(cod)
    try:
        service.definir_observacao(con, c, dados.observacao.strip())
    except service.NaoEncontrada:
        raise HTTPException(404, f"referência {c} não encontrada")
    return detalhe(con, c)


@router.get("/meu-trabalho")
def meu_trabalho(request: Request, de: str = "", ate: str = "", situacao: str = "todas", q: str = "",
                 u=Depends(exige("meu_trabalho"))):
    try:
        return service.trabalho_de(_con(request), u["id"], de, ate, situacao, q)
    except ValueError as e:
        raise HTTPException(422, str(e))
