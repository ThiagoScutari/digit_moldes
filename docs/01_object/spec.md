# Spec — Moldes (fotos identificadas de modelagem)

> Fonte da verdade do produto. Código que diverge desta spec é defeito.
> Plano aprovado em 09/12/2026; workflow e mockups aprovados pelo Thiago em 09/12/2026.
> Sprint 3 (permissões por perfil, navegação, Meu trabalho, usuários) aprovada em 09/12/2026.
> Sprint 2 (tipo e marca, dificuldade, etapas, quadro, relatórios, cadastros) aprovada em 09/12/2026.
> Ajustes de 10/12/2026 (Relatório Geral, Fotos completa por painéis, painéis e papel por foto,
> selos editáveis no detalhe, quadros no modal da miniatura) pedidos pelo Thiago.
> Sugestão de papel por IA e grade "Classificar fotos" aprovadas pelo Thiago em 10/12/2026.
> Serviço (Convertido ou Conf. e Grad.) pedido pelo Thiago em 18/12/2026.

## Objetivo

Substituir o envio de fotos em sequência pelo WhatsApp por um app no celular em
que cada foto já nasce identificada pelo **codProduto** e pelo **papel** (piloto
frente, tag, ficha, quadro…). No computador, as fotos são consultadas e baixadas
uma a uma, por referência ou em massa (ZIP).

## Chave: codProduto

- É a chave primária da referência.
- Entrada normalizada: tira espaços, tira o sufixo `-<dígito>` final, tira zeros
  à esquerda. Exemplo: `0022202902-0` → `22202902`.
- Depois de normalizado, só dígitos, de 8 a 10 caracteres. Fora disso: erro 422.
  O formato da ficha (`0022202902-0`) não é usado na digitação; ele só é aceito
  porque a normalização o reduz ao mesmo código.
- Lido da direita para a esquerda: os 5 últimos dígitos são a ordem do ERP
  (ignorada), os 2 anteriores são a **marca** e o resto (1 a 3 dígitos) é o
  **tipo de peça**. `362202589` → tipo `36`, marca `22`, ordem `02589`.
- Código sem nome cadastrado aparece como "Tipo 54 (sem nome)". Referência
  antiga com menos de 8 dígitos fica sem tipo e sem marca; nada é apagado.

### Tipos de peça e marcas iniciais

| Código | Tipo |
|---|---|
| 2 | Calça |
| 4 | Bermuda |
| 6 | Shorts |
| 8 | Saia |
| 30 | Camisa |
| 32 | Jaqueta |
| 34 | Camiseta |
| 36 | Blusa |
| 38 | Regata |
| 42 | Body |
| 44 | Vestido |
| 48 | Casaco |
| 50 | Colete |
| 54 | Macacão |
| 132 | Chemisier |
| 344 | Vestido Longo |

| Código | Marca |
|---|---|
| 22 | Open |
| 24 | Isy |

O administrador edita as duas listas no app (Cadastros).

## Papéis de foto (ordem do passo a passo)

| Ordem | Código | Nome | Mínimo | Máximo | Só com piloto |
|---|---|---|---|---|---|
| 01 | `piloto-frente` | Piloto frente | 1 | 1 | sim |
| 02 | `piloto-costas` | Piloto costas | 1 | 1 | sim |
| 03 | `piloto-detalhe` | Piloto detalhe | 0 | 10 | sim |
| 04 | `tag-frente` | Tag frente | 1 | 1 | não |
| 05 | `tag-verso` | Tag verso | 0 | 1 | não |
| 06 | `ficha-tecnica` | Ficha técnica | 1 | 10 | não |
| 07 | `quadro-moldes` | Quadro de moldes | 1 | 20 | não |
| 08 | `a-classificar` | A classificar | 0 | 50 | não |

Mínimo 1 = obrigatória. Referência **sem peça piloto** não tem os papéis 01 a 03.
`a-classificar` não entra no passo a passo do celular: guarda as fotos da carga do
acervo que não deu para identificar. No detalhe aparece só quando tem foto.

## Funcionalidades

1. **Login** com usuário e senha; sessão por cookie. O que cada um vê depende do
   perfil (seção "Perfis e permissões"). Usuário desativado não entra.
