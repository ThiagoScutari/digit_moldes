import pytest

from app.modules.referencias.service import CodigoInvalido, normalizar

from .conftest import enviar


@pytest.mark.parametrize("entrada,esperado", [
    ("0022202902-0", "22202902"), (" 22202902 ", "22202902"), ("22202902", "22202902"),
])
def test_normaliza(entrada, esperado):
    assert normalizar(entrada) == esperado


@pytest.mark.parametrize("entrada", ["0000", "ABC123", ""])
def test_normaliza_invalido(entrada):
    with pytest.raises(CodigoInvalido):
        normalizar(entrada)


def test_api_invalido_422(cli):
    assert cli.post("/api/referencias", json={"cod_produto": "ABC123", "tem_piloto": True}).status_code == 422
    assert cli.get("/api/referencias/normalizar", params={"cod": "0000"}).status_code == 422


def test_cria_uma_vez_e_reabre(cli):
    r1 = cli.post("/api/referencias", json={"cod_produto": "0022202902-0", "tem_piloto": True}).json()
    r2 = cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": False}).json()
    assert r1["cod_produto"] == "22202902" and r1["nova"] is True
    assert r2["nova"] is False and r2["tem_piloto"] is True


def test_busca_parcial(cli):
    for c in ("22202902", "22202907", "62201589"):
        cli.post("/api/referencias", json={"cod_produto": c, "tem_piloto": True})
    achados = {r["cod_produto"] for r in cli.get("/api/referencias", params={"q": "222029"}).json()}
    assert achados == {"22202902", "22202907"}


# Lista com miniatura (spec item 7; contrato "Lista com miniatura")
def _capa(cli, cod):
    return {r["cod_produto"]: r for r in cli.get("/api/referencias").json()}[cod]["capa_id"]


def test_capa_e_a_piloto_frente(cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": True})
    enviar(cli, "22202902", "tag-frente")
    enviar(cli, "22202902", "ficha-tecnica")
    f = enviar(cli, "22202902", "piloto-frente").json()
    enviar(cli, "22202902", "piloto-costas")
    assert _capa(cli, "22202902") == f["id"]


def test_capa_e_a_ficha_sem_piloto_frente(cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": False})
    enviar(cli, "22202902", "tag-frente")
    f = enviar(cli, "22202902", "ficha-tecnica").json()
    enviar(cli, "22202902", "ficha-tecnica")
    assert _capa(cli, "22202902") == f["id"]


def test_capa_nula_sem_piloto_frente_nem_ficha(cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": False})
    enviar(cli, "22202902", "tag-frente")
    cli.post("/api/referencias", json={"cod_produto": "22202907", "tem_piloto": True})
    assert _capa(cli, "22202902") is None
    assert _capa(cli, "22202907") is None


def test_capa_volta_a_nula_ao_apagar(cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": True})
    f = enviar(cli, "22202902", "piloto-frente").json()
    assert cli.delete(f"/api/fotos/{f['id']}").status_code == 200
    assert _capa(cli, "22202902") is None
