---
title: "LS-01 — extração restrita das projeções Python"
ticket: "#181"
status: built
interactive: false
review: medium
review_model: gpt-luna
baseline_revision: "0e08765127baa472873babe4be16cd793270908c"
---

# LS-01 — extração restrita das projeções Python

Este slice separa a partição/ordenação de blocos de atividade e a projeção de
descrições contextuais de papéis. `ProcessReader` preserva a fachada usada por
classic, playbook, changes e relationship projection. Os demais read-models de
artefato/habilitador ficam para incrementos seguintes; HTML, âncoras, fontes e
goldens não foram alterados.

## Verification & AC Proof

| Item | Implementação | Verificação | Resultado |
|---|---|---|---|
| Particionar blocos de atividade e manter a ordem condicional do fluxo | `tools/process_studio/process_projections.py`; wrappers compatíveis em `tools/process_studio/reader.py` | `python -X utf8 -m unittest tools.process_studio.test_artifact_actions tools.process_studio.test_reader tools.process_studio.test_catalog` (antes do segundo slice) | 22 testes passaram; teste focal cobre partição, ordenação e caminho sem fluxo. |
| Extrair descrição contextual de papéis mantendo precedência do catálogo | `tools/process_studio/process_projections.py`; `reader.contextual_role_descriptions` permanece importável | Mesmo comando; teste focal cobre fallback narrativo e precedência explícita | Passou. |
| Projetar responsabilidades de papel relevantes a artefato de entrada/resultado | `tools/process_studio/process_projections.py`; `ProcessReader.result_responsibilities` mantém a fachada | `python -X utf8 -m unittest tools.process_studio.test_artifact_actions` | 12 testes passaram, incluindo o caso focal para filtros de operação e tipo de responsabilidade. |
| Preservar a saída de renderização e consumidores da fachada | `tools/process_studio/reader.py` mantém `activity_parts`, `activity_block_order` e todos os atributos atuais | `test_artifact_actions`, `test_reader` e `test_catalog` | Passou; nenhuma golden foi alterada. |
| Verificação do patch | Diff do worktree | `git diff --check` | Passou. |

## Limitações e próximos passos

- A execução prévia sem `-X utf8` rodou 20 testes e falhou em `test_catalog.test_two_process_build_catalog_history_and_publication` por `UnicodeDecodeError` do encoding CP1252 do Windows. O rerun com UTF-8 no primeiro slice terminou com 22 testes e sucesso. Após o segundo slice, o módulo focado terminou com 12 testes e sucesso; um rerun combinado foi interrompido no caso 18, sem falha impressa.
- Este commit cobre dois recortes do LS-01. As rotinas genéricas de badge/ordem de artefatos permanecem em `preview.py`; normalização, ganhos e orientação de habilitadores permanecem em `enablers.py`. Elas já têm uma fronteira reutilizável, então não foram copiadas para o novo módulo. A cobertura das 32 atividades/oito revisões continua pendente. Nenhuma fonte normativa, golden, saída HTML ou contrato público foi alterado.
- Baseline: `0e08765127baa472873babe4be16cd793270908c`. Branch: `codex/issue-181-ls01-projections`. PR #198 está draft e encadeado sobre #197.

## Review

Revisão BMad medium do primeiro slice com GPT Luna: sem achados. Cobertura:
`process_projections.py`, `reader.py`, `test_artifact_actions.py`, callers em
`classic.py`, `playbook.py`, `changes.py`, `formal_process_views.py` e
`relationship_projection.py`, issue #181, plano ADR 004, ADR 004, AGENTS.md e
`docs/CI.md`. Nenhum arquivo atribuído ficou ilegível.

Revisão BMad medium incremental do segundo slice com GPT Luna: sem achados.
Cobertura: `process_projections.py`, `reader.py`, `test_artifact_actions.py`,
`test_activity_focus.py`, callers `artifact_result_activities` e
`profile_operations`, `activity_focus.py`, `responsibilities.py`, issue #181,
plano ADR 004, ADR 004, AGENTS.md e `docs/CI.md`. Nenhum arquivo atribuído
ficou ilegível. O CI completo no SHA `97d7a34` passou; a homologação do piloto
continua pendente.

O workflow manual [52341440842](https://github.com/stancato-cpqd/Living-Studio/actions/runs/52341440842)
no SHA `6f0b6b2` terminou cancelado após o job `Validate / contracts` ficar
na etapa `actions/checkout@v4` até atingir o timeout de 18 minutos. Os outros
15 jobs passaram. O segundo workflow manual
[52347417910](https://github.com/stancato-cpqd/Living-Studio/actions/runs/52347417910)
validou o SHA `97d7a34`: 17 checks passaram e `deploy` foi ignorado. Essa
validação cobre o código dos dois recortes; o commit posterior deste relatório
altera somente documentação. A equivalência completa do piloto e a
homologação continuam NOT VERIFIED.
