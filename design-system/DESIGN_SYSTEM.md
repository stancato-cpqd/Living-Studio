# Soft Glass — Interactive 3D Experience
## Princípios
Soft UI + glassmorphism + Bento editorial + personagens 3D cinematográficos + organic motion. Uma ação visual focal de cada vez. Interface clara, lavanda, sofisticada e lúdica sem aparência infantil. As referências aprovadas governam a composição; placeholders sem texto das imagens não devem ser reproduzidos como conteúdo final.

## Foundations
Tokens em DESIGN_TOKENS.json e tokens.css: canvas #F3F2FA, superfícies #FCFBFF, violeta de ação #7951CB, acento #9271E8, texto #302D48, secundário #666780. Paleta pastel para agrupamentos; estados semânticos usam texto escuro, ícone e rótulo. Não confundir cor de papel, tipo de issue, maturidade ou estado de processo. Plus Jakarta Sans 32/24/18/14/13/12 px; JetBrains Mono para IDs; fallback system-ui. Espaçamento 4 px; card 20 px, painel 24 px, balão 28 px, shell 32 px. Sombras lavanda leves; acrílico branco 65%, blur 28 px, borda branca; fallback opaco. Grid 12 colunas, gap 16 px, sidebar compacta 76 px.

## Hierarquia
Primário: acontecimento no palco. Secundário: chat contextual e trabalho em movimento. Terciário: métricas, navegação e detalhes. Em analytics, a matriz e os indicadores são primários. Mostrar detalhes por drawer/expansão; não replicar todos os indicadores no cabeçalho. Ícones outline com traço consistente 1.75–2 px, tamanhos 16/20/24 px; usar Lucide na produção.

## Estados
Default, hover, active, focus-visible, selected, disabled, loading, empty, error, blocked, pending approval. Interações precisam de feedback e rótulo. Não usar cor isoladamente. Skeleton só durante carregamento real. Templates em PAGE_TEMPLATES.md, anatomia em COMPONENTS.md, movimento em motion-system/MOTION_SYSTEM.md.

## Escopo do domínio
Jornada ilustrativa: Triagem → Discovery → Definição → Refinamento → Implementação → Testes → Entrega → Outcomes. Não tratar essa jornada como BPMN formal. FL3 estratégico (iniciativas), FL2 tático (épicos), FL1 operacional (histórias/tarefas/falhas); colunas configuráveis. AI-Assisted mantém decisão e orquestração humanas. Os níveis de maturidade são proposta, não medição validada.

## Aparência e governança (0.2.0)
Esta pasta é a fonte ativa para catálogo, player e agentes. O kit histórico permanece imutável. Use tokens semânticos, preserve assets e geometria das cenas, valide contraste, foco, onboarding e ambas as jornadas em ambos os temas. Preferência global claro/escuro/sistema, armazenada no navegador. Mudanças visuais compatíveis usam versão minor; correções patch; incompatibilidades major. Não versionar o contrato de eventos por mudanças visuais.

## Navegação global

A barra compartilhada é gerada por `tools/studio_navigation.py` e usa
`studio_navigation.css`. Mostra **Processos** e **Jornadas** com a seção ativa;
as configurações de aparência (Claro, Escuro, Sistema) usam a preferência
`living-studio.appearance` em ambos os módulos. Links relativos preservam o
prefixo do Pages. Controles específicos permanecem no contexto: reprodução
na jornada, zoom/animação no mapa, e acesso a visão geral, fluxo/regras e
documentação no índice lateral de Processos. O tema claro do playbook
preserva as ilustrações e ajusta as superfícies, rótulos e interações.
