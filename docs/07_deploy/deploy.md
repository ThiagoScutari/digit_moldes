# Deploy

> Nada foi publicado ainda. Este documento descreve o alvo; cada item marcado
> `⏳` falta conferir na VPS antes do primeiro `docker compose up`.

## Alvo (informado pelo Thiago em 09/12/2026)

| Item | Valor |
|---|---|
| Domínio | `digitmolde.thiagoscutari.com.br` (DNS na Hostgator) |
| Pasta do código na VPS | `/workspace/digitmoldes` |
| Proxy / HTTPS | Traefik já existente na VPS |
| Portas no host | 8011 (app), 9008/9009 (MinIO), só em `127.0.0.1` |

## Riscos conhecidos

- **Subdomínio de site pessoal.** O Manifesto (princípio 4, seção 1.1) diz que
  subdomínio de site pessoal tende a ser classificado como "Personal Sites" e
  bloqueado por firewall corporativo. Se a rede da AMC ou da fábrica bloquear
  `thiagoscutari.com.br`, o celular não abre o app. Testar da rede de lá antes
  de pôr a equipe para usar; se bloquear, mudar para um domínio de produto.
- **HTTPS é obrigatório**: sem ele o navegador do celular não abre a câmera.

## Passo a passo (de `docs/rules/subir_para_VPS.md`)

1. ⏳ Seção 0 do guia: descobrir na VPS o nome da rede do Traefik, o
   certresolver e o entrypoint HTTPS. Anotar aqui.
2. ⏳ Conferir que 8011, 9008 e 9009 estão livres na VPS (`ss -ltn`).
3. ⏳ DNS: `digitmolde.thiagoscutari.com.br` apontando para o IP da VPS
   (`dig +short digitmolde.thiagoscutari.com.br`).
4. `git clone` em `/workspace/digitmoldes`; `cp .env.example .env` e preencher
   (nunca escrever o `.env` do zero); conferir com o `diff` da Regra 4 do guia.
5. No `docker-compose.yml`, descomentar `networks` e `labels` do `moldes-app`,
   trocando `NOME_DA_REDE_DO_TRAEFIK` e o certresolver pelos valores do passo 1.
6. `docker compose up -d --build` e `docker ps` (os dois contêineres `healthy`).
7. Testar o roteamento pela porta 443 (seção 7 do guia):
   `curl -sI https://digitmolde.thiagoscutari.com.br/api/health` → 200 com
   `server: uvicorn`.
8. Abrir `/m/` no celular, pela rede da fábrica, e tirar uma foto de teste.

## Backup

- SQLite: volume `moldes-dados` (`/data/moldes.db`).
- Fotos: volume `moldes-minio-dados`, bucket `moldes`.
