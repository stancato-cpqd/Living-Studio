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
| LS-00: interação e ficha fria/quente | `tools/process_studio/diagnose_map_baseline.py:20`, `docs/ADR004_BASELINE_INICIAL.md:96` | `python tools/process_studio/diagnose_map_baseline.py _bmad-output/site --runs 10 --output <checkpoint.json>` | Dez amostras por perfil. Mediana/p95 ms para interação/fria/quente: desktop 149,1/254,9; 191,5/238,5; 208,7/281,0. Mobile 148,4/233,5; 194,3/281,8; 134,1/332,1. Mobile limitado 1.293,4/2.150,6; 1.361,3/2.091,4; 839,0/1.971,9. Zero erros JS/rede. |
| LS-00: requests/bytes e rede ociosa da ficha | `tools/process_studio/diagnose_map_baseline.py:96`, `docs/ADR004_BASELINE_INICIAL.md:111` | `python tools/process_studio/diagnose_map_baseline.py _bmad-output/site --runs 10 --profiles mobile_throttled --output <checkpoint.json>` | Desktop/mobile ficha fria 4 requests e 219.178 B em todos runs; repetida 0/0. Limitado fria 0–4 requests e 0–219.178 B; repetida 0/0. Todos os waits networkidle completaram; erros JS/rede 0. Bytes totais de navegação: desktop/mobile 4.776.534 B; limitado 4.776.534–4.972.080 B. |
| LS-00: checkpoints e retomada | `tools/process_studio/diagnose_map_baseline.py:25` | Execução com `--output` e perfis restritos | Checkpoint JSON atômico gravado após cada run nos perfis medidos. `--profiles` permite restringir uma coleta; `--resume` implementa o salto de pares concluídos e valida caminho/contagem, mas a opção explícita de retomada não foi exercitada. |
| LS-00: build completo no CI e bytes de produção | `docs/ADR004_BASELINE_INICIAL.md:44` | [GitHub Actions run 52335895892](https://github.com/stancato-cpqd/Living-Studio/actions/runs/52335895892), SHA `1e7f8fc261fbe7c7bf147ee185a3edb2f87c2a08` | Build completo e 17 checks aplicáveis passaram; um check de deploy foi ignorado por ser PR draft. Bytes CDN/gzip/Brotli e comparação em produção permanecem NOT VERIFIED. Build local Windows com jornadas ainda falha na validação de caminho `artifactDocuments` da jornada Reserva de Salas. |
| #181: revisão do ADR, recorte e critérios finais | `docs/ADR-004-ARQUITETURA-HIBRIDA.md:1` | Revisão/aprovação do responsável: NOT VERIFIED | ADR permanece proposta. Nenhum limiar foi aprovado como resultado, e o piloto não foi homologado. |
| #181: testes funcionais/completos, compatibilidade e aceite do piloto | `docs/Plano_Tecnico_Living_Studio_ADR004.md:262` | Nenhum teste novo foi adicionado; [CI no SHA `1e7f8fc`](https://github.com/stancato-cpqd/Living-Studio/actions/runs/52335895892) passou build e grupos aplicáveis | Paridade de 32 atividades/oito revisões, falhas de rede, acessibilidade e rollback do piloto permanecem NOT VERIFIED. Issue #181 continua aberta. |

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

## Code Review

### 28/12/2026

Revisão BMad medium do intervalo `27ef099..b4a88b9`, com um reviewer Luna
isolado. Um achado confirmado de baixa severidade apontou contagem incorreta
quando `--profiles` repete um perfil; o parser agora rejeita entradas
duplicadas.

- [x] [Review][Patch] Rejeitar perfil duplicado no resumo da coleta [`tools/process_studio/diagnose_map_baseline.py:55`]

Cobertura: diagnóstico, relatório, plano ADR 004, ADR 004, AGENTS.md, issue
#181 e consumidores do diagnóstico. Sem achados restantes; sem testes
executados. `git diff --check` passou.