2. **Referência:** digitar o codProduto, ver como será salvo, informar se tem peça
   piloto. Referência existente abre com as fotos que já tem.
3. **Passo a passo:** uma tela por papel, na ordem da tabela; câmera do celular;
   prévia com Refazer e Usar; "Adicionar outra" onde o máximo é maior que 1;
   "Pular" nas opcionais.
4. **Envio:** cada foto sobe ao tocar em Usar. Sem rede, fica numa fila no
   aparelho (IndexedDB) e reenvia sozinha quando a rede volta.
5. **Revisão:** lista por papel; obrigatória faltando aparece como "Falta".
6. **Concluir:** só com todas as obrigatórias; a referência passa a `completa`.
   Enviar ou apagar foto depois disso volta o status para `em_andamento` se
   faltar obrigatória.
   **Completa por painéis** (decisão do Thiago, 10/12/2026): referência com os
   painéis informados e pelo menos uma foto da piloto (frente, costas ou detalhe)
   fica `completa` mesmo sem concluir no celular. O app confere ao enviar, apagar
   ou mudar o papel de uma foto, ao gravar os painéis e ao iniciar (referências
   que já existiam). Só volta a `em_andamento` quando falta obrigatória **e** a
   regra dos painéis deixa de valer. Não mexe nas etapas.
7. **Lista (computador):** busca por codProduto (parcial), filtro por status,
   seleção múltipla, campo para colar uma lista de códigos. Cada linha mostra a
   miniatura da Piloto frente (sem ela, a primeira página da Ficha técnica;
   sem nenhuma das duas, uma caixa "sem foto"; decisão do Thiago, 10/12/2026) e uma coluna com os
   painéis da referência.
8. **Detalhe:** fotos agrupadas por papel, inteiras (sem corte). Clicar na foto amplia
   (setas passam pelas outras); o ícone de download baixa o original. ZIP da referência.
   - Quem tem `digitalizar` vê, em cada foto, a **lixeira** (apaga só ela) e uma
     **caixa de seleção**: marcar uma ou mais abre a barra "Apagar selecionadas"
     (foto duplicada ou errada). As duas pedem
     confirmação com os nomes; o original e a miniatura vão para `lixeira/` no
     armazenamento e o status, os painéis e a capa são refeitos.
   - Cada foto tem um seletor de **papel** (Piloto frente, Piloto costas, Piloto
     detalhe, Tag frente, Tag verso, Ficha técnica, Quadro de moldes, A classificar).
     Trocar respeita o máximo do papel de destino (cheio: erro 409, troque a outra
     antes); a foto vai para o fim do papel novo. Papel de piloto numa referência
     sem piloto passa a referência para "com piloto".
   - Cada foto do Quadro de moldes tem um campo **painéis** (quantos painéis estão
     naquele quadro). A soma das fotos com número vira os painéis da referência e
     refaz a classificação (correção à mão e "modelagem complexa" continuam valendo).
     Foto que sai do Quadro de moldes perde o número.
   - No topo, os selos são editáveis: **Fotos** (Em andamento ou Completa, à mão,
     por quem tem `referencias`), **Etapa** (abre "Mover etapa", só para quem tem
     `quadro_mover`) e Classificação (já era).
9. **Download em massa:** ZIP com uma pasta por codProduto.

10. **Início e navegação:** o endereço raiz abre o Início do perfil. Quem só
    digitaliza vai direto para "Nova digitalização"; os outros veem um cartão por
    área liberada. No computador, barra lateral fixa; no celular, barra no rodapé
    com até 4 áreas e "Mais" (o resto, Trocar senha e Sair). A barra some durante
    a sequência de fotos. Abrir uma área fora do perfil volta ao Início com o aviso
    "Seu perfil não tem acesso a esta área".
11. **Meu trabalho:** cada pessoa que digitaliza vê só o próprio trabalho, com
    filtro de período (Hoje, Ontem, Esta semana, Este mês, datas escolhidas),
    situação (todas, concluídas, incompletas) e busca por codProduto. Resumo:
    concluídas, incompletas e fotos enviadas no período. Lista agrupada por dia;
    incompleta tem "Continuar".
