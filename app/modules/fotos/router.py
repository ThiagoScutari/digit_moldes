from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel

from app.modules.referencias import service as referencias
from app.modules.usuarios.router import exige, usuario_atual

from . import service
from .papeis import PAPEIS

router = APIRouter(prefix="/api")
LIMITE_BYTES = 40 * 1024 * 1024


def _ctx(request: Request):
    return request.app.state.con, request.app.state.storage


@router.get("/papeis")
def papeis(_=Depends(usuario_atual)):
    return [p.__dict__ for p in PAPEIS]


@router.post("/referencias/{cod}/fotos", status_code=201)
async def enviar(cod: str, request: Request, papel: str = Form(...), arquivo: UploadFile = File(...),
                 u=Depends(exige("digitalizar"))):
    con, storage = _ctx(request)
    try:
        c = referencias.normalizar(cod)
        dados = await arquivo.read(LIMITE_BYTES + 1)
        if len(dados) > LIMITE_BYTES:
            raise service.Recusada("arquivo acima de 40 MB", 413)
        return service.enviar(con, storage, c, papel, dados, u["id"])
    except referencias.CodigoInvalido as e:
        raise HTTPException(422, str(e))
    except referencias.NaoEncontrada:
        raise HTTPException(404, "referência não encontrada")
    except service.Recusada as e:
        raise HTTPException(e.codigo_http, str(e))


@router.delete("/fotos/{foto_id}")
def apagar(foto_id: int, request: Request, _=Depends(exige("digitalizar"))):
    con, storage = _ctx(request)
    try:
        service.apagar(con, storage, foto_id)
    except referencias.NaoEncontrada:
        raise HTTPException(404, "foto não encontrada")
    return {"ok": True}


class NovoPapel(BaseModel):
    papel: str


class PaineisDaFoto(BaseModel):
    paineis: int | None = None


@router.put("/fotos/{foto_id}/papel")
def mudar_papel(foto_id: int, dados: NovoPapel, request: Request, u=Depends(exige("referencias"))):
    con, _ = _ctx(request)
    _foto(con, foto_id)
    try:
        service.mudar_papel(con, foto_id, dados.papel, u["id"])
    except service.Recusada as e:
        raise HTTPException(e.codigo_http, str(e))
    return service.descrever(con, foto_id)


@router.put("/fotos/{foto_id}/paineis")
def paineis(foto_id: int, dados: PaineisDaFoto, request: Request, u=Depends(exige("referencias"))):
    con, _ = _ctx(request)
    _foto(con, foto_id)
    try:
        service.definir_paineis(con, foto_id, dados.paineis, u["id"])
    except service.Recusada as e:
        raise HTTPException(e.codigo_http, str(e))
    return service.descrever(con, foto_id)


def _foto(con, foto_id):
    try:
        return service.obter(con, foto_id)
    except referencias.NaoEncontrada:
        raise HTTPException(404, "foto não encontrada")


@router.get("/fotos/{foto_id}/miniatura")
def miniatura(foto_id: int, request: Request, _=Depends(exige("digitalizar", "referencias"))):
    con, storage = _ctx(request)
    f = _foto(con, foto_id)
    return Response(storage.ler(f["miniatura"]), media_type="image/jpeg",
                    headers={"Cache-Control": "private, max-age=86400"})


@router.get("/fotos/{foto_id}/original")
def original(foto_id: int, request: Request, _=Depends(exige("referencias"))):
    con, storage = _ctx(request)
    f = _foto(con, foto_id)
    nome = service.descrever(con, foto_id)["nome"]
    tipo = "image/png" if nome.endswith(".png") else "image/jpeg"
    return StreamingResponse(storage.ler_stream(f["objeto"]), media_type=tipo, headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(nome)}",
        "Content-Length": str(f["tamanho_bytes"])})
