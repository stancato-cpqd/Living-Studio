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

## Elenco de processos formais
- Resolva papel formal e versão pelo `process-content/<versão>/role-map.json` da raiz do repositório, selecione identidade existente no manifesto v2 e preserve IDs de personagens no roteiro. Em Desenvolver Software v0.12, SEG → `security-specialist`, IMP → `sre`, REV → `architect`, REL → `devops`, DEV → `frontend` ou `backend`. A IA não é papel formal nem substitui autoridade humana. Não converta a associação visual em responsabilidade normativa.


## Ciclo de vida dos artefatos do processo formal
- Para uma história vinculada a uma versão formal, confira ações previstas no catálogo e a origem de cada artefato. Em Desenvolver Software v0.12 a Ideia vem de fora e é consultada; a Iniciativa nasce em D.1. Não invente ações ou eventos de atualização, validação, consulta ou publicação como consequência automática de criar. Narre ações distintas de fato e respeite condições e autoridade. Preserve o contrato do replay e registre divergências de jornadas existentes sem reescrevê-las automaticamente.

## Beats orientados por processo formal
Ao receber `process.formalReference`, use `processActivityId`, `formalRoleId` e `artifactIds` em cada beat editorial; use null para contexto externo ou IA/narrador conforme o campo e explique lacunas. O capítulo não determina a atividade: preserve mudanças, paralelos e retornos entre beats. Planeje instâncias concretas, ações evidenciadas por eventos e responsáveis, separando documentos contextuais e ações previstas. Encaminhe à Journey Author o sidecar /2 (IDs finais após conversão, eventos no intervalo do cursor, escopo e justificativas) conforme `contracts/PROCESS_DRIVEN_JOURNEYS.md`. Para novas jornadas, não declare exceções para forçar publicação; revise a narrativa quando houver divergência. Não associe uma aprovação de plano à validação de resultados.

## Visualização contextual do processo na jornada
O painel contextual e o mapa acompanham o cursor real; vincule cada beat à atividade realmente representada, inclusive retornos, e explicite limites do recorte (por exemplo, planejar um experimento não é executar ou validar resultado). Não escreva cópias de descrições formais no roteiro. Consulte `contracts/PROCESS_DRIVEN_JOURNEYS.md`.

## Rastreabilidade de artefatos na jornada
Use IDs estáveis nas instâncias e vínculos explícitos nos eventos validados; cada ação observada pertence ao intervalo real de cursor do beat e ao ator do evento (não ao locutor). Separe solicitação e execução delegada, preserve decisão explícita e classifique documentos auxiliares com motivo. Não escreva uma linha do tempo manual nem eventos fictícios para preencher o processo. Consulte `contracts/PROCESS_DRIVEN_JOURNEYS.md`.

### Organização do playbook por macroatividade

Na visão interativa, renderize objetivo, aplicabilidade geral (incluindo colaboração transversal), Critérios de conclusão e Habilitadores antes de Atividades, seguidos por Papéis e responsabilidades, Artefatos e Orientações e referências. Remova os atalhos redundantes no início da macroatividade, sem remover âncoras, destinos de busca ou links contextuais. Cada atividade mantém descrição, aplicabilidade específica, critérios de conclusão quando explicitamente declarados na fonte e Habilitadores aplicáveis (IA-assisted, Jataí e futuras extensões do catálogo), papéis com responsabilidades contextualizadas derivadas das operações e artefatos com badges previstos. A lista consolidada de Artefatos é única por ID e abre o histórico **previsto** de interações por atividade (inclusive contextos colaborativos); mantém o ícone, link para ficha, ações e papéis informacionais sem inferir fronteiras, ordem obrigatória, conclusão ou execução. A visão interativa não repete `fluxo_macro` como uma lista independente de Entradas e saídas; preserva a semântica no catálogo, os destinos de busca e a documentação completa. Mostre Critérios de conclusão em seção própria logo após Aplicabilidade, com ícone de checklist e destaque discreto; não invente critérios locais ausentes. Agrupe as orientações de habilitadores em uma seção Habilitadores, somente se houver conteúdo aplicável, preservando os links e âncoras de origem; não codifique nomes de habilitadores na interface. Não duplique conteúdo em novas fontes, não mude IDs/versões nem converta ações previstas em eventos observados nas jornadas. Valide todas as macroatividades, links, temas e regressões integradas de jornadas.

### Ordem didática de artefatos no Process Studio

- Na atividade, ordenar de forma estável pela primeira ação de maior precedência declarada para aquele artefato: Consultado → Criado → Atualizado → Validado → Publicado ou Concluído (mesma prioridade) → Ação não especificada/ação sem precedência conhecida. Se houver várias ações, usar a de menor posição nessa ordem e preservar todos os badges; empates mantêm a ordem do fluxo de origem.
- Na macroatividade, apresentar cada artefato uma única vez, pela primeira aparição na ordem de leitura das atividades (usando a ordenação acima para desempate). Depois, incluir os vínculos exclusivamente colaborativos na ordem dos contextos e os vínculos da macroatividade sem interação local ou colaborativa, preservando a ordem do catálogo para estes últimos. O detalhe do artefato continua na ordem de leitura das atividades e contextos.
- Essas são projeções de apresentação, não alteram o JSON formal, as condições, as operações, os papéis informacionais, a topologia nem o replay. Não inferir sequência obrigatória de execução, publicação ou conclusão a partir da posição. Validar listas e vínculos de todas as macroatividades/atividades e regressões das jornadas publicadas.

