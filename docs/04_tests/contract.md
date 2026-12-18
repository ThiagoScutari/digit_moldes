# Contrato de aceite (Definition of Done)

Cada item vira teste em `tests/`. O auditor confere que os números daqui batem com
o código.

## codProduto

| Entrada | Resultado |
|---|---|
| `0022202902-0` | `22202902` |
| ` 22202902 ` | `22202902` |
| `22202902` | `22202902` |
| `0000` | erro 422 |
| `ABC123` | erro 422 |
| `2220290` (7 dígitos) | erro 422 |
| `12345678901` (11 dígitos) | erro 422 |

| codProduto | Tipo | Marca |
|---|---|---|
| `22202409` | `2` Calça | `22` Open |
| `362202589` | `36` Blusa | `22` Open |
| `3442400152` | `344` Vestido Longo | `24` Isy |

São 16 tipos e 2 marcas iniciais.

## Papéis

- São 8 papéis, na ordem: piloto-frente, piloto-costas, piloto-detalhe,
  tag-frente, tag-verso, ficha-tecnica, quadro-moldes, a-classificar.
- `a-classificar` não aparece nos papéis da referência (passo a passo).
- Obrigatórios com piloto: piloto-frente, piloto-costas, tag-frente,
  ficha-tecnica, quadro-moldes (5).
- Obrigatórios sem piloto: tag-frente, ficha-tecnica, quadro-moldes (3).
- Enviar foto de papel de piloto numa referência sem piloto: erro 422.
- Passar do máximo do papel: erro 409.

## Fotos e status

- Enviar foto grava o original byte a byte no armazenamento e cria a miniatura.
- Miniatura tem no máximo 400 px no maior lado e nenhum EXIF.
- Concluir com obrigatória faltando: erro 409 que lista o que falta.
- Concluir com tudo: status `completa`.
- Apagar foto obrigatória de referência completa: status volta a `em_andamento`.
- Apagar foto leva o original e a miniatura para `lixeira/`; foto inexistente: 404.
- A mesma foto (mesmo sha256) enviada duas vezes na mesma referência: erro 409.
- Painéis informados e uma foto da piloto: status `completa` sem concluir; tirar
  os painéis (e faltando obrigatória) volta a `em_andamento`.
- Status à mão: `completa` grava quem concluiu; status inválido: 422.
- Trocar o papel de uma foto: vai para o fim do papel novo; papel cheio: 409;
  papel desconhecido: 422; papel de piloto em referência sem piloto passa a
  "com piloto".
- Painéis por foto do quadro: a soma vira os painéis da referência e a
  classificação; foto fora do quadro: 422; sair do quadro apaga o número.

## Sugestão por IA

- Sem `ANTHROPIC_API_KEY`: sugerir responde 503 e nada é gravado.
- Sugerir grava `papel_sugerido` e a confiança, sem mudar o papel da foto.
- O modelo recebe a miniatura, nunca o original.
- Resposta recusada ou fora da tabela vira `a-classificar` com confiança baixa.
- Sugerir exige `cadastros`; listar fotos por papel exige `referencias`.

## Download

- ZIP de uma referência contém exatamente os nomes da spec, na raiz.
- ZIP em massa contém uma pasta por codProduto.
- Bytes de cada arquivo no ZIP são iguais aos do original.
- codProduto inexistente no download em massa: erro 404 que lista os códigos.

## Acesso

- Sem login: 401 em toda rota `/api/` exceto `/api/login`, `/api/logout` e `/api/health`.
- São 3 perfis e 9 áreas; a matriz da spec é a de `app/modules/usuarios/permissoes.py`.
- Cada rota protegida por área responde 403 a todo perfil sem a área e não responde
  403 a quem tem (teste percorre a matriz inteira).
- `digitalizacao` cria referência, envia foto e abre a referência pelo código, mas
  recebe 403 na lista, nos ZIPs e em usuários.
- `/api/me` devolve as áreas do perfil e o Início (`/m/` para `digitalizacao`,
  `/inicio/` para os outros).

## Excluir referência

- Excluir apaga a referência, as fotos, as etapas e o histórico; a referência some
  da lista e o detalhe responde 404.
- Os originais e as miniaturas vão para `lixeira/<chave>`, byte a byte.
- Só `admin` exclui: os outros perfis recebem 403 e nada muda.
- Código inexistente: 404. Código inválido: 422.

## Usuários

