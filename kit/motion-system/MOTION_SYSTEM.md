# Organic Motion System
Movimento é linguagem narrativa, não decoração. Um foco de atenção por vez; outros elementos ficam estáveis. Física com antecipação, arcos, follow-through, stagger e continuidade de identidade. Durações propostas em MOTION_TOKENS.json; presets spring em physics-presets.ts. O catálogo usa Web Animations API/CSS, sem dependências. Na produção, Motion/GSAP são opções, não exigência.

## Balões e chat
Entrada ancorada no personagem: opacity 0→1, scale .78→1.035→1, translateY 10→0, 350–450 ms. Saída 250 ms com scale .8 e fade; não remover antes de concluir salvo seek/reduced motion. Uma fala ativa, texto completo no chat. Mensagem desliza 12px e ganha opacidade em 200–350 ms; scroll só se usuário estiver próximo do fim.

## Kanban
1 antecipar e reservar destino; 2 elevar 12–24px, scale 1.05, sombra; 3 percorrer arco com rotação até ±5°, velocidade desacelera no destino; 4 overshoot leve 4px; 5 acomodar e liberar. ~1000ms a 1×, proporcional à distância, máximo ajustável. Reflow dos vizinhos via FLIP ou layout animation. O protótipo demonstra arco e acomodação; reflow integral com múltiplos cards fica para Component Studio. Nunca mover para estado proibido: retrabalho dentro da coluna quando política não permite retorno. Se viewport mudar, recomputar ou cancelar e sincronizar.

## Métricas e navegação
Contagem numérica 800ms, barra/gauge ease-out, heatmap stagger 55ms, trend draw-in, check de aprovação 450ms, timeline transição 400ms, drawer 280ms. Evitar falsa variação de dados: animar valores realmente alterados; na entrada de uma aba, revelar o valor atual a partir de zero sem alterar a fonte de dados. Unidade preservada. Seleção e hover 100–180ms. Cena fade 800ms, sem zoom obrigatório.

## Personagens (contrato futuro)
Idle 4–8s, blink irregular, speaking/gestos, listening, thinking, working, reviewing, concerned, celebrating, moving. IA: flutuação e expressão, processing com pulsação discreta. Transições alinhadas entre poses; sem loops durante pausa quando vinculados à narrativa. Lábios sincronizados apenas quando houver asset/áudio adequado.

## Coreografia e controle
Motor publica evento → ator ativo + balão/chat → movimento de issue quando houver → métricas derivadas → próximo evento. A lógica não espera a animação para validar regras. Playback com relógio virtual, cancelamento em reset/seek, estado reconstituível por replay e velocidade escalada. Reduced motion aplica estado final imediatamente. O laboratório v0.1 demonstra os movimentos isolados e uma sequência curta; não é motor definitivo.

## Coreografia de entrada — v0.1.1
Cada aba possui uma entrada suave, repetida ao revisitar a tela ou acionar Rever entrada. Analytics: KPIs com stagger 65ms e contagem de 800ms; matriz em onda diagonal de 55ms; linha desenhada em 1000ms, área revelada e pontos sequenciais; recomendações após 550ms. Diagnóstico: balão com entrada elástica, gauge e número em 850ms, barras com stagger 75ms. Componentes, referências, tokens, playground e checklist recebem revelação sequencial. As animações são independentes do relógio do simulador e canceladas ao sair da aba ou ativar movimento reduzido; os dados finais são restaurados imediatamente. Sem loops decorativos nos gráficos.

## Controle de posição do simulador (0.1.3)
- Trilho pastel de 8 px, marcador circular de 18 px; preenchimento e marcador compartilham a posição normalizada do evento (0 a N−1).
- Avanço, retorno e reset: 550 ms em 1×, duração ajustada à velocidade com piso de 160 ms; ease-out cubic-bezier(.22,1,.36,1).
- Entrada/reentrada: trilho 350 ms, marcador 450 ms; preenchimento e deslocamento 650 ms quando a posição não é inicial.
- Arraste direto e teclado: resposta imediata, sem atraso artificial. Ao ativar movimento reduzido, cancelar animações e restaurar posição final. Interromper/reorientar a partir da posição visual corrente.
- O controle nativo range continua responsável pela interação e acessibilidade; a camada visual é decorativa e não altera o relógio do motor.

## Cobertura transversal (v0.1.3)
Todos os indicadores devem animar na entrada/reentrada e em alterações programáticas. Não recriar o DOM dos KPIs ao mudar eventos: manter identidade, interpolar número e preenchimento a partir do estado visual atual, cancelar a animação anterior e consolidar o valor alvo. Usar 800 ms / velocidade (mínimo 200 ms), zero em manipulação direta ou movimento reduzido. Valores iguais permanecem estáveis. Timeline, WIP, ator ativo e contador dão feedback somente quando mudam. Gauge, barras e números usam a mesma política. Navegação, replay e modo reduzido cancelam animações concorrentes e preservam estado final. Botões têm compressão discreta e retorno; efeitos de hover não alteram layout. Entradas de palco, chat, colunas e cards são escalonadas; referências estáticas recebem apenas entrada do container.

### Inspeção de dados (v0.2.1)
Tooltip e linha-guia com fade de 160 ms; rastreamento de posição imediato, sem atraso artificial. O destaque e o valor seguem o ponto interpolado durante mudança de snapshot. Movimento reduzido elimina o fade, não a funcionalidade.

## v0.3 — coreografia compartilhada
Contrato implementado em `motion-lab/clock.js` e `motion-lab/MOTION_PLAYGROUND.md`: tracks puras em função do tempo virtual; pause congela o frame; mudança de rate mantém a posição; seek reconstitui os canais. Inspector permite comparar presets e parâmetros com cena pausada. O experimento Hermite demonstra continuidade de posição e tangente estimada; não altera políticas de Jira.

## Linked Issues v1.1
Usar o relógio compartilhado para interpolar altura e posições do Kanban (900 ms), entrada escalonada de vínculos (500 ms, intervalo 45 ms), mudança de cor e progresso de itens fechados. Estado anterior e atual vêm do replay. Movimento reduzido resolve imediatamente. Alteração manual do modo é instantânea na referência; animação dedicada de saída e expansão de modo são evoluções.

## Narrative Motion v1.2
See [NARRATIVE_MOTION.md](NARRATIVE_MOTION.md) for variable frame timing, typewriter, punctuation, reveal shortcut and event scheduling.

## v1.3 speaking halo
The shared avatar halo uses a 1500 ms virtual-time sinusoidal cycle during text revelation. It is frozen on pause and removed on completion, reduced motion and chapter opening. No independent CSS animation clock.

## Action priority (v1.9.11)
Prioridade visual não altera o relógio ou o momento de commit. Os chips preservam a entrada sincronizada existente, inclusive no modo manual. Espaço reservado antes da exibição.


## v1.9.12 — Agrupamento e animação por prioridade
Criações de tickets na mesma fala, com mesmo executor e prioridade, formam um grupo clicável; cada ticket continua acessível individualmente. A entrada é derivada do relógio virtual: featured 420 ms (opacidade, deslocamento de 5 px e escala 0,96–1), normal 260 ms (opacidade e deslocamento de 2 px), subtle 180 ms (opacidade). Movimento reduzido usa o estado final. O palco reserva o espaço dos grupos antes do commit. A lista de detalhes permanece individual.