12. **Usuários (só administrador):** criar, trocar perfil, redefinir senha,
    desativar e reativar. Não há exclusão. Desativar ou redefinir a senha encerra
    as sessões abertas da pessoa. O administrador não desativa a si mesmo nem tira
    o próprio perfil de administrador.
13. **Trocar senha:** qualquer pessoa, com a senha atual. Senha nova com pelo
    menos 8 caracteres (vale também na criação e na redefinição).

14. **Classificação de dificuldade:** Básico, Médio ou Complexo, a partir do
    número de painéis do quadro de moldes e da marcação "Modelagem complexa"
    (franzidos, drapeados, torções). Regra: modelagem complexa → Complexo; senão,
    até 5 painéis Básico, até 7 Médio, mais de 7 Complexo (limites editáveis em
    Cadastros). Sem painéis e sem marcação: sem classificação. Quem classifica
    pode corrigir o resultado à mão; o app guarda quem e quando. A classificação
    aparece numa coluna da lista de referências e no topo do detalhe; "Editar"
    abre um modal com painéis, marcação e dificuldade. Os painéis também podem
    ser digitados no celular, no passo Quadro de moldes, ou por foto do quadro no
   detalhe (item 8).
15. **Etapas:** cada referência passa pelas etapas da tabela "Etapas", na ordem.
    Toda mudança grava data e hora (servidor, UTC; exibidas em horário de
    Brasília) e vai para o histórico com quem fez.
16. **Recebimento:** o administrador cola a lista de codProdutos que chegaram da
    AMC; cada um vira referência (se ainda não existe) com Recebido AMC concluído.
    Quem fotografa digita o código e continua; o app pergunta da peça piloto se
    ninguém respondeu ainda.
17. **Quadro de etapas:** uma coluna por etapa; o cartão fica na coluna da última
    etapa iniciada ou concluída. Administrador arrasta o cartão (no celular, botão
    "Mover para…"); a janela pede o responsável e, no Faturado, a NF.
18. **Relatórios** (tabela "Relatórios"), com filtro de período, marca e tipo, e
    exportação em `.xlsx` e `.pdf`.
19. **Cadastros (só administrador):** tipos de peça, marcas, pessoas (internas e
    externas) e limites de painéis.
20. **Reclassificar pela miniatura:** na lista, clicar na miniatura abre um modal
    com as fotos da piloto (frente, costas, detalhes) e da ficha técnica, e no meio as
   fotos do Quadro de moldes com o campo de painéis de cada uma (item 8); cada foto
    abre ampliada (original, ajustada à tela; clique alterna para 100%; setas
    passam as fotos; Esc fecha). No mesmo modal: painéis, Classificação (mesmas
    regras do item 14) e Etapa. Trocar a etapa segue as regras de "Etapas" e pede
    responsável e NF como no Quadro; só quem tem a área `quadro_mover` troca, os
    outros veem a etapa sem poder mudar. Salvar atualiza a linha da lista sem
    recarregar a página.

21. **Sugestão de papel por IA** (decisão do Thiago, 10/12/2026; ADR-009): o
    administrador pede ao app que olhe uma foto e sugira o papel. O app manda só a
    **miniatura** (400 px, sem EXIF; o original nunca sai do servidor) ao modelo
    Claude Haiku 5.5 da Anthropic, que responde um papel da tabela (ou "não sei") e a
    confiança (alta, média, baixa). A sugestão fica gravada na foto; **nada muda de
    papel sozinho**. Sem a chave `ANTHROPIC_API_KEY`, a sugestão fica desligada
    (503) e o resto do app funciona igual.
22. **Classificar fotos** (tela `/classificar/`, área `referencias`): grade de
    miniaturas de um papel (padrão "A classificar"), com o codProduto, a sugestão
    e a confiança. Marcar várias e aplicar um papel; "Aceitar sugestões" aplica a
    sugestão nas marcadas que têm uma (ou em todas as de confiança alta). Cada
    troca segue as regras do item 8 (máximo do papel; cheio fica listado como
    erro, sem parar as outras). Ao aceitar sugestões, a foto sugerida como Piloto
    frente ou Piloto costas que não cabe (a referência já tem a sua) vai para **Piloto detalhe**
    (decisão do Thiago, 10/12/2026); as de confiança alta são aplicadas primeiro.
    "Aplicar este papel" não faz essa troca: leva todas para o papel escolhido. "Sugerir com IA" (só administrador) roda nas
    fotos da tela que ainda não têm sugestão, mostrando o progresso.

