# PORT REGISTRY — Thiago Scutari Consultoria
## Registro Oficial de Portas por Projeto

**Última atualização:** Novembro 2026
**Regra:** Toda porta usada em qualquer projeto DEVE estar registrada aqui antes de usar.
**Como verificar:** rodar `bash check-ports.sh` antes de iniciar qualquer novo projeto.

---

## Convenção de Numeração

```
8 0 X X  → FastAPI / backend app     (8001, 8002, 8010, 8020...)
8 1 X X  → Evolution API / serviços  (8101, 8102...)
5 4 X X  → PostgreSQL por projeto    (5433, 5434, 5435...)
5 1 7 X  → Vite dev server           (5173, 5174...)
6 3 X X  → Redis por projeto         (6379 compartilhado, 6380+)
9 0 X X  → MinIO / S3 local          (9000/9001 compartilhado, 9002+)
5 5 X X  → Flower / Celery monitor   (5555 padrão, 5556+)
```

---

## Projetos Ativos

### Chatbot Comercial B2B — cb_amc_comercial (AMC)
| Servico | Porta | Status |
|---|---|---|
| FastAPI app | **8005** | Reservada |
| Evolution API (WhatsApp) | **8103** | Reservada |
| PostgreSQL | **5438** | Reservada |

```yaml
# docker-compose.yml — cb_amc_comercial
ports:
  app:       "8005:8000"
  evolution: "8103:8080"
  db:        "5438:5432"
```

---

### Chatbot Imagem Kids
| Servico | Porta | Status |
|---|---|---|
| FastAPI app | **8001** | Reservada |
| Evolution API (WhatsApp) | **8101** | Reservada |
| PostgreSQL | **5433** | Reservada |

```yaml
# docker-compose.yml — imagem-kids
ports:
  app:       "8001:8000"
  evolution: "8101:8080"
  db:        "5433:5432"
```

---

### Chatbot Oasis Resortwear (AMC)
| Servico | Porta | Status |
|---|---|---|
| FastAPI app | **8002** | Reservada |
| Evolution API (WhatsApp) | **8102** | Reservada |
| PostgreSQL | **5434** | Reservada |

```yaml
# docker-compose.yml — oasis
ports:
  app:       "8002:8000"
  evolution: "8102:8080"
  db:        "5434:5432"
```

---

### SGP Costura (DRX Textil)
| Servico | Porta | Status |
|---|---|---|
| FastAPI app | **8010** | Em uso |
| React + Vite (dev) | **5173** | Em uso |
| PostgreSQL | **5435** | Em uso |

```yaml
# docker-compose.yml — sgp-costura
ports:
  app:  "8010:8000"
  vite: "5173:5173"
  db:   "5435:5432"
```

---

### ConfexAI (DRX Textil)
| Servico | Porta | Status |
|---|---|---|
| FastAPI app | **8003** | Em uso |
| React + Vite (dev) | **5174** | Em uso |
| PostgreSQL | **5436** | Em uso |

> ⚠️ **Divergência a reconciliar:** o `check-ports.sh` testa a app do ConfexAI em
> **8020**; aqui está **8003**. Confirmar qual é a porta real em produção e alinhar
> os dois arquivos. (Não afeta o Dashboard CM — 8006 está livre nas duas leituras.)

```yaml
# docker-compose.yml — confexai
ports:
  app:  "8003:8000"
  vite: "5174:5173"
  db:   "5436:5432"
```

---

### CatalogFlow (AMC / Oasis Resortwear)
| Servico | Porta | Status |
|---|---|---|
| FastAPI app | **8004** | Reservada |
| PostgreSQL | **5437** | Reservada |
| Redis | **6380** | Reservada |
| MinIO — API | **9002** | Reservada |
| MinIO — Console | **9003** | Reservada |
| Flower (Celery monitor) | **5556** | Reservada |

```yaml
# docker/docker-compose.yml — catalogflow
ports:
  api:     "8004:8000"
  db:      "5437:5432"
  redis:   "6380:6379"
  minio:   "9002:9000"
  minio-console: "9003:9001"
  flower:  "5556:5555"
```

---

### Dashboard CM — Coleção Verão 2027 (LAC Têxtil / Seaport — confirmar tag)
Dashboard **somente-leitura** de visualização do PLM CM (Coleção Moda). BFF
(FastAPI) + frontend (React + Vite). **Sem banco no v1** (read-only, sem snapshots;
auth do dashboard ainda é stub) — portanto **não consome** PostgreSQL/Redis/MinIO.

| Servico | Porta | Status |
|---|---|---|
| FastAPI BFF | **8006** | Reservada |
| React + Vite (dev) | **5175** | Reservada |
| PostgreSQL (auth — futuro) | — | a reservar quando a auth persistir (próx.: 5439) |

```yaml
# docker-compose.yml — dashboard-cm (quando containerizar; no v1 roda direto)
ports:
  bff:  "8006:8000"
  vite: "5175:5173"
```

> Nota: no Vite, fixar `server.port = 5175` e `server.strictPort = true` para o dev
> server **falhar** se a porta estiver ocupada, em vez de auto-incrementar e invadir
> a faixa de outro projeto (5174 = ConfexAI).

---

### IMAGEM_REPORTS — Imagem Kids (Scutari & Co)
Plataforma de gestão à vista sobre o PLM CM. BFF (FastAPI) + React/Vite +
PostgreSQL (snapshots diários e histórico).

| Servico | Porta | Status |
|---|---|---|
| FastAPI BFF | **8007** | Reservada (S2) |
| React + Vite (dev) | **5176** | Reservada (S3) |
| PostgreSQL | **5439** | Em uso |
| PostgreSQL — homologação na VPS (`127.0.0.1:5442`, só a VPS) | **5442** | Reservada (Lote 21a, 01/12/2026; livre na VPS em 01/12 21:59) |

