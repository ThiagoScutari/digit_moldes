# Deploy

> **Publicado em 09/12/2026** em `https://digitmolde.thiagoscutari.com.br`.
> Contêineres `moldes-app` (healthy) e `moldes-minio` na VPS. Falta só o
> passo 8 (foto de teste no celular, pela rede da fábrica).

## Alvo (informado pelo Thiago em 09/12/2026)

| Item | Valor |
|---|---|
| Domínio | `digitmolde.thiagoscutari.com.br` (DNS na Hostgator) |
| Pasta do código na VPS | `/workspace/digitmoldes` |
| Proxy / HTTPS | Traefik já existente na VPS |
| Portas no host | 8011 (app), 9008/9009 (MinIO), só em `127.0.0.1` |
| Rede do Traefik | `n8n-traefik_app_network` (externa no compose) |
| Certresolver | `le` (Let's Encrypt, TLS challenge) |
| Entrypoints | `websecure` (:443) e `web` (:80, só para redirecionar) |
| Roteadores | `moldes` (https) e `moldes-http` → middleware `moldes-https` (308) |
| Imagem do MinIO | `minio/minio:RELEASE.2025-09-07T16-13-09Z` (a mesma do todo-list) |
| `.env` | só na VPS, `chmod 600`; segredos gerados lá com `openssl rand` |

Valores conferidos com `docker inspect traefik` e com as labels de
`imagem-reports` e `todo-list` (gabarito), não de memória.

## Riscos conhecidos

- **Subdomínio de site pessoal.** O Manifesto (princípio 4, seção 1.1) diz que
  subdomínio de site pessoal tende a ser classificado como "Personal Sites" e
  bloqueado por firewall corporativo. Se a rede da AMC ou da fábrica bloquear
  `thiagoscutari.com.br`, o celular não abre o app. Testar da rede de lá antes
  de pôr a equipe para usar; se bloquear, mudar para um domínio de produto.
- **HTTPS é obrigatório**: sem ele o navegador do celular não abre a câmera.

## Passo a passo (de `docs/rules/subir_para_VPS.md`)

1. ✅ Seção 0 do guia: descobrir na VPS o nome da rede do Traefik, o
   certresolver e o entrypoint HTTPS. Anotar aqui.
2. ✅ Conferir que 8011, 9008 e 9009 estão livres na VPS (`ss -ltn`).
3. ✅ DNS: `digitmolde.thiagoscutari.com.br` apontando para o IP da VPS
   (`dig +short digitmolde.thiagoscutari.com.br`).
4. ✅ Código enviado por `git archive` (o repo é privado e a VPS não tem acesso a ele) em vez de `git clone` em `/workspace/digitmoldes`; `cp .env.example .env` e preencher
   (nunca escrever o `.env` do zero); conferir com o `diff` da Regra 4 do guia.
5. ✅ No `docker-compose.yml`, descomentar `networks` e `labels` do `moldes-app`,
   trocando `NOME_DA_REDE_DO_TRAEFIK` e o certresolver pelos valores do passo 1.
6. ✅ `docker compose up -d --build` e `docker ps` (os dois contêineres `healthy`).
7. ✅ Testar o roteamento pela porta 443 (seção 7 do guia):
   `curl -sI https://digitmolde.thiagoscutari.com.br/api/health` → 200 com
   `server: uvicorn`.
8. ⏳ Abrir `/m/` no celular, pela rede da fábrica, e tirar uma foto de teste.

## Resultado dos testes (09/12/2026)

| Teste | Resultado |
|---|---|
| `GET https://…/api/health` | `200`, corpo `{"ok":true}`, `server: uvicorn` |
| `HEAD https://…/m/` e `/pc/` | `200`, `text/html`, `server: uvicorn` |
| `HEAD http://…/m/` | `308` → `https://digitmolde.thiagoscutari.com.br/m/` |
| Certificado | Let's Encrypt, CN `digitmolde.thiagoscutari.com.br`, vence 09/03/2027 |
| `docker logs moldes-app` | linha `configuracao efetiva` com `COOKIE_SECURE=True`, `DB_PATH=/data/moldes.db` |

**Atenção ao testar a saúde:** `curl -sI …/api/health` (HEAD) dá `404` com
`server: uvicorn`, porque a rota só aceita GET (o mesmo acontece direto em
`127.0.0.1:8011`). O header `server` prova que o Traefik roteou; para ver o
200 use GET: `curl -s -o /dev/null -w '%{http_code}' …/api/health`.

## Problemas encontrados no primeiro deploy

- `minio/minio:RELEASE.2025-04-22T22-12-26Z` deu `pull access denied` no
  Docker Hub. Trocado pela tag que já estava no cache da VPS.
- Docker na VPS só com `sudo` (o usuário `thiago` não está no grupo `docker`).
- No Windows, o `ssh` do Git Bash não autentica (a chave tem senha, guardada
  no ssh-agent do Windows); use `C:\Windows\System32\OpenSSH\ssh.exe`.

## Atualizar a versão na VPS

```bash
git archive --format=tar main | ssh -p 22022 thiago@162.240.102.45 'tar -x -C /workspace/digitmoldes'
ssh -p 22022 thiago@162.240.102.45 'cd /workspace/digitmoldes && sudo docker compose up -d --build moldes-app'
```

O `.env` não está no tar e não é sobrescrito.

Logo depois do `up`, o domínio responde **404 em tudo** por uns 20 s: o Traefik só
encaminha para contêiner `healthy` e o `moldes-app` fica `health: starting`. Espere
`sudo docker inspect -f '{{.State.Health.Status}}' moldes-app` dar `healthy` antes de
testar (visto no deploy de 10/12/2026, miniatura e modal da lista do PC).

## Backup

- SQLite: volume `moldes-dados` (`/data/moldes.db`).
- Fotos: volume `moldes-minio-dados`, bucket `moldes`.

## Carga do acervo (uma vez; spec "Carga do acervo", ADR-007)

Rodar do PowerShell do Thiago, com o `ssh.exe` do Windows. O app fica parado
durante a carga (SQLite com um escritor, ADR-003).

```bash
VPS="C:\Windows\System32\OpenSSH\ssh.exe -p 22022 thiago@162.240.102.45"
# 1. Código novo (etapa Conversão, papel a-classificar, script de carga)
git archive --format=tar main | $VPS 'tar -x -C /workspace/digitmoldes'
# 2. Backup do banco e das fotos, com o app parado
$VPS 'cd /workspace/digitmoldes && sudo docker compose stop moldes-app && mkdir -p backup &&
  sudo docker run --rm -v digitmoldes_moldes-dados:/d -v $PWD/backup:/b alpine tar czf /b/dados-antes-acervo.tgz -C /d . &&
  sudo docker run --rm -v digitmoldes_moldes-minio-dados:/d -v $PWD/backup:/b alpine tar czf /b/minio-antes-acervo.tgz -C /d . &&
  ls -la backup'
# 3. Acervo: só a planilha e as imagens (sem .ads/.adsx/.mdl/.dxf)
tar -c -C docs/acervo Modelagens_OPEN-ISY.xlsx $(cd docs/acervo && find moldes_e_imagens -iname '*.jp*g' -o -iname '*.png') |
  $VPS 'mkdir -p /workspace/digitmoldes/acervo && tar -x -C /workspace/digitmoldes/acervo'
# 4. Imagem nova, simulação e carga (app parado)
$VPS 'cd /workspace/digitmoldes && sudo docker compose build moldes-app &&
  C="sudo docker compose run --rm -v $PWD/acervo:/acervo:ro -v $PWD/scripts:/app/scripts:ro moldes-app python scripts/carregar_acervo.py --planilha /acervo/Modelagens_OPEN-ISY.xlsx --acervo /acervo/moldes_e_imagens --fotos" &&
  $C --simular && $C'
# 5. App de volta
$VPS 'cd /workspace/digitmoldes && sudo docker compose up -d moldes-app && sleep 5 && curl -s 127.0.0.1:8011/api/health'
```

Volta atrás: parar o app, restaurar os dois `.tgz` de `backup/` nos volumes e subir de novo.
Os nomes dos volumes (`digitmoldes_…`) seguem o nome da pasta; conferir com
`sudo docker volume ls` antes do passo 2.
