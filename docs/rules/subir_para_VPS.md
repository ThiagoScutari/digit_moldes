# 🚀 Guia Definitivo de Deploy (Docker + Traefik) — v2

> **O que é este documento.** Checklist obrigatório toda vez que for subir uma
> aplicação nova na VPS com Traefik. Esta versão (v2) incorpora as lições reais do
> deploy do **Lac Têxtil Analytics** (junho/2026) — incluindo as armadilhas que
> custaram horas e que a v1 não cobria. Como o MANIFESTO da consultoria prega: o
> guia cresce por experiência registrada, não por planejamento.
>
> **Mudanças da v1 → v2:** suporte a apps de **dois serviços** (front + BFF,
> domínio único); a label crítica **`traefik.docker.network`**; o jeito certo de
> **testar roteamento** (porta 443, nunca 80); a armadilha do **healthcheck com
> `localhost`/IPv6**; a armadilha do **`.env` incompleto** com `environment:`
> explícito; e a seção de **diagnóstico** que separa problema real de ruído.

---

## 0. Antes de tudo — descubra o ambiente da VPS (não suponha)

Cada VPS é diferente. Antes de escrever o `docker-compose.yml`, **confirme** com a
fonte da verdade, não com a memória:

```bash
# Nome EXATO da rede do Traefik (a label da rede depende disto)
docker inspect traefik --format '{{range $net,$v := .NetworkSettings.Networks}}{{$net}} {{end}}'

# Como o Traefik foi configurado: certresolver, entrypoints
docker inspect traefik --format '{{json .Config.Cmd}}' | tr ',' '\n'

# Em qual pasta vive o compose do Traefik (caso precise mexer nele um dia)
docker inspect traefik --format '{{ index .Config.Labels "com.docker.compose.project.working_dir" }}'

# O que já roda (para não colidir nomes de container)
docker ps --format '{{.Names}}'

# Use um projeto que JÁ funciona como gabarito das labels:
docker inspect <container_que_funciona> --format '{{json .Config.Labels}}' | tr ',' '\n' | grep traefik
```

**Anote:** nome da rede (ex.: `n8n-traefik_app_network`), o nome do **certresolver**
(ex.: `le`), o **entrypoint** HTTPS (ex.: `websecure`). As labels do teu compose
**têm que casar exatamente** com esses nomes.

---

## 1. Estrutura de pastas

Mantenha o `Dockerfile`, o `docker-compose.yml` e o `.env` na **raiz** do projeto.
Para apps de dois serviços (ex.: front + backend), use **dois Dockerfiles
nomeados**:

```text
/nome-do-projeto
├── bff/ (ou app/)        # código do backend
├── web/                  # código do frontend (se houver)
├── Dockerfile.bff        # backend (na raiz)
├── Dockerfile.web        # frontend (na raiz)
├── docker-compose.yml    # na raiz
├── .dockerignore         # na raiz
├── .env.example          # versionado (placeholders)
└── .env                  # na VPS, NUNCA commitado
```

---

## 2. Dois padrões de Dockerfile (single vs multi-stage)

### Backend Python (FastAPI/uvicorn) — não-root

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY app/requirements.txt .          # ou pyproject.toml + uv.lock se usar uv
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd -m appuser && chown -R appuser /app
USER appuser                         # NUNCA rode como root em produção
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Frontend (React/Vite) — multi-stage: build → nginx

```dockerfile
FROM node:22-alpine AS build
WORKDIR /app
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
ARG VITE_API_BASE_URL=""             # ver "armadilha da base URL" abaixo
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
RUN npm run build                    # gera /app/dist

FROM nginx:alpine
COPY web/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
```

---

## 3. O `docker-compose.yml` — as regras (atualizadas)

### Regra 1 — Nomes únicos
Nunca `db`, `api`, `web`. Use `projeto-x-db`, `projeto-x-web`. Colisão de nome
derruba o `up`.

### Regra 2 — Rede externa do Traefik
O serviço entra na rede onde o Traefik está. Confirme o nome (Seção 0).

### ⭐ Regra 3 (NOVA, CRÍTICA) — `traefik.docker.network`
**Se o container está em MAIS DE UMA rede** (o que acontece sempre que o compose
cria a rede `_default` automática **além** da rede externa do Traefik), o Traefik
**não sabe por qual rede falar com o container** e pode **ignorá-lo silenciosamente**.
Adicione, em CADA serviço exposto:

