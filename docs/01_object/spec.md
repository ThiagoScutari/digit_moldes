# Spec — Moldes (fotos identificadas de modelagem)

> Fonte da verdade do produto. Código que diverge desta spec é defeito.
> Plano aprovado em 09/12/2026; workflow e mockups aprovados pelo Thiago em 09/12/2026.

## Objetivo

Substituir o envio de fotos em sequência pelo WhatsApp por um app no celular em
que cada foto já nasce identificada pelo **codProduto** e pelo **papel** (piloto
frente, tag, ficha, quadro…). No computador, as fotos são consultadas e baixadas
uma a uma, por referência ou em massa (ZIP).

## Chave: codProduto

- É a chave primária da referência.
- Entrada normalizada: tira espaços, tira o sufixo `-<dígito>` final, tira zeros
  à esquerda. Exemplo: `0022202902-0` → `22202902`.
- Depois de normalizado, só dígitos, de 6 a 12 caracteres. Fora disso: erro 422.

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

Mínimo 1 = obrigatória. Referência **sem peça piloto** não tem os papéis 01 a 03.

## Funcionalidades

1. **Login** com usuário e senha; sessão por cookie. Perfis: `fotografa`,
   `consulta`, `admin`. `consulta` não envia nem apaga foto.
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
7. **Lista (computador):** busca por codProduto (parcial), filtro por status,
   seleção múltipla, campo para colar uma lista de códigos.
8. **Detalhe:** fotos agrupadas por papel, download de cada uma, ZIP da referência.
9. **Download em massa:** ZIP com uma pasta por codProduto.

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
