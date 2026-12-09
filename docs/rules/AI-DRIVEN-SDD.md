# AI-Driven SDD — Spec-Driven Development conduzido por IA

Metodologia transversal aos projetos de `C:\workspace\`. Extraída da construção
do `meeting_agent` (2026-08), onde foi validada em produção.

> **Como usar este documento.** A Parte I é teoria e cabe em cinco minutos. O
> resto é prático. Se você tem pressa, vá direto à **Parte IV — Catálogo de
> erros reais**: é o que não se encontra em artigo sobre SDD, porque exige ter
> errado antes. As Partes VI e VII dizem como adotar e trazem o que copiar.

---

## Índice

- [Parte I — A ideia](#parte-i--a-ideia)
- [Parte II — A estrutura de documentos](#parte-ii--a-estrutura-de-documentos)
- [Parte III — O auditor: o mecanismo que sustenta tudo](#parte-iii--o-auditor-o-mecanismo-que-sustenta-tudo)
- [Parte IV — Catálogo de erros reais](#parte-iv--catálogo-de-erros-reais)
- [Parte V — O ciclo de trabalho](#parte-v--o-ciclo-de-trabalho)
- [Parte VI — Como adotar](#parte-vi--como-adotar)
- [Parte VII — Templates para copiar](#parte-vii--templates-para-copiar)
- [Apêndice — As regras em uma linha cada](#apêndice--as-regras-em-uma-linha-cada)

---

# Parte I — A ideia

## O princípio, em uma frase

**A especificação é atualizada antes do código, e um documento que descreve algo
que o sistema não faz mais é um defeito — tão real quanto um teste quebrado.**

Não é "documentar bem". Documentação boa é opcional e apodrece. Isto é outra
coisa: a spec é a fonte de verdade, o código existe para satisfazê-la, e a
divergência entre os dois é tratada como bug, com o mesmo peso de um crash.

## Por que isso importa mais quando se programa com IA

Três razões, e nenhuma delas vale para o desenvolvimento tradicional na mesma
intensidade:

**1. O modelo não lembra da sessão passada.** Cada conversa começa do zero. O que
não estiver escrito não existe. Numa equipe humana, o conhecimento tácito
sobrevive nas pessoas; com IA, ele evapora ao fim da janela de contexto. A spec é
a memória do projeto — literalmente, não como metáfora.

**2. O modelo é plausível quando está errado.** Um humano inseguro hesita; o
modelo escreve com a mesma confiança o certo e o inventado. Sem um mecanismo que
confronte afirmação com realidade, o erro entra no repositório com aparência de
acerto. Foi o que aconteceu com IDs de modelo de LLM, com limites numéricos e com
uma premissa sobre formato de áudio — todos os três casos estão na Parte IV.

**3. O modelo produz volume.** Ele escreve mais código por hora do que se revisa
por hora. Sem um portão automático, a deriva entre o que a doc diz e o que o
código faz acumula rápido demais para ser percebida.

## O que a metodologia entrega na prática

No projeto onde nasceu, ela pegou:

- um ID de modelo de LLM que não existia mais no provedor;
- um limite numérico aritmeticamente impossível declarado num prompt;
- uma resposta truncada que chegava ao usuário como se fosse válida;
- um `.gitignore` cuja regra parecia existir e não pegava nada;
- um script documentado para rodar num lugar onde nunca funcionou;
- um documento que descrevia uma esteira de 6 etapas depois que ela virou 7.

Nenhum desses foi encontrado por revisão de código. Todos foram encontrados por
mecanismo automático ou por medição — que é justamente o ponto.

## O que NÃO é

- **Não é documentação exaustiva.** Documenta-se a decisão e a evidência, não o
  óbvio. Código legível dispensa comentário; decisão contraintuitiva, não.
- **Não é cerimônia.** Se um passo não pega defeito, ele sai.
- **Não substitui testes.** Onde couber teste automatizado, use teste. O auditor
  cobre justamente o que teste não alcança: a coerência entre o que se afirma e o
  que se faz.

---

# Parte II — A estrutura de documentos

## `docs/` numerado por pergunta

A numeração não é burocracia: ela responde, na ordem, às perguntas que alguém
novo faz. Quem chega lê 01 e 02; quem vai mexer lê 03 e 06.

| Pasta | Pergunta | O que contém |
|---|---|---|
| `01_object/` | **O quê?** | Objetivo, funcionalidades, entradas e saídas, **e o que está fora de escopo** |
| `02_why/` | **Por quê?** | Business case: o problema operacional e o valor gerado |
| `03_where/` | **Onde e como?** | Camadas, topologia, portas, variáveis de ambiente |
| `04_tests/` | **Como sei que funciona?** | Contrato de aceite — a Definition of Done |
| `05_data/` | **Onde os dados moram?** | Modelo relacional, chaves de object storage, infra |
| `06_decisions/` | **Por que assim?** | Registro de decisões **com a medição que as sustenta** |
| `07_deploy/` | **Como vai ao ar?** | Deploy, operação, diagnóstico, backup |
| `prompts/` | **Como a IA é instruída?** | System prompts versionados — são código, não texto |

Duas observações que só aparecem no uso:

**`01_object` precisa de uma seção de fora-de-escopo.** É a que mais evita
retrabalho. Sem ela, cada sessão nova reabre discussões já fechadas.

**`prompts/` é código.** Um system prompt define comportamento de produção. Ele
entra no versionamento, muda por commit com justificativa, e o auditor confere
que os limites declarados nele batem com os do contrato de aceite. Prompt solto
em variável de ambiente ou colado no chat é o equivalente a código não versionado.

## `CLAUDE.md` na raiz: o briefing permanente

É a primeira coisa que a IA lê em toda sessão. O erro comum é enchê-lo de
informação que o código já diz. O conteúdo útil é outro:

- **Comandos** que não se adivinham (subir, derrubar, rodar teste, ver log).
- **Restrições não óbvias** — a seção mais valiosa. Cada item responde a "isto
  parece errado mas está certo, e aqui está o porquê".
- **O ciclo de trabalho** que se espera que ela execute sozinha.
- **Estado real do repositório** — se não há remoto, se não há test runner, diga.
  Economiza uma sessão inteira de suposição errada.

> Exemplo real de restrição não óbvia, do `meeting_agent`:
>
> *"Mermaid.ink primeiro, Kroki segundo — e nunca reordene sem medir. O Kroki
> devolveu HTTP 500 em 3 de 3 execuções reais, queimando até 60s antes de
> desistir, enquanto o Mermaid.ink respondeu em ~3s logo depois."*
>
> Sem esse parágrafo, a próxima sessão "arruma" a ordem por parecer mais lógica.

## ADR: decisão com a medição junto

Um registro de decisão sem evidência é opinião datada. Com evidência, é o
documento mais útil do projeto — porque decisão contraintuitiva vai ser desafiada,
e o que resolve o desafio é o número, não o argumento.

**Formato mínimo:**

```markdown
## ADR-0NN
### Título que diz a decisão, não o tema

