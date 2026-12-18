"""Contrato, seção Etapas."""
from app.modules.etapas.service import ETAPAS

from .conftest import enviar


def _pessoa(cli, nome):
    return next(p["id"] for p in cli.get("/api/catalogo").json()["pessoas"] if p["nome"] == nome)


def _completa(c, cod):
    c.post("/api/referencias", json={"cod_produto": cod, "tem_piloto": False})
    for p in ("tag-frente", "ficha-tecnica", "quadro-moldes"):
        enviar(c, cod, p)
    assert c.post(f"/api/referencias/{cod}/concluir").status_code == 200


def _status(cli, cod):
    return {e["codigo"]: e["status"] for e in cli.get(f"/api/referencias/{cod}").json()["etapas"]}


def test_ordem_e_puloveis():
    assert [e.codigo for e in ETAPAS] == ["recebido", "digitalizacao", "variante", "conferencia",
                                          "conversao", "graduacao", "entregue", "faturado"]
    assert [e.codigo for e in ETAPAS if e.pode_pular] == ["variante", "conferencia", "graduacao"]


def test_digitalizacao_automatica(laura, cli):
    laura.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": False})
    d = cli.get("/api/referencias/22202902").json()
    dig = next(e for e in d["etapas"] if e["codigo"] == "digitalizacao")
    assert d["posicao"] == "digitalizacao" and dig["status"] == "em_andamento" and dig["pessoa"] == "Laura"
    for p in ("tag-frente", "ficha-tecnica", "quadro-moldes"):
        enviar(laura, "22202902", p)
    laura.post("/api/referencias/22202902/concluir")
    assert _status(cli, "22202902")["digitalizacao"] == "concluida"
    fid = cli.get("/api/referencias/22202902").json()["fotos"][0]["id"]
    cli.delete(f"/api/fotos/{fid}")
    assert _status(cli, "22202902")["digitalizacao"] == "em_andamento"


def test_mover_adiante_pulando(cli):
    _completa(cli, "22202902")
    assert cli.post("/api/referencias/22202902/mover", json={"para": "graduacao", "pessoa_id": _pessoa(cli, "Mana")}).status_code == 409
    assert cli.post("/api/referencias/22202902/mover", json={"para": "entregue"}).status_code == 409
    assert cli.post("/api/referencias/22202902/mover", json={"para": "conferencia"}).status_code == 422
    assert cli.post("/api/referencias/22202902/mover",
                    json={"para": "conferencia", "pessoa_id": _pessoa(cli, "Fran")}).status_code == 200
    st = _status(cli, "22202902")
    assert st["variante"] == "nao_se_aplica" and st["conferencia"] == "em_andamento"


def test_pessoa_externa_na_digitalizacao(cli):
    _completa(cli, "22202902")
    r = cli.post("/api/referencias/22202902/mover", json={"para": "variante", "pessoa_id": _pessoa(cli, "Mana")})
    assert r.status_code == 200
    r = cli.post("/api/referencias/22202902/mover", json={"para": "digitalizacao", "pessoa_id": _pessoa(cli, "João")})
    assert r.status_code == 422


def test_para_tras_reabre_e_limpa(cli):
    _completa(cli, "22202902")
    cli.post("/api/referencias/22202902/mover", json={"para": "variante", "pessoa_id": _pessoa(cli, "Mana")})
    cli.post("/api/referencias/22202902/mover", json={"para": "conferencia", "pessoa_id": _pessoa(cli, "Fran")})
    r = cli.post("/api/referencias/22202902/mover", json={"para": "variante"}).json()
    assert r["posicao"] == "variante"
    st = {e["codigo"]: e for e in r["etapas"]}
    assert st["variante"]["status"] == "em_andamento" and st["variante"]["pessoa"] == "Mana"
    assert st["conferencia"]["status"] == "pendente"
    assert all(h["usuario"] == "Deborah" and h["em"] for h in r["historico"])


def test_ate_faturado_com_nf_e_quadro(cli, fran):
    _completa(cli, "22202902")
    assert cli.post("/api/referencias/22202902/mover", json={"para": "entregue", "nf": "1"}).status_code == 422
    for para, pessoa in (("conferencia", "Fran"), ("conversao", "Fran"), ("graduacao", "Alberto")):
        cli.post("/api/referencias/22202902/mover", json={"para": para, "pessoa_id": _pessoa(cli, pessoa)})
    assert cli.post("/api/referencias/22202902/etapas/graduacao/concluir").status_code == 200
    assert cli.post("/api/referencias/22202902/mover", json={"para": "entregue"}).status_code == 200
    r = cli.post("/api/referencias/22202902/mover", json={"para": "faturado", "nf": "NF 123"}).json()
    fat = next(e for e in r["etapas"] if e["codigo"] == "faturado")
    assert fat["status"] == "concluida" and fat["nf"] == "NF 123" and fat["fim_em"]
    cols = {c["codigo"]: c for c in fran.get("/api/quadro").json()}
    assert [c["cod_produto"] for c in cols["faturado"]["cartoes"]] == ["22202902"]
    assert fran.post("/api/referencias/22202902/mover", json={"para": "entregue"}).status_code == 403


