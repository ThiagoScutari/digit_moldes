"""Contrato, seção Excluir referência (spec, funcionalidade 23)."""
from .conftest import enviar


def _montar(cli, cod="22202902"):
    cli.post("/api/referencias", json={"cod_produto": cod, "tem_piloto": False})
    return [enviar(cli, cod, p).json()["id"] for p in ("tag-frente", "ficha-tecnica")]


def test_excluir_apaga_tudo_e_manda_arquivos_para_a_lixeira(app, cli):
    _montar(cli)
    _montar(cli, "22202903")
    con, storage = app.state.con, app.state.storage
    fotos = [dict(f) for f in con.execute("SELECT objeto, miniatura FROM foto WHERE cod_produto='22202902'")]
    originais = {f["objeto"]: storage.ler(f["objeto"]) for f in fotos}

    r = cli.delete("/api/referencias/0022202902-0")
    assert r.status_code == 200 and r.json()["arquivos_nao_movidos"] == []

    assert cli.get("/api/referencias/22202902").status_code == 404
    assert [x["cod_produto"] for x in cli.get("/api/referencias").json()] == ["22202903"]
    for tabela in ("foto", "etapa_referencia", "etapa_historico", "referencia"):
        assert con.execute(f"SELECT COUNT(*) FROM {tabela} WHERE cod_produto='22202902'").fetchone()[0] == 0, tabela
    for f in fotos:
        assert f["objeto"] not in storage.objetos and f["miniatura"] not in storage.objetos
        assert storage.objetos[f"lixeira/{f['miniatura']}"]
        assert storage.objetos[f"lixeira/{f['objeto']}"] == originais[f["objeto"]]
    # a outra referência continua inteira
    assert len(cli.get("/api/referencias/22202903").json()["fotos"]) == 2


def test_so_admin_exclui(app, cli, fran, laura):
    _montar(cli)
    for c in (fran, laura):
        r = c.delete("/api/referencias/22202902")
        assert r.status_code == 403 and r.json()["detail"] == "Seu perfil não tem acesso a esta área"
    assert len(cli.get("/api/referencias/22202902").json()["fotos"]) == 2


def test_codigo_inexistente_ou_invalido(cli):
    assert cli.delete("/api/referencias/22209999").status_code == 404
    assert cli.delete("/api/referencias/ABC").status_code == 422


def test_arquivo_que_falta_nao_impede_a_exclusao(app, cli):
    _montar(cli)
    f = app.state.con.execute("SELECT miniatura FROM foto WHERE cod_produto='22202902' LIMIT 1").fetchone()
    del app.state.storage.objetos[f["miniatura"]]
    r = cli.delete("/api/referencias/22202902")
    assert r.status_code == 200 and r.json()["arquivos_nao_movidos"] == [f["miniatura"]]
    assert cli.get("/api/referencias/22202902").status_code == 404