**Status:** Aceito e implementado em DD/MM/AAAA.

**Contexto.** O que estava acontecendo. Se veio de um problema real, cite o
relato ou o log — a frase original vale mais que a paráfrase.

**Decisão.** O que foi escolhido.

**Medição.** [tabela com números] ← isto é o que separa ADR de opinião

**Alternativas descartadas, e por quê.** Especialmente a que parece óbvia.

**Consequências.** Inclusive as ruins.
```

**Três regras que a prática impôs:**

1. **Nunca reescreva um ADR errado — emende-o com data.** Quem ler daqui a seis
   meses precisa ver que a decisão mudou e por quê. Reescrever apaga o
   aprendizado e faz a mesma discussão voltar.

2. **Registre o número que te surpreendeu.** Se você esperava 4× e mediu 2×,
   escreva os dois. A surpresa é a informação.

3. **Registre também como medir.** Se a medição tem armadilha — contador que
   atrasa, cache que mascara —, isso vale tanto quanto o resultado. Ver erro
   [B4](#b4--medição-em-lote-com-contador-atrasado).

---

# Parte III — O auditor: o mecanismo que sustenta tudo

Tudo acima é disciplina, e disciplina falha. O que faz a metodologia funcionar é
**um script que confronta as afirmações da documentação com o código e falha o
commit quando divergem.**

## Por que a deriva é silenciosa

Documentação não avisa quando fica errada. Não há stack trace, não há teste
vermelho, nada muda de cor. Ela simplesmente passa a mentir, e continua mentindo
até alguém tomar uma decisão baseada nela.

O momento em que a deriva acontece é o único momento em que corrigi-la é barato —
e é exatamente o momento em que ninguém percebe. O auditor existe para tornar
esse instante visível.

## Como escrever um auditor

Ele é mais simples do que parece. **Não precisa entender código** — ele compara
strings entre arquivos.

```python
#!/usr/bin/env python
"""Confronta o que a especificação afirma com o que o código faz."""
from pathlib import Path
import re, sys

RAIZ = Path(__file__).resolve().parents[1]

spec     = (RAIZ / "docs/01_object/spec.md").read_text(encoding="utf-8")
contrato = (RAIZ / "docs/04_tests/contract.md").read_text(encoding="utf-8")
modelos  = (RAIZ / "app/domain/modelos.py").read_text(encoding="utf-8")

falhas = []

def checar(rotulo, condicao, detalhe=""):
    marca = "OK  " if condicao else "FALHA"
    print(f"  [{marca}] {rotulo}" + (f" -> {detalhe}" if detalhe else ""))
    if not condicao:
        falhas.append(rotulo)

print("=== 1. Chaves de artefato: spec x código ===")
for chave in ("ata.md", "diagrama.mmd", "resumo_falado.ogg"):
    checar(f"'{chave}' consistente", chave in spec and chave in modelos)

print("\n" + "=" * 56)
if falhas:
    print(f"DIVERGENCIAS ({len(falhas)}): " + ", ".join(falhas))
    sys.exit(1)