```yaml
labels:
  - "traefik.docker.network=NOME_DA_REDE_DO_TRAEFIK"
```

> Esta foi a label que faltava no primeiro deploy do Lac Têxtil e que (junto com o
> healthcheck) causou o 404. Os projetos que funcionavam tinham essa label; o novo
> não. **Sem ela, multi-rede = roteamento intermitente ou ausente.**

### Regra 4 — Variáveis de ambiente explícitas + ⚠️ a armadilha do `.env` incompleto
Listar cada var em `environment:` é mais robusto. **MAS:** com `environment:`
explícito, **toda variável precisa existir no `.env`** — uma var **omitida** é
injetada como **string vazia** e **sobrescreve o default do código**. Ex.: esquecer
`CM_BASE_URL` não cai no default `https://...`; vira `""` e quebra.

> **Mitigação obrigatória:** SEMPRE `cp .env.example .env` e preencher — nunca
> escreva o `.env` do zero (arrisca esquecer vars). Confira que todas estão lá:
> ```bash
> # compara os nomes de variável do exemplo com os do .env real
> diff <(grep -oP '^[A-Z_]+(?==)' .env.example | sort) \
>      <(grep -oP '^[A-Z_]+(?==)' .env | sort)
> # (sem saída = idênticos; linhas = faltando/sobrando)
> ```

### ⚠️ Healthcheck — NÃO use `localhost` (armadilha IPv6)
Dentro do container, `localhost` resolve para **IPv6 (`::1`) primeiro**. Se o app
escuta só em **IPv4** (ex.: nginx com `listen 80;`), o healthcheck bate em `::1:80`,
leva **connection refused**, e marca o container como **unhealthy** — *mesmo o app
estando perfeito*. **O Traefik filtra containers unhealthy → o roteador some → 404.**

```yaml
# ❌ Errado (resolve IPv6, falha se o app é IPv4-only)
test: ["CMD", "wget", "-q", "--spider", "http://localhost:80/"]
# ✅ Certo (força IPv4)
test: ["CMD", "wget", "-q", "--spider", "http://127.0.0.1:80/"]
```

> Esta foi a causa-raiz real do 404 do Lac Têxtil: o nginx servia 200 OK, mas o
> healthcheck testava `localhost` → IPv6 → refused → unhealthy → Traefik ignorava.
> **Sempre `127.0.0.1` em healthcheck**, ou faça o app escutar `[::]:80` também.

### Modelo — app de DOIS serviços, domínio único (front + BFF, sem banco)

```yaml
services:
  projeto-web:
    build: { context: ., dockerfile: Dockerfile.web, args: { VITE_API_BASE_URL: "" } }
    container_name: projeto-web
    restart: always
    networks: [traefik_net]
    healthcheck:
      test: ["CMD", "wget", "-q", "--spider", "http://127.0.0.1:80/"]   # IPv4!
      interval: 10s
      timeout: 3s
      retries: 5
    labels:
      - "traefik.enable=true"
      - "traefik.docker.network=n8n-traefik_app_network"                 # ⭐ crítico
      - "traefik.http.routers.projeto-web.rule=Host(`app.seudominio.com.br`)"
      - "traefik.http.routers.projeto-web.entrypoints=websecure"
      - "traefik.http.routers.projeto-web.tls.certresolver=le"
      - "traefik.http.routers.projeto-web.priority=1"                    # menor: catch-all
      - "traefik.http.services.projeto-web.loadbalancer.server.port=80"

  projeto-bff:
    build: { context: ., dockerfile: Dockerfile.bff }
    container_name: projeto-bff
    restart: always
    env_file: .env
    environment:                       # liste TODAS as vars (Regra 4)
      - SECRET_KEY=${SECRET_KEY}
      - DATABASE_URL=${DATABASE_URL}
      # ... todas as outras ...
    networks: [traefik_net]
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health')"]
      interval: 10s
      timeout: 3s
      retries: 5
    labels:
      - "traefik.enable=true"
      - "traefik.docker.network=n8n-traefik_app_network"                 # ⭐ crítico
      - "traefik.http.routers.projeto-bff.rule=Host(`app.seudominio.com.br`) && PathPrefix(`/api`)"
      - "traefik.http.routers.projeto-bff.entrypoints=websecure"
      - "traefik.http.routers.projeto-bff.tls.certresolver=le"
      - "traefik.http.routers.projeto-bff.priority=10"                   # maior: /api ganha
      - "traefik.http.services.projeto-bff.loadbalancer.server.port=8000"

networks:
  traefik_net:
    external: true
    name: n8n-traefik_app_network      # CONFIRME na Seção 0
```

