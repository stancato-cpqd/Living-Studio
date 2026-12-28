# Baseline inicial do mapa 2D — LS-00

**Registro:** 28/12/2026 · **Código-base:** `891ddafbb055ebc67811984b4f348ea234d0a4bc` (checkout LS-00) · **Build local:** Windows / Python 3.11.9

Este registro fixa medidas locais para orientar a repetição do protocolo
LS-00. Não é a baseline completa de desempenho nem evidência de aceite do
piloto: não mede transferência comprimida de produção nem jornadas completas.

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
- A medição de browser local abaixo foi repetida dez vezes por viewport. Ainda
  não cobre ambiente Linux de CI nem publicação completa; esses dados não
  definem limiares finais nem demonstram redução.

## Diagnóstico local repetido (LS-00)

Build isolado com o comando acima, usando `_bmad-output` como diretório vazio
de jornadas e `_bmad-output/site` como destino novo. Resultado: 0 jornadas,
1 processo e 8 revisões. A página vigente permaneceu a mesma. Diagnóstico
reproduzível: `python tools/process_studio/diagnose_map_baseline.py
_bmad-output/site --runs 10`; resultados brutos ficam em
`_bmad-output/measurement-10.json` (artefato local, não versionado). Esta
coleta substitui o resumo anterior de três execuções.

O script usa Chromium headless local e servidor HTTP loopback; cache HTTP do
Chromium é desabilitado antes de cada navegação. `encodedDataLength` do CDP
soma tamanhos codificados por request, incluindo headers; não é uma medida
confiável de gzip/Brotli de produção. O DOM foi contado após `load` e uma
espera fixa de 1,5 s. A matriz anterior contém dez navegações desktop e dez
mobile sem throttling. A coleta de interações abaixo é apenas um smoke de uma
amostra por perfil; a execução de dez amostras não terminou.

| Medida | Resultado observado |
|---|---:|
| HTML serializado exato | 3.068.405 bytes (2.996,49 KiB) |
| Tags serializadas | 36.041; `<details>` 1.040; `<template>` 132 |
| DOM conectado | 10.584 elementos; 132 templates com 25.638 descendentes internos |
| Requests finalizados / bytes codificados CDP | 41 / 4.557.356 bytes em cada execução |
| `navigation_ms`, desktop (n=10) | mediana 1.059,9 ms; p95 nearest-rank 1.429,5 ms; min 903,7; max 1.429,5 |
| `navigation_ms`, mobile (n=10) | mediana 1.013,2 ms; p95 nearest-rank 1.142,8 ms; min 922,1; max 1.142,8 |

Esses tempos são de navegação local até conclusão do evento `load`, não
first interaction, LCP ou ready funcional do mapa. O p95 usa nearest-rank
(10ª observação em cada grupo); as amostras são dez por viewport. O build
omitiu jornadas: a pasta de origem estava vazia para isolar a falha
`artifactDocuments` descrita acima; não representa o artefato completo de
publicação nem valida journeys. Não houve throttling, WebKit, screenshots,
traces, execução Linux/CI ou perfil quente. O diagnóstico é local e não
altera UI/produto.

## Smoke local de interação e ficha (não baseline)

Foi usada a rota real com `?skipTour=1`, necessária para dispensar o diálogo
de boas-vindas que torna o mapa inerte no estado inicial. O script seleciona
dinamicamente, como o smoke de CI, a primeira atividade com links de papel e
artefato; no HTML medido foi estação D, atividade D.1. Em cada perfil, o
clique no seletor lateral revelou o detalhe e o link de papel abriu uma ficha
real `[data-entity-dialog]`; a ficha foi fechada e reaberta no mesmo contexto.

| Perfil (n=1) | Interação mapa (ms) | Ficha fria (ms; requests; bytes CDP) | Ficha repetida (ms; requests; bytes CDP) | Erros JS/rede |
|---|---:|---:|---:|---:|
| Desktop 1440×900 | 171,7 | 219,5; 4; 219.178 | 166,7; 0; 0 | 0 / 0 |
| Mobile 390×844 | 156,5 | 210,5; 4; 219.178 | 134,7; 0; 0 | 0 / 0 |
| Mobile limitado 390×844 | 2.996,7 | 3.887,7; 4; 219.178 | 1.606,7; 0; 0 | 0 / 0 |

O perfil limitado usa CDP: latência 150 ms, download 200 KiB/s, upload
96 KiB/s e CPU 4×. São observações únicas de smoke, sem percentis. Os quatro
requests frios são carregamentos de documentos solicitados pela ficha; a
reabertura foi atendida sem novos requests. Totais de navegação do smoke
foram 4.776.534 bytes CDP e 45 requests em cada perfil. Esses bytes são do
loopback, com cache desabilitado, e não modelam CDN/compressão de produção.

A tentativa de executar `--runs 10` nos três perfis permaneceu ativa por cerca
de 5 min 50 s, consumiu aproximadamente 10 s de CPU e não produziu JSON; foi
interrompida. Portanto não há distribuição de 10 amostras para interação,
ficha, requests ou erros, e o smoke de n=1 não substitui essa coleta. O
diagnóstico continua com padrão de dez runs por perfil para a próxima
execução; esse padrão ainda não foi validado até o fim com os passos de
interação.

## Próxima coleta

Comparar base e candidata no mesmo runner/commit de dados, prefixo de URL,
viewport e perfil de rede. Coletar ao menos dez execuções por configuração;
registrar bytes transferidos (com e sem compressão), DOM conectado, templates,
primeira interação, abertura fria/quente de ficha, requests e erros. Separar
cache frio/quente e desktop/mobile. Traces e resultados devem identificar SHA,
build, navegador e método de cálculo. As metas da issue e do plano continuam
propostas até essa coleta e revisão.
