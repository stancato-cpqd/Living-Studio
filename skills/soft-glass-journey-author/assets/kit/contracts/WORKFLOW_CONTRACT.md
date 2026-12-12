# Workflow Contract 1.0 — Adaptive Workflow (kit v1.5)

O perfil de workflow é independente do cenário e do perfil visual. A fonte de verdade é `workflows/*.json`, validada por `contracts/workflow.schema.json` (Draft 2020-12) e pelo reducer `runtime/src/engine.js`. O perfil externo é selecionado com `--workflow`. Sem ele, o modo legado preserva as regras e a configuração de WIP anteriores; o exemplo principal usa explicitamente o perfil CPQD externo.

## Estrutura

- `version`: 1; `id`: identificador estável do perfil.
- `levels`: objeto indexado por ID de nível, de 1 a 8 níveis. Cada nível define `label`, `kinds` (tipos únicos globalmente), `parentLevel` (ou null), `columns` (3 a 30) e `transitions`.
- `metricsLevel`: nível a partir do qual são calculados os indicadores operacionais; se omitido, FL1 quando existente, senão o último nível.
- Colunas: `id`, `label`, `aliases`, `requires` (identificadores de critérios de evidência). Opcionalmente `group`, `wip`, `commit`, `childPolicy` (`active` ou `allDone`), `discovery`, `cancel`, `testing`, `decompositionClosed`, `noOpenDefects`, `requiredGate`.
- Primeira coluna é a entrada e última é terminal. Exatamente uma coluna intermediária marca o compromisso. IDs, rótulos e aliases não podem identificar colunas distintas no mesmo nível. WIP positivo somente em colunas intermediárias. Grupos são metadados de organização e aparecem na prévia do editor e nos cabeçalhos dos perfis personalizados; não criam novos estados.

## Transições

`transitions` contém pares `[origem, destino]` de IDs. Não é inferida nenhuma passagem intermediária. O evento `issue.move` fornece `payload.id` e `payload.to` (preferencialmente ID estável; rótulo e alias legados também aceitos). A origem é o estado atual do ticket. O motor exige uma aresta explícita, não a proximidade visual das colunas. Todas as colunas devem ser alcançáveis da entrada e possuir caminho até a conclusão. Não há saída da coluna terminal. O perfil padrão CPQD tem retorno Discovery → Backlog antes do compromisso e não possui arestas de retorno após compromisso. Em outros perfis, retornos ou saltos dependem das arestas explicitamente declaradas; não há uma chave separada de proibição de retorno pós-compromisso. A exceção histórica Discovery → entrada não verifica critérios de destino.

Exemplo parcial de `transitions`: `[["implementation","technical-review"],["implementation","ready-test"],["technical-review","ready-test"]]`.

O destino também aplica critérios, WIP, políticas de filhos/defeitos e gates. `requiredGate` exige gate aprovado associado ao destino; gates já existentes para esse destino precisam estar aprovados. `gate.open.payload.before` usa igualmente ID/rótulo/alias do destino permitido. O cenário não altera as regras durante o replay. A troca de perfil exige nova validação e reinicialização.

## Editor e compatibilidade

Abra `examples/workflow-studio.html`. Edite níveis, colunas, WIP, agrupamento, critérios, flags e pares de transição. Renomear rótulo preserva o ID; manter aliases para compatibilidade. Alterar o ID atualiza as arestas no editor, mas não reescreve os roteiros. Reordenar muda a apresentação e pode mudar a semântica da primeira/última coluna; não cria novas arestas. O botão de gerar fluxo sequencial substitui as arestas por uma cadeia (use apenas intencionalmente).

Importe o perfil ou o cenário, valide com o reducer e exporte o JSON. O editor é um configurador de referência: seu teste de compatibilidade é semântico, não substitui a validação estrutural completa do compilador nem aplica o perfil ao simulador aberto. Valide e compile:

```sh
python runtime/build.py --scenario scenarios/antifraude.ownership.demo.json --workflow workflows/cpqd.json --validate-only
python runtime/build.py --scenario scenarios/antifraude.ownership.demo.json --workflow workflows/cpqd.json --out examples/simulation-lab.html
python runtime/build.py --scenario scenarios/adaptive-workflow.demo.json --workflow workflows/cpqd-alternativo.json --out examples/adaptive-workflow.html
python runtime/build.py --scenario scenarios/single-level.demo.json --workflow workflows/single-level.demo.json --out examples/single-level.html
python runtime/build_workflow_studio.py
```

Perfis externos substituem o WIP posicional legado do cenário. O compilador verifica ainda nível do capítulo, tipos, referências, âncoras e execução de todos os eventos. O Codex deverá integrar importação/aplicação atômica de cenário, workflow e apresentação em runtime, usando os mesmos contratos; não reimplementar regras no renderer. A política de autoridade humana AI-Assisted, elenco e biblioteca de cenas permanecem os da referência. Não há homologação de negócio CPQD nesta versão.