print("SPEC E CODIGO ESTAO SINCRONIZADOS")
```

Trinta linhas já pegam defeito real. No `meeting_agent` ele chegou a ~130
checagens organizadas em dez seções, e rodava em menos de um segundo.

## O que vale a pena checar

Por ordem de retorno:

| Classe | Exemplo concreto |
|---|---|
| **Identificadores repetidos** | nome de arquivo, chave de storage, coluna de banco citada na spec e no código |
| **Limites numéricos** | "5 a 7 itens" no prompt tem de ser "5 a 7" no contrato |
| **Portas** | mesma porta na arquitetura, no `docker-compose.yml` e no registro central |
| **Colunas do banco** | toda coluna do ORM está no documento de dados, e vice-versa |
| **Padrão x override** | valor padrão no código igual ao do `.env.example` |
| **Ausência deliberada** | o que foi removido de propósito não voltou (`ffmpeg` no `Dockerfile`) |
| **Promessa não cumprida** | spec que descreve funcionalidade ainda não implementada, sem marcação |
| **Coerência derivada** | número de etapas no doc extraído do próprio código, não fixo |

## A regra de ouro: toda checagem precisa provar que sabe falhar

**Uma checagem que nunca falhou não é uma checagem — é uma linha que dá a
impressão de segurança.**

Depois de escrever uma, quebre o código de propósito e confirme que ela acusa:

```bash
cp arquivo.md /tmp/bak
sed -i 's/valor_certo/valor_errado/' arquivo.md
python scripts/auditar_specs.py        # tem de FALHAR aqui
cp /tmp/bak arquivo.md
python scripts/auditar_specs.py        # e voltar a passar
```

Isso pegou duas checagens minhas que estavam quebradas — uma que não sabia
passar, outra que não sabia falhar. Ver [E2](#e2--checagem-que-não-sabia-passar).

## Duas camadas: hook local e CI

| Onde | Quando | Protege quem |
|---|---|---|
| `.githooks/pre-commit` | a cada commit | quem rodou `git config core.hooksPath .githooks` |
| CI no GitHub | a cada push e PR | **o repositório** |

As duas, não uma. O hook dá retorno imediato, mas depende de alguém lembrar de
ativá-lo numa máquina nova. O CI não depende de ninguém, e por isso é a garantia
real. **Rode o CI na mesma versão de Python do servidor de produção** — sintaxe
nova passando no CI e quebrando no deploy é uma forma cara de descobrir isso.

E deixe uma saída: `git commit --no-verify` para WIP deliberado. Portão sem
escape vira portão contornado por hábito.

---

# Parte IV — Catálogo de erros reais

Todos aconteceram de verdade, no mesmo projeto, entre 2026-06 e 2026-08. Estão
agrupados por **classe de erro**, porque o valor está em reconhecer o padrão — o
caso específico não vai se repetir, a classe vai.

Cada um traz: **o que aconteceu**, **por que passou**, **a regra que ficou**.

---

## Classe A — Erros de premissa

*Afirmar em vez de medir. A classe mais frequente e a mais barata de evitar.*

### A1 — Identificador de modelo escolhido de memória

**O que aconteceu.** Três IDs de modelo de LLM foram indicados com convicção para
substituir o que estava em uso. Os três estavam descontinuados no provedor e
devolviam HTTP 400.

**Por que passou.** Nomes de modelo mudam mais rápido que a memória de qualquer
um — humana ou treinada. Todos os três eram plausíveis; dois tinham existido.

**Como se resolveu.** Uma chamada de listagem ao catálogo real da conta, antes de
escrever qualquer linha. Os três reprovaram; o quarto candidato passou e virou a
escolha.

**A regra:**

> **Nunca escreva um identificador de serviço externo sem listá-lo na API da
> conta real.** Vale para modelo de LLM, ID de voz, nome de bucket, região.
> Documentação de terceiro, tutorial e memória não substituem `GET /models`.

Isso pegou de novo dois meses depois: um ID de voz configurado num `.env` não
existia na conta (`HTTP 400 voice_not_found`). Mesma classe, provedor diferente.

**No auditor:** `checar("modelo do config aparece nos docs", ...)` — e, mais
importante, uma linha no `CLAUDE.md` mandando validar antes de trocar.

---

### A2 — Amostra de um tratada como medição

**O que aconteceu.** Estimei o tamanho de um texto medindo **um** exemplo:
1.950 caracteres. A média de três exemplos deu **2.584** — 32% a mais.

**Por que passou.** Um exemplo parece suficiente quando o resultado é
"aproximadamente isto". Não é: variação entre execuções de LLM é grande.

**A regra:**

> **Amostra de um é indício, não medição.** Três é o mínimo para escrever um
> número numa spec. Se só houver um, escreva "indício" e diga que é de um caso.

---

### A3 — Conclusão falsa deduzida de duas premissas verdadeiras

**O que aconteceu.** A spec fixou: "mensagem de voz exige OGG/OPUS" (verdade) +
"a API devolve MP3" (verdade, no padrão) → "logo, precisaria de FFmpeg, e não
vale" (**falso**). A API aceitava um parâmetro `output_format=opus_48000_64` que
devolvia OGG/OPUS pronto. Uma requisição derrubou a conclusão.

**Por que passou.** Este é o erro mais perigoso da classe, porque **cada premissa
é verificável e correta**. O encadeamento é que não vale. E encadeamento
plausível não dispara nenhum alarme.

**Como apareceu.** O usuário não argumentou: colocou o parâmetro no `.env` e
mandou conferir. A medição resolveu em trinta segundos o que a discussão não
resolveria.

**A regra:**

> **Deduzir de duas verdades não é medir.** Quando a conclusão for "não vale a
> pena", ela é uma hipótese sobre o mundo, não um teorema. Custa uma requisição
> testar. Faça a requisição.

**No auditor:** checagens que garantem que a ausência deliberada continua ausente
(`ffmpeg` fora do `Dockerfile`) e que a decisão corrigida não regride.

---

### A4 — Limite numérico afirmado em vez de derivado

**O que aconteceu.** Um prompt declarava "entre 15 e 25 nós". As regras de
estrutura do próprio prompt (1 raiz + 4 a 6 ramos + 2 a 4 folhas por ramo)
permitiam **13 a 31**. O intervalo declarado era aritmeticamente impossível de
respeitar, e a saída "fora do limite" era, na verdade, correta.

**A regra:**

> **Limite que sai de outras regras tem de ser calculado a partir delas.** Se
> você escreveu um número redondo, provavelmente inventou. Faça a conta.

**No auditor:** a checagem recalcula o intervalo a partir das regras e compara
com o declarado — não confere se dois textos batem, confere se o número **é
derivável**.

---

## Classe B — Erros de silêncio

*Falhas que não se anunciam. A classe mais cara, porque o dano é descoberto
tarde e por terceiros.*

### B1 — Resposta truncada entregue como resultado válido

**O que aconteceu.** Uma resposta de LLM bateu no teto de tokens e foi cortada.
O código verificava recusa por política, mas não truncamento. O conteúdo parcial
atravessou o saneador, o renderizador e chegou ao usuário como um diagrama de 4
nós — que parecia só um diagrama pobre, não um erro. A única pista era o log
dizendo "4000 tokens de saída", exatamente o teto.

**A regra:**

> **Resultado parcial é falha, não resultado.** Sempre verifique o motivo de
> parada, não só o sucesso da chamada. E prefira teto de saída generoso: cobra-se
> o que se gera, não o que se reserva — teto apertado só compra risco.

**No auditor:** `checar("codigo detecta truncamento", "max_tokens" in analise)`.

---

### B2 — Duas instâncias processando a mesma coisa

**O que aconteceu.** Uma instância local ficou rodando com o mesmo token de bot
da instância em produção. As duas processaram todo áudio recebido, em paralelo,
sem erro e sem aviso — cobrando em dobro nas APIs. Descoberto porque o usuário
recebeu cada resposta duas vezes.

**A regra:**

> **Credencial de identidade única (token de bot, webhook, fila) precisa ser
> exclusiva por ambiente.** E o boot precisa dizer em voz alta qual ambiente é.

**Como se corrigiu:** o boot passou a imprimir ambiente, identidade e modelos em
uso; o pré-voo de deploy lembra da exclusividade do token.

---

### B3 — Valor do `.env` sobrescrevendo o padrão do código em silêncio

**O que aconteceu.** Trocamos o modelo padrão no código. Não mudou nada: os dois
ambientes tinham a variável **declarada** no `.env` com o valor antigo. O sistema
subiria no modelo velho indefinidamente, sem um único sinal.

**A regra:**

> **Configuração efetiva tem de aparecer no boot.** Não o padrão do código — o
> valor que está realmente em uso. Sem isso, `.env` desatualizado é indetectável.

```
==========================================================
  Ambiente : PRODUCAO
  Bot      : @meu_bot
  Modelo   : claude-sonnet-5
  Voz      : eleven_multilingual_v2     ← esta linha existe por causa deste erro
