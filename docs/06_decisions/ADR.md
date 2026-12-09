# Decisões

## ADR-001
### O app é web instalável (PWA), não nativo

**Status:** Aceito em 09/12/2026 (plano aprovado pelo Thiago).

**Contexto.** Hoje as fotos vão pelo WhatsApp, em sequência, sem referência.
O app precisa abrir a câmera, identificar cada foto e enviar.

**Decisão.** Página web com `<input type="file" accept="image/*" capture="environment">`,
instalável na tela inicial. Um só código, junto com o backend.

**Medição.** Fotos do quadro na pasta 22202902: 4000 × 2252, 2,5 e 2,7 MB, tiradas
com a câmera nativa (Galaxy S24). O `capture` usa essa mesma câmera, então a
resolução é a original. Amostra de uma pasta: indício, não medição (regra 2);
conferir com 3 aparelhos no teste de campo.

**Alternativas descartadas.** App nativo: instalação e atualização por aparelho,
segundo código, sem ganho para tirar foto e enviar.

**Consequências.** Exige HTTPS (o navegador só libera câmera em site seguro).
Fila offline depende de IndexedDB do navegador.

## ADR-002
### codProduto normalizado é a chave primária

**Status:** Aceito em 09/12/2026 (decisão do Thiago).

**Contexto.** A ficha mostra `0022202902-0`, a tag e a pasta usam `22202902`.

**Decisão.** Guardar só dígitos, sem zeros à esquerda e sem o `-<dígito>` final.

**Medição.** 25 referências de exemplo em `docs/contexto.md`: todas só dígitos,
de 8 a 10 caracteres. Por isso o limite aceito é 6 a 12, com folga.

**Alternativas descartadas.** Guardar como digitado: duplicaria a mesma peça.

**Consequências.** O `-0` da ficha se perde; se um dia ele distinguir variantes,
esta decisão precisa ser emendada.

## ADR-003
### SQLite sem ORM, MinIO só para arquivos

**Status:** Aceito em 09/12/2026.

**Decisão.** `sqlite3` da biblioteca padrão, esquema em `app/db.py`, sem ORM nem
migrações. Arquivos só no MinIO.

**Medição.** ~6 MB por referência (pasta 22202902: 5,8 MB). Mil referências ≈ 6 GB
no MinIO e poucos MB no SQLite.

**Alternativas descartadas.** PostgreSQL: mais um serviço para um volume pequeno.

**Consequências.** Um processo escritor; o app roda com 1 worker. Backup = copiar o
`.db` e replicar o bucket.

## ADR-004
### Permissão por área, migração aditiva de colunas

**Status:** Aceito em 09/12/2026 (Sprint 3). Emenda o "sem migrações" do ADR-003.

**Decisão.** Cada perfil é um conjunto de áreas (`app/modules/usuarios/permissoes.py`),
e cada rota declara a área que exige. As telas leem as mesmas áreas por `/api/me`,
mas o bloqueio vale no servidor. Colunas novas entram por `ALTER TABLE ... ADD COLUMN`
quando faltam, no boot; nunca se apaga ou renomeia coluna.

**Alternativas descartadas.** Checar o nome do perfil em cada rota: espalha a regra
e quebra a cada perfil novo. Ferramenta de migração (Alembic): pesada para um
SQLite sem ORM com poucas colunas novas.

**Consequências.** Mudar o que um perfil vê é editar a matriz (spec e
`permissoes.py`, conferidos pelo auditor). Renomear ou apagar coluna exige um
ADR novo.
