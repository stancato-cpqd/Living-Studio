---
title: "LS-00 — baseline local do mapa 2D"
ticket: "#181"
status: built
interactive: true
review: "medium"
baseline_revision: "891ddafbb055ebc67811984b4f348ea234d0a4bc"
---

# LS-00 — baseline local do mapa 2D

## Verification & AC Proof

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
|---|---|---|---|
| LS-00: diagnóstico local reproduzível | `tools/process_studio/diagnose_map_baseline.py:16`, `docs/ADR004_BASELINE_INICIAL.md:60` | `python tools/build_journey_site.py --source _bmad-output --registry process-content/releases.json --output _bmad-output/site` | Build isolado concluído: 0 jornadas, 1 processo, 8 revisões. HTML vigente de 3.068.405 bytes; 36.041 tags serializadas, 1.040 `<details>`, 132 `<template>`. |
| LS-00: amostras desktop/mobile | `tools/process_studio/diagnose_map_baseline.py:34`, `:54`, `:59`; `docs/ADR004_BASELINE_INICIAL.md:60` | `python tools/process_studio/diagnose_map_baseline.py _bmad-output/site --runs 10` | 10 navegações por viewport; 41 requests e 4.557.356 bytes CDP codificados em cada run. DOM conectado 10.584 elementos; templates: 132, com 25.638 descendentes. Mediana/p95: desktop 1059,9/1429,5 ms; mobile 1013,2/1142,8 ms. |
| LS-00: smoke de interação e ficha | `tools/process_studio/diagnose_map_baseline.py:16`, `docs/ADR004_BASELINE_INICIAL.md:88` | `python tools/process_studio/diagnose_map_baseline.py _bmad-output/site --runs 1` | Um run por perfil (desktop, mobile, mobile limitado). Interação 171,7/156,5/2996,7 ms; ficha fria 219,5/210,5/3887,7 ms; repetida 166,7/134,7/1606,7 ms. Sem erros JS/rede. n=1 é smoke, não baseline estatística. |
| LS-00: matriz de dez amostras de interação/ficha | `docs/ADR004_BASELINE_INICIAL.md:106` | `python tools/process_studio/diagnose_map_baseline.py _bmad-output/site --runs 10` | NOT VERIFIED: processo permaneceu ativo por ~5m50s, consumiu ~10s CPU e não escreveu JSON; interrompido. Sem percentis. |
| LS-00: publicação integral e bytes comprimidos | `docs/ADR004_BASELINE_INICIAL.md:44` | Full build e perfis de produção: NOT VERIFIED | Build com jornadas falhou na validação Windows do caminho `artifactDocuments` de Reserva de Salas. Loopback não representa CDN nem gzip/Brotli de produção. |
| #181: revisão do ADR, recorte e critérios finais | `docs/ADR-004-ARQUITETURA-HIBRIDA.md:1` | Revisão/aprovação do responsável: NOT VERIFIED | ADR permanece proposta. Nenhum limiar foi aprovado como resultado, e o piloto não foi homologado. |
| #181: testes funcionais/completos, compatibilidade e aceite do piloto | `docs/Plano_Tecnico_Living_Studio_ADR004.md:262` | Testes automatizados: não adicionados nem executados | Paridade de 32 atividades/oito revisões, Chromium/WebKit completo, falhas de rede, acessibilidade e rollback permanecem NOT VERIFIED. Issue #181 continua aberta. |

## Review

Nível medium, dois passes. Um achado de baixa severidade apontou uma frase
desatualizada sobre ausência de medições; a frase e o resumo antigo de três
execuções foram corrigidos no commit `277d5be`. Sem achados restantes. A revisão
cobriu o diagnóstico, o relatório, a fachada `ProcessReader`, o build e a
política de CI. As limitações de journeys, rede, cache e execução CI são
deliberadas e permanecem abertas, não rejeições do reviewer.

## Commits

- `891ddaf`: ADR proposto e baseline estática inicial.
- `4cd59f1`: diagnóstico local em Chromium e primeiro registro de runs.
- `277d5be`: dez amostras por viewport e correção do registro.
