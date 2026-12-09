# Manifesto de Projetos — Consultoria Thiago Scutari

> **Versão:** 1.0.0
> **Status:** Ativo
> **Autor:** Thiago Scutari
> **Aplicabilidade:** Todos os projetos de desenvolvimento da consultoria — independente de cliente, stack ou setor
> **Criado em:** 2026-06-05

---

## Por que este documento existe

Este manifesto é a base operacional para **qualquer projeto** de desenvolvimento e entrega da consultoria. Ele cobre tudo o que precisa estar em pé antes do código chegar ao olho do cliente: ambiente público, narrativa, stakeholders, contingência de demonstração.

Não substitui especificações técnicas (spec, ADRs, PRDs) de cada projeto. **Complementa.** Cada projeto tem sua arquitetura, suas decisões, seu domínio de negócio. O manifesto é o que vem antes e o que se mantém igual entre todos eles.

Toda falha de campo que escapa do scope técnico — demo que não abriu, pitch que não convenceu, ambiente do cliente que reagiu mal — gera um aprendizado consolidado neste documento. O manifesto não cresce por planejamento; cresce por experiência registrada.

---

## Princípios

1. **Demo é produto.** Uma demo que falha equivale a um produto que não funciona, independentemente do código estar perfeito.
2. **Todo ambiente corporativo é hostil até prova em contrário.** Firewalls, proxies, VPNs, políticas de TI agressivas e SSL inspection são o padrão em empresas de médio e grande porte — não a exceção.
3. **HTTPS resolve criptografia. Não resolve permissão.** As duas coisas precisam ser tratadas em paralelo: SSL no servidor, whitelist no TI do cliente.
4. **Produto precisa de domínio próprio.** Subdomínio de site pessoal ou de consultoria é categorizado como "Personal Site" pelos firewalls corporativos e bloqueado por política padrão.
5. **Plano B não é opcional — é simultâneo ao Plano A.** Contingência preparada na hora não é contingência, é improviso.
6. **O pitch precede o produto.** Sem narrativa clara para a persona certa, o produto perfeito não vende.
7. **Aliado interno é endosso, não infraestrutura.** Nunca depender de laptop, rede ou conta do cliente para conduzir uma demo.
8. **Sem checklist completo, demo é remarcada.** Improviso em campo custa mais caro que remarcação combinada.

---

## 1. Premissas de Ambiente Público

### 1.1 Domínio do produto

| Item | Critério |
|------|----------|
| Domínio próprio do produto, separado do domínio pessoal ou da consultoria | Produto hospedado em domínio com nome de produto (ex: `<produto>.app`, `<produto>.com.br`) — nunca em subdomínio de site pessoal |
| Domínio submetido para classificação nos vendors de firewall | Submeter manualmente a Fortinet (FortiGuard), Palo Alto, Cisco Talos, Symantec/Broadcom, Forcepoint e Zscaler. Categoria-alvo: "Business" ou "Information Technology". Propagação leva 1–2 semanas |
| Domínio acessível em rede aberta | URL principal responde 200 em rede aberta (4G, residencial) — testado em sessão anônima |

**Justificativa:** firewalls corporativos modernos (FortiGate, Palo Alto, Cisco Umbrella, Zscaler) classificam todo domínio na internet em categorias — "Business", "News", "Banking", "Personal Sites", "Newly Registered Domain", "Uncategorized". Domínios com nome de pessoa ou hospedados em subdomínio de portfólio caem em "Personal Sites" por padrão, e a política corporativa típica bloqueia essa categoria. Esse é um problema de estratégia de produto, não de infraestrutura — não tem solução técnica no servidor.

### 1.2 HTTPS e certificado