==========================================================
```

**No auditor:** checagem de que o padrão do código e o do `.env.example` são
iguais — divergência entre eles é a semente do problema.

---

### B4 — Medição em lote com contador atrasado

**O que aconteceu.** Para descobrir o custo por caractere de dois modelos, medi o
consumo antes e depois de um lote de três chamadas. Deu **232 créditos para 1.434
caracteres** — menos do que a parte mais barata sozinha deveria custar. Número
impossível.

**Por que passou perto de virar spec.** Porque um número impossível ainda é um
número, e teria entrado no documento se eu não tivesse feito a conta de
consistência.

**Como se resolveu.** Uma requisição isolada por modelo, esperando o contador
estabilizar. Aí sim: 0,252 e 0,505 crédito por caractere.

**A regra:**

> **Contador de consumo de API costuma atrasar minutos.** Meça isolado, espere
> estabilizar, e **confira se o número é possível** antes de registrá-lo. Delta
> de lote não serve.

---

## Classe C — Erros de deriva

*O documento e o código deixaram de concordar. É a classe que a metodologia
existe para atacar — e ela ainda escapa quando falta a checagem específica.*

### C1 — Numeração de etapas desatualizada no guia

**O que aconteceu.** A esteira passou de 6 para 7 etapas. Editei a cauda do
exemplo de log no guia de operação e esqueci o começo: ficou `[1/6]` na primeira
linha e `[7/7]` na última, no mesmo bloco. Ficou assim por horas, com o auditor
passando em ~130 checagens.

**Por que passou.** Não havia checagem para isso. **O auditor só pega o que
alguém pensou em conferir** — essa é a limitação estrutural dele.

**A regra:**

> **Quando um erro de deriva escapar, a correção não é só corrigir o documento —
> é acrescentar a checagem.** Senão ele volta.

**A checagem que nasceu** é do tipo mais valioso, porque **deriva o esperado do
código** em vez de comparar dois textos fixos:

```python
etapas = sorted(set(re.findall(r"\[(\d)/(\d)\]", codigo_da_esteira)))
total = etapas[0][1]
checar(f"guia usa a mesma numeracao do codigo (x/{total})",
       not re.search(r"\[\d/(?!" + total + r")\d\]", guia))