23. **Excluir referência** (só administrador, área `excluir_referencias`; pedido do
    Thiago, 14/12/2026): para códigos criados por engano ou repetidos. Na lista,
    marcar uma ou várias e "Excluir"; no detalhe, botão "Excluir referência". A
    janela de confirmação mostra os códigos, as fotos e o tamanho e pede para
    digitar `EXCLUIR`. Some do banco a referência, as fotos, as etapas e o
    histórico; os arquivos (original e miniatura) vão para `lixeira/` no MinIO,
    de onde dá para recuperar à mão. Não há desfazer pela tela. Código que não
    existe: 404.

## Etapas

| Ordem | Código | Nome | Responsável | Pode pular |
|---|---|---|---|---|
| 1 | `recebido` | Recebido AMC | registro | não |
| 2 | `digitalizacao` | Digitalização | interno | não |
| 3 | `variante` | Variante | interno ou externo | sim |
| 4 | `conferencia` | Conferência | interno ou externo | sim |
| 5 | `conversao` | Conversão | interno ou externo | não |
| 6 | `graduacao` | Graduação | interno ou externo | sim |
| 7 | `entregue` | Entregue AMC | registro | não |
| 8 | `faturado` | Faturado | registro | não |

- Status de uma etapa: `pendente`, `em_andamento`, `concluida`, `nao_se_aplica`.
- **Conversão** = passar o molde do Audaces (`.adsx`) para o Modaris (`.mdl`).
  Algumas referências são entregues só digitalizadas e convertidas: Variante,
  Conferência e Graduação ficam com a equipe interna da AMC e, aqui, como
  "não se aplica" (decisão do Thiago, 09/12/2026).
- "registro" = só data e hora e quem registrou (sem responsável); Faturado aceita
  o número da NF.
- **Posição** da referência = a etapa de maior ordem que está em andamento ou
  concluída. É a coluna do quadro e a "Etapa" da lista.
- **Mover para uma etapa adiante:** conclui a etapa da posição (se em andamento),
  marca como `nao_se_aplica` as puladas (só Variante, Conferência e Graduação
  podem; outra no meio: erro 409) e inicia a etapa de destino com o responsável escolhido (etapa
  "registro" é concluída na hora). Responsável obrigatório nas etapas com
  responsável; Digitalização só aceita interno.
- **Mover para trás:** a etapa de destino volta a `em_andamento` (etapa
  "registro" continua concluída) e as seguintes voltam a `pendente`.
- **Digitalização automática:** criar ou retomar a referência no celular inicia
  a Digitalização; concluir a referência conclui a Digitalização. O responsável é
  a pessoa interna com o mesmo nome do usuário (sem acento, só o primeiro nome).
- **Sequência estrita:** nenhuma etapa começa sem a anterior concluída (ou
  "não se aplica", nas que podem pular). Abrir no celular um código ainda sem
  Recebido AMC registra o Recebido naquele momento, por quem abriu, e começa a
  Digitalização (decisão do Thiago, 09/12/2026). Referências anteriores à Sprint 2
  ganham o Recebido na data em que foram criadas.
- **Entrada, saída e dias:** cada etapa com responsável mostra entrada (início),
  saída (fim) e dias corridos no calendário de Brasília (mesmo dia = 0; sem saída,
  conta até hoje). O detalhe mostra a etapa atual e, abaixo, o histórico das
  etapas e das mudanças; "Mover etapa" pergunta o destino. O ciclo mostra os dias
  do Recebido AMC até a Entrega AMC (ou até hoje).
- **Em lote:** no Quadro, o administrador cola uma lista de codProdutos e leva
  todos para Entregue AMC ou Faturado (com NF). Cada linha pode trazer a própria
  data (colada do Excel: data e código); sem data na linha vale a data do
  formulário, e sem nenhuma, agora. A data vira meio-dia de Brasília. As etapas
  anteriores se fecham: em andamento fica concluída (com o responsável e a saída
  na data do lote); pendente que pode pular fica `nao_se_aplica`; pendente
  obrigatória fica concluída sem data. Primeiro o app mostra a prévia ("Conferir")
  e só grava em "Aplicar". Não cria referência; a que já está no destino ou
  adiante fica como está; repetida conta uma vez (vale a primeira linha).
