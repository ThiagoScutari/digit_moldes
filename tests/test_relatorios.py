"""Contrato, seção Relatórios."""
import io

import pytest

from app.modules.relatorios.service import RELATORIOS

from .test_etapas import _completa, _pessoa


def _montar(cli):
    _completa(cli, "22202902")
    _completa(cli, "3442400152")
    for cod in ("22202902", "3442400152"):
        cli.post(f"/api/referencias/{cod}/mover", json={"para": "conferencia", "pessoa_id": _pessoa(cli, "Fran")})
        cli.post(f"/api/referencias/{cod}/mover", json={"para": "conversao", "pessoa_id": _pessoa(cli, "Fran")})
        assert cli.post(f"/api/referencias/{cod}/mover", json={"para": "entregue"}).status_code == 200
    cli.post("/api/referencias/22202902/mover", json={"para": "faturado", "nf": "77"})


def test_sao_11():
    assert len(RELATORIOS) == 11


@pytest.mark.parametrize("codigo", [r.codigo for r in RELATORIOS])
@pytest.mark.parametrize("formato", ["json", "xlsx", "pdf"])
def test_todos_em_tres_formatos(fran, cli, codigo, formato):
    _montar(cli)
    r = fran.get(f"/api/relatorios/{codigo}?formato={formato}")
    assert r.status_code == 200, r.text
    if formato == "json":
        assert r.json()["colunas"]
    elif formato == "xlsx":
        from openpyxl import load_workbook
        assert load_workbook(io.BytesIO(r.content)).active["A1"].value
    else:
        assert r.content.startswith(b"%PDF")


def test_a_faturar_e_filtro_de_marca(cli):
    _montar(cli)
    r = cli.get("/api/relatorios/a-faturar").json()
    assert [l[0] for l in r["linhas"]] == ["3442400152"]
    r = cli.get("/api/relatorios/faturadas").json()
    assert [l[0] for l in r["linhas"]] == ["22202902"] and r["linhas"][0][-1] == "77"
    r = cli.get("/api/relatorios/entregues?marca=22").json()
    assert [l[0] for l in r["linhas"]] == ["22202902"] and r["filtros"][-1] == "Marca: Open"
    r = cli.get("/api/relatorios/ciclo-amc").json()
    assert [l[0] for l in r["linhas"]] == ["22202902", "3442400152", "Média"] and r["linhas"][-1][-1] == 0 and r["total"] == 2
    r = cli.get("/api/relatorios/por-etapa").json()
    assert r["linhas"][-1] == ["Total", 0, 2, 2]


def test_erros_e_acesso(cli, laura):
    assert cli.get("/api/relatorios/nao-existe").status_code == 404
    assert cli.get("/api/relatorios/faturadas?de=2026-13-01").status_code == 422
    assert cli.get("/api/relatorios/faturadas?formato=csv").status_code == 422
    assert laura.get("/api/relatorios/faturadas").status_code == 403


def test_geral_traz_todas_as_referencias(cli):
    _montar(cli)
    cli.post("/api/referencias", json={"cod_produto": "62201571", "tem_piloto": False})
    r = cli.get("/api/relatorios/geral").json()
    assert r["colunas"][:6] == ["codProduto", "Tipo", "Marca", "Etapa", "Serviço", "Classificação"]
    assert r["colunas"][-2:] == ["Faturado em", "NF"]
    por_cod = {l[0]: l for l in r["linhas"]}
    assert set(por_cod) == {"22202902", "3442400152", "62201571"} and r["total"] == 3
    assert por_cod["22202902"][3] == "Faturado" and por_cod["22202902"][-1] == "77" and por_cod["22202902"][-2]
    assert por_cod["3442400152"][-2:] == ["", ""]
    assert por_cod["22202902"][4] == "Convertido" and por_cod["62201571"][4] == ""
    assert por_cod["22202902"][8] == len(cli.get("/api/referencias/22202902").json()["fotos"]) > 0
    assert [l[0] for l in cli.get("/api/relatorios/geral?marca=24").json()["linhas"]] == ["3442400152"]
