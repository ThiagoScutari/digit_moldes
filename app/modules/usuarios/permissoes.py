"""Perfis e áreas. Espelha a tabela "Perfis e permissões" da spec (o auditor confere).

Mudar o que um perfil vê é editar PERMISSOES aqui e a tabela da spec no mesmo commit.
"""

AREAS = ("digitalizar", "meu_trabalho", "referencias", "quadro_ver", "quadro_mover", "relatorios", "usuarios", "cadastros",
         "excluir_referencias")

PERMISSOES = {
    "digitalizacao": ("digitalizar", "meu_trabalho"),
    "digitalizacao_relatorios": ("digitalizar", "meu_trabalho", "referencias", "quadro_ver", "relatorios"),
    "admin": ("digitalizar", "meu_trabalho", "referencias", "quadro_ver", "quadro_mover", "relatorios", "usuarios",
              "cadastros", "excluir_referencias"),
}

NOMES = {
    "digitalizacao": "Digitalização",
    "digitalizacao_relatorios": "Digitalização + relatórios",
    "admin": "Administrador",
}

PERFIS = tuple(PERMISSOES)


def areas(perfil: str) -> tuple[str, ...]:
    return PERMISSOES.get(perfil, ())


def inicio(perfil: str) -> str:
    """Quem só digitaliza começa na própria tela de fotos; os outros, no Início com cartões."""
    return "/m/" if perfil == "digitalizacao" else "/inicio/"