- **Serviço** (pedido do Thiago, 18/12/2026; ADR-010): diz o que foi entregue do
  molde. Não é escolhido à mão: sai das etapas.

  | Código | Nome | Quando |
  |---|---|---|
  | `conf_grad` | Conf. e Grad. | Graduação concluída |
  | `convertido` | Convertido | Conversão concluída e Graduação não concluída |

  Sem Conversão concluída, a referência fica sem serviço ("—"). Para corrigir,
  mova a etapa. Aparece numa coluna da lista de referências (com filtro), no topo
  do detalhe, no cartão do Quadro (com filtro) e no Relatório Geral. No acervo,
  "Conferidos e Graduados" vira Conf. e Grad. e "Digitalizados e Convertidos" vira
  Convertido.
- **Sem data:** etapas carregadas do acervo antigo (seção "Carga do acervo")
  ficam sem entrada e saída até alguém completar. Sem data, a etapa mostra
  "sem data", não conta dias e fica fora dos relatórios por período.

## Carga do acervo

Carga única (`scripts/carregar_acervo.py`) do trabalho feito antes do app, a
partir da planilha `Modelagens_OPEN-ISY.xlsx` e da pasta `moldes_e_imagens`
(ficam em `docs/acervo/`, fora do git).

| Situação na planilha | Etapas concluídas | Não se aplica |
|---|---|---|
| Conferidos e Graduados | Recebido, Digitalização, Conferência, Conversão, Graduação, Entregue | Variante |
| Digitalizados e Convertidos | Recebido, Digitalização, Conversão, Entregue | Variante, Conferência, Graduação |
| Digitalizado - sem informações | Recebido, Digitalização, Entregue | Variante, Conferência, Graduação (Conversão também; corrigir à mão se precisar) |
| Modelagem para Fazer (coluna A) | Recebido; Digitalização em andamento | |

- Datas vazias (seção Etapas, "Sem data"); `registrado_por` = quem rodou a carga.
- Responsável só quando o acervo mostra: Conferência com Debora (pasta
  `CONFERIDOS DÉBORA`) ou Mana (pasta `CONFERIDOS MANA` ou "Mana" na planilha).
  O resto fica vazio para manutenção.
- Dificuldade da coluna "Classificação": BASICO = básico, MEDIO = médio,
  DIFICIL = complexo, gravada como correção à mão.
- Referência que já existe no app não é alterada (a carga só acrescenta).
- Peça piloto: não definida (o celular pergunta no primeiro acesso), a não ser
  que a carga encontre foto da peça; aí fica "com piloto".
- **Fotos** (`--fotos`; precisa do MinIO): só das referências da planilha que
  ainda não têm nenhuma foto no app,
  das pastas cujo nome começa pelo codProduto (`.jpeg`, `.jpg`, `.png`), em ordem
  de nome. Original intacto, como no envio pelo celular; repetida (mesmo
  sha256) é ignorada; quem enviou = quem rodou a carga.

| Nome do arquivo | Papel |
|---|---|
| foto da câmera (`AAAAMMDD_HHMMSS.jpg…`), a que vira `.ads` no Audaces | `quadro-moldes` |
| contém `ficha` | `ficha-tecnica` |
| `tag` | `tag-frente` |
| `peça`, `peca` ou `frt` | `piloto-frente` |
| `cts` | `piloto-costas` |
| o resto (WhatsApp e outros) | `a-classificar` |

  Passou do máximo do papel: a foto vai para `a-classificar`.
- A carga roda com `--simular` primeiro e lista o que faria.

## Relatórios

