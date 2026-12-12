# Skills do Living Studio

Estas seis skills organizam a criação de uma jornada a partir de uma ideia. A **Journey Author** conduz a conversa, reúne as entregas das demais e verifica se há condições de compilar e importar a jornada. As pastas aqui contêm **candidatas de projeto**; estar no repositório não significa que estejam instaladas no ChatGPT, aprovadas ou disponíveis no player.

## Por onde começar

No Codex com acesso a este repositório, peça: **“Leia `skills/soft-glass-journey-author/SKILL.md` e me ajude a criar uma jornada sobre [tema] para [público].”** Você pode começar só com uma ideia; a Journey Author aproveita as respostas ao longo da conversa e propõe o que faltar. Se quiser apenas revisar uma parte, diga qual etapa ou artefato quer trabalhar.

Quando estiverem instaladas e validadas no ambiente de destino, as skills poderão ser chamadas diretamente pelo nome. Até lá, siga as instruções nos arquivos do repositório e trate os resultados como candidatos.

| Skill | Quando entra | O que entrega | Instruções |
| --- | --- | --- | --- |
| **Journey Author** | Do briefing à integração e revisão | Briefing, coordenação, pacote e relatório de validação quando houver compilação real | [SKILL.md](soft-glass-journey-author/SKILL.md) |
| **Process Designer** | Quando a ideia precisa virar um caso compreensível | Caso, mapa de processo opcional, decisões, premissas e lacunas | [SKILL.md](soft-glass-process-designer/SKILL.md) |
| **Workflow Designer** | Quando é preciso decidir se um quadro aparece na jornada | Opção sem quadro ou perfil candidato com registros, níveis e transições | [SKILL.md](soft-glass-workflow-designer/SKILL.md) |
| **Story Director** | Depois do caso e da decisão sobre o quadro | Arco, capítulos, beats, falas, intenções de eventos e artefatos | [SKILL.md](soft-glass-story-director/SKILL.md) |
| **Character Studio** | Quando a história precisa de personagens ou variantes | Fichas, imagens e manifestos candidatos, conforme recursos disponíveis | [SKILL.md](soft-glass-character-studio/SKILL.md) |
| **Scene Studio** | Depois dos beats, junto ao planejamento de personagens | Ambientes, composição, enquadramentos, participantes e âncoras por cena | [SKILL.md](soft-glass-scene-studio/SKILL.md) |

O caminho usual é **ideia → caso/processo → workflow opcional → história → personagens e cenas → integração**. Há idas e voltas quando um asset, uma regra do motor ou uma decisão do usuário altera o roteiro. Uma história narrativa pode dispensar processo formal e quadro visível; isso deve ficar explícito na decisão editorial.

## O que verificar antes de usar um resultado

Cada skill registra as decisões, sua procedência e as lacunas em um **handoff** separado. A Journey Author confere esses handoffs e distingue três resultados:

1. **Rascunho editorial:** ideia estruturada, ainda sem promessa de reprodução.
2. **Pacote validado:** gerado pelo compilador canônico com referências que existem no registro do destino.
3. **Importação e aceite visual:** testes posteriores no player; passar no JSON Schema não os substitui.

Um perfil de workflow, personagem, variante ou cena novos dependem de cadastro confiável antes de serem usados por uma jornada importável. Expressões, poses e enquadramentos descritos editorialmente ainda não são ações dinâmicas do player.

Para o protocolo compartilhado, consulte [contrato de colaboração](../docs/SKILLS_CONTRACT.md), [schema de handoff](../docs/HANDOFF_SCHEMA.json) e [manifesto da base](../docs/CONTRACTS_MANIFEST.json). Para status e testes pendentes, consulte [checklist](../docs/SKILLS_CHECKLIST.md) e [backlog](../docs/BACKLOG.md). Os detalhes de entradas, arquivos e validação de cada etapa ficam nos `SKILL.md` da tabela.

## Interface e apresentação

Para decisões visuais novas, consulte o [design system ativo](../design-system/). As cópias do kit são referências históricas e não devem substituir as orientações atuais de UI/UX.

## Integração com o repositório ativo

A publicação usa [engine](../engine/README.md), `assets/v1/` e `contracts/v1/` verificados contra o snapshot do contrato 1.0. As cópias autocontidas das skills permanecem versionadas para instalação independente; não são a fonte de publicação. Ao trabalhar no repositório, consulte a biblioteca e os contratos da versão de destino. Não substitua arquivos v1 nem altere os hashes compartilhados para aprovar novas variantes. A evolução de poses e cenas exige versão e integração próprias.
