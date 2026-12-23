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

## Escopo das skills

- **Compartilhado.** Character Studio mantém identidades, avatares e referências visuais. Os modos de biblioteca da Scene Studio servem à criação e à evolução de ambientes e assets sem roteiro. Consulte o Design System ativo e valide identidade, consistência e acessibilidade no contexto de uso.
- **Jornadas.** Journey Author, Process Designer, Workflow Designer, Story Director e o modo de composição narrativa da Scene Studio trabalham com roteiro, capítulos, cenas e validação do replay. A Process Designer fornece o mapa editorial usado no handoff da jornada.
- **Processos.** A futura autoria de definições formais, incluindo interpretação de fontes, consistência de papéis e artefatos e aderência de jornadas à versão do processo, depende do contrato formal. Reutilize a biblioteca e as capacidades visuais compartilhadas. Consulte a [integração de Process Studio](../tools/process_studio/README.md).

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

Para processos formais, a biblioteca ativa v2 e o [mapa de papéis versionado](../process-content/0.12/role-map.json) são a fonte para escolher personagens em novas jornadas. Consulte o registro real do destino; o kit histórico não deve ser atualizado por cópias de assets. Os 13 IDs de personagem incluem Segurança e SRE; o Agente de IA não corresponde a um papel formal.

## Jornadas orientadas pelo processo
O modo formal utiliza o [contrato de vínculo /2](../contracts/PROCESS_DRIVEN_JOURNEYS.md) a partir do catálogo versionado ativo. Process Designer seleciona o recorte; Story Director vincula beats; Journey Author valida e publica o arquivo lateral sem modificar o replay. Jornadas ilustrativas e livres continuam independentes. O piloto Jataí preserva divergências preexistentes explicitamente sinalizadas.

O player formal deriva o painel contextual (Atividade, Papéis, Artefatos) e o mapa sincronizado da versão oficial. O roteiro fornece somente vínculos, recorte e evidências; não replica o processo nem equipara passagem narrativa a conclusão.

A rastreabilidade deriva as instâncias, operações validadas, eventos complementares, atores e relações explícitas até o commit do replay. Não mantenha uma linha do tempo paralela; consulte o contrato /2.

### Organização do playbook por macroatividade

Na visão interativa, renderize diretamente título e descrição da macroatividade, sem agrupador Visão geral. Os contextos de atividades colaborativas ficam sempre visíveis junto da descrição, com ícone discreto, link para a macroatividade relacionada quando resolvida no catálogo e as âncoras originais, sem título colapsável. Aplicabilidade geral e Critérios de conclusão têm ícones lineares próprios, iniciam recolhidos e precedem Atividades. Mostre a contagem dos critérios a partir dos blocos da fonte. Numere as atividades pela ordem de leitura. Depois delas, apresente Papéis e responsabilidades, Artefatos, Habilitadores, Guias e técnicas, Riscos e controles e Diretrizes transversais no mesmo nível visual, sem o título intermediário Recursos da macroatividade, omitindo seções sem conteúdo e mantendo as divulgações recolhidas. Orientações de responsabilidade ficam recolhidas dentro de Papéis e responsabilidades; orientações sobre artefatos, dentro de Artefatos. Use título menor, ícone discreto, alinhamento com o conteúdo do grupo e preserve as âncoras, a expansão por busca e a navegação por teclado. Separe somente os grandes blocos com divisores. Remova os atalhos redundantes no início da macroatividade, sem remover âncoras, destinos de busca ou links contextuais. Cada card de atividade expandida mantém descrição seguida de Aplicabilidade, Orientações, Papéis envolvidos, Artefatos, Habilitadores e Guias e técnicas somente quando aplicáveis. Todos os títulos têm mesmo nível visual, alinhamento, ícones e recuo; sem divisores internos. Critérios locais só quando explicitamente declarados na fonte. Habilitadores (incluindo IA-assisted e Jataí, quando aplicáveis) e Guias e técnicas ficam em menus recolhíveis. Preserve responsabilidades contextualizadas e badges de operações previstas. A lista consolidada de Artefatos é única por ID e abre o histórico **previsto** de interações por atividade (inclusive contextos colaborativos); mantém o ícone, link para ficha, ações previstas sem exibir papéis informacionais (preservados no JSON) nem inferir fronteiras, ordem obrigatória, conclusão ou execução. A visão interativa não repete `fluxo_macro` como uma lista independente de Entradas e saídas; preserva a semântica no catálogo, os destinos de busca e a documentação completa. Mostre Critérios de conclusão em seção recolhível própria logo após Aplicabilidade, com ícone de checklist e contagem derivada; não invente critérios locais ausentes. Agrupe as orientações de habilitadores em uma seção Habilitadores, somente se houver conteúdo aplicável, preservando os links e âncoras de origem; não codifique nomes de habilitadores na interface. Não duplique conteúdo em novas fontes, não mude IDs/versões nem converta ações previstas em eventos observados nas jornadas. Valide todas as macroatividades, links, temas e regressões integradas de jornadas.

