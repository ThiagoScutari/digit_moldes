# Onde e como

Monolito modular: um processo FastAPI serve a API (`/api/...`) e as telas
estáticas (`web/`). SQLite em arquivo, MinIO para os arquivos.

## Módulos (`app/modules/`)

| Módulo | Responsabilidade |
|---|---|
| `usuarios` | login, sessão por cookie, perfis e permissões por área (`permissoes.py`), cadastro de usuários, trocar senha |
| `referencias` | normalizar codProduto, criar, buscar, concluir, Meu trabalho |
| `fotos` | papéis, upload, miniatura, apagar |
| `downloads` | ZIP de uma referência e em massa, em streaming |
| `cadastros` | tipos de peça, marcas, pessoas, limites; tipo e marca a partir do codProduto |
| `classificacao` | painéis, modelagem complexa, dificuldade |
| `etapas` | etapas, mover, histórico, recebimento, quadro |
| `relatorios` | relatórios prontos e exportação `.xlsx` (openpyxl) e `.pdf` (fpdf2) |

Telas (`web/`): `/entrar/` login · `/inicio/` Início · `/m/` digitalizar ·
`/meu/` Meu trabalho · `/pc/` referências · `/quadro/` · `/relatorios/` ·
`/cadastros/` · `/usuarios/` · `/senha/`. A navegação
(barra lateral ou do rodapé) é montada por `web/js/nav.js` a partir de `/api/me`.

Os módulos conversam só pelas funções de `service.py` uns dos outros, nunca
pelas tabelas alheias.

## Portas (registradas em `docs/rules/PORT-REGISTRY.md`)

| Serviço | Porta no host | Porta no contêiner |
|---|---|---|
| App FastAPI | 8011 | 8000 |
| MinIO API | 9008 | 9000 |
| MinIO console | 9009 | 9001 |

Na VPS, todas publicadas só em `127.0.0.1`; o acesso público passa pelo Traefik
(HTTPS, exigido pela câmera do navegador).

## Variáveis de ambiente (`.env.example`)

| Variável | Padrão no código |
|---|---|
| `DB_PATH` | `data/moldes.db` |
| `MINIO_ENDPOINT` | `moldes-minio:9000` |
| `MINIO_ACCESS_KEY` | (sem padrão) |
| `MINIO_SECRET_KEY` | (sem padrão) |
| `MINIO_BUCKET` | `moldes` |
| `MINIO_SECURE` | `false` |
| `COOKIE_SECURE` | `true` |
| `ADMIN_LOGIN` | `admin` |
| `ADMIN_SENHA` | (sem padrão; cria o admin no primeiro boot) |
| `ANTHROPIC_API_KEY` | (sem padrão; sem ela a sugestão de papel por IA fica desligada) |

`MINIO_ENDPOINT=memoria` guarda os arquivos na memória do processo: só para
desenvolvimento local sem MinIO; tudo some ao reiniciar.

A configuração efetiva (sem segredos) é impressa no boot.
