"""Contrato, seção Usuários."""
from .conftest import logar


def _id(cli, login):
    return next(u["id"] for u in cli.get("/api/usuarios").json() if u["login"] == login)


def test_criar_e_listar(cli):
    r = cli.post("/api/usuarios", json={"login": "Thiago", "nome": "Thiago", "senha": "12345678", "perfil": "admin"})
    assert r.status_code == 201
    u = next(u for u in cli.get("/api/usuarios").json() if u["login"] == "thiago")  # login guardado minúsculo
    assert u["ativo"] is True and u["perfil_nome"] == "Administrador"


def test_validacoes_de_criacao(cli):
    base = {"login": "nova", "nome": "Nova", "senha": "12345678", "perfil": "digitalizacao"}
    assert cli.post("/api/usuarios", json={**base, "senha": "1234567"}).status_code == 422
    assert cli.post("/api/usuarios", json={**base, "perfil": "consulta"}).status_code == 422
    assert cli.post("/api/usuarios", json={**base, "login": "laura"}).status_code == 409


def test_desativar_derruba_sessao_e_login(app, cli, laura):
    assert laura.get("/api/me").status_code == 200
    assert cli.put(f"/api/usuarios/{_id(cli, 'laura')}", json={"ativo": False}).status_code == 200
    assert laura.get("/api/me").status_code == 401
    assert laura.post("/api/login", json={"login": "laura", "senha": "senha-laura"}).status_code == 401
    cli.put(f"/api/usuarios/{_id(cli, 'laura')}", json={"ativo": True})
    assert laura.post("/api/login", json={"login": "laura", "senha": "senha-laura"}).status_code == 200


def test_redefinir_senha_encerra_sessoes(app, cli, fran):
    assert cli.put(f"/api/usuarios/{_id(cli, 'fran')}", json={"senha": "curta"}).status_code == 422
    assert cli.put(f"/api/usuarios/{_id(cli, 'fran')}", json={"senha": "nova-senha-fran"}).status_code == 200
    assert fran.get("/api/me").status_code == 401
    logar(app, "fran", "nova-senha-fran")


def test_trocar_perfil_vale_na_hora(cli, fran):
    assert fran.get("/api/referencias").status_code == 200
    cli.put(f"/api/usuarios/{_id(cli, 'fran')}", json={"perfil": "digitalizacao"})
    assert fran.get("/api/referencias").status_code == 403


def test_admin_nao_se_desativa_nem_se_rebaixa(cli):
    eu = _id(cli, "deborah")
    assert cli.put(f"/api/usuarios/{eu}", json={"ativo": False}).status_code == 409
    assert cli.put(f"/api/usuarios/{eu}", json={"perfil": "digitalizacao"}).status_code == 409
    assert cli.get("/api/me").json()["perfil"] == "admin"


def test_admin_desativa_outro_admin(cli):
    assert cli.put(f"/api/usuarios/{_id(cli, 'admin')}", json={"ativo": False}).status_code == 200


def test_trocar_a_propria_senha(app, laura):
    outra = logar(app, "laura", "senha-laura")
    assert laura.post("/api/me/senha", json={"atual": "errada", "nova": "senha-nova-1"}).status_code == 422
    assert laura.post("/api/me/senha", json={"atual": "senha-laura", "nova": "curta"}).status_code == 422
    assert laura.post("/api/me/senha", json={"atual": "senha-laura", "nova": "senha-nova-1"}).status_code == 200
    assert laura.get("/api/me").status_code == 200       # esta sessão continua
    assert outra.get("/api/me").status_code == 401       # as outras caem
    logar(app, "laura", "senha-nova-1")


def test_migracao_de_perfis_antigos(tmp_path):
    import sqlite3
    from app.db import conectar
    caminho = str(tmp_path / "velho.db")
    v = sqlite3.connect(caminho)
    v.executescript("""
        CREATE TABLE usuario (id INTEGER PRIMARY KEY, login TEXT UNIQUE NOT NULL, nome TEXT NOT NULL,
            senha_hash TEXT NOT NULL, perfil TEXT NOT NULL, criado_em TEXT NOT NULL);
        CREATE TABLE referencia (cod_produto TEXT PRIMARY KEY, tem_piloto INTEGER NOT NULL, status TEXT NOT NULL,
            observacao TEXT, criado_por INTEGER, criado_em TEXT NOT NULL, atualizado_em TEXT NOT NULL);
        INSERT INTO usuario VALUES (1,'f','F','x','fotografa','2026-12-01'), (2,'c','C','x','consulta','2026-12-01'),
            (3,'a','A','x','admin','2026-12-01');
        INSERT INTO referencia VALUES ('22202902',1,'completa',NULL,1,'2026-12-01','2026-12-02T10:00:00+00:00');
    """)
    v.commit(); v.close()
    con = conectar(caminho)
    assert [r[0] for r in con.execute("SELECT perfil FROM usuario ORDER BY id")] == ["digitalizacao", "digitalizacao", "admin"]
    assert all(r[0] == 1 for r in con.execute("SELECT ativo FROM usuario"))
    r = con.execute("SELECT concluido_por, concluido_em FROM referencia").fetchone()
    assert tuple(r) == (1, "2026-12-02T10:00:00+00:00")
    conectar(caminho)  # idempotente
