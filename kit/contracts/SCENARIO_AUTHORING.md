# Atualização v1.9.1

Para autoria desacoplada, consulte primeiro `NARRATIVE_PROCESS_DECOUPLING.md` e `scenario.schema.json`. Declare `processStages` independentemente de `chapters`; cada beat explicita `processStage` (ou `null`), `scene` e capítulo. Use nível da etapa ou override `flightLevel`. Não inferir status de tickets a partir da etapa. O contrato anterior permanece válido sem `processStages`.

# Guia de autoria de cenários — contrato 1.0

## Quem escreve o roteiro
O autor de conteúdo define o problema de negócio, personagens/papéis, acontecimentos, falas naturais, capítulos, artefatos, decisões e indicadores observados. Não define cores, duração de animações, curvas, posições de balão, pixels ou layout. Para reutilizar o kit, selecione uma das estações semânticas disponíveis; o perfil visual já contém os assets e coordenadas calibradas.

## Estrutura do cenário
`contractVersion: "1.0"`, `schemaVersion: 1`, `id`, `title`, `description`, `mode: "AI-Assisted"`, `config`, `events`, `chapters`, `beats` e, opcionalmente, `metricLabels`. JSON UTF-8, sem comentários nem código executável. Consulte `scenario.schema.json` e `../scenarios/antifraude.demo.json` para exemplo completo.

- `events`: lista em ordem cronológica. Cada evento tem `id`, `day`, `type`, `actor: {id, kind}` e `payload`. Dia é tempo de negócio simulado, não tempo de reprodução. IDs únicos. Use o catálogo e as chaves exatas. O reducer é a autoridade sobre as regras e referências.
- `chapters`: uma entrada por etapa utilizada, em ordem da primeira visita. Campos: `id`, `title`, `subtitle`, `description`, `flightLevel`. IDs atualmente suportados: `discovery`, `architecture`, `implementation`, `testing`, `deployment`, `results`. Pode omitir etapas não usadas e revisitar as já declaradas. Títulos e descrições podem ser diferentes do exemplo.
- `beats`: uma entrada por fala/quadro narrativo. Campos: `id` único, `chapter`, `speaker`, `text` (até 240 caracteres), `throughEvent`. Este último é o ID do último evento aplicado inclusive, ou `null` para estado inicial. A sequência de cursores não pode recuar e o último quadro precisa cobrir todos os eventos. Pode repetir um cursor para mostrar outra fala sem alterar o estado.
- `metricLabels`: mapa de nome técnico de uma observação para texto amigável. Ex.: `{"reservationRate":"Taxa de reserva"}`. Não defina KPIs de fluxo manualmente.
- `config.wip`: limites demonstrativos por índice de coluna, começando em zero. Apenas etapas intermediárias aceitam limite inteiro positivo; políticas devem ser coerentes com o cenário.

## Processo de construção
1. Escreva o enredo, objetivo e hipóteses, com falas naturais e curtas. Separe as etapas da jornada de valor das macroatividades oficiais de Desenvolver Software.
2. Modele os fatos como eventos. Use `issue.create` para iniciativa/épico/história/tarefa/falha e `parent` para hierarquia. O nível e status inicial são derivados. Soluções/experimentos e defeitos têm estruturas próprias. Não invente ações não suportadas.
3. Inclua evidências antes de avançar issues. Consulte `EVENT_CATALOG.md` e `../reference-library/simulation-engine/ENGINE.md` para políticas e requisitos de transição. Uma falha de teste sistêmico fica vinculada à história, não gera retrocesso. Em AI-Assisted as mudanças controladas são humanas.
4. Divida em `beats`: cada fala referencia o último evento já aplicado. Se quiser visualizar cada movimentação, use um quadro separado para cada movimento; eventos agrupados podem ser apresentados apenas pelo estado final. Para uma fala sem mudança, repita o cursor. Para abertura de etapa, basta trocar `chapter` no próximo quadro. Não inclua evento artificial de abertura no reducer.
5. Use os papéis calibrados listados abaixo. Se precisar de outro enquadramento ou falante, peça ao responsável visual que amplie o perfil, sem modificar a narrativa para apontar para alguém errado.
6. Valide e compile. Corrija mensagens de schema/reducer; nunca altere regras de fluxo para forçar um exemplo a passar. Revise narrativa e conteúdo separadamente.

## Falante visual vs. ator de evento
`events[].actor.id` é identidade lógica no motor (ex.: `produto`, `assistant`). `beats[].speaker` é o papel semântico visual (ex.: `product-lead`, `ai-agent`). Um quadro pode apresentar vários eventos praticados por diferentes atores; não há conversão automática do ator de negócio em falante. Um `dialogue` no reducer registra uma fala e entra nas contagens de ações, mas não gera automaticamente um novo balão. O texto apresentado vem de `beats[].text`. Evite contradições e não use contagem de ações como esforço ou produtividade.