## Habilitadores estratégicos do processo

- Para a versão formal, leia o JSON e a extensão versionada `enablers.json` ao lado da fonte. IA-assisted e Jataí são os dois pilares estratégicos de Desenvolver Software v0.12; o IDP não é um terceiro habilitador neste recorte. Não transforme a lista em catálogo de ferramentas.
- O adaptador extrai as orientações IA-assisted dos blocos formais, preservando texto e âncoras. A extensão contém fichas, orientação por ID de macroatividade e orientações complementares de Jataí por ID de atividade. Não copie orientações IA das atividades nem mantenha listas inversas manualmente. Valide todos os IDs, versão e conteúdo não vazio. Considere todas as atividades e inclua Jataí apenas quando aplicável; não presuma funcionalidades, obrigações ou ganhos numéricos não comprovados.
- Process Studio: Habilitadores integra Explore por perspectiva; ficha de cada habilitador mostra propósito, capacidades, benefícios esperados, orientações, indicadores candidatos e vínculos agrupados na ordem do processo. Atividade ↔ habilitador funciona nos dois sentidos, também no leitor formal, busca e glossário. Ícones outline: sparkles violeta e abelha âmbar; hierarquia e contraste equivalentes nos temas claro/escuro. No mapa, destaque somente relacionamentos derivados.
- Jornada vinculada ao processo: use `enablerIds` opcional no lado editorial e no beat do sidecar /2 somente quando o uso for demonstrado na narrativa. Valide que o ID está declarado na atividade daquela versão. A ficha da atividade mostra aplicabilidade; a barra mostra uso efetivo demonstrado no momento (não conclusão). Jataí como produto em evolução não é evidência de reúso da plataforma. Não adicione eventos fictícios nem altere o replay existente para preencher o campo. Consulte `contracts/PROCESS_DRIVEN_JOURNEYS.md`.
- Teste navegação em ambos os sentidos, seção ausente quando não aplicável, busca, links da documentação formal, os dois temas e mobile; valide sidecars e todas as jornadas no build integrado.

## Versão formal do processo

Consulte process-content/releases.json. Preserve processId e processVersion no handoff formal e no vínculo da jornada. Resolva fontes na pasta da versão. Registre lacunas sem usar a vigente como substituta de um vínculo existente. Confira cada beat, autoridade, operação e habilitador. Nunca transfira exceções do piloto para uma nova versão ou jornada.

### Processos com grafo de execução versionado
Consulte o contrato `PROCESS_DRIVEN_JOURNEYS.md` e a fonte da revisão exata. Separe sequência, retorno, habilitação, acionamento e consolidação; agregações de apresentação não são atividades nem beats. Preserve jornadas legadas sem recatalogar papéis. Para Desenvolver Software 26.12.13, entendimento e decisão são essenciais com Discovery proporcional; Setup compartilhado é acionado apenas por lacuna; QA define a estratégia e execução de validação pode ser atribuída a profissional competente/autorizado (cliente em V.4 quando pertinente); GF autoriza a release de itens selecionados, distinta de validação de item e implantação. Épico fechado por entrega integral do software, não implantação. Não invente tickets, evidências, novas releases, conclusão ou reexecução de Setup para preencher uma narrativa.

## Guias e técnicas do processo
Preserve a versão formal exata. Consulte o catálogo `guides.json` quando existente; a aplicabilidade vem dos IDs `guias` nas atividades. Guias são material didático opcional, não novos passos, responsabilidades, eventos ou provas de execução. Encaminhe autoria/revisão à skill Guide Author. Em sidecars de jornada /2, `guideIds` opcionais só podem referenciar guias da atividade e versão selecionadas; não os adicione às jornadas históricas automaticamente. Verifique navegação, links, temas e mobile em mudanças que afetem apresentação.

### Operações previstas e condições

Leia a versão formal exata, inclusive por_operacao. Artefatos criados previstos são principais ainda que condicionais; a condição deve ser respeitada no roteiro e não prova execução. Renderize contorno tracejado e ícone de ramificação somente em operações previstas explicitamente classificadas como fluxo alternativo no perfil versionado operation-flows. Operações normais, mesmo condicionais, mantêm o badge padrão e acesso à condição da fonte; preserve badges de eventos observados sem essa simbologia. Não replique condições nos beats nem migre automaticamente jornadas históricas.

## Política de CI e publicação

Use a política única em [docs/CI.md](../../docs/CI.md) (na CI, `python tools/ci_pipeline.py plan`). O perfil é escolhido automaticamente por impacto, nunca por mensagem de commit ou pela vontade de pular testes. Preserve contratos, ambos os temas, desktop/mobile e o smoke de todas as jornadas e versões. Execute os grupos direcionados indicados pelo plano; diante de impacto desconhecido, motor, contrato, design system, versão nova ou alteração de CI, execute a regressão completa. A regressão completa também é noturna. Não confunda validação seletiva com aceite integral e informe o perfil e resultados efetivos. A publicação depende de todos os grupos selecionados aprovados; não recompile o artefato testado.

### Métodos sob habilitadores
Consulte o perfil editorial `process-content/enabler-methods/<versão>.json`, quando existente, para apresentar métodos opcionais como BMAD dentro de IA-assisted. O método não é novo pilar nem novo `enablerId`; preserve contexto, fontes e autoridade humana. Não atribua uso efetivo de BMAD a cenas sem evidência narrativa nem altere jornadas ou revisões históricas. Valide os links bidirecionais, busca, documentação, temas e dispositivos.