```

Se a esteira virar 8 etapas amanhã, a checagem se ajusta sozinha.

---

### C2 — Spec adiantada escrita no presente

**O que aconteceu.** A spec dizia "a entrega tem quatro peças" quando a quarta
estava especificada mas não implementada. Em SDD isso é ambíguo por natureza — a
spec precede o código de propósito, e a janela entre os dois é legítima.

**A regra:**

> **Janela entre spec e código é legítima; janela invisível é defeito.** Marque
> explicitamente o que está especificado e não implementado (`⏳ a implementar`),
> com ponteiro para o ADR que decidiu.

**No auditor** — a checagem se auto-desliga quando a implementação chega:

```python
citado = marca in spec
implementado = marca in codigo
if citado and not implementado:
    checar("marcado como pendente", "a implementar" in spec)
elif implementado:
    checar("implementado, remover a marca", "a implementar" not in spec)
```

---

### C3 — Estimativa apresentada em formato de medição

**O que aconteceu.** Ao trocar de modelo, ajustei os timestamps de um log real
para *projetar* o comportamento do modelo novo, e deixei isso no guia com
aparência de log capturado. Ninguém que lesse aquilo saberia distinguir estimativa
de medição.

**Por que é grave.** É a falha que corrói a confiança em todo o resto do
documento. Se um número pode ser inventado, todos podem.

**A regra:**

> **Nunca formate uma estimativa como medição.** Log, tabela de resultado e
> timestamp são gêneros que afirmam "isto aconteceu". Estimativa se escreve como
> estimativa, com a palavra "estimado" visível.

---

## Classe D — Erros de ambiente

*Funciona aqui e quebra lá. Só aparecem no ambiente que você não usa para
desenvolver.*

### D1 — Script documentado para rodar onde nunca funcionou

**O que aconteceu.** Um script de manutenção estava documentado em três lugares
como `python3 scripts/limpar.py`, para rodar no host do servidor. Ele importa a
aplicação, que precisa de SQLAlchemy e boto3 — dependências que só existem dentro
do contêiner. No servidor ele morria com `ModuleNotFoundError`.

**Por que passou.** Sempre foi executado na máquina de desenvolvimento, onde o
`venv` tem tudo instalado. **Nunca funcionou no servidor**, e ninguém tinha
tentado.

**A regra:**

> **Todo script precisa declarar onde roda.** Script que importa a aplicação roda
> no contêiner e entra na imagem; script que roda no host — pré-voo, auditoria —
> tem de ser **stdlib puro**, porque executa *antes* de a imagem existir.

**A checagem que nasceu** deriva a regra do próprio código, cobrindo scripts
futuros sem manutenção:

```python
for script in (RAIZ / "scripts").glob("*.py"):
    usa_app = re.search(r"^\s*(from|import) app\.", script.read_text(), re.M)
    if usa_app:
        checar(f"{script.name}: esta na imagem", script.name in copies_do_dockerfile)
        checar(f"{script.name}: docs mandam rodar no conteiner",
               f"exec -T bot python scripts/{script.name}" in docs)
    else:
        checar(f"{script.name}: stdlib puro, roda no host",
               script.name not in copies_do_dockerfile)
```

---

### D2 — Caminho absoluto de máquina de desenvolvimento

**O que aconteceu.** Um script tinha `RAIZ = Path(r"C:\workspace\projeto")`
fixo. No Linux do servidor, `FileNotFoundError` — e como esse script era o portão
do pre-commit, **nenhum commit seria possível no servidor**.

Pior: eu já havia "corrigido" isso antes. A substituição não pegou e eu não
percebi, porque não verifiquei.

**A regra:**

> **Toda edição por script tem de afirmar sua âncora.** `assert alvo in texto`
> antes de substituir. Substituição silenciosa que não encontra o alvo é o modo
> mais comum de uma correção não existir.

Vale para o caminho também: `Path(__file__).resolve().parents[1]`, nunca
literal.

---

### D3 — Diretório de trabalho que não persiste

**O que aconteceu.** Rodei uma sequência de "simulações do servidor" que, por um
`cd` que não persistia entre comandos, executaram **todas contra o repositório
original**. Os resultados eram verdes e não significavam nada.

**Como se descobriu.** Instrumentando o script para imprimir o caminho absoluto
que ele realmente estava usando.

**A regra:**

> **Quando um teste passa fácil demais, confirme que ele testou o que você acha.**
> Faça-o imprimir onde está, contra o que está rodando, qual versão leu. Teste
> verde no lugar errado é pior que teste vermelho.

---

### D4 — Regra de `.gitignore` que parecia existir

**O que aconteceu.** O `.gitignore` tinha `.m4a` — que casa apenas com um arquivo
chamado literalmente `.m4a`, não com `*.m4a`. Um áudio de 64 MB foi versionado
com a regra aparentemente no lugar. **Continua no histórico até hoje**, porque
removê-lo exigiria reescrever a história.

**A regra:**

> **Regra de ignore se verifica, não se lê.** `git check-ignore -v caminho/do/arquivo`
> diz qual regra pegou — ou que nenhuma pegou.

---

## Classe E — Erros do próprio verificador

*A classe mais insidiosa: o mecanismo que deveria pegar erros passa a produzi-los,
ou a dar falsa segurança.*

### E1 — Checagem que reprovava o comentário que explicava a ausência

**O que aconteceu.** Escrevi uma checagem para garantir que o `ffmpeg` não
voltasse ao projeto: procurava a string em todo o código. Ela reprovou o próprio
comentário que **explica por que o ffmpeg não é usado**.

E aconteceu de novo, no mesmo dia, com outra checagem: procurar um nome de arquivo
no `Dockerfile` inteiro fazia o comentário que diz "este arquivo fica de fora" ser
lido como se ele estivesse dentro.

**A regra:**

> **Menção não é instrução.** Cheque a instrução — a linha `COPY`, a chamada de
> função, o import —, nunca o texto do arquivo inteiro. Documentar por que algo
> está ausente é o que impede alguém de reintroduzi-lo: se a checagem pune isso,
> ela está trabalhando contra o objetivo.

```python
# errado: le o arquivo todo, inclusive comentarios
"ffmpeg" not in dockerfile

