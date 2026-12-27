# Atualização v1.9.1 — Barra de processo e capítulo

Manter uma única barra superior para etapas formais. No modo desacoplado, o palco mostra capítulo narrativo independente; mudanças de etapa e ambiente não criam Chapter Intro. Etapa atual violeta, etapas visitadas lavanda (não conclusão formal), externas sem destaque ativo. Sem segunda navegação de capítulos. Ver `../contracts/NARRATIVE_PROCESS_DECOUPLING.md`.

# Action Chips

Ações sincronizadas com o commit aparecem como chips clicáveis no histórico da conversa. No palco, o balão exibe a fala e as mudanças de Jira e documentos aparecem na projeção da cena. Consulte `contracts/ACTION_CHIPS.md` e `QA-v1.9-ACTIONS.md`. A revisão integrada v1.9 continua pendente.

# Catálogo de componentes
Cada componente: estados default, hover, focus, selected, disabled quando aplicável; usar tokens e nomes acessíveis. O catálogo standalone demonstra um subconjunto funcional, não todos os componentes em produção.

| Família | Componente | Anatomia / comportamento |
|---|---|---|
| Shell | Sidebar / Topbar / Tabs | ícone 20, alvo 44, label/tooltip, aba ativa com pill violeta |
| Shell | Drawer / Modal | título, fechar, conteúdo, foco e retorno ao gatilho; glass ou sólido |
| Primitivos | Button / IconButton / Chip | radius 12, primário violeta, secundário branco, ghost, estado semântico textual |
| Primitivos | Input / Select / Toggle | label explícito, borda, foco, erro textual |
| Simulation | Stage | fundo e slots de personagens; z-order; uma fala ativa; anchor normalizado |
| Simulation | SpeechBubble | autor, fala, cauda, max 3–4 linhas antes de expandir; scale/translate/fade |
| Simulation | AcrylicChat | autor, avatar, texto, hora simulada, scroll auto condicional, histórico; sem composer no modo passivo |
| Simulation | JourneyTimeline | nós completos check, atual anel violeta, futuros neutros, gate/impedimento rotulado |
| Simulation | Playback | anterior/próximo/play/pause/reiniciar/seek; estado visível; velocidade exclusivamente em Configurações |
| Workflow | KanbanBoard / Column | seletor FL, coluna pastel, título, contagem, WIP opcional e scroll |
| Workflow | IssueCard | ID mono, título, tipo, responsável/estado; branco elevado; impedimento rotulado |
| Workflow | DragPreview / DropZone | sombra, inclinação, curva, alvo tracejado, reflow; animação não muda regras |
| Workflow | Gate / Blocked / WIP | motivo, critérios, ação humana; sem cor exclusiva |
| Workflow | DependencyConnector | relação explícita entre IDs e níveis; não cruzar linhas desnecessárias |
| Analytics | MetricTile | rótulo, valor/unidade, contexto, tendência opcional, trilha quando houver meta |
| Analytics | Gauge / LevelSelector | arco com valor textual e escala 1–5, não misturar seleção com resultado real |
| Analytics | Heatmap | células numeradas, legenda, headers, N/A neutro, alternativa tabular |
| Analytics | Trend / HorizontalBars | eixo, período, unidade, valor, legenda; linha suave e preenchimento leve |
| Assessment | Question / Answer / Evidence | pergunta, opções, N/A justificado, evidência, progresso e validação |
| Assessment | Result / Recommendation | score, cobertura, limitações, ações priorizadas |
| Process | MacroActivity / ActivityRow | ícone, título, descrição, entradas/saídas e expansão |
| Process | Artifact / Role / AI Capability | tipo, origem, responsável, descrição e estado de revisão |

O palco não exibe badge de dia simulado; a informação temporal permanece disponível nos dados e indicadores pertinentes.

## Contratos de composição
Um `eventId` identifica o evento narrativo; `actorId`, `sceneId`, `utterance`, `issueTransition`, `metricChanges` são opcionais e independentes. Um único estado de reprodução alimenta palco, chat, kanban e timeline. Cards usam IDs estáveis. Animações são projeções do estado, não fonte de verdade. As APIs completas serão definidas na etapa Simulation Engine.

### Playback Seek (0.1.3)
Trilho lavanda de 8 px, preenchimento violeta e marcador circular de 18 px. Range nativo com camada visual decorativa, foco visível e texto acessível indicando evento atual e total. Avanço/retorno/reset animados; manipulação direta imediata. A primeira posição é zero no trilho, embora o contador mostre 1/N.

