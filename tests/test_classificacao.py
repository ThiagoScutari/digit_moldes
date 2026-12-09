"""Contrato, seções codProduto (tipo e marca) e Classificação; e os cadastros."""
import pytest

from app.modules.cadastros.service import LIMITES_INICIAIS, MARCAS_INICIAIS, TIPOS_INICIAIS, partes
from app.modules.classificacao.service import calcular


@pytest.mark.parametrize("cod,tipo,tipo_nome,marca,marca_nome", [
    ("22202409", "2", "Calça", "22", "Open"),
    ("362202589", "36", "Blusa", "22", "Open"),
    ("3442400152", "344", "Vestido Longo", "24", "Isy"),
])
def test_tipo_e_marca_saem_do_codigo(cli, cod, tipo, tipo_nome, marca, marca_nome):
    r = cli.get(f"/api/referencias/normalizar?cod={cod}").json()
    assert (r["tipo"], r["tipo_nome"], r["marca"], r["marca_nome"]) == (tipo, tipo_nome, marca, marca_nome)


@pytest.mark.parametrize("entrada", ["2220290", "12345678901"])
def test_codigo_fora_de_8_a_10_digitos(cli, entrada):
    assert cli.post("/api/referencias", json={"cod_produto": entrada, "tem_piloto": False}).status_code == 422


def test_sementes():
    assert len(TIPOS_INICIAIS) == 16 and len(MARCAS_INICIAIS) == 2
    assert dict(LIMITES_INICIAIS) == {"limite_basico": "5", "limite_medio": "7"}
    assert partes("22202409") == ("2", "22")


def test_tipo_sem_cadastro_aparece_como_codigo(cli):
    r = cli.get("/api/referencias/normalizar?cod=992202409").json()
    assert r["tipo_nome"] == "Tipo 99 (sem nome)"


@pytest.mark.parametrize("paineis,complexa,esperado", [
    (5, False, "basico"), (6, False, "medio"), (7, False, "medio"), (8, False, "complexo"),
    (3, True, "complexo"), (None, False, None),
])
def test_calculo_da_dificuldade(paineis, complexa, esperado):
    assert calcular(paineis, complexa, {"basico": 5, "medio": 7}) == esperado


def test_classificar_manual_e_voltar_ao_automatico(cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": False})
    r = cli.put("/api/referencias/22202902/classificacao", json={"paineis": 4}).json()["classificacao"]
    assert r["dificuldade"] == "basico" and not r["manual"] and r["classificado_por"] == "Deborah"
    r = cli.put("/api/referencias/22202902/classificacao", json={"paineis": 4, "dificuldade": "complexo"}).json()
    assert r["classificacao"]["dificuldade"] == "complexo" and r["classificacao"]["manual"]
    # painéis pelo celular respeitam a correção à mão
    r = cli.put("/api/referencias/22202902/paineis", json={"paineis": 6}).json()["classificacao"]
    assert r["paineis"] == 6 and r["dificuldade"] == "complexo"
    r = cli.put("/api/referencias/22202902/classificacao", json={"paineis": 6}).json()["classificacao"]
    assert r["dificuldade"] == "medio" and not r["manual"]
    assert cli.put("/api/referencias/22202902/classificacao", json={"paineis": 0}).status_code == 422
    assert cli.put("/api/referencias/22202902/classificacao", json={"dificuldade": "facil"}).status_code == 422


def test_limites_mudam_o_calculo(cli):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": False})
    assert cli.put("/api/cadastros/limites", json={"basico": 7, "medio": 9}).status_code == 200
    r = cli.put("/api/referencias/22202902/classificacao", json={"paineis": 6}).json()["classificacao"]
    assert r["dificuldade"] == "basico"
    assert cli.put("/api/cadastros/limites", json={"basico": 9, "medio": 9}).status_code == 422


def test_laura_informa_paineis_mas_nao_classifica(laura):
    laura.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": False})
    assert laura.put("/api/referencias/22202902/paineis", json={"paineis": 9}).status_code == 200
    assert laura.put("/api/referencias/22202902/classificacao", json={"paineis": 9}).status_code == 403


def test_filtros_da_lista(cli):
    for cod in ("22202902", "362202589", "3442400152"):
        cli.post("/api/referencias", json={"cod_produto": cod, "tem_piloto": False})
    cli.put("/api/referencias/22202902/classificacao", json={"paineis": 3})
    def cods(q):
        return {i["cod_produto"] for i in cli.get(f"/api/referencias?{q}").json()}
    assert cods("marca=24") == {"3442400152"}
    assert cods("tipo=36") == {"362202589"}
    assert cods("dificuldade=basico") == {"22202902"}
    assert cods("dificuldade=sem") == {"362202589", "3442400152"}
    assert cods("etapa=digitalizacao") == {"22202902", "362202589", "3442400152"}


def test_cadastros(cli, fran):
    assert cli.put("/api/cadastros/tipos", json={"codigo": "60", "nome": "Top"}).status_code == 200
    cat = cli.get("/api/catalogo").json()
    assert {"codigo": "60", "nome": "Top"} in cat["tipos"] and len(cat["tipos"]) == 17
    assert cli.put("/api/cadastros/tipos", json={"codigo": "060", "nome": "X"}).status_code == 422
    assert cli.put("/api/cadastros/marcas", json={"codigo": "2", "nome": "X"}).status_code == 422
    assert cli.delete("/api/cadastros/tipos/60").status_code == 200
    assert cli.delete("/api/cadastros/tipos/60").status_code == 404
    pid = cli.post("/api/cadastros/pessoas", json={"nome": "Ana", "tipo": "externo"}).json()["id"]
    assert cli.put(f"/api/cadastros/pessoas/{pid}", json={"nome": "Ana", "tipo": "outro"}).status_code == 422
    assert fran.get("/api/catalogo").status_code == 200
    assert fran.put("/api/cadastros/tipos", json={"codigo": "61", "nome": "X"}).status_code == 403