- Usuário desativado: login 401 e sessões abertas passam a 401.
- Redefinir a senha de alguém encerra as sessões dessa pessoa.
- Administrador desativando a si mesmo ou tirando o próprio `admin`: 409.
- Senha com menos de 8 caracteres (criar, redefinir, trocar): 422.
- Trocar senha com a senha atual errada: 422.
- Login repetido: 409. Perfil inexistente: 422.

## Meu trabalho

- Concluir grava `concluido_por` e `concluido_em`; a referência conta para quem concluiu.
- Referência que volta a `em_andamento` deixa de contar como concluída.
- Incompleta aparece para quem a criou ou enviou foto nela.
- Fotos do resumo são só as enviadas pela pessoa no período.
- Cada pessoa vê só o próprio trabalho.
- O dia é o de Brasília: conclusão às 01:00 UTC conta no dia anterior.

## Classificação

| Painéis | Modelagem complexa | Dificuldade |
|---|---|---|
| 5 | não | basico |
| 6 | não | medio |
| 7 | não | medio |
| 8 | não | complexo |
| 3 | sim | complexo |
| (vazio) | não | (vazio) |

- Correção à mão vale sobre o cálculo e grava quem e quando; voltar ao automático
  recalcula.
- Limites alterados em Cadastros mudam o cálculo das próximas classificações.

## Lista com miniatura

- Cada referência da lista traz `capa_id`: o id da foto `piloto-frente`.
- Sem `piloto-frente`, `capa_id` é a primeira `ficha-tecnica` (por sequência).
- Referência sem nenhuma das duas: `capa_id` nulo.
- Apagar a foto `piloto-frente` faz o `capa_id` voltar a nulo.

## Etapas

- São 8 etapas, na ordem: recebido, digitalizacao, variante, conferencia,
  conversao, graduacao, entregue, faturado.
- Podem pular: variante, conferencia, graduacao (3).
- Criar referência no celular registra o Recebido AMC (se faltava) e inicia a
  Digitalização; concluir a referência conclui a Digitalização.
- Mover adiante com o Recebido AMC pendente: erro 409.
- Dias da etapa: entrada e saída no mesmo dia = 0; ciclo conta do Recebido até a
  Entrega.
- Mover adiante pulando Conversão: erro 409. Pulando Variante e Conferência:
  elas ficam `nao_se_aplica` (entrega só digitalizada e convertida).
- Serviço: Graduação concluída = `conf_grad`; só Conversão concluída = `convertido`;
  sem Conversão concluída = vazio. Voltar a etapa para antes da Conversão tira o
  serviço. O filtro `servico` da lista aceita `convertido`, `conf_grad` e `sem`.
- Etapa sem data: detalhe, quadro e relatórios respondem sem erro; dias vazio.
- Carga do acervo: cria as referências com as etapas da tabela, não mexe nas que
  já existem e, com `--simular`, não grava nada.
- Fotos da carga: câmera vira quadro-moldes, ficha vira ficha-tecnica, WhatsApp
  vira a-classificar; foto de peça define "com piloto"; repetida é ignorada.
- Mover para etapa com responsável sem informar a pessoa: erro 422. Pessoa
  externa na Digitalização: erro 422.
- Mover para trás reabre a etapa de destino e volta as seguintes a `pendente`.
- Toda mudança cria linha no histórico com usuário, data e hora.
- Recebimento: códigos novos viram referência com Recebido AMC concluído;
  existentes só ganham o registro; inválidos voltam listados, sem erro geral.
- Referência recebida pede a peça piloto no primeiro acesso pelo celular.
- Em lote: prévia não grava; aplicar leva a Faturado com NF e a data da linha
  (meio-dia de Brasília), fecha as anteriores (puláveis pendentes viram
  `nao_se_aplica`, obrigatórias pendentes ficam concluídas sem data, em andamento
  mantém o responsável); repetida, inválida e inexistente voltam listadas; a que
  já está adiante não muda. NF fora do Faturado, destino que não seja Entregue
  ou Faturado e data inválida: erro 422. Sem `quadro_mover`: 403.

## Relatórios

- São 11 relatórios. Cada um responde em JSON, `.xlsx` e `.pdf`.
- `a-faturar` lista só entregues sem Faturado concluído.
- `ciclo-amc` traz os dias do Recebido à Entrega e a média na última linha.
- Filtro de marca e tipo restringe todas as linhas.
- `geral` traz uma linha por referência (com e sem etapa), com o serviço e com
  faturamento vazio enquanto não faturada.
- Relatório sem período não mostra "null" na tela (bug de 10/12/2026).
