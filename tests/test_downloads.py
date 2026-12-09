import io
import zipfile

from .conftest import enviar


def _prepara(cli, cod, papeis):
    cli.post("/api/referencias", json={"cod_produto": cod, "tem_piloto": True})
    return {p: enviar(cli, cod, p).json() for p in papeis}


def test_zip_referencia_nomes_e_bytes(app, cli):
    _prepara(cli, "22202902", ["piloto-frente", "ficha-tecnica"])
    enviar(cli, "22202902", "ficha-tecnica")
    r = cli.get("/api/referencias/22202902/zip")
    assert r.headers["content-disposition"].endswith('"22202902.zip"')
    zf = zipfile.ZipFile(io.BytesIO(r.content))
    assert zf.namelist() == ["22202902_01_piloto-frente.jpg", "22202902_06_ficha-tecnica_1.jpg",
                             "22202902_06_ficha-tecnica_2.jpg"]
    originais = {app.state.storage.objetos[k] for k in app.state.storage.objetos if "/thumbs/" not in k}
    assert {zf.read(n) for n in zf.namelist()} == originais


def test_zip_em_massa_pasta_por_referencia(cli):
    _prepara(cli, "22202902", ["tag-frente"])
    _prepara(cli, "62201589", ["tag-frente"])
    r = cli.get("/api/downloads/zip", params={"codigos": "0022202902-0, 62201589"})
    assert r.status_code == 200
    nomes = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
    assert nomes == ["22202902/22202902_04_tag-frente.jpg", "62201589/62201589_04_tag-frente.jpg"]


def test_zip_em_massa_inexistente_404(cli):
    _prepara(cli, "22202902", ["tag-frente"])
    r = cli.get("/api/downloads/zip", params={"codigos": "22202902 99999999"})
    assert r.status_code == 404
    assert r.json()["detail"]["ausentes"] == ["99999999"]