# certo: so as instrucoes
copies = "\n".join(l for l in dockerfile.splitlines()
                   if l.strip().upper().startswith("COPY"))
```

E, para "não invoque binário externo", cheque o que torna a invocação possível
(`subprocess`, `os.system`) — não o nome do binário.

---

### E2 — Checagem que não sabia passar

**O que aconteceu.** Uma checagem usava `send_file\([^)]*voice_note=True` para
confirmar que a chamada tinha certo parâmetro. O `[^)]*` parava no primeiro
parêntese — que era de um argumento interno, `_arquivo()`. A checagem reprovava o
código correto.

**A regra:**

> **Toda checagem nova passa por dois testes: com o código certo (tem de passar)
> e com o código quebrado de propósito (tem de falhar).** Só as duas juntas
> provam que ela mede alguma coisa.

---

### E3 — Alerta que se contradizia

**O que aconteceu.** Um verificador de pré-deploy emitia alerta sobre endereços
de `localhost` apenas em modo produção, e o texto dizia "em `--producao` estes
alertas viram bloqueios" — ou seja, prometia bloquear no modo em que já estava.

**A regra:**

> **Mensagem de diagnóstico é interface.** Se ela mente sobre o que vai
> acontecer, custa mais tempo que o problema que reporta. Leia o texto no modo em
> que ele aparece.

---

## Classe F — Delegar ao modelo o que o código garante

*Pedir ao LLM aquilo que uma função de dez linhas faz com certeza.*

### F1 — Atribuição de falas perdida na síntese

**O que aconteceu.** Uma ata de reunião com quatro participantes saiu analisando
apenas um. A cadeia de resumos comprimia a atribuição por locutor, e o passo final
concluía que houve um só participante.

**Como se resolveu.** A lista de locutores passou a ser extraída **por regex** da
transcrição e injetada no prompt como fato verificado, com instrução explícita de
não questioná-la.

**A regra:**

> **O que pode ser derivado deterministicamente do dado bruto não deve ser
> inferido pelo modelo.** Extraia por código e injete como fato.

---

### F2 — Regra de formatação que o modelo aplica "quase sempre"

**O que aconteceu.** O prompt mandava escrever siglas foneticamente
(`CRM` → `cê-erre-eme`) para a síntese de voz. O modelo converteu na maioria das
ocorrências e deixou duas passarem — justamente nas **últimas** aparições, quando
a regra já tinha sido aplicada várias vezes.

**A regra:**

> **Regra que precisa valer em toda ocorrência não pode depender de o modelo
> lembrar.** Prompt decide *quais* casos se aplicam; código garante *que* se
> aplicam. Mantenha os dois — o prompt cobre o julgamento semântico, o código
> cobre a consistência mecânica.

**E o detalhe que faz a diferença: o mapa é explícito.** A tentação é converter
toda palavra em caixa alta, o que resolveria as siglas futuras — e quebraria as
que se leem como palavra (`USP`, `FIFA`, `ONU`). Um mapa fechado cobre o
vocabulário conhecido, deixa o resto intacto, e **registra em log o que
encontrou sem saber tratar**:

```
[Voz] Siglas sem grafia falada: LLM — serão soletradas pela voz como vieram.
```

Na primeira execução em produção, esse log acusou `LLM` — num projeto sobre
modelos de linguagem, a sigla mais óbvia foi a que faltou. **Reportar em vez de
adivinhar** transformou um defeito silencioso numa linha de log acionável.

> **Padrão geral:** quando não puder tratar um caso com segurança, **não
> adivinhe — registre**. O log vira a lista de melhorias do próximo ciclo.

---

### F3 — Chamada de LLM para dado que já estava na resposta anterior

**O que aconteceu.** Havia uma chamada dedicada só para extrair tema e objetivo —
informação que o documento gerado no passo anterior já continha. Custava ~1.700
tokens e um ciclo inteiro de espera por reformular o que já estava escrito.

**Como se resolveu.** O prompt do documento passou a exigir duas linhas em
formato fixo no topo, e um regex as lê. Zero chamadas, e o documento ficou melhor:
agora se identifica logo na abertura.

**A regra:**

> **Antes de acrescentar uma chamada, pergunte se a anterior pode devolver o
> campo.** Peça ao prompt existente em vez de abrir uma rodada nova.

---

## Classe G — Erros com pessoas do outro lado

### G1 — Texto tecnicamente correto e ofensivo

**O que aconteceu.** A diarização criou um "participante" a partir de três
interjeições em quatro segundos. A ata escreveu sobre essa pessoa um parágrafo
que ela leria como avaliação de desempenho — algo próximo de "contribuiu pouco
para a discussão".

**O primeiro reflexo estava errado.** Pensei em omitir participantes marginais.
Isso é pior: some com a pessoa do registro.

**Como se resolveu.** Mudando o **sujeito** da frase — de pessoa para registro.
Não "fulano falou pouco", mas "há pouca fala capturada deste locutor". O fato é o
mesmo, a atribuição não é.

**A regra:**

> **Antes de gerar texto sobre pessoas, leia como se você fosse a pessoa citada.**
> Onde o dado for característica do sistema (áudio, captura, recorte), o sujeito
> da frase é o sistema — nunca a pessoa.

---

# Parte V — O ciclo de trabalho

Para **toda** mudança — feature, correção ou refatoração:

```
1. BRANCH      feature/  fix/  docs/  chore/
2. SPEC        atualizar docs/ ANTES de tocar no código
3. IMPLEMENTAR o código passa a satisfazer a spec recém-escrita
4. VERIFICAR   rodar o auditor + o que comprova a mudança
5. COMMIT      semântico, com o PORQUÊ no corpo
6. MERGE       --no-ff em main, e apagar a branch
```

## O passo 2 é o que todo mundo pula

E é o que faz a metodologia funcionar. Escrever a spec primeiro força a decisão a
existir antes da implementação — e frequentemente muda a implementação. Duas
vezes neste projeto a spec escrita antes revelou que a feature pedida não era a
feature necessária.

## Commits carregam o raciocínio, não o diff

O diff já está no commit. O que se perde é **por que**. Um bom corpo de commit
responde: o que quebrou, por que passou despercebido, o que foi medido, e qual
mecanismo impede a volta.

```
fix: nota de voz sai por send_file, nao por reply

