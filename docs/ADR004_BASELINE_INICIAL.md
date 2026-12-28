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
  contornar a falha. O build completo e os 17 checks aplicáveis passaram no
  [CI do PR, SHA `1e7f8fc`](https://github.com/stancato-cpqd/Living-Studio/actions/runs/52335895892);
  `deploy` foi ignorado por se tratar de PR draft. O sucesso no CI não mede
  bytes comprimidos/CDN nem remove a limitação local do Windows.
- O build de mapa isolado com `process-source` e `process-release` não foi
  usado; o `process-release` da CLI não corresponde ao formato singular
  `process-content/releases.json`. A medida acima usa corretamente
  `--registry`, mas omite jornadas para manter o resultado reproduzível neste
  checkout Windows.
- A medição de browser local abaixo foi repetida dez vezes por viewport e por
  perfil de interação. Ainda não mede ambiente de produção, CDN ou compressão;
  esses dados não definem limiares finais nem demonstram redução.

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
publicação nem valida journeys. Essa matriz de navegação não teve throttling;
não foram medidos WebKit, screenshots, traces, execução Linux/CI ou perfil
quente. O diagnóstico é local e não altera UI/produto.

## Diagnóstico local de interação e ficha (n=10)

Foi usada a rota real com `?skipTour=1`, necessária para dispensar o diálogo
de boas-vindas que torna o mapa inerte no estado inicial. O script seleciona
dinamicamente, como o smoke de CI, a primeira atividade com links de papel e
artefato; no HTML medido foi estação D, atividade D.1. Em cada perfil, o
clique no seletor lateral revelou o detalhe e o link de papel abriu uma ficha
real `[data-entity-dialog]`; a ficha foi fechada e reaberta no mesmo contexto.

| Perfil (n=10) | Interação mapa mediana/p95 ms | Ficha fria mediana/p95 ms; requests / bytes CDP por abertura | Ficha repetida mediana/p95 ms; requests / bytes CDP por abertura | Erros JS/rede |
|---|---:|---:|---:|---:|
| Desktop 1440×900 | 149,1 / 254,9 | 191,5 / 238,5; 4 / 219.178 | 208,7 / 281,0; 0 / 0 | 0 / 0 |
| Mobile 390×844 | 148,4 / 233,5 | 194,3 / 281,8; 4 / 219.178 | 134,1 / 332,1; 0 / 0 | 0 / 0 |
| Mobile limitado 390×844 | 1.293,4 / 2.150,6 | 1.361,3 / 2.091,4; 0–4 / 0–219.178 | 839,0 / 1.971,9; 0 / 0 | 0 / 0 |

O perfil limitado usa CDP: latência 150 ms, download 200 KiB/s, upload
96 KiB/s e CPU 4×. O p95 usa nearest-rank (10ª observação em cada grupo). O
tempo de interação termina quando o detalhe fica visível; o de ficha termina
quando o título do diálogo fica visível. O script espera `networkidle` antes
de fechar a janela de requests/bytes, sem somar essa espera à latência de
abertura. No perfil limitado, três das dez aberturas frias não geraram tráfego
adicional; as outras sete registraram quatro requests e 219.178 bytes CDP.
Toda ficha repetida registrou zero requests e bytes depois da espera por rede
ociosa. Nenhum timeout de idle, erro JS ou erro de rede foi observado.

Navegação total: desktop e mobile tiveram 45 requests e 4.776.534 bytes CDP
em cada run. O perfil limitado variou entre 45–46 requests e 4.776.534–
4.972.080 bytes. São contagens loopback com cache desabilitado, incluindo
headers; não modelam CDN nem compressão de produção.

Para preservar progresso, `--output <arquivo.json>` grava checkpoints
atômicos depois de cada perfil/run concluído. `--profiles` seleciona perfis e
`--resume` reutiliza os pares concluídos, exigindo que `--path` e `--runs`
sejam iguais. Uma interrupção durante um run repete somente esse run.

## Próxima coleta

Comparar base e candidata no mesmo runner/commit de dados, prefixo de URL,
viewport e perfil de rede. Traces e resultados devem identificar SHA, build,
navegador e método de cálculo. Os limites e metas da issue e do plano
continuam propostas até revisão com ambiente de publicação representativo.
