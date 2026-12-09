"""Contrato, seção Etapas: carga do acervo e etapas sem data."""
import openpyxl
import pytest

from app.modules.acervo import service as acervo
from scripts import carregar_acervo

from .test_etapas import _status


def _planilha(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "controle"
    ws.append(["Modelagem para Fazer", None, None, "Contagem", "Entregue na AMC", "Classificação", "Descrição", None, None])
    ws.append([542200920, "Mana", None, 1, 22202903, None, "Conferidos e Graduados", None, None])
    ws.append([None, None, None, 2, 442202445, "DIFICIL", "Digitalizados e Convertidos", None, None])
    ws.append([None, None, None, 3, 362202397, "MEDIO", "Conferidos e Graduados", "Mana", None])
    ws.append([None, None, None, 4, 362401021, None, "Digitalizado - sem informações", None, None])
    ws.append([None, None, None, 5, 3124520, None, "Conferidos e Graduados", None, None])  # 7 dígitos: inválido
    caminho = tmp_path / "p.xlsx"
    wb.save(caminho)
    (tmp_path / "acervo" / "CONFERIDOS DÉBORA" / "22202903").mkdir(parents=True, exist_ok=True)
    return str(caminho), str(tmp_path / "acervo")


def _carregar(app, tmp_path, simular=False):
    planilha, pasta = _planilha(tmp_path)
    plano = acervo.planejar(acervo.ler_planilha(planilha), acervo.conferentes_por_pasta(pasta))
    adm = app.state.con.execute("SELECT id FROM usuario WHERE login='admin'").fetchone()["id"]
    return acervo.aplicar(app.state.con, plano, adm, simular=simular)


def test_carga_cria_com_as_etapas_da_tabela(app, cli, tmp_path):
    r = _carregar(app, tmp_path)
    assert sorted(r["novas"]) == ["22202903", "362202397", "362401021", "442202445", "542200920"]
    assert [x[0] for x in r["invalidos"]] == ["3124520"]
    assert _status(cli, "22202903") == {"recebido": "concluida", "digitalizacao": "concluida", "variante": "nao_se_aplica",
                                        "conferencia": "concluida", "conversao": "concluida", "graduacao": "concluida",
                                        "entregue": "concluida", "faturado": "pendente"}
    st = _status(cli, "442202445")
    assert st["conferencia"] == st["graduacao"] == st["variante"] == "nao_se_aplica" and st["conversao"] == "concluida"
    assert _status(cli, "362401021")["conversao"] == "nao_se_aplica"
    assert _status(cli, "542200920")["digitalizacao"] == "em_andamento"
    d = cli.get("/api/referencias/22202903").json()
    conf = next(e for e in d["etapas"] if e["codigo"] == "conferencia")
    assert conf["pessoa"] == "Debora" and conf["inicio_em"] is None and conf["dias"] is None
    assert d["posicao"] == "entregue"
    conf = next(e for e in cli.get("/api/referencias/362202397").json()["etapas"] if e["codigo"] == "conferencia")
    assert conf["pessoa"] == "Mana"
    ref = app.state.con.execute("SELECT * FROM referencia WHERE cod_produto='442202445'").fetchone()
    assert ref["dificuldade"] == "complexo" and ref["dificuldade_manual"] == 1 and ref["piloto_definido"] == 0


def test_carga_nao_mexe_em_existente_e_simular_nao_grava(app, cli, tmp_path):
    cli.post("/api/referencias", json={"cod_produto": "22202903", "tem_piloto": False})
    antes = _status(cli, "22202903")
    r = _carregar(app, tmp_path, simular=True)
    assert r["existentes"] == ["22202903"] and len(r["novas"]) == 4
    assert app.state.con.execute("SELECT COUNT(*) FROM referencia").fetchone()[0] == 1
    _carregar(app, tmp_path)
    assert _status(cli, "22202903") == antes


@pytest.mark.parametrize("codigo", ["por-etapa", "por-responsavel", "lista-etapa", "lista-responsavel", "faturadas",
                                    "a-faturar", "entregues", "recebidas", "tempo-etapa", "ciclo-amc"])
def test_sem_data_nao_quebra_relatorios_nem_quadro(app, cli, tmp_path, codigo):
    _carregar(app, tmp_path)
    assert cli.get(f"/api/relatorios/{codigo}").status_code == 200
    assert cli.get(f"/api/relatorios/{codigo}?formato=pdf").status_code == 200
    assert cli.get("/api/quadro").status_code == 200


def test_script_simular(app, tmp_path, capsys):
    planilha, pasta = _planilha(tmp_path)
    db = tmp_path / "m.db"
    from app.db import conectar
    from app.modules.usuarios import service as usuarios
    usuarios.garantir_admin(conectar(str(db)), "admin", "senha-admin")
    assert carregar_acervo.main(["--planilha", planilha, "--acervo", pasta, "--db", str(db), "--simular"]) == 0
    assert "novas: 5" in capsys.readouterr().out


def test_papel_do_arquivo():
    p = acervo.papel_do_arquivo
    assert p("20261201_153418.jpg.jpeg") == p("20261124_150800.jpg (1).jpeg") == p("20261125_144006.jpg") == "quadro-moldes"
    assert p("62201569ficha.jpeg") == p("362202395 ficha.jpeg") == "ficha-tecnica"
    assert p("TAG.jpeg") == "tag-frente" and p("PEÇA.jpeg") == p("FRT.jpeg") == "piloto-frente" and p("cts.jpeg") == "piloto-costas"
    assert p("WhatsApp Image 2026-12-01 at 10.00.00.jpeg") == p("442202476.jpeg") == "a-classificar"


def test_fotos_da_carga(app, cli, tmp_path):
    from .conftest import jpeg
    _carregar(app, tmp_path)
    pasta = tmp_path / "acervo" / "22202903 - AMC"
    pasta.mkdir(parents=True)
    camera = jpeg()
    for nome, dados in (("20261201_153418.jpg.jpeg", camera), ("20261201_160000.jpg.jpeg", camera),
                        ("WhatsApp Image 1.jpeg", jpeg()), ("PEÇA.jpeg", jpeg()), ("22202903.adsx", b"x")):
        (pasta / nome).write_bytes(dados)
    adm = app.state.con.execute("SELECT id FROM usuario WHERE login='admin'").fetchone()["id"]
    fotos = acervo.fotos_por_referencia(str(tmp_path / "acervo"), ["22202903"])
    r = acervo.carregar_fotos(app.state.con, app.state.storage, fotos, adm)
    assert r["por_papel"] == {"quadro-moldes": 1, "a-classificar": 1, "piloto-frente": 1} and r["repetidas"] == 1
    d = cli.get("/api/referencias/22202903").json()
    assert d["tem_piloto"] and "a-classificar" not in d["papeis"]
    assert sorted(f["papel"] for f in d["fotos"]) == ["a-classificar", "piloto-frente", "quadro-moldes"]
    assert cli.get("/api/referencias/22202903/zip").status_code == 200