| Item | Critério |
|------|----------|
| Certificado emitido por CA reconhecida | Let's Encrypt, ZeroSSL, ou CA paga reconhecida pelo trust store padrão de Windows, macOS, iOS e Android |
| Renovação automática configurada | Cron job, reverse proxy (Traefik, Caddy, nginx + certbot), ou serviço gerenciado |
| Monitor de expiração externo | UptimeRobot, StatusCake ou similar — alerta com no mínimo 14 dias de antecedência |
| Verificação na véspera | `curl -I https://<dominio>` retorna 200 e cabeçalho `strict-transport-security` |

### 1.3 Acesso em rede corporativa

**Premissa fundamental:** HTTPS resolve criptografia, não permissão. O cadeado verde diz que o canal entre cliente e servidor está criptografado — não diz nada sobre o firewall corporativo permitir esse canal existir. O firewall decide bloquear ou liberar **antes** do handshake TLS sequer começar.

**Mecanismos pelos quais firewalls corporativos bloqueiam tráfego HTTPS válido:**

1. **Categorização de domínio (causa mais comum).** O domínio é consultado em listas de classificação dos vendors. Categorias como "Uncategorized", "Personal Sites" e "Newly Registered Domain" são bloqueadas por padrão na maioria das políticas corporativas. Mitigação: ver seção 1.1.

2. **SSL Inspection (TLS interception).** Em empresas mais maduras, o firewall instala um certificado raiz da empresa no laptop do colaborador e faz man-in-the-middle "autorizado" — descriptografa o tráfego, inspeciona o conteúdo, re-criptografa. HTTPS deixa de ser opaco para o firewall, e políticas de conteúdo se aplicam mesmo em tráfego criptografado.

3. **Reputação de IP do servidor.** O IP do servidor é consultado em listas de reputação. VPS de provedores comuns (Hostinger, DigitalOcean, OVH, Contabo) pode ter reputação misturada porque hospeda de tudo — incluindo, eventualmente, malware ou spam de outros clientes da mesma faixa. Mitigação: monitorar o IP em listas como MXToolbox e Spamhaus; considerar IP dedicado em provedor enterprise quando o ticket comercial justificar.

**Checklist de acesso corporativo:**

- [ ] Confirmar com TI do cliente, **48h antes**, que o domínio está liberado no firewall corporativo — enviar e-mail formal com URL, IP fixo, porta (443) e um one-pager do produto
- [ ] Pedir IP fixo de saída do cliente (se aplicável) e adicionar à whitelist do servidor
- [ ] Testar o fluxo completo via hotspot 4G/5G **antes** da reunião. Se funciona no 4G mas não na rede do cliente, o problema é o firewall do cliente — descoberta precisa acontecer na véspera, não na sala
- [ ] Levar dois aparelhos com plano de dados ativo (celular + roteador 4G, ou dois celulares)
- [ ] Verificar reputação do IP do servidor em MXToolbox e Spamhaus

### 1.4 Camadas de contingência em cascata

Os cinco planos abaixo precisam estar **prontos antes da reunião**. Montar plano de contingência durante a demo é improviso, não contingência.

| Plano | Descrição | Tempo de transição |
|-------|-----------|---------------------|
| **A** | Demo ao vivo na URL de produção, pela rede do cliente | — |
| **B** | Demo ao vivo na URL de produção, pelo hotspot 4G/5G do apresentador | < 2 min |
| **C** | Demo local rodando no laptop do apresentador, projetando a tela (containers/binários pré-built) | < 5 min |
| **D** | Vídeo gravado em 1080p, MP4, 3–5 minutos do fluxo completo, com narração ao vivo do apresentador por cima | imediato |
| **E** | Slides PDF com screenshots do fluxo completo + roteiro impresso | imediato |

**Regra de ouro:** se o Plano A falhar, anunciar a transição com naturalidade ("Vou abrir o material que preparei localmente — fica mais fluido"), nunca pedir desculpa pelo ambiente do cliente. Isso preserva autoridade.

### 1.5 Dados de demonstração