def test_recebimento(cli, laura):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": False})
    r = cli.post("/api/recebimentos", json={"codigos": "362202589\n22202902, 0022202902-0; abc 3442400152"}).json()
    assert r == {"novas": ["362202589", "3442400152"], "existentes": ["22202902"], "invalidos": ["abc"]}
    assert _status(cli, "362202589")["recebido"] == "concluida"
    n = laura.get("/api/referencias/normalizar?cod=362202589").json()
    assert n["existe"] and not n["piloto_definido"]
    laura.post("/api/referencias", json={"cod_produto": "362202589", "tem_piloto": True})
    d = laura.get("/api/referencias/362202589").json()
    assert d["tem_piloto"] and d["piloto_definido"] and d["posicao"] == "digitalizacao"


def test_celular_registra_recebido_e_sequencia_estrita(app, cli, laura):
    laura.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": False})
    d = cli.get("/api/referencias/22202902").json()
    rec = next(e for e in d["etapas"] if e["codigo"] == "recebido")
    assert rec["status"] == "concluida" and rec["fim_em"]
    assert d["ciclo"]["recebido_em"] == rec["fim_em"] and d["ciclo"]["dias_ate_entrega"] == 0
    assert next(e for e in d["etapas"] if e["codigo"] == "digitalizacao")["dias"] == 0
    app.state.con.execute("DELETE FROM etapa_referencia WHERE cod_produto='22202902' AND etapa='recebido'")
    r = cli.post("/api/referencias/22202902/mover", json={"para": "conferencia", "pessoa_id": _pessoa(cli, "Fran")})
    assert r.status_code == 409 and "Recebido" in r.json()["detail"]


def test_migracao_da_recebido_as_antigas(tmp_path):
    from app.db import conectar
    con = conectar(str(tmp_path / "m.db"))
    con.execute("INSERT INTO referencia (cod_produto, tem_piloto, status, criado_em, atualizado_em) "
                "VALUES ('22202902', 0, 'em_andamento', '2026-11-01T12:00:00+00:00', '2026-11-01T12:00:00+00:00')")
    con.execute("DELETE FROM etapa_referencia")
    from app.db import migrar
    migrar(con)
    st = dict(con.execute("SELECT etapa, inicio_em FROM etapa_referencia WHERE cod_produto='22202902'").fetchall())
    assert st == {"digitalizacao": "2026-11-01T12:00:00+00:00", "recebido": "2026-11-01T12:00:00+00:00"}


def test_so_digitalizada_e_convertida(cli):
    """Entrega só digitalizada e convertida: Variante e Conferência ficam "não se aplica"; Graduação também."""
    _completa(cli, "22202902")
    r = cli.post("/api/referencias/22202902/mover", json={"para": "conversao", "pessoa_id": _pessoa(cli, "Fran")})
    assert r.status_code == 200
    assert cli.post("/api/referencias/22202902/mover", json={"para": "entregue"}).status_code == 200
    st = _status(cli, "22202902")
    assert st["variante"] == st["conferencia"] == st["graduacao"] == "nao_se_aplica"
    assert st["conversao"] == "concluida" and st["entregue"] == "concluida"


def _hist(app, cod, etapa):
    return app.state.con.execute("SELECT * FROM etapa_referencia WHERE cod_produto=? AND etapa=?", (cod, etapa)).fetchone()


