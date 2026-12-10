from fastapi import APIRouter, Depends, HTTPException, Request

from app.modules.fotos.papeis import POR_CODIGO
from app.modules.referencias import service as referencias
from app.modules.usuarios.router import exige

from . import service

router = APIRouter(prefix="/api")


@router.get("/sugestao")
def estado(request: Request, _=Depends(exige("referencias"))):
    return {"ligada": request.app.state.cliente_ia is not None, "modelo": service.MODELO}


@router.get("/fotos")
def listar(request: Request, papel: str = "a-classificar", _=Depends(exige("referencias"))):
    if papel not in POR_CODIGO:
        raise HTTPException(422, f"papel desconhecido: {papel}")
    return service.listar(request.app.state.con, papel)


@router.post("/fotos/{foto_id}/sugerir")
def sugerir(foto_id: int, request: Request, _=Depends(exige("cadastros"))):
    st = request.app.state
    try:
        return service.sugerir(st.con, st.storage, st.cliente_ia, foto_id)
    except service.SemChave as e:
        raise HTTPException(503, str(e))
    except referencias.NaoEncontrada:
        raise HTTPException(404, "foto não encontrada")
    except Exception as e:  # erro da API da Anthropic (saldo, limite, rede): a tela mostra e segue
        if type(e).__module__.startswith("anthropic"):
            raise HTTPException(502, f"IA indisponível: {getattr(e, 'message', None) or e}")
        raise
