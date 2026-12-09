"""Contrato, seção Meu trabalho."""
from .conftest import enviar


def _completa(c, cod):
    c.post("/api/referencias", json={"cod_produto": cod, "tem_piloto": False})
    for p in ("tag-frente", "ficha-tecnica", "quadro-moldes"):
        assert enviar(c, cod, p).status_code == 201
    assert c.post(f"/api/referencias/{cod}/concluir").status_code == 200


def test_conta_para_quem_concluiu(laura, fran):
    _completa(laura, "22202902")
    laura.post("/api/referencias", json={"cod_produto": "362202589", "tem_piloto": False})
    enviar(laura, "362202589", "tag-frente")
    enviar(fran, "362202589", "ficha-tecnica")
    enviar(fran, "362202589", "quadro-moldes")
    fran.post("/api/referencias/362202589/concluir")

    meu = laura.get("/api/meu-trabalho").json()
    assert meu["resumo"] == {"concluidas": 1, "incompletas": 0, "fotos": 4}
    assert [i["cod_produto"] for d in meu["dias"] for i in d["itens"]] == ["22202902"]
    dela = fran.get("/api/meu-trabalho").json()
    assert dela["resumo"] == {"concluidas": 1, "incompletas": 0, "fotos": 2}
    item = dela["dias"][0]["itens"][0]
    assert item["cod_produto"] == "362202589" and item["fotos"] == 3 and item["fotos_minhas"] == 2


def test_incompleta_e_voltar_a_em_andamento(laura):
    _completa(laura, "22202902")
    laura.post("/api/referencias", json={"cod_produto": "22202409", "tem_piloto": False})
    enviar(laura, "22202409", "tag-frente")
    fid = laura.get("/api/referencias/22202902").json()["fotos"][0]["id"]
    assert laura.delete(f"/api/fotos/{fid}").status_code == 200  # obrigatória: volta a em_andamento
    meu = laura.get("/api/meu-trabalho").json()
    assert meu["resumo"]["concluidas"] == 0 and meu["resumo"]["incompletas"] == 2
    incompletas = laura.get("/api/meu-trabalho?situacao=incompletas").json()
    assert {i["cod_produto"] for d in incompletas["dias"] for i in d["itens"]} == {"22202902", "22202409"}
    assert all(i["faltantes"] > 0 for d in incompletas["dias"] for i in d["itens"])
    assert laura.get("/api/meu-trabalho?situacao=concluidas").json()["dias"] == []
    busca = laura.get("/api/meu-trabalho?q=2409").json()
    assert [i["cod_produto"] for d in busca["dias"] for i in d["itens"]] == ["22202409"]


def test_dia_de_brasilia(app, laura):
    _completa(laura, "22202902")
    con = app.state.con
    # 01:00 UTC do dia 09 = 22:00 do dia 08 em Brasília
    con.execute("UPDATE referencia SET concluido_em='2026-12-09T01:00:00+00:00'")
    con.execute("UPDATE foto SET enviado_em='2026-12-09T01:00:00+00:00'")
    dia8 = laura.get("/api/meu-trabalho?de=2026-12-08&ate=2026-12-08").json()
    assert dia8["resumo"]["concluidas"] == 1 and dia8["dias"][0]["data"] == "2026-12-08"
    assert dia8["dias"][0]["itens"][0]["hora"] == "22:00"
    assert laura.get("/api/meu-trabalho?de=2026-12-09&ate=2026-12-09").json()["resumo"]["concluidas"] == 0


def test_datas_invalidas(laura):
    assert laura.get("/api/meu-trabalho?de=09/12/2026").status_code == 422
    assert laura.get("/api/meu-trabalho?de=2026-12-09&ate=2026-12-01").status_code == 422
    assert laura.get("/api/meu-trabalho?situacao=outra").status_code == 422


def test_cada_um_ve_so_o_seu(laura, cli):
    _completa(cli, "22202902")
    assert laura.get("/api/meu-trabalho").json()["resumo"] == {"concluidas": 0, "incompletas": 0, "fotos": 0}
