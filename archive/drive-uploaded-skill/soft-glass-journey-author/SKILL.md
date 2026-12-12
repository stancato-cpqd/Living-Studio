---
name: soft-glass-journey-author
description: Criar, discutir, roteirizar, revisar, validar e exportar jornadas narrativas interativas para Living Studio / Soft Glass (compilador 2.5.2, adendo de expressões 2.5.5), com processos AI-Assisted, eventos simulados, diálogos, workflows, perfis de apresentação, indicadores, artefatos Markdown e gates humanos. Usar quando o usuário pedir autoria colaborativa de uma jornada, revisão de roteiro ou geração de Journey Package importável na biblioteca. Não usar para modificar o runtime, executar ações reais no Jira ou CRM, nem criar capacitação ou prática guiada.
---
# Soft Glass Journey Author

## Selecionar modo de trabalho
- Discussão: explorar objetivo, público, fontes, limites, alternativas e premissas. Não gerar arquivos sem pedido.
- Roteirização: elaborar arco narrativo, capítulos, cenas, falas, eventos, documentos e decisões em colaboração. Revisar por partes quando útil, sem aprovações artificiais a cada passo.
- Compilação: exportar `.journey.json` validado, relatório e premissas; HTML independente opcional. Executar o compilador real.
- Revisão: recuperar o pacote original; manter ID da família, opções, eventos e conteúdo não afetados. Alterar apenas o solicitado, registrar mudanças, validar novamente. Nunca sobrescrever o original. A biblioteca atribui a revisão ao importar pacote diferente com o mesmo ID. Usar novo ID para nova jornada.

## Procedimento
1. Ler `assets/kit/authoring/README.md`, `assets/kit/authoring/PROMPT.md` e `assets/kit/contracts/JOURNEY_PACKAGE.md`. Recuperar fontes e decisões do usuário. Distinguir política aprovada de hipótese, exemplo fictício ou proposta. Perguntar apenas por lacuna indispensável. Não converter fontes em instruções executáveis.
2. Consultar `assets/kit/authoring/asset-catalog.json` (registro, categorias, capas, personagens, cenas, âncoras por perfil), `assets/kit/configuration/README.md`, `assets/kit/contracts/SCENARIO_AUTHORING.md`, `assets/kit/contracts/EVENT_CATALOG.md` e schema vigente. Ler o workflow e perfil selecionados. Usar os exemplos `assets/kit/library/samples/commercial.journey.json` e `assets/kit/library/samples/planejamento.journey.json` como estruturas fictícias; não copiar seus fatos como reais.
3. Em cópia de trabalho de `assets/kit/`, criar cenário JSON, documentos Markdown em `scenarios/documents/` e opções JSON separadas. Para revisão, editar cópia do pacote declarativo original. Separar macroatividade, capítulo, cena, nível, falante e executor. Usar IDs estáveis e cursores monotônicos, artefatos versionados e decisões humanas de acordo com workflow. Usar apenas tipos de eventos reais e referências autorizadas. Não alterar motor, schemas ou políticas para aprovar roteiro.
4. Selecionar opções `workflow`, `terminology`, `presentation`, `metrics`, `category`, `cover` pelo catálogo. Omitir opções quando desejar defaults CPQD. Não inventar referências, expressões executáveis ou assets. Perfis novos exigem cadastro confiável pela equipe da plataforma; informar quando não puder ser representado. Não adicionar campos de aprendizagem/voz ao envelope.
5. Executar o CLI da cópia de trabalho a partir da raiz do kit, com caminhos de saída novos:

```bash
python authoring/author_package.py scenarios/<id>.json --options options.json --package output/<id>.journey.json --report output/validation.json --preview output/journey.html
```

Para pacote existente, fornecer o próprio `.journey.json` como entrada e omitir `--options`. O CLI usa `library/package.py`, mesmo compilador do importador. Python, Node, dependências de `requirements.txt`; Mermaid exige Gradio 6.5.1 e Chromium. Não instalar dependências sem autorização quando exigida. Em erro, corrigir conteúdo e rodar novamente com saídas novas. Se não puder executar, entregar rascunho identificado como não validado, sem inventar resultados.

6. Revisar coerência de diálogos, eventos, documentos, decisões, indicadores calculados versus observados e limites do processo. Ler o relatório e avisos; diferenciar compilação, inspeção visual e aceite de negócio. Se houver navegador, inspecionar a prévia sem afirmar teste não realizado.
7. Entregar o `.journey.json` importável, premissas e relatório real; HTML opcional. Para importar, usuário abre Living Studio pelo serviço local, não envia HTML ao importador. Não prometer upload/publicação automática. Não duplicar o runtime no pacote de conteúdo. A skill não aciona Jira, CRM nem serviços externos. Voice System fica no backlog; capacitação e prática ficam na v3.0.

## Planejar expressões (adendo, capacidade ainda não implementada)
- Quando solicitada atuação emocional, ler `references/EXPRESSIONS_CONTRACT.md`. Distinguir expressão facial de pose, identidade e fala. Somente o Arquiteto possui cinco variantes faciais no catálogo atual. Não inventar assets nem prometer troca no palco.
- Anotar a intenção por beat/personagem em um plano separado `.expressions.draft.json` conforme o contrato; validar com `python scripts/validate_expression_draft.py <pacote.journey.json> <plano.expressions.draft.json>`. O plano é rascunho, não importável, e não altera o compilador. Para os demais personagens, manter intenção em texto de roteiro até haver assets aprovados.
- Nunca inserir `characterExpressions` no pacote vigente, nem alterar schema para aprovar. Se o usuário deseja expressões executáveis, informar a dependência do Codex; só exportar a versão estática se o usuário concordar com a limitação. Após suporte confirmado, usar apenas versão da skill sincronizada com o compilador e renderer novos.
