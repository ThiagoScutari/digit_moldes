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

## Papéis

- São 7 papéis, na ordem: piloto-frente, piloto-costas, piloto-detalhe,
  tag-frente, tag-verso, ficha-tecnica, quadro-moldes.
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
- A mesma foto (mesmo sha256) enviada duas vezes na mesma referência: erro 409.

## Download

- ZIP de uma referência contém exatamente os nomes da spec, na raiz.
- ZIP em massa contém uma pasta por codProduto.
- Bytes de cada arquivo no ZIP são iguais aos do original.
- codProduto inexistente no download em massa: erro 404 que lista os códigos.

## Acesso

- Sem login: 401 em toda rota `/api/` exceto `/api/login`, `/api/logout` e `/api/health`.
- Perfil `consulta` enviando ou apagando foto: 403.
