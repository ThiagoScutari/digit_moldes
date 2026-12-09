import io

from PIL import Image

from app.modules.fotos.papeis import PAPEIS, obrigatorios

from .conftest import enviar, jpeg


def test_oito_papeis_na_ordem():
    assert [p.codigo for p in PAPEIS] == ["piloto-frente", "piloto-costas", "piloto-detalhe",
                                         "tag-frente", "tag-verso", "ficha-tecnica", "quadro-moldes", "a-classificar"]


def test_obrigatorios():
    assert obrigatorios(True) == ["piloto-frente", "piloto-costas", "tag-frente", "ficha-tecnica", "quadro-moldes"]
    assert obrigatorios(False) == ["tag-frente", "ficha-tecnica", "quadro-moldes"]


def test_original_intacto_e_miniatura_sem_exif(app, cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": True})
    dados = jpeg(tamanho=(4000, 2252), exif_gps=True)
    f = enviar(cli, "22202902", "quadro-moldes", dados).json()
    assert f["nome"] == "22202902_07_quadro-moldes_1.jpg"
    assert cli.get(f"/api/fotos/{f['id']}/original").content == dados
    thumb = Image.open(io.BytesIO(cli.get(f"/api/fotos/{f['id']}/miniatura").content))
    assert max(thumb.size) <= 400
    assert len(thumb.getexif()) == 0


def test_piloto_em_referencia_sem_piloto_422(cli):
    cli.post("/api/referencias", json={"cod_produto": "442202500", "tem_piloto": False})
    assert enviar(cli, "442202500", "piloto-frente").status_code == 422


def test_maximo_409(cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": True})
    assert enviar(cli, "22202902", "tag-frente").status_code == 201
    assert enviar(cli, "22202902", "tag-frente").status_code == 409


def test_mesma_foto_duas_vezes_409(cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": True})
    dados = jpeg(cor=(1, 2, 3))
    assert enviar(cli, "22202902", "quadro-moldes", dados).status_code == 201
    assert enviar(cli, "22202902", "quadro-moldes", dados).status_code == 409


def test_nao_imagem_422(cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": True})
    assert enviar(cli, "22202902", "tag-frente", b"isto nao e imagem").status_code == 422


def _completa(cli, cod="22202902"):
    cli.post("/api/referencias", json={"cod_produto": cod, "tem_piloto": True})
    ids = {}
    for p in ("piloto-frente", "piloto-costas", "tag-frente", "ficha-tecnica", "quadro-moldes"):
        ids[p] = enviar(cli, cod, p).json()["id"]
    return ids


def test_concluir_falta_409_e_completo(cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": True})
    enviar(cli, "22202902", "tag-frente")
    r = cli.post("/api/referencias/22202902/concluir")
    assert r.status_code == 409
    assert "piloto-costas" in r.json()["detail"]["faltantes"]
    _completa(cli, "62201589")
    assert cli.post("/api/referencias/62201589/concluir").json()["status"] == "completa"


def test_apagar_obrigatoria_volta_status(app, cli):
    ids = _completa(cli)
    cli.post("/api/referencias/22202902/concluir")
    assert cli.delete(f"/api/fotos/{ids['piloto-costas']}").status_code == 200
    assert cli.get("/api/referencias/22202902").json()["status"] == "em_andamento"
    assert any(k.startswith("lixeira/") for k in app.state.storage.objetos)
