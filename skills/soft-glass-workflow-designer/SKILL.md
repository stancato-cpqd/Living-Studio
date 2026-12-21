---
name: soft-glass-workflow-designer
description: Modelar ou descartar conscientemente um quadro de trabalho para uma jornada Living Studio. A partir do caso e do processo editorial, definir registros, níveis, colunas, transições, critérios, responsabilidades, WIP e gates; validar perfil candidato no schema e reducer reais. Usar quando a jornada precisa mostrar workflow, ou quando é preciso registrar a opção narrativa sem quadro. Não inventar tickets nem cadastrar perfis no player.
---
# Soft Glass Workflow Designer

Contrato de colaboração `0.2`; kit de referência `v2.5.5`. Entregar proposta editorial e, se necessário, perfil candidato separado do pacote importável.

## Entradas e entregas

- Receber briefing e mapa/handoff da Process Designer; quando não houver processo formal, avaliar se o quadro agrega algo à narrativa. Validar handoff recebido com `python scripts/validate_shared.py --handoff <arquivo>` e conferir a referência ao mapa, as decisões e as lacunas.
- Ler `references/shared/SKILLS_CONTRACT.md`, manifesto, `HANDOFF_SCHEMA.json`, `kit-contracts/contracts/workflow.schema.json` e `kit-contracts/contracts/NARRATIVE_PROCESS_DECOUPLING.md`. Executar `python scripts/validate_shared.py --check`.
- Entregar `workflow-plan.json` (modo `none`, `reuse` ou `candidate`) e `handoff.json` no mesmo diretório. Em `candidate`, entregar também `<id>.workflow.json` conforme o schema do kit. Executar `python scripts/validate_workflow_plan.py <plano> <handoff> --engine <kit/runtime/src/engine.js>`; a validação do reducer requer Node e o kit real do destino.

## Procedimento

1. Justificar se há registros em quadro. `none` mantém história puramente narrativa sem tickets; `reuse` aponta a um perfil já conhecido, mas só fica utilizável após conferir o registro do destino; `candidate` exige perfil novo, cadastro confiável e compatibilidade com o roteiro. Não converter etapas de processo, capítulos ou cenas em colunas automaticamente.
2. Para `candidate`, definir cada nível, tipos de registro, eventual nível pai, colunas, transições explícitas, critérios (`requires`), ponto de compromisso único, WIP, gates e políticas de filhos quando justificadas. Associar responsáveis humanos/IA editorialmente no plano, sem confundir papel com executor ou criar pessoa fictícia no registro.
3. Verificar schema e `SGEngine.validateWorkflow` do reducer real; para eventos do roteiro, executar também `SGEngine.validateScenario` ou replay com o perfil quando disponível. O schema sozinho não testa alcance das colunas, aliases, compromisso e outras invariantes do reducer. Registrar no handoff a evidência exata: sem cenário, dizer somente “perfil válido”, nunca “jornada compatível”.
4. Preservar decisões e lacunas do processo no handoff, inclusive a escolha de não exibir quadro. Propostas não se tornam fatos confirmados. Se um perfil novo faltar ao registro confiável, marcar cadastro pendente; não alterar o registro só para passar no teste.

Não modificar reducer, schema, player ou workflow existente. Um perfil candidato não é perfil disponível; a Journey Author só compila com referência registrada e testada. As etapas do processo continuam distintas dos estados do quadro.

## Processo formal
Consuma o plano `formalReference` da Process Designer, mantendo status, níveis e eventos independentes das atividades. Compare os eventos de artefato com as operações e responsabilidades da versão selecionada, e explicite solicitações humanas quando a IA executa ações. Não trate movimentação de ticket como atualização formal de conteúdo. Consulte `contracts/PROCESS_DRIVEN_JOURNEYS.md` e encaminhe lacunas à Journey Author.

## Visualização contextual do processo na jornada
O painel Artefatos distingue operações previstas pelo processo das ações observadas no beat. Não invente eventos para preencher operações previstas; preserve o recorte e o estado real do replay. Consulte `contracts/PROCESS_DRIVEN_JOURNEYS.md`.

## Rastreabilidade de artefatos na jornada
Conserve eventos e relações explícitas por ID (pai, iniciativa, documentos vinculados); movimento, atribuição e evidência são registros complementares, não atualização formal automática. Não represente handoff ou transição FLSA sem evento/evidência estruturada. Consulte `contracts/PROCESS_DRIVEN_JOURNEYS.md`.

## Versão formal do processo

Consulte process-content/releases.json. Preserve processId e processVersion no handoff formal e no vínculo da jornada. Resolva fontes na pasta da versão. Registre lacunas sem usar a vigente como substituta de um vínculo existente. Confira transições, paralelismos e decisões na versão indicada. Sinalize incompatibilidades sem modificar o roteiro.

### Processos com grafo de execução versionado
Consulte o contrato `PROCESS_DRIVEN_JOURNEYS.md` e a fonte da revisão exata. Separe sequência, retorno, habilitação, acionamento e consolidação; agregações de apresentação não são atividades nem beats. Preserve jornadas legadas sem recatalogar papéis. Para Desenvolver Software 26.12.13, entendimento e decisão são essenciais com Discovery proporcional; Setup compartilhado é acionado apenas por lacuna; QA define a estratégia e execução de validação pode ser atribuída a profissional competente/autorizado (cliente em V.4 quando pertinente); GF autoriza a release de itens selecionados, distinta de validação de item e implantação. Épico fechado por entrega integral do software, não implantação. Não invente tickets, evidências, novas releases, conclusão ou reexecução de Setup para preencher uma narrativa.

## Guias e técnicas do processo
Preserve a versão formal exata. Consulte o catálogo `guides.json` quando existente; a aplicabilidade vem dos IDs `guias` nas atividades. Guias são material didático opcional, não novos passos, responsabilidades, eventos ou provas de execução. Encaminhe autoria/revisão à skill Guide Author. Em sidecars de jornada /2, `guideIds` opcionais só podem referenciar guias da atividade e versão selecionadas; não os adicione às jornadas históricas automaticamente. Verifique navegação, links, temas e mobile em mudanças que afetem apresentação.
