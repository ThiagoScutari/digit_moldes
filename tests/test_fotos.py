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


def test_paineis_e_foto_da_piloto_deixam_completa(cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": True})
    enviar(cli, "22202902", "piloto-frente")
    assert cli.get("/api/referencias/22202902").json()["status"] == "em_andamento"
    r = cli.put("/api/referencias/22202902/classificacao", json={"paineis": 4}).json()
    assert r["status"] == "completa"
    r = cli.put("/api/referencias/22202902/classificacao", json={"paineis": None}).json()
    assert r["status"] == "em_andamento"


def test_paineis_sem_foto_da_piloto_nao_completa(cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": True})
    enviar(cli, "22202902", "tag-frente")
    assert cli.put("/api/referencias/22202902/classificacao", json={"paineis": 4}).json()["status"] == "em_andamento"
    enviar(cli, "22202902", "piloto-costas")
    assert cli.get("/api/referencias/22202902").json()["status"] == "completa"


def test_status_a_mao(app, cli, fran, laura):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": True})
    r = fran.put("/api/referencias/22202902/status", json={"status": "completa"})
    assert r.status_code == 200 and r.json()["status"] == "completa"
    assert app.state.con.execute("SELECT concluido_por FROM referencia").fetchone()[0] is not None
    assert fran.put("/api/referencias/22202902/status", json={"status": "em_andamento"}).json()["status"] == "em_andamento"
    assert fran.put("/api/referencias/22202902/status", json={"status": "pronta"}).status_code == 422
    assert laura.put("/api/referencias/22202902/status", json={"status": "completa"}).status_code == 403


def test_mudar_papel(cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": False})
    a = enviar(cli, "22202902", "ficha-tecnica").json()["id"]
    b = enviar(cli, "22202902", "ficha-tecnica").json()["id"]
    r = cli.put(f"/api/fotos/{b}/papel", json={"papel": "tag-frente"})
    assert r.status_code == 200 and r.json()["nome"] == "22202902_04_tag-frente.jpg"
    assert cli.put(f"/api/fotos/{a}/papel", json={"papel": "tag-frente"}).status_code == 409
    assert cli.put(f"/api/fotos/{a}/papel", json={"papel": "nada"}).status_code == 422
    r = cli.put(f"/api/fotos/{a}/papel", json={"papel": "piloto-frente"})
    assert r.status_code == 200
    ref = cli.get("/api/referencias/22202902").json()
    assert ref["tem_piloto"] and ref["piloto_definido"] and "piloto-frente" in ref["papeis"]


def test_paineis_por_foto_do_quadro(cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": True})
    q1 = enviar(cli, "22202902", "quadro-moldes").json()["id"]
    q2 = enviar(cli, "22202902", "quadro-moldes").json()["id"]
    tag = enviar(cli, "22202902", "tag-frente").json()["id"]
    assert cli.put(f"/api/fotos/{q1}/paineis", json={"paineis": 3}).json()["paineis"] == 3
    cli.put(f"/api/fotos/{q2}/paineis", json={"paineis": 4})
    c = cli.get("/api/referencias/22202902").json()["classificacao"]
    assert c["paineis"] == 7 and c["dificuldade"] == "medio"
    assert cli.put(f"/api/fotos/{tag}/paineis", json={"paineis": 2}).status_code == 422
    assert cli.put(f"/api/fotos/{q1}/paineis", json={"paineis": 0}).status_code == 422
    cli.put(f"/api/fotos/{q2}/papel", json={"papel": "a-classificar"})
    assert cli.get("/api/referencias/22202902").json()["classificacao"]["paineis"] == 3
    assert cli.delete(f"/api/fotos/{q1}").status_code == 200
    assert cli.get("/api/referencias/22202902").json()["classificacao"]["paineis"] is None


def test_apagar_leva_original_e_miniatura_para_lixeira(app, cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": True})
    a = enviar(cli, "22202902", "quadro-moldes").json()["id"]
    objeto, mini = app.state.con.execute("SELECT objeto, miniatura FROM foto WHERE id=?", (a,)).fetchone()
    assert cli.delete(f"/api/fotos/{a}").status_code == 200
    objetos = app.state.storage.objetos
    assert f"lixeira/{objeto}" in objetos and f"lixeira/{mini}" in objetos
    assert objeto not in objetos and mini not in objetos
    assert cli.get("/api/referencias/22202902").json()["fotos"] == []
    assert cli.delete(f"/api/fotos/{a}").status_code == 404
