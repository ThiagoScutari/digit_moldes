"""Contrato, seção Acesso: a matriz inteira, rota por rota e perfil por perfil."""
import pytest
from fastapi.routing import APIRoute

from app.modules.usuarios.permissoes import AREAS, PERMISSOES, areas

from .conftest import enviar

PERFIS_LOGIN = {"admin": ("deborah", "senha-foto"), "digitalizacao_relatorios": ("fran", "senha-fran"),
                "digitalizacao": ("laura", "senha-laura")}


def _areas_da_rota(rota: APIRoute):
    for dep in rota.dependant.dependencies:
        if hasattr(dep.call, "areas"):
            return dep.call.areas
    return None


def _rotas_protegidas(app):
    out = []
    for r in app.routes:
        if isinstance(r, APIRoute) and _areas_da_rota(r):
            for m in r.methods:
                out.append((m, r.path, _areas_da_rota(r)))
    return out


def test_matriz_espelha_a_spec():
    assert set(PERMISSOES) == set(PERFIS_LOGIN)
    assert len(AREAS) == 8
    for perfil, lista in PERMISSOES.items():
        assert set(lista) <= set(AREAS), perfil


def test_toda_rota_de_dados_declara_area(app):
    livres = {"/api/login", "/api/logout", "/api/health", "/api/me", "/api/me/senha", "/api/papeis", "/api/catalogo"}
    for r in app.routes:
        if isinstance(r, APIRoute) and r.path.startswith("/api/") and r.path not in livres:
            assert _areas_da_rota(r), f"{r.path} sem área"


@pytest.mark.parametrize("perfil", list(PERFIS_LOGIN))
def test_cada_rota_respeita_a_matriz(app, cli, perfil):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": False})
    fid = enviar(cli, "22202902", "tag-frente").json()["id"]
    from .conftest import logar
    c = logar(app, *PERFIS_LOGIN[perfil])
    valores = {"{cod}": "22202902", "{foto_id}": str(fid), "{usuario_id}": "1", "{etapa}": "variante",
              "{codigo}": "por-etapa", "{pessoa_id}": "1", "{relatorio}": "por-etapa"}
    for metodo, caminho, exigidas in _rotas_protegidas(app):
        url = caminho
        for k, v in valores.items():
            url = url.replace(k, v)
        if metodo == "DELETE":
            continue  # apagar de verdade mudaria as outras checagens; coberto abaixo
        params = {"codigos": "22202902"} if "downloads" in url else None
        resp = c.request(metodo, url, params=params, json={} if metodo in ("POST", "PUT") else None)
        pode = bool(set(exigidas) & set(areas(perfil)))
        if pode:
            assert resp.status_code != 403, f"{perfil} {metodo} {url} deveria passar"
        else:
            assert resp.status_code == 403, f"{perfil} {metodo} {url} deveria ser 403 (veio {resp.status_code})"
            assert resp.json()["detail"] == "Seu perfil não tem acesso a esta área"


def test_laura_digitaliza_mas_nao_ve_lista_nem_zip(laura):
    assert laura.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": False}).status_code == 200
    fid = enviar(laura, "22202902", "tag-frente").json()["id"]
    assert laura.get("/api/referencias/22202902").status_code == 200
    assert laura.get(f"/api/fotos/{fid}/miniatura").status_code == 200
    assert laura.delete(f"/api/fotos/{fid}").status_code == 200
    for rota in ("/api/referencias", "/api/referencias/22202902/zip", "/api/downloads/zip?codigos=22202902",
                 "/api/usuarios", f"/api/fotos/{fid}/original"):
        assert laura.get(rota).status_code == 403, rota


def test_me_traz_areas_e_inicio(laura, fran, cli):
    m = laura.get("/api/me").json()
    assert m["areas"] == ["digitalizar", "meu_trabalho"] and m["inicio"] == "/m/"
    assert fran.get("/api/me").json()["inicio"] == "/inicio/"
    assert "usuarios" not in fran.get("/api/me").json()["areas"]
    assert "usuarios" in cli.get("/api/me").json()["areas"]


def test_raiz_abre_o_inicio(anonimo):
    r = anonimo.get("/", follow_redirects=False)
    assert r.status_code in (302, 307) and r.headers["location"] == "/inicio/"
