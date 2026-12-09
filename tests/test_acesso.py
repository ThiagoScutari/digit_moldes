from .conftest import enviar


def test_sem_login_401(anonimo):
    for rota in ("/api/referencias", "/api/papeis", "/api/me", "/api/referencias/22202902/zip"):
        assert anonimo.get(rota).status_code == 401, rota
    assert anonimo.get("/api/health").status_code == 200


def test_senha_errada_401(anonimo):
    assert anonimo.post("/api/login", json={"login": "deborah", "senha": "x"}).status_code == 401


def test_consulta_nao_envia_nem_apaga(cli, leitor):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": True})
    fid = enviar(cli, "22202902", "tag-frente").json()["id"]
    assert enviar(leitor, "22202902", "tag-verso").status_code == 403
    assert leitor.delete(f"/api/fotos/{fid}").status_code == 403
    assert leitor.get("/api/referencias/22202902").status_code == 200