| Item | Padrão |
|------|--------|
| Dados | Dados reais do cliente (ou simulação com identidade visual e contexto dele), **já carregados** no ambiente |
| Cenários | Pelo menos um caso de uso completo, ponta-a-ponta, executável ao vivo |
| Credenciais | Usuário de demo dedicado (não a conta admin do apresentador) |
| Integrações externas | Em modo mock/offline determinístico — sem dependência de rede externa ou de sistemas do cliente em produção |
| Nomes de arquivo e label | Profissionais e contextualizados ao cliente. Nunca `teste_v3_final.pdf`, `joao_dev`, `xpto123` |

---

## 2. Premissas de Narrativa

### 2.1 Frase-âncora dos primeiros 30 segundos

Todo produto resolve uma dor específica. Antes da reunião, escrever uma frase única que responda à principal objeção da persona-alvo, em vocabulário dela. Essa frase precisa ser dita nos primeiros 30 segundos, estar no primeiro slide, e voltar pelo menos duas vezes durante a demo.

**Exemplo (genérico):** *"Você não precisa mudar nada no seu processo atual. Só recebe a saída pronta."*

Se a persona-alvo perguntar a mesma coisa pela terceira vez durante a demo, o pitch falhou — não o produto.

### 2.2 Estrutura do roteiro (15 minutos máximo)

| Bloco | Duração | Conteúdo |
|-------|---------|----------|
| **1. Problema** | 2 min | Descrever a dor da persona-alvo com o vocabulário dela, sem jargão técnico |
| **2. Quem faz o quê** | 1 min | Diagrama claro dos atores envolvidos. Quem mexe em quê. Onde o produto entra |
| **3. Demo do fluxo** | 8 min | Caminho feliz ponta-a-ponta, sem entrar em código, backend ou jargão |
| **4. Diferenciais** | 2 min | Os 2–3 pontos onde o produto se diferencia da concorrência ou do status quo |
| **5. Próximos passos** | 2 min | Proposta concreta com escopo, prazo e métricas de sucesso |

### 2.3 Adaptação por persona

Toda sala de demo tem múltiplas personas. Identificar quem domina a conversa e calibrar 70% do tempo para essa persona.

| Persona | Linguagem | Evitar |
|---------|-----------|--------|
| **Operacional** (quem usa o produto no dia a dia) | "Menos retrabalho", "menos tempo gasto", "ferramentas que eu já uso" | Stack técnica, jargão de arquitetura |
| **Técnico** (TI, CTO, arquiteto) | Integrações, segurança, autenticação, isolamento, observabilidade, uptime | Preço, ROI comercial, narrativa de vendas |
| **Decisor** (dono, diretor, gerente sênior) | ROI, redução de ciclo, fidelização, dados, vantagem competitiva | Stack técnica, detalhes de implementação |

---

## 3. Premissas de Stakeholders

### 3.1 Mapeamento prévio (48h antes)

- [ ] Lista de participantes confirmados com cargo e área
- [ ] Identificar o **decisor** — quem assina contrato ou tem orçamento
- [ ] Identificar o **cético** — quem vai resistir (geralmente quem tem mais a perder com mudança de processo). Preparar respostas para as objeções dele
- [ ] Identificar o **aliado interno** — quem já está convencido e vai ajudar a vender internamente

### 3.2 Aliado interno

- [ ] Briefing 24h antes — alinhar narrativa, antecipar objeções, eventualmente combinar perguntas plantadas que abram tópicos
- [ ] Compartilhar com o aliado, com antecedência: vídeo de demo gravado, slides PDF, one-pager com diferenciais
- [ ] **Nunca depender do laptop, rede ou conta do aliado durante a demo.** Ele é endosso, não infraestrutura

---

## 4. Checklist de Véspera (24h antes)

Marcar **todos** os itens. Se algum não puder ser cumprido, **a demo é remarcada** — nunca improvisada.

