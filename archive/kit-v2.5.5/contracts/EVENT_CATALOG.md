# Catálogo de eventos — contrato 1.0

Os 23 tipos abaixo são aceitos pelo reducer atual (18 originais e 5 de Collaborative Ownership). O schema valida formato e autorização básica; o reducer valida ordem, referências e políticas. `actor.kind` e `actor.id` identificam quem executou o evento; `day` é dia simulado não negativo e monotônico. IDs de evento são únicos.

| Tipo | Ator permitido | Payload (campos; ? opcional) | Efeito / apresentação de referência |
|---|---|---|---|
| `issue.create` | human | `id`, `kind`, `title`, `parent?` | Cria card na primeira coluna; nível e necessidade de pai derivam do perfil. |
| `evidence.record` | human | `id`, `criterion`, `reference` | Registra evidência de critério; painel de detalhes. |
| `issue.move` | human | `id`, `to` | Move card com trajetória orgânica; motor verifica fluxo, WIP, evidências e gates. |
| `initiative.cancel` | human | `id`, `reason` | Cancela iniciativa elegível; card sai do quadro. |
| `block.set` | human | `id`, `reason`, `reasonKind?` | Marca impedimento; retrabalho ativo não é impedimento. |
| `block.clear` | human | `id`, `resolution` | Remove impedimento e acumula duração. |
| `defect.find` | human | `id`, `parent`, `title` | Defeito vinculado ao item em teste, sem card independente. |
| `defect.resolve` | human | `id`, `evidence` | Resolve defeito mediante evidência; sem retorno de coluna. |
| `solution.propose` | human, ai, system | `id`, `initiative`, `hypothesis` | Registra hipótese em Discovery; painel de soluções. |
| `experiment.record` | human, ai, system | `solution`, `result` | Registra resultado do experimento. |
| `solution.decide` | human | `id`, `decision` | Decisão humana sobre hipótese experimentada. |
| `artifact.create` | human, ai, system | `id`, `issue`, `kind`, `title` | Cria metadados de artefato em rascunho. |
| `artifact.review` | human | `id`, `decision` | Registra revisão humana. |
| `artifact.revise` | human, ai, system | `id` | Retorna artefato solicitado para rascunho. |
| `gate.open` | human | `id`, `issue`, `before`, `artifacts` | Abre gate para uma transição permitida; painel de decisões. |
| `gate.decide` | human | `id`, `decision` | Decide gate; aprovação requer artefatos aprovados. |
| `dialogue` | human, ai, system | `text` | Registra fala no motor; não abre balão automaticamente. |
| `metric.observe` | human, ai, system | `name`, `value`, `unit` | Registra observação de outcome; painel de indicadores. |

| `issue.assign` | human | `id`, `person` | Define responsável humano. |
| `issue.unassign` | human | `id` | Remove responsável. |
| `issue.participant.add` | human | `id`, `person` | Inclui colaborador humano ou IA. |
| `issue.participant.remove` | human | `id`, `personId` | Remove colaborador. |
| `issue.executor.set` | human | `id`, `person` (ou null) | Define ou remove executor humano ou IA. |

`person` contém `id` e `kind` (`human` ou `ai`). Para `issue.move` e `gate.open`, preferir IDs de coluna estáveis. Ver `WORKFLOW_CONTRACT.md`.

## Apresentação (não eventos do reducer)

`chapter.intro` é um quadro derivado quando o capítulo muda, inclusive retomadas; não altera estado nem conta como ação de IA/humano. `scene.change` é derivado da troca de asset. O diálogo visual vem de `beats[].text`, e não do evento `dialogue`; o agrupamento de eventos por cursor é intencional. Não invente `issue.decompose`, `issue.block`, `metric.update` ou `outcome.observe` como tipos do motor. Decomposição usa `issue.create` com `parent`, impedimento usa `block.set`, métricas de fluxo são derivadas e outcomes usam `metric.observe`.

Extensões futuras exigem versão do contrato, reducer, schema, adapter, renderer e testes. Não envie eventos desconhecidos.