def test_lote_faturado_fecha_anteriores_com_data_da_linha(app, cli, laura):
    laura.post("/api/referencias", json={"cod_produto": "22202903", "tem_piloto": False})  # digitalização em andamento
    cli.post("/api/recebimentos", json={"codigos": "362202402"})
    texto = "21/10/2026\t22202903\n2026-11-05 00:00:00\t0362202402-0\n22202903\n999\n442202440"
    prev = cli.post("/api/lotes", json={"codigos": texto, "para": "faturado", "nf": "12"}).json()
    assert prev["simulado"] and [a["cod"] for a in prev["aplicadas"]] == ["22202903", "362202402"]
    assert prev["repetidas"] == ["22202903"] and prev["invalidos"] == ["999"] and prev["nao_encontradas"] == ["442202440"]
    assert _status(cli, "22202903")["faturado"] == "pendente"  # simular não grava
    r = cli.post("/api/lotes", json={"codigos": texto, "para": "faturado", "nf": "12", "simular": False}).json()
    assert not r["simulado"] and len(r["aplicadas"]) == 2
    assert _status(cli, "22202903") == {"recebido": "concluida", "digitalizacao": "concluida", "variante": "nao_se_aplica",
                                        "conferencia": "nao_se_aplica", "conversao": "concluida",
                                        "graduacao": "nao_se_aplica", "entregue": "concluida", "faturado": "concluida"}
    fat = _hist(app, "22202903", "faturado")
    assert fat["nf"] == "12" and fat["fim_em"] == "2026-10-21T15:00:00+00:00"
    assert _hist(app, "362202402", "faturado")["fim_em"].startswith("2026-11-05")
    assert _hist(app, "22202903", "conversao")["fim_em"] is None  # pendente fechada fica sem data
    assert _hist(app, "22202903", "digitalizacao")["pessoa_id"]  # em andamento mantém o responsável
    de_novo = cli.post("/api/lotes", json={"codigos": texto, "para": "faturado", "simular": False}).json()
    assert de_novo["ja_estavam"] == ["22202903", "362202402"] and not de_novo["aplicadas"]


def test_lote_entregue_e_recusas(cli, fran):
    cli.post("/api/recebimentos", json={"codigos": "22202903 362202402"})
    cli.post("/api/lotes", json={"codigos": "362202402", "para": "faturado", "simular": False})
    r = cli.post("/api/lotes", json={"codigos": "22202903 362202402", "para": "entregue", "data": "2026-12-01",
                                     "simular": False}).json()
    assert [a["cod"] for a in r["aplicadas"]] == ["22202903"] and r["adiante"] == [{"cod": "362202402", "etapa": "Faturado"}]
    assert _status(cli, "22202903")["entregue"] == "concluida" and _status(cli, "22202903")["faturado"] == "pendente"
    assert cli.post("/api/lotes", json={"codigos": "22202903", "para": "entregue", "nf": "1"}).status_code == 422
    assert cli.post("/api/lotes", json={"codigos": "22202903", "para": "conversao"}).status_code == 422
    assert cli.post("/api/lotes", json={"codigos": "22202903", "para": "entregue", "data": "31/02/2026"}).status_code == 422
    assert cli.post("/api/lotes", json={"codigos": "", "para": "entregue"}).status_code == 422
    assert fran.post("/api/lotes", json={"codigos": "22202903", "para": "entregue"}).status_code == 403


def test_servico_sai_das_etapas(cli):
    from app.modules.etapas.service import servico
    assert servico({}) is None
    assert servico({"conversao": "em_andamento"}) is None
    assert servico({"conversao": "concluida", "graduacao": "nao_se_aplica"}) == "convertido"
    assert servico({"conversao": "concluida", "graduacao": "em_andamento"}) == "convertido"
    assert servico({"conversao": "concluida", "graduacao": "concluida"}) == "conf_grad"


def test_servico_na_lista_no_detalhe_e_no_quadro(cli):
    fran = _pessoa(cli, "Fran")
    for cod in ("22202902", "3442400152", "62201571"):
        _completa(cli, cod)
    for cod in ("22202902", "3442400152"):
        cli.post(f"/api/referencias/{cod}/mover", json={"para": "conversao", "pessoa_id": fran})
    cli.post("/api/referencias/22202902/mover", json={"para": "entregue"})
    cli.post("/api/referencias/3442400152/mover", json={"para": "graduacao", "pessoa_id": fran})
    assert cli.post("/api/referencias/3442400152/etapas/graduacao/concluir").status_code == 200
    lista = {r["cod_produto"]: r for r in cli.get("/api/referencias").json()}
    assert lista["22202902"]["servico_nome"] == "Convertido"
    assert lista["3442400152"]["servico"] == "conf_grad" and lista["3442400152"]["servico_nome"] == "Conf. e Grad."
    assert lista["62201571"]["servico"] is None
    assert [r["cod_produto"] for r in cli.get("/api/referencias?servico=conf_grad").json()] == ["3442400152"]
    assert [r["cod_produto"] for r in cli.get("/api/referencias?servico=sem").json()] == ["62201571"]
    assert cli.get("/api/referencias/22202902").json()["servico"] == "convertido"
    cartoes = {c["cod_produto"]: c for col in cli.get("/api/quadro").json() for c in col["cartoes"]}
    assert cartoes["22202902"]["servico"] == "convertido"
    # voltar para antes da Conversão tira o serviço
    cli.post("/api/referencias/22202902/mover", json={"para": "conferencia", "pessoa_id": fran})
    assert cli.get("/api/referencias/22202902").json()["servico"] is None
