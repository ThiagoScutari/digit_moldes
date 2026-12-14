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
| piloto_definido | INTEGER | 0 na referência criada pelo recebimento, até alguém responder no celular |
| paineis | INTEGER | número de painéis do quadro de moldes |
| modelagem_complexa | INTEGER | 1 = franzidos, drapeados, torções |
| dificuldade | TEXT | basico, medio, complexo ou vazio |
| dificuldade_manual | INTEGER | 1 = corrigida à mão (o cálculo não sobrescreve) |
| classificado_por | INTEGER | → usuario.id |
| classificado_em | TEXT | |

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
| paineis | INTEGER | só no Quadro de moldes: painéis daquele quadro (a soma vai para referencia.paineis) |
| papel_sugerido | TEXT | papel sugerido pela IA (ADR-009); `a-classificar` = não soube |
| sugestao_confianca | TEXT | alta, media ou baixa |
| sugerido_em | TEXT | quando a IA olhou a foto |

`UNIQUE (cod_produto, papel, sequencia)` e `UNIQUE (cod_produto, sha256)`.

### tipo_peca

| Coluna | Tipo | Nota |
|---|---|---|
| codigo | TEXT PK | 1 a 3 dígitos, sem zero à esquerda |
| nome | TEXT | |

### marca

| Coluna | Tipo | Nota |
|---|---|---|
| codigo | TEXT PK | 2 dígitos |
| nome | TEXT | |

### pessoa

| Coluna | Tipo | Nota |
|---|---|---|
| id | INTEGER PK | |
| nome | TEXT | |
| tipo | TEXT | interno, externo |
| ativo | INTEGER | 1 ou 0 (não há exclusão) |

### config

| Coluna | Tipo | Nota |
|---|---|---|
| chave | TEXT PK | `limite_basico` (5), `limite_medio` (7) |
| valor | TEXT | |

### etapa_referencia

| Coluna | Tipo | Nota |
|---|---|---|
| id | INTEGER PK | |
| cod_produto | TEXT | → referencia.cod_produto |
| etapa | TEXT | código da etapa (spec) |
| status | TEXT | em_andamento, concluida, nao_se_aplica (sem linha = pendente) |
| pessoa_id | INTEGER | → pessoa.id; vazio nas etapas "registro" |
| nf | TEXT | só no Faturado |
| inicio_em | TEXT | |
| fim_em | TEXT | |
| registrado_por | INTEGER | → usuario.id |

`UNIQUE (cod_produto, etapa)`.

### etapa_historico

| Coluna | Tipo | Nota |
|---|---|---|
| id | INTEGER PK | |
| cod_produto | TEXT | |
| etapa | TEXT | |
| de_status | TEXT | |
| para_status | TEXT | |
| pessoa_id | INTEGER | |
| nf | TEXT | |
| usuario_id | INTEGER | → usuario.id; vazio quando automático sem usuário |
| em | TEXT | ISO 8601 UTC |

### sessao

| Coluna | Tipo | Nota |
|---|---|---|
| token | TEXT PK | 32 bytes aleatórios, hex |
| usuario_id | INTEGER | → usuario.id |
| expira_em | TEXT | 30 dias |

## Migração

`app/db.py` cria as tabelas novas inteiras e, num banco que já existe, acrescenta
as colunas que faltam (`ALTER TABLE ... ADD COLUMN`), sem apagar nada (ADR-004).
Na primeira subida da Sprint 2: tipos, marcas, pessoas (Fran, Laura, Thiago,
Debora internos; Mana, João, Alberto externos) e limites entram só se a tabela
estiver vazia; cada referência sem etapas ganha a Digitalização (concluída se a
referência está `completa`, em andamento se não).

Na primeira subida da Sprint 3: perfis `fotografa` e `consulta` viram
`digitalizacao`; referência `completa` sem `concluido_em` recebe `criado_por` e
`atualizado_em`.

## Chaves no MinIO

- Original: `<codProduto>/<papel>/<sequencia>_<sha256[:12]>.jpg`
- Miniatura: `<codProduto>/thumbs/<papel>_<sequencia>_<sha256[:12]>.jpg`
- Apagada: movida para `lixeira/<chave original>` (foto apagada ou referência
  excluída; na referência vão o original e a miniatura).