### Ordem didática de artefatos no Process Studio

- Na atividade, ordenar de forma estável pela primeira ação de maior precedência declarada para aquele artefato: Consultado → Criado → Atualizado → Validado → Publicado ou Concluído (mesma prioridade) → Ação não especificada/ação sem precedência conhecida. Se houver várias ações, usar a de menor posição nessa ordem e preservar todos os badges; empates mantêm a ordem do fluxo de origem.
- Na macroatividade, apresentar cada artefato uma única vez, pela primeira aparição na ordem de leitura das atividades (usando a ordenação acima para desempate). Depois, incluir os vínculos exclusivamente colaborativos na ordem dos contextos e os vínculos da macroatividade sem interação local ou colaborativa, preservando a ordem do catálogo para estes últimos. O detalhe do artefato continua na ordem de leitura das atividades e contextos.
- Essas são projeções de apresentação, não alteram o JSON formal, as condições, as operações, os papéis informacionais, a topologia nem o replay. Não inferir sequência obrigatória de execução, publicação ou conclusão a partir da posição. Validar listas e vínculos de todas as macroatividades/atividades e regressões das jornadas publicadas.

### Destaque contextual de navegação no Process Studio

Use o destaque transitório compartilhado do leitor ao saltar para atividades, papéis, artefatos, verbetes ou resultados de busca: iluminação suave com a cor de acento do tema ativo, respeitando o arredondamento existente, sem moldura sólida nem alteração de layout. O efeito desaparece após aproximadamente 2,8 segundos e reinicia em nova navegação; em movimento reduzido, mantenha indicação estática temporária. Preserve o foco semântico, o scroll, a busca textual e a abertura de detalhes. Diferencie a modalidade de interação: toque/clique não deve exibir a moldura global de foco (inclusive quando Safari considera foco programático como :focus-visible); teclado e campos de edição mantêm indicação de foco. Ao retomar o teclado, restaure a indicação imediatamente. Valide a navegação real e o foco calculado também em WebKit móvel, não apenas disparando o evento de iluminação. Não acrescente cores ou animações ao JSON formal, aos roteiros ou ao kit congelado. Valide temas claro/escuro, navegação repetida, acessibilidade e regressões das jornadas.

### Navegação inicial por perspectiva e referência

Mantenha Papéis e responsabilidades e Artefatos como os únicos cards ilustrados de Explore por perspectiva: dois cards de mesma largura, altura, proporção de imagem (20:11), tipografia, contador e chevron alinhados. Use ilustrações 3D Soft Glass coordenadas: equipe canônica e composição de documentos/tickets/fluxos na mesma paleta e iluminação; sem texto incorporado. Preserve a arte de papéis existente e use WebP versionado para a arte de artefatos. Referências do processo agrupa Glossário (contagem dinâmica de verbetes) e Documentação do processo em uma lista compacta com ícones lineares e chevrons. Não exiba o botão Como o processo flui no índice do mapa: a leitura didática está no guia FLSA quando disponível; a documentação formal mantém o fluxo operacional e suas regras. Abaixo dos dois cards, agrupe Habilitadores e Guias e técnicas em uma lista compacta de largura total, com uma borda externa compartilhada, divisor entre itens, ícones lineares sem fundo colorido ou gradiente, contadores e chevrons. Use a mesma superfície de Referências do processo nos dois temas. O guia abre página própria; Habilitadores mantém seu leitor contextual. Oculte destinos ausentes na versão. Não ofereça atalhos redundantes de Visão geral e Fluxo e regras. A Documentação do processo abre a página clássica própria (indice.html), com barra global, retorno explícito ao mapa, índice, busca, BPMN, exportações e preferência de tema compartilhada. Preserve rotas anteriores e leitores contextuais nas fichas e resultados; não abra a documentação completa em popup. Valide acesso direto, retorno ao mapa e persistência do tema em telas estreitas e largas. A diferenciação é semântica: perspectivas de atuação e de artefatos versus recursos de consulta. Preserve todos os destinos, diálogos, fallback sem JavaScript, contadores dinâmicos e temas claro/escuro; não mova dados no JSON formal. Verifique a simetria e o carregamento das imagens em mobile, a abertura do glossário, navegação por teclado e o build integrado das jornadas.

