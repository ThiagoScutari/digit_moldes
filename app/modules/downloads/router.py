from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.modules.referencias import service as referencias
from app.modules.usuarios.router import exige

from . import service

router = APIRouter(prefix="/api")


def _zip(gerador, nome: str) -> StreamingResponse:
    return StreamingResponse(gerador, media_type="application/zip",
                             headers={"Content-Disposition": f'attachment; filename="{nome}"'})


@router.get("/referencias/{cod}/zip")
def zip_referencia(cod: str, request: Request, _=Depends(exige("referencias"))):
    con, storage = request.app.state.con, request.app.state.storage
    try:
        c = referencias.normalizar(cod)
        gerador = service.zip_referencia(con, storage, c)
    except referencias.CodigoInvalido as e:
        raise HTTPException(422, str(e))
    except referencias.NaoEncontrada:
        raise HTTPException(404, "referência não encontrada")
    return _zip(gerador, f"{c}.zip")


@router.get("/downloads/conferir")
def conferir(codigos: str, request: Request, _=Depends(exige("referencias"))):
    achados, ausentes = service.conferir_codigos(request.app.state.con, _separar(codigos))
    return {"encontrados": achados, "ausentes": ausentes}


@router.get("/downloads/zip")
def zip_em_massa(codigos: str, request: Request, _=Depends(exige("referencias"))):
    con, storage = request.app.state.con, request.app.state.storage
    achados, ausentes = service.conferir_codigos(con, _separar(codigos))
    if ausentes:
        raise HTTPException(404, {"mensagem": "referências não encontradas", "ausentes": ausentes})
    if not achados:
        raise HTTPException(422, "nenhum codProduto informado")
    return _zip(service.zip_em_massa(con, storage, achados), f"moldes_{date.today().isoformat()}.zip")


def _separar(texto: str) -> list[str]:
    import re
    return [t for t in re.split(r"[\s,;]+", texto or "") if t]
