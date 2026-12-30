---
name: soft-glass-workflow-designer
description: Modelar a Gestão do Fluxo formal opcional de um processo sob Process Author ou o quadro editorial/de simulação de uma jornada sob Journey Author. Definir registros, níveis, colunas, estados, transições, critérios, WIP e mapeamentos explícitos. Validar contratos e distinguir referência documental de replay. Não inventar tickets nem cadastrar perfis automaticamente.
---
# Soft Glass Workflow Designer

Escolha modo formal ou editorial. As entradas e procedimento abaixo são do modo editorial (contrato de colaboração `0.2`); consulte a seção formal para catalogar Gestão do Fluxo. Entregar perfil candidato separado do pacote importável.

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

## Modo formal — Gestão do Fluxo

Sob Process Author, decidir se Gestão do Fluxo faz sentido. Se não, registrar não aplicável no handoff; não criar catálogo vazio nem importar FLSA/Jira. Se sim, ler o contrato `contracts/process-flow-management.schema.json` e o validador `tools/process_studio/flow_management.py`. Modelar catálogo consultivo com IDs locais, perfis, níveis, quadros, tipos de registros/tickets (quando existirem), colunas, estados, transições, políticas, cadências, indicadores e mapeamentos verificáveis. Vincular explicitamente à revisão e às entidades formais; não transformar fases em estados, registros em tickets ou fluxo de trabalho em grafo formal. Relacionar por ID e derivar inversas. Não declarar configuração de ferramenta real sem fonte.

Se a jornada vinculada também simular tickets, propor separadamente `flow-management/replay/<catalogId>.json` conforme `contracts/process-flow-replay.schema.json`, com colunas/aliases, critérios, terminologia e níveis explícitos. O motor deriva as transições do catálogo e valida eventos por workflow. Sem política da revisão, não inventar simulador ou reaproveitar CPQD. Não alterar definição formal a partir de eventos observados.

Valide o catálogo e a política com Process Author e o build ativo. Para roteiro formal existente, preserve `formalReference`, atividade e revisão exatas e consulte `contracts/PROCESS_DRIVEN_JOURNEYS.md`.

Na autoria dentro do repositório, consulte primeiro o catálogo ativo (`tools.process_studio.catalog.ProcessCatalog`), a revisão exata e os contratos em `contracts/`, a biblioteca `assets/v2/` e o design system ativo. As referências embarcadas do kit v2.5.5 e os comandos de pacote autônomo preservam o fluxo de jornada legado; não os use como fonte normativa de processo. Não copiar regras, IDs ou associações de outra família. Para detalhes de implementação/QA consulte `tools/process_studio/README.md`, `design-system/` e `docs/CI.md`; para regras contextuais de Desenvolver Software, consulte exclusivamente `docs/PROCESS_DESENVOLVER_SOFTWARE_CONTEXT.md` e a fonte versionada.

### Leitura visual do contexto

Na visão interativa de atividades e macroatividades, apresente os tickets primeiro,
agrupando o nome e os níveis FL declarados em um único componente visual; mantenha
cada destino navegável e as descrições nos tooltips. Níveis ambíguos ou ausentes
seguem a resolução do catálogo, sem inventar vínculos. Orientações diretas e
vínculos não-ticket das subatividades ficam abaixo, discretos e sem marcadores
visuais de lista. Preserve a documentação clássica, os dados formalizados e os
destinos de navegação.