### Papéis com fala calibrada no perfil entregue

| Capítulo | Papéis disponíveis |
|---|---|
| Discovery | `product-lead`, `ai-agent` |
| Análise e refino | `architect`, `ai-agent` |
| Implementação | `frontend`, `backend`, `architect` (enquadramento de arquitetura) |
| Testes | `qa` |
| Homologação e implantação | `devops`, `qa` |
| Resultados | `product-lead` |

Os onze papéis estão na galeria. Outros falantes exigem uma âncora e uma imagem em que realmente apareçam. Não adicione coordenadas inventadas ao cenário. Novos assets e perfis pertencem à camada visual.

## Exemplo reduzido de quadro

```json
{
  "id": "B-004",
  "chapter": "discovery",
  "speaker": "product-lead",
  "text": "Boa. Vou registrar essa oportunidade para investigarmos com calma.",
  "throughEvent": "EV-004"
}
```

O ID do evento deve existir no mesmo cenário; não copie este quadro isoladamente como se fosse um cenário completo. O arquivo `../scenarios/reserva.smoke.json` é um exemplo mínimo executável, inclusive com dois quadros no mesmo cursor.

## Prompt reutilizável para criar um novo roteiro com IA

> Use o catálogo de eventos e o JSON Schema do Soft Glass Scenario Contract v1.0 como contratos vinculantes. Produza um JSON UTF-8 válido com capítulos, eventos de negócio e quadros narrativos separados. O objetivo de negócio e as regras específicas serão fornecidos pelo usuário. Não invente atividades oficiais, dados reais, permissões ou métricas. Identifique dados fictícios. Use o modo AI-Assisted, com decisões humanas onde exigido. As falas devem parecer uma conversa de trabalho, não mensagens de status. Escolha papéis visuais calibrados e deixe cores, coordenadas, animações, imagens e tempos de tela para o perfil de apresentação. Use IDs únicos e cursores throughEvent inclusivos e não regressivos. Se um comportamento não estiver no catálogo, declare a lacuna antes de propor uma extensão; não invente um tipo de evento. Entregue o JSON e uma síntese das premissas para validação do conteúdo. Execute o validador quando houver acesso às ferramentas.

## Verificação

```sh
python runtime/build.py --scenario scenarios/meu-roteiro.json --validate-only
python runtime/build.py --scenario scenarios/meu-roteiro.json --out examples/meu-roteiro.html
```

Um roteiro estruturalmente válido não é automaticamente fiel ao processo CPQD. A validação de negócio e a revisão dos diálogos permanecem responsabilidade da frente de conteúdo.

## v1.2 — Narrative Motion
No manual duration is needed. Each beat calculates reveal time from graphemes and punctuation. Optional `narrative` object supports `trigger` (`onEnter`, `onTypingStart`, `onTypingComplete`, `parallel`, `onExit`), `charactersPerSecond`, `holdMs`. Default commits the batch through `throughEvent` once the utterance finishes. Each beat commits one ordered batch; use separate beats for separately timed actions. See `../motion-system/NARRATIVE_MOTION.md`. Existing scenarios are unchanged and valid.

## v1.3 — optional actor portraits

`actorAvatars` maps event actor identifiers to cast asset IDs, e.g. `{"assistant":"ai-agent","produto":"product-lead"}`. Use only explicit identity mappings; omit ambiguous actors. The compiler rejects unknown target cast IDs. No event type or reducer rule changed; old scenarios remain valid.


## v1.4 / v1.5 — responsabilidade e workflow
Use `issue.assign`, `issue.unassign`, `issue.participant.add`, `issue.participant.remove` e `issue.executor.set` para atribuições explícitas. O responsável é humano; executor e colaboradores podem ser IA. Para novos roteiros, use IDs estáveis de colunas em `issue.move.payload.to` e `gate.open.payload.before`. Tipos de ticket e níveis devem existir no perfil selecionado. Use `--workflow` no compilador; não altere o roteiro automaticamente para mascarar uma incompatibilidade. Ver `WORKFLOW_CONTRACT.md`.


## Incremento v1.6
Para avisos narrativos opcionais use `notices` com `beforeBeat`; veja `NARRATIVE_NOTICE.md`. Não crie eventos de negócio para disclaimers.

## Optional terminal summary (v1.8)
See `JOURNEY_SUMMARY.md`. Configure narrative title/text only, not duplicated metrics.

## Prioridade visual opcional
Use `actionPresentation.defaults` por tipo de evento e `actionPresentation.overrides` por ID de evento existente. Valores: `featured`, `normal`, `subtle`. O override tem precedência. Não use prioridade para alterar o estado de negócio. Veja ACTION_CHIPS.md.
