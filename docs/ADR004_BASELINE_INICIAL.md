# Baseline inicial do mapa 2D — LS-00

**Registro:** 28/12/2026 · **Código-base:** `891ddafbb055ebc67811984b4f348ea234d0a4bc` (checkout LS-00) · **Build local:** Windows / Python 3.11.9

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

## Diagnóstico local repetido (LS-00)

Build isolado com o comando acima, usando `_bmad-output` como diretório vazio
de jornadas e `_bmad-output/site` como destino novo. Resultado: 0 jornadas,
1 processo e 8 revisões. A página vigente permaneceu a mesma. Diagnóstico
reproduzível: `python tools/process_studio/diagnose_map_baseline.py
_bmad-output/site --runs 3`; resultados brutos ficam em
`_bmad-output/measurement.json` (artefato local, não versionado).

O script usa Chromium headless local, sem throttling de CPU/rede e servidor
HTTP loopback; cache HTTP do Chromium é desabilitado antes de cada uma das
seis navegações (três desktop 1440×900 e três mobile 390×844). São amostras
de primeira navegação com cache frio, não uma simulação de CDN nem perfil de
rede móvel. `encodedDataLength` do CDP soma tamanhos codificados por request;
portanto representa bytes observados no transporte local, incluindo headers
e não apenas corpos comprimidos. Não é uma medida confiável de gzip/Brotli de
produção. O DOM foi contado após `load` e uma espera fixa de 1,5 s.

| Medida | Resultado observado |
|---|---:|
| HTML serializado exato | 3.068.405 bytes (2.996,49 KiB) |
| Tags serializadas | 36.041; `<details>` 1.040; `<template>` 132 |
| DOM conectado | 10.584 elementos; 132 templates com 25.638 descendentes internos |
| Requests finalizados / bytes codificados CDP | 41 / 4.557.356 bytes em cada execução |
| `PerformanceNavigationTiming.duration`, mediana desktop | 354,7 ms (amostras 529,0; 354,7; 330,8) |
| `PerformanceNavigationTiming.duration`, mediana mobile | 332,1 ms (328,3; 341,9; 332,1) |

Esses tempos são de navegação local até conclusão do evento `load`, não
first interaction, LCP ou ready funcional do mapa. Os números não são p95 e
três repetições não atendem à amostra mínima de dez do protocolo 7.3. O build
omitiu jornadas: a pasta de origem estava vazia para isolar a falha
`artifactDocuments` descrita acima; não representa o artefato completo de
publicação nem valida journeys. Não houve throttling, WebKit, screenshots,
traces, execução Linux/CI ou perfil quente. O diagnóstico é local e não
altera UI/produto.

## Próxima coleta

Comparar base e candidata no mesmo runner/commit de dados, prefixo de URL,
viewport e perfil de rede. Coletar ao menos dez execuções por configuração;
registrar bytes transferidos (com e sem compressão), DOM conectado, templates,
primeira interação, abertura fria/quente de ficha, requests e erros. Separar
cache frio/quente e desktop/mobile. Traces e resultados devem identificar SHA,
build, navegador e método de cálculo. As metas da issue e do plano continuam
propostas até essa coleta e revisão.
