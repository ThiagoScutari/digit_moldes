"""Contrato, seção Sugestão por IA (ADR-009). O cliente da Anthropic é falso: nada sai da máquina."""
from types import SimpleNamespace

from app.modules.sugestao import service

from .conftest import enviar


class ClienteFalso:
    def __init__(self, papel="piloto-frente", confianca="alta", stop="end_turn"):
        self.pedidos, self.papel, self.confianca, self.stop = [], papel, confianca, stop
        self.messages = self

    def parse(self, **kw):
        self.pedidos.append(kw)
        saida = None if self.stop == "refusal" else service.Resposta(papel=self.papel, confianca=self.confianca)
        return SimpleNamespace(parsed_output=saida, stop_reason=self.stop,
                               usage=SimpleNamespace(input_tokens=300, output_tokens=12))


def _foto(cli, papel="a-classificar"):
    cli.post("/api/referencias", json={"cod_produto": "22202902", "tem_piloto": True})
    return enviar(cli, "22202902", papel).json()["id"]


def test_sem_chave_503(cli):
    fid = _foto(cli)
    assert cli.post(f"/api/fotos/{fid}/sugerir").status_code == 503
    assert cli.get("/api/sugestao").json()["ligada"] is False


def test_sugere_sem_mudar_papel_e_manda_so_a_miniatura(app, cli):
    fid = _foto(cli)
    app.state.cliente_ia = falso = ClienteFalso("tag-frente", "media")
    r = cli.post(f"/api/fotos/{fid}/sugerir")
    assert r.status_code == 200 and r.json()["papel_sugerido"] == "tag-frente"
    lista = cli.get("/api/fotos?papel=a-classificar").json()
    assert [(f["id"], f["papel"], f["papel_sugerido"], f["sugestao_confianca"]) for f in lista] == \
        [(fid, "a-classificar", "tag-frente", "media")]
    assert lista[0]["cod_produto"] == "22202902"
    pedido = falso.pedidos[0]
    assert pedido["model"] == "claude-haiku-5-5"
    import base64
    mandado = base64.b64decode(pedido["messages"][0]["content"][0]["source"]["data"])
    f = app.state.con.execute("SELECT * FROM foto WHERE id=?", (fid,)).fetchone()
    assert mandado == app.state.storage.ler(f["miniatura"]) != app.state.storage.ler(f["objeto"])


def test_recusa_vira_a_classificar(app, cli):
    fid = _foto(cli)
    app.state.cliente_ia = ClienteFalso(stop="refusal")
    r = cli.post(f"/api/fotos/{fid}/sugerir").json()
    assert (r["papel_sugerido"], r["sugestao_confianca"]) == ("a-classificar", "baixa")


def test_acesso(app, cli, fran):
    fid = _foto(cli)
    app.state.cliente_ia = ClienteFalso()
    assert fran.post(f"/api/fotos/{fid}/sugerir").status_code == 403
    assert fran.get("/api/fotos?papel=a-classificar").status_code == 200
    assert fran.get("/api/fotos?papel=xyz").status_code == 422