> **Domínio único (recomendado para front+BFF):** mesmo Host, o Traefik manda
> `/api/*` (priority maior) para o BFF e o resto para o front. Evita CORS, usa um DNS
> só, e o cookie de sessão flui (same-origin). O front buildado chama a API
> **relativa** (sem host).

### ⚠️ Armadilha da base URL do front
Se o código do front já concatena o prefixo (ex.: `${BASE}/api/v1`), a base URL de
produção deve ser **vazia** (`VITE_API_BASE_URL=`), resultando em `/api/v1`
relativo. Pôr `/api` viraria `/api/api/v1` (quebrado). **Confirme no código como a
URL é montada antes de definir a base.**

### nginx do SPA (web/nginx.conf) — fallback, sem tratar /api
```nginx
server {
  listen 80;                           # (opcional: listen [::]:80; p/ IPv6)
  server_name _;
  root /usr/share/nginx/html;
  index index.html;
  location / { try_files $uri $uri/ /index.html; }   # rotas do React Router
  location /assets/ { expires 1y; add_header Cache-Control "public, immutable"; }
  # NÃO trate /api aqui — o Traefik roteia /api para o BFF na borda.
}
```

---

## 4. O `.env` (segurança)

- Para serviços que conversam **dentro** do Docker, use o **nome do serviço** como
  host, não `localhost` (ex.: `db:5432`, não `localhost:5432`).
- **Em produção (HTTPS):** `SESSION_COOKIE_SECURE=true` (com `false`, cookie de
  sessão não funciona em HTTPS → ninguém loga).
- **Hashes bcrypt / valores com `$`:** envolva em **aspas simples** no `.env`
  (`VAR='...$2b$...'`), senão o `$` é interpretado e o valor quebra.
- **Segredos só na VPS:** gere hashes e `SECRET_KEY` na máquina/servidor, nunca em
  chat/commit. `.env` no `.gitignore`; só `.env.example` (com placeholders) é
  versionado.

---

## 5. Checklist de pré-deploy

- [ ] **DNS:** registro `A` do (sub)domínio → IP da VPS, **salvo** (clicou em
      ADICIONAR) e **propagado**. Confirme: `nslookup app.seudominio.com.br 8.8.8.8`
      retorna o IP certo (não `NXDOMAIN`).
- [ ] **Rede do Traefik** confirmada (Seção 0) e batendo com a label
      `traefik.docker.network` e a rede `external`.
- [ ] **certresolver e entrypoint** das labels batem com a config do Traefik (`le`,
      `websecure`).
- [ ] **`.env` completo** (`cp .env.example .env`, todas as vars preenchidas; `diff`
      da Regra 4 sem faltas). `SESSION_COOKIE_SECURE=true`. Aspas em valores com `$`.
- [ ] **Healthcheck com `127.0.0.1`** (não `localhost`).
- [ ] **Nomes de container únicos** (sem colisão com `docker ps`).
- [ ] **Porta** do `EXPOSE` = porta da label `loadbalancer.server.port`.
- [ ] **Base URL do front** correta (vazia se o código já concatena o prefixo).

---

## 6. Subir e verificar

```bash
docker compose up -d --build          # (ou docker-compose, conforme a versão)
docker compose ps                     # os containers estão Up e (healthy)?
docker compose logs -f                # "Application startup complete", sem erro de config
```

Espere o healthcheck virar **healthy** (o Traefik só cria a rota depois disso) e o
certificado emitir (uns segundos).

---

## 7. ⭐ Como testar o roteamento (a lição que mais custou)

**NÃO teste na porta 80.** Na maioria das configs do Traefik **não há listener na
:80** (só `:443`/websecure, sem redirect 80→443). Então **qualquer** Host na porta
80 devolve **404 do Traefik — por design**, mesmo com tudo saudável. Testar na :80 e
ver 404 leva à conclusão FALSA de que "o roteamento caiu".