| Código | Nome | O que mostra |
|---|---|---|
| `por-etapa` | Quantidade por etapa | Referências em cada etapa agora (em andamento e concluídas) |
| `por-responsavel` | Quantidade por responsável | Por pessoa: etapas em andamento agora e concluídas no período |
| `lista-etapa` | Referências por etapa | Referências numa etapa, com responsável e dias na etapa |
| `lista-responsavel` | Referências por responsável | O que está em andamento com uma pessoa |
| `faturadas` | Faturadas por data | Faturadas no período, com data, hora e NF |
| `a-faturar` | A faturar | Entregues e ainda não faturadas, com dias desde a entrega |
| `entregues` | Entregues por data | Entregues na AMC no período |
| `recebidas` | Recebidas por data | Recebidas da AMC no período |
| `tempo-etapa` | Tempo por etapa | Tempo médio (dias) de cada etapa por responsável, nas concluídas no período |
| `ciclo-amc` | Do recebimento à entrega | Dias do Recebido AMC até a Entrega AMC de cada referência entregue no período, com a média |
| `geral` | Relatório Geral | Todas as referências: codProduto, tipo, marca, etapa, serviço, classificação, painéis, fotos, quantidade de fotos, tamanho, atualizado e faturamento (data e NF) |

O `.xlsx` tem os filtros e a data de geração no cabeçalho e uma linha por
registro; o `.pdf` tem título, período, filtros e data e hora de geração.

## Perfis e permissões

| Área | `digitalizacao` | `digitalizacao_relatorios` | `admin` |
|---|---|---|---|
| `digitalizar` | sim | sim | sim |
| `meu_trabalho` | sim | sim | sim |
| `referencias` | não | sim | sim |
| `quadro_ver` | não | sim | sim |
| `quadro_mover` | não | não | sim |
| `relatorios` | não | sim | sim |
| `usuarios` | não | não | sim |
| `cadastros` | não | não | sim |
| `excluir_referencias` | não | não | sim |

- `digitalizacao` (Laura): Início é a própria "Nova digitalização".
- `digitalizacao_relatorios` (Fran) e `admin` (Thiago, Debora): Início com cartões.
- `digitalizar`: criar referência, enviar e apagar foto, concluir; abrir uma
  referência pelo codProduto para continuar, ver as miniaturas dela.
- `referencias`: lista, detalhe, observação, download de foto e ZIPs.
- `referencias` também classifica a dificuldade.
- `excluir_referencias`: excluir referências (funcionalidade 23).
- `quadro_ver`: ver o quadro e as etapas; `quadro_mover`: mover, concluir e
  registrar recebimento.
- A permissão vale no servidor: rota fora do perfil responde 403.
- **Quem fez:** a referência conta no Meu trabalho de quem a concluiu
  (`concluido_por`). Fotos contam para quem enviou. Se a referência volta a
  `em_andamento`, deixa de contar como concluída para ninguém.
- Datas do Meu trabalho no horário de Brasília (UTC−3, sem horário de verão).

## Nomes de arquivo no download

`<codProduto>_<ordem>_<papel>.jpg` quando o máximo do papel é 1;
`<codProduto>_<ordem>_<papel>_<sequencia>.jpg` quando pode haver mais de uma.
Exemplo: `22202902_07_quadro-moldes_2.jpg`. A extensão é a do formato
original: aceitos só JPEG (`.jpg`) e PNG (`.png`), até 40 MB por foto.

- ZIP de uma referência: `22202902.zip`, arquivos na raiz.
- ZIP em massa: `moldes_AAAA-MM-DD.zip`, uma pasta `<codProduto>/` por referência.

## Armazenamento

- Original intacto no MinIO, sem recompressão (as fotos do quadro são
  digitalizadas depois no Audaces).
- Miniatura JPEG de até 400 px, sem EXIF (tira GPS), só para a tela.
- Metadados no SQLite. Detalhes em `docs/05_data/modelo.md`.

## Fora de escopo (v1)

- Upload de `.ads` / `.adsx` do Audaces.
- OCR da ficha técnica ou da tag; integração com ERP.
- Versões antigas de uma foto (refazer substitui; o original vai para `lixeira/`).
- App nativo (Android/iOS). É web instalável (PWA).
- Edição de imagem (girar, recortar).
- Login de responsáveis externos (são só nomes escolhidos como responsáveis); permissão por marca, tipo ou referência;
  recuperação de senha por e-mail (quem esquecer pede a um administrador).
