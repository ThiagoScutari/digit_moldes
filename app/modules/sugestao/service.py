"""Sugestão de papel por IA (spec, funcionalidade 21; ADR-009).

Manda só a miniatura (400 px, sem EXIF) ao Claude Haiku 5.5 e grava a sugestão na foto.
Nada muda de papel aqui: quem aceita é a pessoa, na grade /classificar/.
"""
import base64
from typing import Literal

from pydantic import BaseModel

from app.db import agora
from app.modules.fotos import service as fotos
from app.modules.fotos.papeis import A_CLASSIFICAR, PAPEIS

MODELO = "claude-haiku-5-5"
CONFIANCAS = ("alta", "media", "baixa")

PapelCodigo = Literal[tuple(p.codigo for p in PAPEIS)]  # type: ignore[valid-type]


class Resposta(BaseModel):
    papel: PapelCodigo
    confianca: Literal["alta", "media", "baixa"]


INSTRUCOES = """Você classifica fotos de uma oficina de modelagem de roupas. Cada referência (uma peça) tem estas fotos:

- piloto-frente: a peça de roupa pronta (peça piloto), inteira, vista de frente. Pode estar no manequim, num cabide ou estendida numa mesa.
- piloto-costas: a mesma peça inteira vista de costas (sem botões, decote ou bolsos frontais; costas lisas, zíper traseiro, gola por trás).
- piloto-detalhe: close de um detalhe da peça (bolso, babado, costura, acabamento, botão).
- tag-frente: a etiqueta/tag de papel ou papelão presa à peça, com anotações (código, observações), vista de frente.
- tag-verso: o verso dessa tag, normalmente com poucas anotações.
- ficha-tecnica: folha de papel (ou tela impressa) com a ficha técnica: tabela de medidas, textos, desenho técnico da peça.
- quadro-moldes: moldes de papel kraft (bege/pardo) recortados e presos sobre um quadro escuro com borda branca pontilhada, fotografado de cima.
- a-classificar: use quando não for nenhum dos casos acima ou não der para saber.

Responda o papel mais provável e a confiança: alta (certeza), media (provável), baixa (palpite).
Frente e costas da piloto, e frente e verso da tag, são os casos mais difíceis: só use confiança alta se estiver claro."""


class SemChave(RuntimeError):
    pass


def perguntar(cliente, miniatura: bytes) -> tuple[str, str, dict]:
    """(papel, confiança, uso de tokens). Recusa ou resposta inválida: a-classificar, baixa."""
    imagem = {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                          "data": base64.standard_b64encode(miniatura).decode()}}
    r = cliente.messages.parse(
        model=MODELO, max_tokens=1024, system=INSTRUCOES,
        thinking={"type": "disabled"}, output_config={"effort": "low"},
        messages=[{"role": "user", "content": [imagem, {"type": "text", "text": "Qual é o papel desta foto?"}]}],
        output_format=Resposta)
    uso = {"entrada": getattr(r.usage, "input_tokens", 0), "saida": getattr(r.usage, "output_tokens", 0)}
    out = r.parsed_output if r.stop_reason != "refusal" else None
    if out is None or out.papel not in {p.codigo for p in PAPEIS} or out.confianca not in CONFIANCAS:
        return A_CLASSIFICAR, "baixa", uso
    return out.papel, out.confianca, uso


def sugerir(con, storage, cliente, foto_id: int, gravar: bool = True) -> dict:
    if cliente is None:
        raise SemChave("sugestão por IA desligada: falta ANTHROPIC_API_KEY no servidor")
    f = fotos.obter(con, foto_id)
    papel, confianca, uso = perguntar(cliente, storage.ler(f["miniatura"]))  # nunca o original
    if gravar:
        con.execute("UPDATE foto SET papel_sugerido=?, sugestao_confianca=?, sugerido_em=? WHERE id=?",
                    (papel, confianca, agora(), foto_id))
    return {**fotos.descrever(con, foto_id), "papel_sugerido": papel, "sugestao_confianca": confianca, "uso": uso}


def listar(con, papel: str, limite: int = 600) -> list[dict]:
    """Fotos de um papel, para a grade /classificar/."""
    ids = [r[0] for r in con.execute("SELECT id FROM foto WHERE papel=? ORDER BY cod_produto, sequencia LIMIT ?",
                                     (papel, limite))]
    out = []
    for i in ids:
        d = fotos.descrever(con, i)
        d["cod_produto"] = fotos.obter(con, i)["cod_produto"]
        out.append(d)
    return out
