import io
import os

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.config import Config
from app.main import criar_app
from app.modules.usuarios import service as usuarios
from app.storage import MemoriaStorage


def jpeg(cor=(200, 100, 50), tamanho=(1200, 800), exif_gps=False) -> bytes:
    img = Image.new("RGB", tamanho, cor)
    img.paste(Image.frombytes("RGB", (64, 64), os.urandom(64 * 64 * 3)), (0, 0))  # bytes únicos por foto
    saida = io.BytesIO()
    if exif_gps:
        exif = Image.Exif()
        exif[0x8825] = {1: "S", 2: (23.0, 33.0, 0.0)}  # GPSInfo
        exif[0x010F] = "samsung"
        img.save(saida, "JPEG", exif=exif)
    else:
        img.save(saida, "JPEG")
    return saida.getvalue()


@pytest.fixture
def app():
    cfg = Config(db_path=":memory:", cookie_secure=False, admin_login="admin", admin_senha="senha-admin")
    a = criar_app(cfg, storage=MemoriaStorage())
    usuarios.criar_usuario(a.state.con, "deborah", "Deborah", "senha-foto", "admin")
    usuarios.criar_usuario(a.state.con, "fran", "Fran", "senha-fran", "digitalizacao_relatorios")
    usuarios.criar_usuario(a.state.con, "laura", "Laura", "senha-laura", "digitalizacao")
    return a


def _logado(app, login, senha):
    c = TestClient(app)
    assert c.post("/api/login", json={"login": login, "senha": senha}).status_code == 200
    return c


@pytest.fixture
def cli(app):
    return _logado(app, "deborah", "senha-foto")


@pytest.fixture
def fran(app):
    return _logado(app, "fran", "senha-fran")


@pytest.fixture
def laura(app):
    return _logado(app, "laura", "senha-laura")


def logar(app, login, senha):
    return _logado(app, login, senha)


@pytest.fixture
def anonimo(app):
    return TestClient(app)


def enviar(cli, cod, papel, dados=None):
    if dados is None:
        dados = jpeg()
    return cli.post(f"/api/referencias/{cod}/fotos", data={"papel": papel},
                    files={"arquivo": ("foto.jpg", dados, "image/jpeg")})