## Contrato de movimento dos indicadores
KPI, gauge e progress bar preservam identidade ao atualizar dados. O número e a barra interpolam de forma coordenada; valores iguais não recebem movimento artificial. Em entrada, a barra revela o valor real. Em zero, trilho permanece vazio. Em manipulação direta, resposta imediata.

## Linked Issues (v1.1)
Ver `LINKED_ISSUES.md`: referências navegáveis a soluções, épicos, itens FL1 e defeitos, modos compacto/resumido/expandido e altura variável. Não duplicar cards nem contabilizar vínculos como WIP.

## Character Avatar (v1.3)
See [CHARACTER_AVATAR.md](CHARACTER_AVATAR.md). Shared avatar sizes, identity mapping and virtual-clock speaking halo.

## Ajuste v1.5.1
Cauda curta e suavizada: comprimento maximo 18 px desktop / 12 px mobile, margem facial 12/8 px. Ocultar quando nao houver espaco seguro. Testes em 30 falas por viewport.


## Incremento v1.6
Narrative Notice: painel acrílico sobre cena difusa, título, texto, detalhe opcional, ícone e CTA. Variantes context/orientation/concept/attention/reflection. Em telas estreitas, palco de 440 px com largura limitada ao container e card rolável quando necessário. Ver contrato.

## Artifact Viewer (v1.7)

Soft Glass modal reusing the existing accessible native dialog. Metadata header with actor avatars, current status, ticket and version selector; segmented Visualização / Markdown control with aria-pressed; scrollable read-only document surface; filename and selected version metadata. Source mode preserves whitespace and wraps long lines. Responsive at 390 px; the dialog can scroll. Entry points: event shortcut, linked artifact in issue details, artifact catalog. No automatic modal interruption. See contracts/ARTIFACT_VIEWER.md.

## Artifact Viewer / Mermaid figure (v1.7.1)

Superfície clara, borda lavanda, toolbar discreta com zoom e expansão. Diagrama em SVG inerte com scroll interno; a fonte Markdown permanece intacta. Erro de sintaxe usa diagnóstico e bloco de código. A versão do documento é definida pelo cursor da jornada.

## Journey Summary
Terminal acrylic card, four responsive metric tiles, observed outcomes, pending counts, restart and analytical detail actions. Use existing Soft Glass tokens and reduced-motion behavior. See `contracts/JOURNEY_SUMMARY.md`.

### Event emphasis / Auto-expand (v1.9)
No nível visível, um card existente que ganha um vínculo expande temporariamente durante a janela após o commit; respeita o modo global ao recolher. O contorno violeta destaca mudanças derivadas dos snapshots, não do texto da fala. Ambos são funções do tempo virtual e não acionam troca automática de nível. Movimento reduzido elimina a interpolação. Documentos associados também destacam o card e o atalho quando aplicável.

## v1.9.2
Consultar CINEMATIC_LAYOUT.md para overlay, Chapter Navigator e Contextual Metrics Bar.

## Advanced Roadmap (v1.9.4)
See `../contracts/ADVANCED_ROADMAP.md`: shared hierarchy/Gantt rows, sticky desktop table, local scroll, adjustable split, virtual-clock motion.


## Guided Onboarding

Spotlight de orientação da plataforma, separado de avisos narrativos. Consulte `GUIDED_ONBOARDING.md`.

## Action Priority (v1.9.11)
Featured: borda funcional, ícone e peso de texto maiores; normal: chip padrão; subtle: superfície neutra. No player publicado, os chips com detalhes clicáveis ficam no histórico e aparecem após o commit. Ver contracts/ACTION_CHIPS.md.


## v1.9.12 — Agrupamento e animação por prioridade
Criações de tickets na mesma fala, com mesmo executor e prioridade, formam um grupo clicável; cada ticket continua acessível individualmente. A entrada é derivada do relógio virtual: featured 420 ms (opacidade, deslocamento de 5 px e escala 0,96–1), normal 260 ms (opacidade e deslocamento de 2 px), subtle 180 ms (opacidade). Movimento reduzido usa o estado final. O palco reserva o espaço dos grupos antes do commit. A lista de detalhes permanece individual.

### Seletor de jornadas
     
O título da jornada é um botão que abre um diálogo nativo com pesquisa por título e descrição, sem distinção de acentos ou caixa. Reutiliza capas, gradientes, descrições e marca experimental do catálogo; a jornada atual é identificada por rótulo e `aria-current`. Duas colunas em desktop; painel inferior de uma coluna no celular, com scroll interno. O foco entra no diálogo e retorna ao título no fechamento (Escape ou botão). Ao selecionar outra jornada, a URL muda para o player correspondente; fechar sem trocar preserva o estado pausado. A entrada do site recupera a última jornada publicada ou a padrão. O compilador congelado permanece intacto.

