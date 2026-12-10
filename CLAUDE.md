# CLAUDE.md — Moldes (digit_moldes)

PWA para fotografar, por codProduto, peça piloto, tag, ficha técnica e quadro de
moldes, e baixar tudo em ZIP. Leia `docs/01_object/spec.md` antes de mexer.

## Estado real do repositório

- Remoto: github.com/ThiagoScutari/digit_moldes. No ar em https://digitmolde.thiagoscutari.com.br (09/12/2026).
- Testes: `pytest` (138 testes). Armazenamento nos testes é `MemoriaStorage`;
  **o MinIO real ainda não foi exercitado** (nenhum MinIO disponível no primeiro ciclo).
- Telas conferidas de ponta a ponta com Chrome headless, não em celular real.

## Comandos

```bash
python -m venv venv && venv/Scripts/pip install -r requirements-dev.txt   # Windows
python scripts/auditar_specs.py          # auditor (stdlib, roda no host)
python -m pytest -q                      # testes
# rodar local sem MinIO (arquivos na memória, somem ao reiniciar):
MINIO_ENDPOINT=memoria ADMIN_SENHA=teste COOKIE_SECURE=false uvicorn app.main:app_factory --factory --port 8011
cp .env.example .env && docker compose up -d --build   # app + MinIO
git config core.hooksPath .githooks      # uma vez por clone
python scripts/carregar_acervo.py --planilha docs/acervo/Modelagens_OPEN-ISY.xlsx --acervo docs/acervo/moldes_e_imagens --fotos --simular   # carga do acervo (ADR-007)
```

Entrada: `http://<host>:8011/` → `/inicio/` (login em `/entrar/`). Telas: `/m/` digitalizar,
`/meu/` Meu trabalho, `/pc/` referências, `/quadro/` etapas, `/relatorios/`, `/cadastros/`,
`/usuarios/`, `/senha/`, `/classificar/` (papel das fotos, com sugestão por IA, ADR-009).
A câmera só abre em HTTPS (ou localhost).

## Restrições não óbvias

- **codProduto é guardado normalizado** (`0022202902-0` → `22202902`). Nunca
  compare ou busque pelo texto digitado; passe por `referencias.service.normalizar`.
- **O original vai intacto para o MinIO.** Não recomprima nem gire: as fotos do
  quadro são digitalizadas depois no Audaces. Só a miniatura é reprocessada (e sem EXIF).
- **1 worker do uvicorn.** SQLite com um escritor (ADR-003). Subir workers corrompe
  a premissa; troque o banco antes.
- **ZIP é `ZIP_STORED` em streaming.** JPEG não encolhe; compressão só gasta CPU.
- **Os papéis de foto moram em `app/modules/fotos/papeis.py` e na tabela da spec.**
  O auditor exige os dois iguais; mude os dois no mesmo commit.
- **Portas 8011, 9008, 9009** estão no `docs/rules/PORT-REGISTRY.md`. Não troque sem
  registrar lá primeiro.
- **Permissão é por área, no servidor.** Toda rota de dados declara `exige("<área>")`;
  a matriz mora em `app/modules/usuarios/permissoes.py` e na spec (o auditor confere).
  Esconder um botão na tela não protege nada.
- **Coluna nova entra em `COLUNAS_NOVAS` de `app/db.py`** (ADR-004). Nunca apague nem
  renomeie coluna.
- **Etapas, tipos, marcas e relatórios moram no código e na spec** (`etapas/service.py`,
  `cadastros/service.py`, `relatorios/service.py`); o auditor confere as tabelas e as
  contagens do contrato. Tipo e marca não são gravados: saem do codProduto (ADR-005).
- **A conexão SQLite é uma só, atrás de `ConexaoSegura`** (ADR-006): cada comando roda
  numa trava e devolve as linhas já lidas. Não abra transação de vários comandos sem
  rever isso.
- **PDF usa fonte core (latin-1).** Texto vai por `_latin1()` em `relatorios/service.py`;
  travessão e emoji viram `?`.
- **Acervo real em `docs/acervo/`** (fora do git, ~1 GB). Limpeza feita em 09/12/2026;
  `_quarentena/` e `_verificar/` ali dentro esperam decisão do Thiago.
- **Dados da API entram no DOM só por `textContent`** (helper `h()` em `web/js/comum.js`).

## Ciclo de trabalho (executar sem pedir permissão a cada passo)

1. BRANCH `feature/` `fix/` `docs/` `chore/`
2. SPEC: atualizar `docs/` ANTES do código
3. IMPLEMENTAR
4. VERIFICAR: `python scripts/auditar_specs.py` + `pytest`
5. COMMIT semântico, com o PORQUÊ no corpo
6. MERGE `--no-ff` em `main` e apagar a branch

Regras completas: `docs/rules/AI-DRIVEN-SDD.md`. Deploy: `docs/rules/subir_para_VPS.md`.
