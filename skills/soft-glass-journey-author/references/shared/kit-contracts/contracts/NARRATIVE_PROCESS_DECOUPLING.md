# Narrative & Process Decoupling — v1.9.1

## Objetivo
Separar o contexto do processo formal da estrutura narrativa, da cena visual e dos eventos de negócio. O perfil de workflow continua independente de todos eles. Não introduzir uma segunda barra de navegação nem alterar o reducer.

## Contrato de autoria

O campo opcional `processStages` ativa o modo desacoplado. As etapas aparecem na ordem declarada, na barra superior. Seus IDs são estáveis e seus títulos são independentes dos nomes de capítulos e dos status do Jira.

- `processStages[]`: `id`, `title`, `flightLevel` (nível padrão existente no workflow). De 1 a 12 etapas.
- `chapters[]`: `id`, `title`, `subtitle`, `description`. Identificadores livres, de 1 a 100 capítulos; ordem declarada corresponde à primeira visita. Não declarar `flightLevel` no capítulo desacoplado.
- `beats[]`: mantém `id`, `chapter`, `speaker`, `text`, `throughEvent` e `narrative` opcional; acrescenta `processStage` e `scene` obrigatórios. `processStage` pode ser `null` para uma passagem anterior, posterior ou externa ao processo formal. `scene` é um ID da biblioteca de cenas, com âncora válida para o falante.
- `beats[].flightLevel`: substitui o nível padrão da etapa quando necessário; é obrigatório quando `processStage` é `null`. O seletor manual de nível continua disponível.

Exemplo parcial de cenário (não é um JSON executável completo):

```json
{
  "processStages": [
    {"id":"analysis","title":"Analisar e projetar solução","flightLevel":"FL2"},
    {"id":"build","title":"Implementar","flightLevel":"FL1"},
    {"id":"test","title":"Testar","flightLevel":"FL1"}
  ],
  "chapters": [
    {"id":"race","title":"Uma corrida contra o tempo","subtitle":"Da construção à verificação","description":"A equipe avança com qualidade."}
  ],
  "beats": [
    {"id":"B-016","chapter":"race","processStage":"build","scene":"implementation","speaker":"frontend","text":"A história está pronta para testes.","throughEvent":"EV-050"},
    {"id":"B-017","chapter":"race","processStage":"test","scene":"testing","speaker":"qa","text":"Vou executar os testes.","throughEvent":"EV-051"}
  ]
}
```

O exemplo completo validado é `scenarios/antifraude.decoupled.demo.json`. Ele mantém os 118 eventos do cenário v1.8/v1.9; a classificação das etapas e os capítulos são ilustrativos, não uma homologação do processo do CPQD.

## Semântica de apresentação

A dimensão `chapter` governa o título do palco e o Chapter Intro. A abertura é gerada na primeira fala e em cada mudança de capítulo (inclusive retomadas), sem novo evento de negócio. A dimensão `processStage` governa exclusivamente a indicação da etapa atual, não o status do ticket nem a permissão de transição. A dimensão `scene` governa a imagem e as âncoras de fala. O Flight Level automático vem do quadro, com fallback para o nível da etapa. Mudanças isoladas de etapa ou cena não criam abertura de capítulo.

O estado de negócio é reconstruído pelo cursor `throughEvent`, conforme o timing do diálogo. As dimensões narrativas mudam ao entrar no quadro, podendo anteceder o commit das ações nele contidas. O estado dos cards, artefatos, indicadores e Action Chips continua determinado pelo reducer e pelo relógio compartilhado. `processStage` não gera uma transição em tickets.

A barra superior exibe a etapa atual em violeta e etapas já visitadas em lavanda; visita não significa conclusão formal da macroatividade. Ao voltar na timeline, as indicações são recalculadas. Ao clicar em uma etapa, navega-se à primeira ocorrência daquela etapa no roteiro. Etapas não representadas são desabilitadas. Em contexto externo, nenhuma etapa fica ativa. O resumo final também não possui etapa ativa. Uma mudança de etapa não é, necessariamente, uma mudança de ambiente.

Avisos mantêm as dimensões do quadro anterior; antes da primeira fala, o aviso não ativa etapa formal. O encerramento usa o último contexto visual sem executar eventos adicionais. `chapter`, `stage`, `scene`, `level` ficam disponíveis nos frames compilados e em `SGSceneQA.dimensions` para testes.

## Compatibilidade e validação

Sem `processStages`, o contrato mantém o modo legado: capítulos com os seis IDs de cena conhecidos, nível declarado por capítulo, cenas escolhidas pelos overrides do perfil visual. Não misturar campos de beat do modo novo com o modo antigo. Os quatro cenários anteriores continuam recompiláveis, com seus quadros e eventos originais.

O schema distingue os modos. O validador rejeita etapas, capítulos, níveis e âncoras inválidos, referências ausentes, duplicatas e cursores inconsistentes; o reducer continua sendo a autoridade sobre regras de negócio. O perfil externo de workflow não ganha novas regras de transição por causa dos capítulos.

## Compilar e testar

```sh
python runtime/build.py --scenario scenarios/antifraude.decoupled.demo.json --out examples/narrative-decoupling.html
python tests/test_decoupling.py
python tests/test_decoupling_browser.py
python tests/test_integrated_playback.py narrative-decoupling.html
python tests/test_contract.py
node --test tests/test_engine_regression_v15.cjs tests/test_workflow.cjs tests/test_ownership.cjs
```

A implementação de referência gera HTML autocontido. O carregamento de JSON em runtime e o AI Authoring Kit consolidado continuam no escopo da v2.0/Codex. Preservar assets, animações, notices, Markdown/Mermaid, Action Chips, vínculos, ownership e summary. Não incluir Learning ou Idea Inbox.
