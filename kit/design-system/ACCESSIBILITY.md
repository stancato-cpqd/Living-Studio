# Acessibilidade e desempenho
Meta: WCAG 2.2 AA; não alegar conformidade sem auditoria. Texto normal >=4.5:1, grande >=3:1, controles/indicadores essenciais >=3:1; validar contraste sobre acrílico e utilizar fundo opaco quando necessário. Não usar pastel como texto normal. Teclado, foco visível, ordem lógica, labels, skip link, landmarks e alvos preferencialmente >=44px. Ícones decorativos aria-hidden; botões somente ícone precisam de nome acessível. Estado não depende de cor.

Animações: respeitar prefers-reduced-motion e toggle explícito; nessa modalidade, reposicionamento imediato, sem paralaxe, idle, zoom ou contagem animada; conteúdo e navegação permanecem disponíveis. Sem flashes repetitivos. Pause interrompe narrativa e animações em curso quando houver reprodução. Fala completa disponível no chat, mesmo se balão for curto. Não forçar scroll se usuário estiver lendo histórico. Gráficos com números, legenda e equivalentes textuais. Modais devem gerir foco e Escape; evitar excesso de regiões live e anunciar eventos significativos.

Performance: animar transform/opacity; evitar animar blur, sombra extensa e propriedades que causam layout contínuo. Pré-carregar assets necessários, lazy load demais. Limitar paralaxe/loops e usar imagem estática como fallback. Testar desktop, mobile, teclado, reduced motion, zoom 200% e contraste antes de release.

O Playback Seek mantém input range nativo, teclado, foco visível e aria-valuetext. A camada visual não recebe eventos. Movimento reduzido desativa o deslocamento animado.

Gráficos interativos: fornecer exploração por mouse, toque e teclado, rótulos de período/valor/unidade, foco visível, resumo textual e saída por Escape.
