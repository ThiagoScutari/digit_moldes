# Dados

SQLite em arquivo (`DB_PATH`, padrão `data/moldes.db`) para metadados; MinIO
(bucket `MINIO_BUCKET`, padrão `moldes`) para os arquivos.

## Tabelas

### usuario

| Coluna | Tipo | Nota |
|---|---|---|
| id | INTEGER PK | |
| login | TEXT UNIQUE | |
| nome | TEXT | |
| senha_hash | TEXT | pbkdf2_sha256, 200 000 iterações, com sal |
| perfil | TEXT | digitalizacao, digitalizacao_relatorios, admin |
| criado_em | TEXT | ISO 8601 UTC |
| ativo | INTEGER | 1 ou 0; desativado não entra (não há exclusão) |
| ultimo_acesso | TEXT | último login |

### referencia

| Coluna | Tipo | Nota |
|---|---|---|
| cod_produto | TEXT PK | normalizado (spec) |
| tem_piloto | INTEGER | 1 ou 0 |
| status | TEXT | em_andamento, completa |
| observacao | TEXT | |
| criado_por | INTEGER | → usuario.id |
| criado_em | TEXT | |
| atualizado_em | TEXT | |
| concluido_por | INTEGER | → usuario.id; quem concluiu (Meu trabalho) |
| concluido_em | TEXT | vazio enquanto `em_andamento` |

### foto

| Coluna | Tipo | Nota |
|---|---|---|
| id | INTEGER PK | |
| cod_produto | TEXT | → referencia.cod_produto |
| papel | TEXT | código do papel (spec) |
| sequencia | INTEGER | 1, 2, 3… dentro do papel |
| objeto | TEXT | chave do original no MinIO |
| miniatura | TEXT | chave da miniatura no MinIO |
| tamanho_bytes | INTEGER | |
| largura | INTEGER | |
| altura | INTEGER | |
| sha256 | TEXT | |
| enviado_por | INTEGER | → usuario.id |
| enviado_em | TEXT | |

`UNIQUE (cod_produto, papel, sequencia)` e `UNIQUE (cod_produto, sha256)`.

### sessao

| Coluna | Tipo | Nota |
|---|---|---|
| token | TEXT PK | 32 bytes aleatórios, hex |
| usuario_id | INTEGER | → usuario.id |
| expira_em | TEXT | 30 dias |

## Migração

`app/db.py` cria as tabelas novas inteiras e, num banco que já existe, acrescenta
as colunas que faltam (`ALTER TABLE ... ADD COLUMN`), sem apagar nada (ADR-004).
Na primeira subida da Sprint 3: perfis `fotografa` e `consulta` viram
`digitalizacao`; referência `completa` sem `concluido_em` recebe `criado_por` e
`atualizado_em`.

## Chaves no MinIO

- Original: `<codProduto>/<papel>/<sequencia>_<sha256[:12]>.jpg`
- Miniatura: `<codProduto>/thumbs/<papel>_<sequencia>_<sha256[:12]>.jpg`
- Apagada: movida para `lixeira/<chave original>`.
