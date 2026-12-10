"""Monolito modular: API em /api, telas estáticas de web/."""
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.config import Config
from app.db import conectar
from app.modules.cadastros.router import router as cadastros_router
from app.modules.downloads.router import router as downloads_router
from app.modules.etapas.router import router as etapas_router
from app.modules.fotos.router import router as fotos_router
from app.modules.referencias.router import router as referencias_router
from app.modules.relatorios.router import router as relatorios_router
from app.modules.sugestao.router import router as sugestao_router
from app.modules.usuarios import service as usuarios
from app.modules.usuarios.router import router as usuarios_router

log = logging.getLogger("moldes")
WEB = Path(__file__).resolve().parents[1] / "web"


def criar_app(config: Config | None = None, storage=None) -> FastAPI:
    config = config or Config()
    app = FastAPI(title="Moldes", docs_url=None, redoc_url=None)
    app.state.config = config
    app.state.con = conectar(config.db_path)
    if storage is None and config.minio_endpoint == "memoria":
        from app.storage import MemoriaStorage  # só para desenvolvimento local: some ao reiniciar
        storage = MemoriaStorage()
    if storage is None:
        from app.storage import MinioStorage
        storage = MinioStorage(config.minio_endpoint, config.minio_access_key, config.minio_secret_key,
                               config.minio_bucket, config.minio_secure)
    app.state.storage = storage
    usuarios.garantir_admin(app.state.con, config.admin_login, config.admin_senha)
    app.state.cliente_ia = None  # sugestão de papel (ADR-009): só com a chave
    if config.anthropic_api_key:
        import anthropic
        app.state.cliente_ia = anthropic.Anthropic(api_key=config.anthropic_api_key, timeout=60.0)
    print(f"[moldes] configuracao efetiva: {config.resumo()}", flush=True)

    for r in (usuarios_router, referencias_router, fotos_router, downloads_router, cadastros_router, etapas_router,
              relatorios_router, sugestao_router):
        app.include_router(r)

    @app.get("/api/health")
    def health():
        app.state.con.execute("SELECT 1")
        return {"ok": True}

    @app.get("/")
    def raiz():
        return RedirectResponse("/inicio/")

    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
    return app


def app_factory() -> FastAPI:
    return criar_app()
