"""Papéis de foto. Fonte: tabela "Papéis de foto" em docs/01_object/spec.md (o auditor confere)."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Papel:
    ordem: int
    codigo: str
    nome: str
    minimo: int
    maximo: int
    so_com_piloto: bool
    instrucao: str


PAPEIS: tuple[Papel, ...] = (
    Papel(1, "piloto-frente", "Piloto frente", 1, 1, True, "Peça no manequim, de frente, inteira na foto. Fundo liso."),
    Papel(2, "piloto-costas", "Piloto costas", 1, 1, True, "Peça no manequim, de costas, inteira na foto. Fundo liso."),
    Papel(3, "piloto-detalhe", "Piloto detalhe", 0, 10, True, "Detalhes da peça: bolso, babado, acabamento."),
    Papel(4, "tag-frente", "Tag frente", 1, 1, False, "Tag de observações presa à peça, frente."),
    Papel(5, "tag-verso", "Tag verso", 0, 1, False, "Verso da tag, se tiver anotações."),
    Papel(6, "ficha-tecnica", "Ficha técnica", 1, 10, False, "Uma foto por página, em pé e inteira."),
    Papel(7, "quadro-moldes", "Quadro de moldes", 1, 20, False, "Uma foto por quadro. Resolução original."),
    Papel(8, "a-classificar", "A classificar", 0, 50, False, "Foto do acervo antigo ainda sem papel."),
)
A_CLASSIFICAR = "a-classificar"  # fora do passo a passo (spec)

POR_CODIGO = {p.codigo: p for p in PAPEIS}


def papeis_da_referencia(tem_piloto: bool) -> list[Papel]:
    return [p for p in PAPEIS if (tem_piloto or not p.so_com_piloto) and p.codigo != A_CLASSIFICAR]


def obrigatorios(tem_piloto: bool) -> list[str]:
    return [p.codigo for p in papeis_da_referencia(tem_piloto) if p.minimo >= 1]


def nome_arquivo(cod_produto: str, papel: str, sequencia: int, extensao: str) -> str:
    p = POR_CODIGO[papel]
    base = f"{cod_produto}_{p.ordem:02d}_{p.codigo}"
    if p.maximo > 1:
        base += f"_{sequencia}"
    return f"{base}.{extensao}"