```bash
# ✅ Teste no caminho REAL (HTTPS / porta 443), resolvendo o Host localmente:
curl -ksI --resolve app.seudominio.com.br:443:127.0.0.1 https://app.seudominio.com.br/
#   200 + 'server: nginx'  → o backend respondeu (roteou) ✅
#   404 SEM header 'server' → veio do Traefik (não roteou) ❌
#   404 COM 'server: uvicorn'/'nginx' → roteou; o 404 é do APP, não do Traefik ✅
```

**Assinatura do 404 do Traefik** (não roteou): `content-type: text/plain`,
`x-content-type-options: nosniff`, `content-length: 19`, **sem** header `server`.
Se há header `server:`, o Traefik **roteou** e o status veio do backend.

---

## 8. Diagnóstico de roteamento (404) — em ordem

1. **É 404 do Traefik ou do app?** Veja o header `server` (Seção 7). Com `server`,
   o roteamento está OK — investigue o app.
2. **O container está `healthy`?** `docker inspect -f '{{.State.Health.Status}}' <c>`.
   Se `unhealthy`, o Traefik o ignora → 404. Quase sempre é o **healthcheck com
   `localhost`/IPv6** (Seção 3). Teste dentro do container:
   `docker exec <c> wget -qO- http://127.0.0.1:PORTA/` vs `http://localhost:PORTA/`.
3. **A label `traefik.docker.network` existe?** Se o container está em multi-rede
   sem ela, o Traefik o ignora.
4. **As labels batem com o Traefik?** certresolver (`le`), entrypoint (`websecure`),
   rede external. Compare com um projeto que funciona (Seção 0).
5. **DNS/cert:** `nslookup ... 8.8.8.8` resolve? `acme.json` tem o cert do domínio?
6. **`context canceled` nos logs do Traefik = RUÍDO BENIGNO.** O provider docker
   perde o stream de eventos quando o `dockerd` reinicia (ex.: upgrade) e reconecta
   sozinho. **Não é a causa de um 404 persistente** — não vá atrás disso.
7. **Logs vazios do Traefik = normal.** No nível default (ERROR), um boot limpo não
   imprime nada. Ausência de log ≠ travamento.

---

## 9. ⚠️ Cuidado ao mexer no Traefik (infra compartilhada)

O Traefik serve **todos** os projetos da VPS. Antes de reiniciar/recriar:

- **Corrija no projeto, não no Traefik.** A maioria dos 404 de um projeto novo se
  resolve no `docker-compose.yml` **dele** (healthcheck, label de rede) — **sem
  tocar no Traefik**.
- **`acme.json`:** garanta que está em **bind-mount persistido** (ex.:
  `/opt/n8n-traefik/letsencrypt/acme.json`, perms `0600`). Recriar o Traefik sem
  isso re-emite TODOS os certificados e pode bater o **rate limit do Let's Encrypt**
  (5/domínio/semana) → sites sem HTTPS por dias.
- **Recriar só o Traefik:** `docker compose up -d --force-recreate traefik` (com o
  nome do serviço no fim — NUNCA sem, que recriaria tudo).
- **Hardening recomendado (janela à parte):** fixe a tag (`traefik:v3.6.2`, não
  `:latest`) para um `pull` futuro não trazer versão-surpresa; e considere um
  entrypoint `web` com redirect 80→443 (assim a :80 não confunde testes).

---

## 10. Resumo — erros que NÃO cometeremos mais

- ⛔ Testar roteamento na **porta 80** e concluir que "caiu" (use **:443**, Seção 7).
- ⛔ Healthcheck com **`localhost`** quando o app é IPv4-only (use **`127.0.0.1`**).
- ⛔ Esquecer a label **`traefik.docker.network`** em containers multi-rede.
- ⛔ Criar o `.env` do zero e esquecer vars (use **`cp .env.example .env`**;
  var faltando vira `""` e sobrescreve o default).
- ⛔ `SESSION_COOKIE_SECURE=false` em produção HTTPS (ninguém loga).
- ⛔ Valor com `$` no `.env` sem **aspas simples** (hash bcrypt quebra).
- ⛔ Base URL do front errada (vazia se o código já concatena o prefixo).
- ⛔ Caçar **`context canceled`** achando que é a causa (é ruído benigno).
- ⛔ Reiniciar/recriar o **Traefik** por um 404 que era do **projeto** (mexa no
  projeto; o Traefik é infra compartilhada).
- ⛔ `container_name` genérico; DNS para IP errado; rede `external` errada.
