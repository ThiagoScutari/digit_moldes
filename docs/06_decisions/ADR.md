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
(Emendado no ADR-005: passou a 8 a 10, porque tipo e marca saem das posições.)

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

## ADR-005
### Tipo e marca calculados do codProduto; etapas com posição

**Status:** Aceito em 09/12/2026 (Sprint 2).

**Decisão.** Tipo e marca não são gravados na referência: saem do codProduto na
leitura (o resto à esquerda dos 7 últimos dígitos e os 2 antes dos 5 últimos), e
os nomes vêm das tabelas `tipo_peca` e `marca`. O codProduto aceito passa a ter
8 a 10 dígitos. Cada etapa iniciada vira uma linha em `etapa_referencia`; sem
linha, a etapa está pendente. A posição da referência no quadro é a etapa de
maior ordem iniciada ou concluída. Exportação com `openpyxl` (.xlsx) e `fpdf2`
(.pdf), ambas em Python puro.

**Alternativas descartadas.** Gravar tipo e marca: duplicaria o que o código já
diz e poderia divergir. Uma coluna "etapa atual" na referência: perde as datas de
cada etapa, que os relatórios precisam. WeasyPrint para PDF: exige bibliotecas do
sistema na imagem.

**Consequências.** Corrigir o nome de um tipo corrige todas as referências na
hora. Código fora de 8 a 10 dígitos não entra mais; os antigos ficam sem tipo.

## ADR-006
### Uma conexão SQLite compartilhada, com trava

**Status:** Aceito em 09/12/2026 (Sprint 2).

**Contexto.** As rotas síncronas do FastAPI rodam numa pool de threads e todas
usavam a mesma `sqlite3.Connection`. No teste ponta a ponta da Sprint 2, o detalhe
pediu várias miniaturas juntas e uma delas voltou 500 (`sqlite3.InterfaceError`).
O erro já podia acontecer desde a Sprint 1; só não tinha aparecido.

**Decisão.** `app/db.py` embrulha a conexão em `ConexaoSegura`: `execute`,
`executemany` e `executescript` rodam dentro de uma `RLock` e devolvem as linhas
já lidas, então nenhum cursor fica aberto fora da trava. Vale porque o app usa
autocommit e não tem transação de vários comandos.

**Alternativas descartadas.** Uma conexão por requisição: muda todas as rotas e o
`app.state.con` dos testes. Rotas `async`: rodariam no laço de eventos e
bloqueariam o servidor nas leituras do MinIO.

**Consequências.** As consultas ficam em fila, o que é irrelevante no volume da
Debora. Uma transação de vários comandos, se vier, precisa segurar a trava inteira.


## ADR-007
### Etapa Conversão e carga do acervo sem datas

**Status:** Aceito em 09/12/2026.

**Contexto.** Faltava a etapa em que o molde passa do Audaces (`.adsx`) para o
Modaris (`.mdl`), e parte das referências é entregue só digitalizada e convertida
(Variante, Conferência e Graduação ficam com a AMC). O trabalho anterior ao app
(planilha e pasta de moldes) não tem datas.

**Decisão.** Conversão entra como etapa 5, entre Conferência e Graduação, sem
poder pular; Conferência passa a poder pular. A carga do acervo
(`app/modules/acervo`, `scripts/carregar_acervo.py`) grava as etapas com
`inicio_em` e `fim_em` vazios e só acrescenta referências novas. Os códigos das
etapas não mudaram, então as linhas que já existem continuam valendo.

**Alternativas descartadas.** Pôr a data da carga como data das etapas: os
relatórios de tempo e de entregas no período sairiam falsos. Uma etapa
"Conversão" opcional: ela é obrigatória nas duas formas de entrega.

**Consequências.** Etapa sem data mostra "sem data", não conta dias e fica fora
dos relatórios por período até alguém completar. Código de 7 dígitos (3124520,
3124847) não entra (ADR-005). As fotos do acervo que o nome do arquivo não
identifica entram no papel `a-classificar`, que fica fora do passo a passo do
celular; classificar uma a uma pela tela fica para depois.


## ADR-008
### Fotos "completa" também por painéis e foto da piloto

**Status:** Aceito em 10/12/2026 (pedido do Thiago).

**Contexto.** As referências do acervo e as revistas no computador têm painéis e
foto da peça, mas nunca passaram pelo "Concluir" do celular, então a coluna
Fotos mostrava quase tudo "Em andamento".

**Decisão.** `status` continua gravado em `referencia`, e passa a `completa`
também quando há painéis e uma foto da piloto (frente, costas ou detalhe). O app
confere ao enviar, apagar ou trocar o papel de uma foto, ao gravar os painéis e no
boot (`migrar`). O selo Fotos do detalhe pode ser corrigido à mão. Nada disso
mexe nas etapas. Os painéis podem vir por foto do quadro (coluna nova
`foto.paineis`, ADR-004); a soma vira `referencia.paineis`.

**Alternativas descartadas.** Calcular o status na leitura: o Meu trabalho e os
filtros leem a coluna; mudar todos os leitores era maior que o ganho.

**Consequências.** Quem fez a mudança que completou fica como `concluido_por`; nas
completadas no boot, quem criou a referência. Uma referência pode estar completa
faltando tag ou ficha.


## ADR-009
### Sugestão de papel com o Claude Haiku 5.5, pela miniatura

**Status:** Aceito em 10/12/2026 (Thiago: "Vamos fazer").

**Contexto.** A carga do acervo deixou 410 fotos em "A classificar" (o nome do
arquivo não dizia o que eram). Classificar uma a uma é lento.

**Decisão.** O app pede ao modelo `claude-haiku-5-5` (API da Anthropic) o papel de
cada foto, mandando só a miniatura de 400 px (sem EXIF), com saída estruturada
(papel da tabela ou "não sei", e confiança). A sugestão é gravada na foto
(`papel_sugerido`, `sugestao_confianca`, `sugerido_em`) e só vira papel quando
alguém aceita na grade `/classificar/`. Uma foto por chamada, disparada pela
tela (o progresso aparece sem fila no servidor). Só o administrador dispara.

**Alternativas descartadas.** Modelo de visão na VPS (CLIP): imagem Docker maior,
CPU alta, acerto menor sem ajuste. Classificador próprio: poucos exemplos (5
costas, 12 fichas). Mudar o papel direto pela IA: erro silencioso no acervo.

**Consequências.** As miniaturas saem do servidor para a Anthropic. Custo
estimado abaixo de US$ 0,001 por foto. Sem a chave o app segue igual, sem o
botão funcionar (503).


## ADR-010
### Serviço (Convertido ou Conf. e Grad.) sai das etapas

**Status:** Aceito em 18/12/2026 (pedido do Thiago: "uma categoria para indicar
quando um molde foi Convertido / Conf. e Grad.").

**Contexto.** A planilha do acervo separava "Digitalizados e Convertidos" de
"Conferidos e Graduados", e a carga já traduz isso em etapas (ADR-007). No app
não havia como ver nem filtrar essa diferença.

**Decisão.** O serviço é calculado na leitura a partir das etapas: Graduação
concluída = Conf. e Grad.; senão Conversão concluída = Convertido; senão nada.
Não há coluna nova no banco.

**Alternativas descartadas.** Campo escolhido à mão: duplicaria a informação das
etapas e os dois poderiam discordar (molde marcado Conf. e Grad. com a Graduação
"não se aplica").

**Consequências.** Para corrigir o serviço, move-se a etapa. Uma referência com a
Graduação em andamento aparece como Convertido até a Graduação ser concluída.
