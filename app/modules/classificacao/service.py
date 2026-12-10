"""Dificuldade: Básico, Médio ou Complexo (spec, funcionalidade 14)."""
from app.db import agora
from app.modules.cadastros import service as cadastros

DIFICULDADES = ("basico", "medio", "complexo")
NOMES = {"basico": "Básico", "medio": "Médio", "complexo": "Complexo"}


class Recusada(ValueError):
    pass


def calcular(paineis: int | None, modelagem_complexa: bool, limites: dict) -> str | None:
    if modelagem_complexa:
        return "complexo"
    if paineis is None:
        return None
    if paineis <= limites["basico"]:
        return "basico"
    if paineis <= limites["medio"]:
        return "medio"
    return "complexo"


def _validar_paineis(paineis):
    if paineis is not None and not (0 < paineis <= 999):
        raise Recusada("painéis: um número de 1 a 999")


def classificar(con, cod: str, paineis: int | None, modelagem_complexa: bool, dificuldade: str | None,
                usuario_id: int) -> None:
    """dificuldade=None: automática pelo cálculo; um valor: correção à mão."""
    _validar_paineis(paineis)
    if dificuldade is not None and dificuldade not in DIFICULDADES:
        raise Recusada(f"dificuldade inválida: {dificuldade}")
    calc = calcular(paineis, modelagem_complexa, cadastros.limites(con))
    final = dificuldade or calc
    con.execute("UPDATE referencia SET paineis=?, modelagem_complexa=?, dificuldade=?, dificuldade_manual=?, "
                "classificado_por=?, classificado_em=? WHERE cod_produto=?",
                (paineis, int(bool(modelagem_complexa)), final, int(dificuldade is not None), usuario_id, agora(), cod))
    from app.modules.referencias import service as referencias
    referencias.recalcular_status(con, cod, usuario_id)


def definir_paineis(con, cod: str, paineis: int | None, usuario_id: int) -> None:
    """Pelo celular: só os painéis; respeita uma correção à mão já feita."""
    _validar_paineis(paineis)
    r = con.execute("SELECT modelagem_complexa, dificuldade, dificuldade_manual FROM referencia WHERE cod_produto=?",
                    (cod,)).fetchone()
    manual = r["dificuldade"] if r["dificuldade_manual"] else None
    classificar(con, cod, paineis, bool(r["modelagem_complexa"]), manual, usuario_id)


def descrever(r, nomes_usuario: dict) -> dict:
    d = r["dificuldade"]
    return {"paineis": r["paineis"], "modelagem_complexa": bool(r["modelagem_complexa"]),
            "dificuldade": d, "dificuldade_nome": NOMES.get(d), "manual": bool(r["dificuldade_manual"]),
            "classificado_por": nomes_usuario.get(r["classificado_por"]), "classificado_em": r["classificado_em"]}