- [ ] Domínio do produto categorizado como "Business" nos vendors de firewall (ou whitelist confirmada com TI do cliente)
- [ ] HTTPS válido em produção, verificado via `curl -I`
- [ ] Confirmação por escrito com TI do cliente de que o domínio está liberado
- [ ] Dados de demo carregados e testados em sessão anônima do navegador
- [ ] Hotspot 4G/5G com bateria cheia + plano de dados confirmado
- [ ] Laptop com ambiente local pronto para subir em < 2 min (containers/binários pré-built)
- [ ] Vídeo MP4 1080p de 3–5 min com fluxo completo, salvo localmente (não no Drive)
- [ ] Slides PDF com screenshots do fluxo, salvos localmente
- [ ] Roteiro impresso em papel
- [ ] Briefing com aliado interno realizado
- [ ] Teste do fluxo completo em sessão limpa (anônima) do navegador, em rede aberta

---

## 5. Pós-Demo (24h depois)

- [ ] E-mail de follow-up com: resumo da reunião, link da demo gravada, respostas escritas para objeções levantadas, próximos passos com datas
- [ ] Conversa 1:1 com o aliado interno para feedback honesto sobre a percepção da sala
- [ ] Registrar neste manifesto qualquer risco novo descoberto que ainda não esteja coberto

---

## 6. Histórico de Lições Aprendidas

Cada entrada nesta seção registra uma demo ou entrega de campo de algum projeto da consultoria, com falhas categorizadas e aprendizados consolidados. Aprendizados que se repetem em múltiplos projetos viram princípios ou checklist nas seções acima.

---

### 2026-06-04 — Demo CatalogFlow @ Oasis Resortwear

**Contexto:** apresentação do produto CatalogFlow (codename PDF Oasis) para a gerente comercial e o gerente de TI (Luis) da Oasis Resortwear, em sala física na sede do cliente.

**Falhas registradas:**

| Falha | Categoria | Impacto |
|-------|-----------|---------|
| Produto hospedado em subdomínio do site pessoal da consultoria (`catalogo.thiagoscutari.com.br`) | Estratégia de produto | Categorizado como "Personal Site" pelos firewalls corporativos, bloqueado por política padrão antes do tráfego HTTPS começar |
| Certificado SSL não estava ativo no domínio público | Ambiente | Browser bloqueou acesso no primeiro teste (problema independente do firewall) |
| Firewall corporativo bloqueou o domínio mesmo via HTTPS | Ambiente | Descoberta tardia de que HTTPS resolve criptografia, não permissão |
| FortiClient apareceu na tela do laptop do aliado interno | Stakeholders | Quebrou o fluxo e expôs amadorismo — apresentador dependia da infraestrutura do aliado |
| Recorreu a PDFs de teste antigos como improviso | Dados de demo | Comprometeu percepção de valor — material não-curado em demo formal |
| Pitch não respondeu à objeção da persona operacional desde o início | Narrativa | Gerente comercial perguntou múltiplas vezes "vou ter que manipular isso?" — o produto perdeu autoridade em cima de confusão narrativa |
| Sem plano B preparado | Contingência | Demo perdeu o timing irrecuperável da reunião |

**Consequências:**
- Demo encerrada antes do fim
- Percepção de valor comprometida com o decisor (gerente comercial)
- Necessidade de remarcação com custo de credibilidade

**Aprendizados consolidados no manifesto:**
1. Produto precisa de domínio próprio, separado de domínio pessoal → seção 1.1
2. HTTPS não substitui whitelist de firewall → seção 1.3
3. Cinco planos de contingência (A–E) prontos antes da reunião → seção 1.4
4. Frase-âncora nos primeiros 30 segundos respondendo à objeção da persona operacional → seção 2.1
5. Aliado interno nunca vira infraestrutura técnica → seção 3.2

---

*Este documento é vivo. Toda demo ou entrega de campo (sucesso ou fracasso) em qualquer projeto da consultoria gera uma entrada nova na seção 6, com falhas categorizadas e aprendizados consolidados. O manifesto não substitui spec, ADRs ou PRDs de cada projeto — ele cobre o que está antes do código e o que se mantém igual entre projetos.*