### Cabeçalho da jornada

O título principal usa exclusivamente `scenario.title`; a descrição editorial opcional usa `scenario.description` em tamanho secundário. Não exibir versão, modo de autoria, rótulos de importação ou título genérico de processo no cabeçalho. O S da navegação mantém somente a identidade; a troca de jornada está no título. O título da aba usa Living Studio e o título da jornada.

### Telas do player publicado

Cena, Fluxo de trabalho e Indicadores são destinos da mesma navegação. Fluxo reúne Kanban e Plano. Indicadores reúne resultados até o cursor atual e acesso aos gráficos de evolução. A tela de cena mantém o processo, o palco e a timeline juntos. O menu ao lado do Play reúne velocidade e avanço automático. Trocar de tela preserva o cursor e pausa a reprodução.

### Scene Jira Overlay (candidato)

Projeção de `issue.move` habilitada em todas as jornadas publicadas, independente da tela de Fluxo de trabalho. Exibir apenas o card afetado e os rótulos reais de origem/destino, sem moldura externa; blur radial e movimento regido pelo relógio virtual. As transições de uma mesma fala dividem a janela de ações existente, sem prolongar a narrativa. Quando a atribuição e a movimentação consecutivas afetam o mesmo ticket na mesma fala, o card atualiza o responsável na coluna de origem e depois se desloca em uma única animação. Em movimento reduzido, mostrar o destino sem deslocamento. Reservar precedência para títulos, balões, conversa, avisos e âncoras faciais disponíveis; suprimir se não houver espaço seguro. Cenas sem âncoras exigem validação visual específica. A seleção FL do quadro não interfere na projeção. Não alterar eventos, estado, contratos congelados ou imagens. Além de movimentação, projetar criação, atualização real da descrição/vínculos, atribuição/remoção de responsável, impedimento/desbloqueio e criação de artefato associado a um ticket. Nos demais eventos, mostrar um único card central com ação e detalhe textual, sem colunas fictícias. Na atribuição, usar o mapeamento de avatares da jornada e alternar responsável anterior/novo; na atualização, sinalizar campos alterados e contagem de vínculos, sem reproduzir a descrição integral. Solicitações delegadas e eventos sem alteração efetiva não geram animação. Preservar a ordem dos eventos na mesma fala e o orçamento temporal existente. O controle editorial granular de ênfase permanece para o próximo incremento.


## Habilitadores estratégicos

Ícones outline reutilizáveis de 24×24 (sparkles violeta para IA-assisted, abelha âmbar para Jataí) seguem a mesma espessura de traço e têm contraste temático; não usar emoji. Títulos das orientações têm a mesma hierarquia, links com rótulo textual e espaçamentos consistentes. A terceira perspectiva é um card compacto de largura total, preservando a simetria dos demais. Destaque no mapa identifica vínculos formais e pode ser limpo; não representa progresso. Na jornada, chips opcionais de uso demonstrado não substituem o painel de aplicabilidade.

### Escala de janelas do Process Studio

Adote os tokens do Design System para diálogos compactos (480 px), intermediários (850 px) e expandidos (1100 px). Busca e galerias de papéis/habilitadores usam até 850 px; glossário até 820 px; fichas de papéis e habilitadores até 1050 px; leitor contextual de artefatos/referências em modal até 1100 px. Expansão e retração da galeria para ficha são centralizadas, com transição de largura (320 ms) somente enquanto aberta, sem trocar de diálogo; respeite `prefers-reduced-motion`. Telas estreitas mantêm a largura do viewport menos 28 px; scroll interno, foco, retorno ao gatilho, contexto da atividade, cabeçalho e fechamento por teclado permanecem funcionais. Preserve a leitura de artefatos no painel da macroatividade quando já aberto, e mantenha tooltips, seletores/configurações e diálogos próprios das jornadas compactos conforme suas regras. Valide geometria e transição em ambos os temas e desktop/mobile, com Chromium e WebKit, e regressão de todas as jornadas.

Exceção contextual do mapa: quando houver personagens de habilitadores, a galeria aberta pelo mapa e a ficha de um personagem selecionado usam gaveta lateral (até 35rem ou 52% do viewport) em desktop e inferior (largura integral, meia altura do viewport) abaixo de 840 px, para preservar o enquadramento dos personagens em movimento ou selecionados. A expansão explícita da ficha volta ao modal centralizado. As demais galerias e fichas preservam as dimensões padrão. A gaveta mantém foco, retorno ao gatilho, cabeçalho fixo, scroll interno, fechamento por teclado e ausência de overflow horizontal. A escala visual do robô pode ser menor que a da Jataí, mantendo o alvo interativo de pelo menos 44 px.
