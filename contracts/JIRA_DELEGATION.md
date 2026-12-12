# Jira simulado no contrato de jornada 1.1

Use `format: soft-glass.journey/1`, `schemaVersion: 1` e
`contractVersion: "1.1"`. Cada evento tem ID, dia, tipo, ator e payload.

| Evento | Ator | Payload |
| --- | --- | --- |
| `issue.request` | Humano que solicita | ID da iniciativa em `id`, `operation` (`create` ou `update`) e `instruction` |
| `issue.create` delegado | Agente de IA | `id`, `kind: initiative`, `title`, `description` e `request` com o ID da solicitação |
| `issue.update` delegado | Agente de IA | `id`, nova `description`, `artifacts` com IDs de documentos da iniciativa e `request` |

A solicitação precisa preceder a execução e autoriza uma única ação do mesmo
tipo sobre a mesma iniciativa. A atualização substitui a descrição e a lista de
documentos vinculados. Criação humana, atribuição, registro de evidência e
transições seguem o workflow selecionado. O histórico do card e as ações da
jornada mostram o solicitante e o executor. O replay funciona sem conexão ao Jira.

O campo opcional `scenario.speechBubble: "detached"` coloca os balões em uma
faixa abaixo da imagem. Cada balão mantém nome e avatar do personagem do
catálogo. O compilador valida a existência da cena e do personagem, e a
apresentação dispensa a âncora de fala nesse modo.
