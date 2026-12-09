from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response

from app.modules.usuarios.router import exige

from . import service

router = APIRouter(prefix="/api")
TIPOS = {"xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "pdf": "application/pdf"}


@router.get("/relatorios")
def listar(_=Depends(exige("relatorios"))):
    return [r._asdict() for r in service.RELATORIOS]


@router.get("/relatorios/{codigo}")
def gerar(codigo: str, request: Request, de: str = "", ate: str = "", marca: str = "", tipo: str = "",
          etapa: str = "", pessoa_id: int | None = None, formato: str = "json", _=Depends(exige("relatorios"))):
    try:
        r = service.gerar(request.app.state.con, codigo, de, ate, marca, tipo, etapa, pessoa_id)
    except service.Recusado as e:
        raise HTTPException(404 if "desconhecido" in str(e) and "relatório" in str(e) else 422, str(e))
    if formato == "json":
        return r
    if formato not in TIPOS:
        raise HTTPException(422, "formato: json, xlsx ou pdf")
    corpo = service.para_xlsx(r) if formato == "xlsx" else service.para_pdf(r)
    nome = f"{codigo}_{r['de']}_a_{r['ate']}.{formato}" if service.POR_CODIGO[codigo].usa_periodo else f"{codigo}.{formato}"
    return Response(corpo, media_type=TIPOS[formato],
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(nome)}"})