Em producao o envio caiu na degradacao com "unexpected keyword
argument 'voice_note'", e o audio chegou como anexo.

Causa: Message.reply() delega a send_message(), que aceita file= mas
NAO aceita voice_note. So send_file() tem o parametro. Confirmado na
assinatura real do SDK instalado, nao de memoria.

Por que passou: testei a esteira de audio de ponta a ponta, mas nao o
envio. A lacuna estava exatamente no unico trecho que nao da para
exercitar sem o bot no ar.

Duas checagens novas, ambas testadas contra a regressao.
```

Seis meses depois, esse texto vale mais que o diff.

## Sobre autonomia da IA no ciclo

Deixe explícito no `CLAUDE.md` que os seis passos são executados **sem pedir
permissão a cada um**. Pedir confirmação por passo transforma um ciclo de dois
minutos numa conversa de vinte. O portão de qualidade é o auditor, não a
aprovação humana intermediária.

---

# Parte VI — Como adotar

## Em um projeto novo — a ordem importa

**Dia 1, antes de qualquer código:**

1. `docs/01_object/spec.md` — o que é, e **o que não é**.
2. `docs/04_tests/contract.md` — como saber que funciona.
3. `CLAUDE.md` — comandos, restrições, o ciclo de trabalho.
4. `scripts/auditar_specs.py` — comece com **três** checagens.
5. `.githooks/pre-commit` + `git config core.hooksPath .githooks`.
6. CI rodando o auditor.

O resto (`02_why`, `03_where`, `05_data`, `06_decisions`, `07_deploy`) nasce
quando houver o que registrar. `06_decisions` costuma ganhar o primeiro ADR na
primeira semana, e é o que mais rende.

## Em um projeto que já existe — retrofit sem parar tudo

**Não escreva a documentação toda antes de começar.** Isso trava e desanima. A
ordem que funciona é inversa:

**Passo 1 — Escreva o auditor primeiro, com o que já existe.**
Cinco checagens sobre fatos que você já conhece: as portas, o nome do banco, uma
constante crítica. Sem escrever nenhuma spec ainda. Isso já pega defeito.

**Passo 2 — `CLAUDE.md` com as restrições não óbvias.**
Percorra o código procurando "isto parece errado mas está certo". Cada uma vira
um parágrafo. É a maior economia isolada de tempo em sessões futuras.

**Passo 3 — `docs/06_decisions/` retroativo, só do que ainda dói.**
Não documente o histórico inteiro. Documente as decisões que **voltam a ser
questionadas**. Se ninguém questiona, não precisa de ADR.

**Passo 4 — Spec por área, conforme mexer.**
Vai alterar o módulo de pagamento? Escreve `01_object` da parte de pagamento
antes. A documentação cresce pelas áreas vivas; as mortas ficam sem spec, e tudo
bem — spec de código que ninguém toca é custo sem retorno.

**Passo 5 — Ligue o hook e o CI.**
Só depois de o auditor ter alguma massa. Ligar cedo demais gera ruído e o portão
vira hábito de `--no-verify`.

## Sinais de que está funcionando

- O auditor pegou algo que você não teria visto.
- Você abriu o registro de decisões para responder "por que isto está assim?".
- Uma sessão nova de IA entendeu o projeto sem você reexplicar.
- Uma decisão foi reaberta e **fechada pelo número**, não pela discussão.

## Sinais de que virou cerimônia

- Checagens que nunca falharam desde que foram escritas.
- ADRs sem medição.
- Spec atualizada depois do código, "para ficar em dia".
- `--no-verify` virou rotina.

Nesses casos, corte. Um auditor de 20 checagens que pegam defeito vale mais que
um de 150 decorativas.

---

# Parte VII — Templates para copiar

## Prompt de bootstrap

Para colar numa sessão nova de IA, num projeto que ainda não usa a metodologia:

```
Vamos adotar AI-Driven Spec-Driven Development neste projeto. Leia
C:\workspace\AI-DRIVEN-SDD.md e siga a Parte VI (retrofit).

