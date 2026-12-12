# Scenario & Presentation Contract — mapeamento v1.0

A interface reage a estados, não executa diretamente comandos arbitrários do roteiro. O reducer recebe apenas os 18 tipos documentados. O adapter resolve quadros narrativos e o perfil visual. O relógio controla o progresso visual sem modificar o estado de negócio.

| Entrada | Estado / projeção | Comportamento na referência | Evolução prevista no Codex |
|---|---|---|---|
| Primeiro `beat` ou troca de `chapter` | Estado anterior ao cursor do quadro | Chapter Intro, fundo difuso, título, subtítulo, descrição e botão Continuar; quadro próprio | Manter navegação e parametrização |
| Troca de asset resolvida pelo perfil | Sem mutação de negócio | Crossfade de 600 ms | Preload e transição robusta |
| `beats[].speaker/text` | Falante ativo, texto, cursor | Balão com cauda SVG ancorada, avatar e chat | Fala fora de cena explícita, se projetada posteriormente |
| `issue.create` | Nova issue e nível derivado | Card surge na coluna inicial (ou posição final do grupo) | Animação de decomposição da biblioteca, se evento individual |
| `issue.move` | Stage/estado de destino | Transporte curvo e rearranjo dos cards vizinhos no mesmo quadro/nível | Preservar continuidade para múltiplos movimentos individuais |
| `initiative.cancel` | Iniciativa terminal | Remoção do quadro | Saída animada dedicada |
| `block.set`, `block.clear` | Flag e motivo | Destaque de card, detalhes e KPI | Toast/explicação contextual quando aplicável |
| `defect.find`, `defect.resolve` | Defeito ligado a história | Destaque, detalhes e indicador | Detalhes ricos sem criar card de defeito independente |
| `solution.propose`, `solution.decide`, `experiment.record` | Hipóteses, resultado e status | Inspeção no painel de soluções (metadados; nem todos os detalhes experimentais são exibidos) | Visualizador completo de hipóteses/experimentos |
| `evidence.record` | Evidências por critério | Detalhe da issue | Evidências navegáveis com documentos reais quando fornecidos |
| `artifact.create`, `artifact.review`, `artifact.revise` | Artefato, autor/revisor, status | Painel de metadados | Visualizador de documento completo se conteúdo fornecido |
| `gate.open`, `gate.decide` | Estado do gate | Inspeção do gate no painel; decisão roteirizada | Gate interativo no modo capacitação, com regras explícitas |
| `dialogue` | Log lógico do motor e ação | Não gera balão sozinho; usar `beat` | Possível adapter explícito futuro |
| `metric.observe` | Observação histórica de outcome | Painel de indicadores e nome de `metricLabels` | Gráfico analítico interativo conforme Component Studio |
| Mudança do estado de issues | Métricas derivadas | KPIs de WIP, concluídas, defeitos, ações IA com contagem e barra animadas | Dashboard e filtros completos |

## Contrato temporal
- `day`: tempo simulado de negócio, monotônico; `throughEvent`: cursor inclusivo resolvido para índice de eventos aplicados. O estado de abertura é o cursor do quadro anterior (ou zero no início).
- Intro e diálogo têm durações em milissegundos do perfil. Crossfade padrão 600 ms, com movimento reduzido sem transições elaboradas. A UI não soma os tempos de tela ao tempo simulado de negócio.
- O adapter gera um quadro `intro` quando o capítulo muda, inclusive retomadas. O motor não recebe esse quadro como evento. O estado de cada diálogo é o replay até seu cursor. O clock interpola entre o estado anterior e o atual; ao pausar, congela as animações narrativas, e ao retroceder, recompõe o estado. A navegação de etapa procura sua primeira entrada.
- Os eventos intermediários dentro de um grupo podem não ter animação própria. Para granularidade visual, escreva mais quadros, sem duplicar eventos. O renderer de referência não é um scheduler de eventos simultâneos arbitrários.

## Perfil de apresentação
`presentation.schema.json` define `contractVersion`, `id`, `introMs`, `dialogueMs`, `anchors` e `visualOverrides`.

`anchors[sceneId][role] = [x, y, faceX, faceY, faceWidth, faceHeight]` usa coordenadas normalizadas de 0 a 1 na imagem original: os dois primeiros números definem a ponta da cauda; os quatro restantes delimitam a área do rosto a evitar. O adapter valida as referências e bounds. O renderer converte para o viewport considerando object-fit, tenta evitar sobreposição e compartilha origem de escala entre balão e cauda. Não há detecção automática de rostos. A calibração exige verificação visual ao mudar imagens.

`visualOverrides[chapterId][speaker] = sceneId` resolve casos em que o personagem fala em etapa cuja imagem não o contém. Ex.: `implementation.architect -> architecture`. O capítulo lógico e seu Flight Level permanecem os mesmos. Não invente âncoras, não use outro personagem como fallback.

Os textos das etapas e falas pertencem ao cenário; estilos, assets, durações padrão e ancoragem pertencem ao perfil/renderer. O perfil não contém regras CPQD.

## Extensão visual v1.1 — Linked Issues
`solution.propose/decide` projeta a solução dentro da iniciativa, `issue.create/move` projeta filhos e status no pai (sem duplicar cards), `defect.find/resolve` projeta a subtarefa dentro do item FL1. Nenhum evento ou schema novo. O progresso do épico é derivado dos filhos FL1 fechados. Ver `design-system/LINKED_ISSUES.md`.

## v1.2 timing
Business event types and payloads remain unchanged. Event projections become visible at the beat's narrative trigger (default after the text reveal); all linked issue and KPI animations use the same virtual time. See `../motion-system/NARRATIVE_MOTION.md`.


## v1.5 — Adaptive Workflow
`issue.create` usa tipo e nível do perfil; `issue.move` anima diretamente da origem ao destino permitido. Mudanças no perfil não são eventos narrativos; requerem nova validação e replay. Os cinco eventos de ownership da v1.4 atualizam avatares e histórico sem mudar de coluna. Ver `WORKFLOW_CONTRACT.md`.
