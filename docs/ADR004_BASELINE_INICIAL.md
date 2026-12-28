# Baseline inicial do mapa 2D — LS-00

**Registro:** 28/12/2026 · **Código-base:** `57350d4feb9d4d857310a7f78460665de9e849b8` · **Build local:** Windows / Python 3.11.9

Este registro fixa uma primeira medida estática para orientar a repetição do
protocolo LS-00. Não é a baseline completa de desempenho nem evidência de
aceite do piloto: não mediu transferência comprimida, tempo de abertura,
interação, ficha fria/quente, rede lenta ou variação entre execuções.

## Reprodução

Em PowerShell, a partir da raiz do repositório, crie uma pasta de jornadas
vazia e uma pasta de saída nova. A pasta vazia isola o mapa formal da falha de
validação da jornada publicada observada neste ambiente Windows.

```powershell
$source = Join-Path $env:TEMP 'living-studio-empty-journeys'
New-Item -ItemType Directory -Path $source -Force | Out-Null
$output = Join-Path $env:TEMP 'living-studio-process-baseline'
python tools/build_journey_site.py --source $source --registry process-content/releases.json --output $output
```

Página medida:
`processes/cpqd-desenvolver-software/26.12.19/index.html`.
O build foi feito com o registro oficial de releases, sem alterar fontes. O
mapa 3D permaneceu habilitado como no caminho padrão de `--registry`.

## Medidas estáticas observadas

| Medida | Resultado |
|---|---:|
| HTML inicial descomprimido | 3.068.405 bytes (2.996,49 KiB) |
| Elementos HTML contados no arquivo | 36.041 |
| Elementos `<details>` | 1.040 |
| Elementos `<template>` | 132 |
| Referências locais em `script`/`link` | 25 |

Os números contam marcação serializada. O total de elementos inclui descendentes
de `<template>`, que não entram no DOM ativo da mesma forma; por isso essa
contagem não substitui a medição no navegador de DOM conectado e templates
separadamente. Esta execução também não fornece bytes HTTP comprimidos nem
tempos de carregamento.

## Limitações observadas

- O build completo com a pasta `journeys/` falhou em validação de
  `artifactDocuments` de `reserva-salas-flsa.journey.json`: um caminho com
  barras invertidas (`import-i53abgso\\4\\doc-005.md`) não corresponde ao
  padrão de caminho POSIX do schema. Nenhuma fonte ou golden foi alterado para
  contornar a falha.
- O build de mapa isolado com `process-source` e `process-release` não foi
  usado; o `process-release` da CLI não corresponde ao formato singular
  `process-content/releases.json`. A medida acima usa corretamente
  `--registry`, mas omite jornadas para manter o resultado reproduzível neste
  checkout Windows.
- Não foram feitas medições de browser nem repetição estatística. Repetir o
  protocolo no Chromium desktop/mobile e em ambiente Linux de CI, com a
  publicação completa, antes de definir limiares finais ou alegar redução.

## Próxima coleta

Comparar base e candidata no mesmo runner/commit de dados, prefixo de URL,
viewport e perfil de rede. Coletar ao menos dez execuções por configuração;
registrar bytes transferidos (com e sem compressão), DOM conectado, templates,
primeira interação, abertura fria/quente de ficha, requests e erros. Separar
cache frio/quente e desktop/mobile. Traces e resultados devem identificar SHA,
build, navegador e método de cálculo. As metas da issue e do plano continuam
propostas até essa coleta e revisão.
