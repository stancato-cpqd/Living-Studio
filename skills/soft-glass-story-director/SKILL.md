---
name: soft-glass-story-director
description: Roteirizar uma jornada Living Studio a partir de briefing, mapa de processo e decisão de workflow. Criar arco, capítulos, beats, falas, intenções de eventos, artefatos, decisões, indicadores e necessidades visuais com cursores coerentes e procedência. Usar na fase de história antes de cenas e compilação; não tratar roteiro editorial como cenário importável nem inventar eventos do reducer.
---
# Soft Glass Story Director

Contrato de colaboração `0.2`; kit de referência `v2.5.5`. Produzir roteiro editorial separado de `soft-glass.journey/1`.

## Entradas e saída

- Receber briefing, mapa da Process Designer e decisão da Workflow Designer, incluindo opção sem quadro. Validar cada handoff com `python scripts/validate_shared.py --handoff <arquivo>`; conferir também os artefatos referenciados, sua procedência e lacunas. Não copiar a etapa de processo para `chapter`, `scene` ou coluna.
- Ler `references/shared/SKILLS_CONTRACT.md`, manifesto, `HANDOFF_SCHEMA.json`, `kit-contracts/contracts/scenario.schema.json`, `EVENT_CATALOG.md` e `NARRATIVE_PROCESS_DECOUPLING.md`; executar `python scripts/validate_shared.py --check`.
- Entregar `story-outline.json` conforme `references/STORY_OUTLINE_SCHEMA.json` e handoff separado. Executar `python scripts/validate_story.py <story-outline.json> <handoff.json>`. Encaminhar papéis e necessidades de cena à Character Studio e Scene Studio. A Journey Author fará a conversão ao cenário e a compilação canônica.

## Procedimento

1. Formular objetivo dramático, mudança observável e arco por capítulos; dar a cada beat um falante, fala breve, propósito e uma referência opcional à etapa do processo. `chapterId`, `processStepId`, `sceneId`, `speakerId`, `actorId` e `eventId` representam coisas diferentes. Uma história sem processo ou quadro pode ter capítulos e beats.
2. Listar somente eventos de negócio suportados no schema do cenário. Para intenção sem tipo suportado, usar `type: null`, registrar a lacuna e não inventar evento executável. Separar diálogo visual do evento `dialogue` do reducer. Decisões que exigem pessoa continuam atribuídas a pessoa; agente pode propor e registrar rascunho quando o contrato permitir.
3. Ordenar eventos, atribuir IDs únicos e usar `throughEvent` inclusivo em beats: `null` antes do primeiro evento, ou ID do último evento aplicado até aquela fala. Repetição é permitida, recuo não; o último beat cobre todos os eventos. Eventos não usados ou não validados permanecem intenção editorial, nunca executáveis.
4. Registrar artefatos e indicadores como proposta com procedência. Distinguir observações (`metric.observe`) de métricas calculadas pelo motor; não fabricar valores como resultados reais. Identificar falantes/cenas/âncoras que requerem cadastro, sem declarar disponibilidade com base apenas no catálogo embarcado.
5. Validar estrutura e sequência, revisar coerência narrativa, repassar lacunas e decisões no handoff. Validação do outline não equivale a replay do reducer, compilação, importação ou aceite visual. Quando o roteiro for convertido para cenário, a Journey Author deve executar esses testes separadamente.

Não alterar schemas, reducer ou registro confiável para acomodar um enredo. Não apresentar processo ilustrativo como regra de negócio confirmada.

## Narração — contrato alvo 1.2
- Use `kind: narration` no beat editorial, sem `speakerId`; diálogo usa `kind: dialogue` (ou omitido) e exige `speakerId`. Preservar propósito, capítulo, cena e cursor. Narração contextualiza, explica conceitos, passagem de tempo ou síntese; não repete o diálogo nem inventa ator/evento. Pode acompanhar eventos atribuídos a atores reais. Manter até 240 caracteres; dividir trechos longos. Não converter em aviso ou personagem.
- Leia a narração em voz alta. Use frases curtas, explique o termo técnico no contexto e preserve a condição, a decisão e quem tem autoridade. Exemplo: “A equipe explora alternativas quando precisa decidir como resolver o problema.” Em revisões, compare o antes e o depois com o mesmo beat, cursor e vínculo formal.

## Recorte de processo formal

Receba da Process Designer o escopo, identidade e revisão exata; não modifique a definição e não recatalogue históricos. Use `contracts/PROCESS_DRIVEN_JOURNEYS.md` para vínculo /2, explicite papéis, operações e evidências; categorias de artefato e ticket são independentes. A narrativa não precisa mostrar todos os passos em sequência nem transformar toda operação prevista em evento. Condições e decisões são da fonte, não inventadas para preencher o enredo.

Use IDs de personagens da biblioteca e a associação visual opcional da revisão; não confunda personagem com papel, ator ou aprovador. Uma atividade representada não está automaticamente concluída. `enablerIds` e `guideIds` só quando referenciados na revisão/contexto e demonstrados; não adicionar eventos para preencher badges. Manter rastreabilidade por instância e cursor.

Na autoria dentro do repositório, consulte primeiro o catálogo ativo (`tools.process_studio.catalog.ProcessCatalog`), a revisão exata e os contratos em `contracts/`, a biblioteca `assets/v2/` e o design system ativo. As referências embarcadas do kit v2.5.5 e os comandos de pacote autônomo preservam o fluxo de jornada legado; não os use como fonte normativa de processo. Não copiar regras, IDs ou associações de outra família. Para detalhes de implementação/QA consulte `tools/process_studio/README.md`, `design-system/` e `docs/CI.md`; para regras contextuais de Desenvolver Software, consulte exclusivamente `docs/PROCESS_DESENVOLVER_SOFTWARE_CONTEXT.md` e a fonte versionada.