```yaml
# docker-compose.yml — imagem_reports (BFF e Vite entram no S2/S3)
ports:
  db: "5439:5432"
# VPS, homologação (docker-compose.prod.yml + docker-compose.homolog.yml, DB_PORT=5442)
#   imagem-reports-homolog-db: "127.0.0.1:5442:5432"
```

---

### Transcritor B2B Telegram — transverver_audio (Scutari & Co)
Esteira de transcricao e analise de reunioes. Ingestao via Telegram MTProto
(Telethon), transcricao Deepgram, ata/Mermaid via Claude (Anthropic), resumo falado via
ElevenLabs, artefatos em MinIO e metadados em PostgreSQL.

| Servico | Porta | Status |
|---|---|---|
| App (health/admin — futuro) | **8008** | Reservada |
| PostgreSQL | **5440** | Reservada |
| MinIO — API | **9004** | Reservada |
| MinIO — Console | **9005** | Reservada |

```yaml
# docker-compose.yml — transverver_audio
ports:
  db:            "5440:5432"
  minio:         "9004:9000"
  minio-console: "9005:9001"
  # app: "8008:8000" — reservada, ainda NAO publicada (ver nota)
```

> **Confirmado na VPS em 23/08/2026** (AlmaLinux 9.8, 162.240.102.45): as quatro
> portas estao livres la, sem conflito com os ~21 containers ja em execucao. As
> tres publicadas ficam em `127.0.0.1` — a maquina nao tem firewall ativo
> (`INPUT` com policy `ACCEPT`), entao publicar em `0.0.0.0` exporia os servicos
> na internet.
>
> Nota: o bot Telethon fala MTProto e faz **apenas conexoes de saida** — nao
> precisa de porta publicada para funcionar. A **8008** fica reservada desde ja
> para o endpoint de health/admin previsto, evitando que outro projeto a tome;
> o mapeamento so entra no compose quando esse endpoint existir.

---

### todo_list — tarefas e agenda do Thiago (Scutari & Co)
PWA de tarefas e agenda pessoal e profissional. FastAPI + React/Vite + PostgreSQL +
MinIO; captura por audio/texto/foto (Deepgram + Claude), bot do Telegram, Google Agenda.

| Servico | Porta | Status |
|---|---|---|
| FastAPI (API) | **8009** | Reservada (S1) |
| PostgreSQL | **5441** | Reservada (S1) |
| React + Vite (dev) | **5177** | Reservada (S1) |
| MinIO — API | **9006** | Reservada (S1) |
| MinIO — Console | **9007** | Reservada (S1) |

```yaml
# docker-compose.yml — todo_list (prefixo de conteiner todo-list-)
ports:
  todo-list-api:   "127.0.0.1:8009:8000"
  todo-list-db:    "127.0.0.1:5441:5432"
  todo-list-minio: "127.0.0.1:9006:9000"   # console "127.0.0.1:9007:9001"
```

> Registrada em 16/11/2026. Na VPS, publicar so em `127.0.0.1` (sem firewall ativo).

### Moldes — fotos identificadas de modelagem (digit_moldes)
PWA para fotografar peça piloto, tag, ficha técnica e quadro de moldes por codProduto,
e baixar em massa (ZIP). FastAPI + SQLite (arquivo, sem porta) + MinIO próprio.

| Servico | Porta | Status |
|---|---|---|
| App FastAPI | **8011** | Em uso (09/12/2026, VPS) |
| MinIO API | **9008** | Em uso (09/12/2026, VPS) |
| MinIO console | **9009** | Em uso (09/12/2026, VPS) |

```yaml
# docker-compose.yml — digit_moldes (prefixo de conteiner moldes-)
ports:
  moldes-app:   "127.0.0.1:8011:8000"
  moldes-minio: "127.0.0.1:9008:9000"   # console "127.0.0.1:9009:9001"
```

> Registrada em 09/12/2026, antes do código. Ainda não conferida com `check-ports.sh`
> nem na VPS: conferir antes do primeiro deploy.

---

## Infraestrutura Compartilhada (VPS)

| Servico | Porta | Observacao |
|---|---|---|
| PostgreSQL principal | 5432 | Instancia standalone |
| Redis | 6379 | Compartilhado entre projetos |
| MinIO (S3 local) | 9000 / 9001 | Storage / console |
| Nginx / Caddy | 80 / 443 | Proxy reverso publico |

---

## Portas NUNCA usar

| Porta | Motivo |
|---|---|
| 22 | SSH |
| 3000 | Conflito frequente (Next.js, Rails, Node) |
| 5000 | Conflito frequente (Flask padrao) |
| 5432 | PostgreSQL nativo do host |
| 6379 | Redis compartilhado — usar 6380+ por projeto |
| 8000 | Porta interna dos containers |
| 8080 | Porta interna Evolution API |
| 9000 / 9001 | MinIO compartilhado — usar 9002+ por projeto |

---

## Proximas portas disponiveis

| Tipo | Proxima |
|---|---|
| FastAPI app | **8012** |
| Evolution API | **8104** |
| PostgreSQL | **5443** |
| Vite dev | **5178** |
| Redis | **6381** |
| MinIO API | **9010** |
| MinIO Console | **9011** |
| Flower | **5557** |

---

## Procedimento obrigatorio — Novo projeto

1. Rodar `bash check-ports.sh`
2. Reservar as portas neste documento antes de codar
3. Passar as portas no brief do Claude Code — nunca deixar ele decidir
4. Confirmar apos `docker compose up` com `docker ps`

---

Thiago Scutari Consultoria SLU LTDA — Registro interno — Agosto 2026
