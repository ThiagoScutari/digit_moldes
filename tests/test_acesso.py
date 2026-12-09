from .conftest import enviar


def test_sem_login_401(anonimo):
    for rota in ("/api/referencias", "/api/papeis", "/api/me", "/api/referencias/22202902/zip"):
        assert anonimo.get(rota).status_code == 401, rota
    assert anonimo.get("/api/health").status_code == 200


def test_senha_errada_401(anonimo):
    assert anonimo.post("/api/login", json={"login": "deborah", "senha": "x"}).status_code == 401