### Habilitadores estratégicos
Process Designer mantém o catálogo/relacionamentos da versão formal; Story Director e Journey Author registram `enablerIds` opcional exclusivamente para uso demonstrado no beat. Consulte o contrato de jornadas e `process-content/README.md`; preserve o replay, o escopo IA-assisted/Jataí, a natureza condicional e o modelo de fonte única.


## Onboarding compartilhado da plataforma

O tour é uma camada de apresentação, não uma atividade, evento ou beat. Use o motor ativo em `design-system/onboarding.js` e `design-system/onboarding.css`, com adaptadores independentes em `tools/journey_player/journey-onboarding.js` e `tools/process_studio/process-onboarding.js`. Preserve o snapshot do compilador e a chave de conclusão existente das jornadas; o processo possui chave própria. O botão Ajuda usa o mesmo ícone e posição na barra global, imediatamente antes de Configurações, em ambos os módulos; não o duplique na barra contextual da jornada. Ao evoluir menus, painéis ou seletores, revise as etapas, alvos e estados de prévia, mantendo ajuda para repetir, dispensa, foco restaurado, navegação por teclado, temas e mobile. O tour não deve criar eventos, alterar o cursor, mudar o JSON formal nem deixar histórico de navegação de demonstração. Use `skipTour` para QA não dedicado; execute também o teste específico do onboarding e as regressões de jornadas.

Consulte process-content/releases.json e o role-map.json da versão. Exemplos da 0.12 não definem regras para outras revisões.

### Relevância editorial por atividade e macroatividade

Consulte/atualize `process-content/relevance/<versão>.json` para a revisão exata do processo. Classifique cada vínculo de papel e artefato como principal ou secundário pelo propósito local, não apenas por RACI ou frequência. Priorize atores diretamente envolvidos e insumos/resultados definidores; preserve todos os demais no grupo “Outros” com contador e expansão local acessível. Nenhuma lista não vazia pode ficar sem principal. Não altere fontes formais publicadas, nem replique a classificação em beats ou sidecars de jornadas; relevância visual não muda responsabilidade, aplicabilidade ou rastreabilidade. Preserve a ordem em cada grupo, busca com expansão automática de ocorrências, leitura formal e galerias completas. Valide cobertura, ambos os temas, desktop/mobile, teclado e todas as jornadas.

### Consistência dos títulos e busca global

Na visão do mapa, Atividades, Papéis e Artefatos usam ícones lineares do mesmo tamanho e acento nos títulos das macroatividades. A busca global mantém tamanho intrínseco da lupa, layout flexível, filtros roláveis e área de resultados contida na janela nos dois temas. Preserve a versão dos assets no HTML; valide dimensões calculadas, abertura, filtros, fechamento e ícones nas versões publicadas em Chromium e WebKit (desktop/mobile). Não altere o JSON formal ou os roteiros para corrigir apresentação.

## Guide Author
[Skill candidata de guias e técnicas](soft-glass-guide-author/SKILL.md): autoria e revisão de Markdown versionado, metadados, evidências de origem e referências opcionais ao processo; não transfere regras normativas ao conteúdo didático.

### Navegação entre macroatividades

No painel do mapa, use a ordem do catálogo para Atividade anterior e Próxima atividade. A ordem de leitura não implica dependência de execução. O seletor inicia recolhido, inclusive ao retornar a uma estação. Liste todas as macroatividades, marque a atual e preserve sentido, tipo e condição de cada relação do grafo, incluindo retornos e habilitações. Sem relação direta, use o objetivo da macroatividade. Mantenha a rota documental disponível para referências internas sem repetir o link no rodapé. Verifique extremos, Escape, retorno de foco, temas e larguras.

### Leitura orientada à execução (#134)