Comece pelo Passo 1: escreva scripts/auditar_specs.py com no maximo
cinco checagens, sobre fatos que ja existem no codigo — nao invente
spec ainda. Para cada checagem, prove que ela sabe falhar: quebre o
alvo de proposito, rode, mostre a falha, restaure.

Depois me mostre o resultado e proponha as proximas cinco.
```

## Esqueleto do auditor

Ver [Parte III](#como-escrever-um-auditor). Pontos a manter:

- saída legível linha a linha, com `[OK]` / `[FALHA]`;
- `sys.exit(1)` em qualquer divergência (é o que faz o portão fechar);
- **stdlib puro** — ele roda antes de a imagem existir;
- seções numeradas por tema, para localizar rápido o que falhou.

## Hook de pre-commit

```sh
#!/bin/sh
set -e
[ -f "scripts/auditar_specs.py" ] || exit 0

if   [ -x "venv/Scripts/python.exe" ]; then PY="venv/Scripts/python.exe"
elif [ -x "venv/bin/python" ];        then PY="venv/bin/python"
elif command -v python3 >/dev/null;   then PY="python3"
else echo "[pre-commit] Python nao encontrado; auditoria ignorada."; exit 0
fi

echo "[pre-commit] Auditando sincronia entre especificacao e codigo..."
"$PY" scripts/auditar_specs.py && exit 0

cat <<'MSG'

------------------------------------------------------------------
COMMIT BLOQUEADO: a especificacao divergiu do codigo.

As linhas [FALHA] acima apontam onde o documento afirma uma coisa e o
codigo faz outra. Em SDD isso e um defeito.

  1. Decida qual lado esta certo.
  2. Corrija o OUTRO lado.
  3. Rode de novo.

Commit intencionalmente parcial (WIP):  git commit --no-verify
------------------------------------------------------------------
MSG
exit 1
```

Instalação, uma vez por clone: `git config core.hooksPath .githooks`

## CI

```yaml
name: Auditoria SDD
on: [push, pull_request]
jobs:
  auditar:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.9'      # a MESMA do servidor de producao
      - run: python scripts/auditar_specs.py
```

Se o projeto tem `docker-compose.yml`, acrescente `cp .env.example .env` antes de
qualquer `docker compose config` — ele não roda sem `.env`, e isso já quebrou o
CI aqui.

## Template de ADR

Ver [Parte II](#adr-decisão-com-a-medição-junto). Antes de dar por pronto,
confira:

- [ ] Tem número medido, não adjetivo?
- [ ] A alternativa óbvia está descartada com motivo?
- [ ] As consequências ruins estão listadas?
- [ ] Se corrigiu um ADR anterior, é **emenda datada** e não reescrita?

---

# Apêndice — As regras em uma linha cada

Para colar no `CLAUDE.md` de um projeto novo.

**Premissa**
1. Nunca escreva identificador de serviço externo sem listá-lo na API da conta real.
2. Amostra de um é indício, não medição — três é o mínimo para virar spec.
3. Deduzir de duas verdades não é medir; se a conclusão é "não vale", teste.
4. Limite que sai de outras regras se calcula, não se afirma.

**Silêncio**
5. Resultado parcial é falha — verifique o motivo de parada, não só o sucesso.
6. Credencial de identidade única precisa ser exclusiva por ambiente.
7. Configuração efetiva aparece no boot, não só o padrão do código.
8. Contador de consumo atrasa: meça isolado e confira se o número é possível.

**Deriva**
9. Erro de deriva que escapou vira checagem nova, não só correção pontual.
10. Marque explicitamente spec adiantada (`⏳ a implementar`).
11. Nunca formate estimativa como medição.

**Ambiente**
12. Todo script declara onde roda: host (stdlib) ou contêiner (importa a app).
13. Toda edição por script afirma sua âncora (`assert alvo in texto`).
14. Teste que passa fácil demais: confirme contra o que ele rodou.
15. Regra de ignore se verifica com `git check-ignore -v`, não se lê.

**Verificador**
16. Menção não é instrução — cheque a instrução, não o texto do arquivo.
17. Toda checagem passa por dois testes: código certo passa, código quebrado falha.
18. Mensagem de diagnóstico é interface: não pode mentir sobre o que vai acontecer.

**Delegação ao modelo**
19. O que se deriva do dado bruto se extrai por código e se injeta como fato.
20. Regra que vale em toda ocorrência não depende de o modelo lembrar.
21. Quando não souber tratar com segurança, não adivinhe — registre em log.
22. Antes de nova chamada de LLM, veja se a anterior pode devolver o campo.

**Pessoas**
23. Leia o texto gerado como se fosse a pessoa citada; se o dado é do sistema, o sujeito é o sistema.

---

*Extraído do `meeting_agent` (`C:\workspace\meeting_agent`), onde cada erro deste
catálogo tem um commit e um ADR correspondente. Quando uma regra parecer
excessiva, vá ler o ADR: várias parecem erradas à primeira vista e já foram
desafiadas com premissas plausíveis e falsas.*
