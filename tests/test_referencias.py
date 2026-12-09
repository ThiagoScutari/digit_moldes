import pytest

from app.modules.referencias.service import CodigoInvalido, normalizar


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