Para revisões com responsabilidades por operação estruturadas e exceções operacionais, a projeção interativa prioriza objetivo, atividades e, em seguida, as seções recolhidas de aplicabilidade, critérios e recursos. Na atividade, manter descrição e aplicabilidade, executores das operações de resultado (ou de consulta quando não houver resultado/decisão), revisão e decisão contextualizadas e até três resultados destacados. Não confundir revisão, recomendação ou colaboração com execução; não alterar a classificação de relevância, que continua incluindo toda criação prevista. Um limite visual não altera o caráter principal de um artefato: todos os demais vínculos, consultas, orientações e recursos são acessíveis em Informações complementares. Preservar âncoras, expansão por pesquisa, tooltips, navegação e documentação clássica. A ordem histórica permanece para fontes sem a estrutura de exceções. Validar as sete macroatividades e 32 atividades da revisão 26.12.16, incluindo A.1 (consulta), I.3 (revisão), P.3 e R.4 (decisões), e validar aceite visual antes de publicar.

### Relevância, aplicabilidade e fluxo alternativo

Ao revisar versões com `excecoes_operacionais`, registre gatilho, responsabilidade, evidência e retorno em regra versionada. Valide a ocorrência fora dos inventários regulares, as referências de volta e a preservação dos controles. Nas subatividades, mostre apenas o papel, sem badges de atuação adicionais. No tooltip do próprio papel, reúna a responsabilidade, operações, explicação e condições, acessíveis por mouse, teclado e toque. Preserve os rótulos na ficha de responsabilidades por artefato e a navegação para a ficha. Em especial, preserve quem executa, quem colabora e quem tem autoridade para decidir em cada operação.

Todo artefato com ação Criar prevista deve ser principal na atividade e na macroatividade, mesmo quando a criação for condicional. Use schemaVersion 2 no perfil de relevância para novas revisões; perfis históricos v1 continuam legíveis. Priorize também insumos essenciais e resultados centrais atualizados, validados ou publicados. Condicional não significa secundário nem dispensa controle obrigatório. Diferencie criação se inexistente, atualização se impactado, consulta/reúso quando suficiente e validação quando houver avaliação efetiva; evite operação implícita. Preserve a condição específica em por_operacao, com responsabilidade e contexto. Classifique explicitamente cada ocorrência/operação no perfil versionado process-content/operation-flows/<versão>.json (normal ou alternativo); valide cobertura total. Condição, opcionalidade, reúso e relevância não definem fluxo alternativo. Reserve contorno tracejado + ícone de ramificação na cor da operação para desvios reais (Discovery simplificado, acionamento de Setup, correção/reteste). Operações normais mantêm o badge original, mesmo condicionais; clique/toque/teclado consulta condição e contexto da fonte, com foco restaurado. Se uma ação ocorrer em ambos os fluxos, exiba os dois badges e condições separadas. Use a mesma simbologia na atividade, inventário de macroatividade, ficha e operações previstas na jornada, nunca em eventos observados. Valide criação principal, cobertura e ambos os temas, desktop/mobile e jornadas sem reescrever referências versionadas.

### Aviso de consulta histórica
A interface do Process Studio usa o registro oficial para distinguir acesso direto de navegação deliberada, permite dispensar o alerta sem timeout e conserva a indicação de versão histórica no seletor. A mudança explícita para a vigente usa rotas e âncoras publicadas, ou o índice vigente como fallback. A versão de processo vinculada a cada jornada não muda.

## Política de CI e publicação

Use a política única em [docs/CI.md](../docs/CI.md) (na CI, `python tools/ci_pipeline.py plan`). O perfil é escolhido automaticamente por impacto, nunca por mensagem de commit ou pela vontade de pular testes. Preserve contratos, ambos os temas, desktop/mobile e o smoke de todas as jornadas e versões. Execute os grupos direcionados indicados pelo plano; diante de impacto desconhecido, motor, contrato, design system, versão nova ou alteração de CI, execute a regressão completa. A regressão completa também é noturna. Não confunda validação seletiva com aceite integral e informe o perfil e resultados efetivos. A publicação depende de todos os grupos selecionados aprovados; não recompile o artefato testado.

### Métodos sob habilitadores
Apresente métodos opcionais como BMAD dentro de IA-assisted conforme o [perfil editorial de métodos](../process-content/README.md#métodos-opcionais-de-habilitadores). Preserve a autoridade dos papéis humanos e os vínculos com a revisão, as atividades e os artefatos oficiais. Use fontes oficiais, contexto específico por atividade e a distinção entre apoio direto e complementar. Registre uso efetivo em cenas somente quando houver evidência narrativa. Valide acesso direto, retorno ao contexto de origem, foco, busca, documentação e leiaute nos dois temas e em desktop/mobile.
