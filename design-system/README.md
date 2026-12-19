# Design system ativo

Fonte oficial de UI/UX do Living Studio. Base histórica: `../archive/kit-v2.5.5/design-system/` (0.1.3). Consulte [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md), [COMPONENTS.md](COMPONENTS.md), [ACCESSIBILITY.md](ACCESSIBILITY.md), [CHANGELOG.md](CHANGELOG.md). O catálogo e o player usam os tokens ativos na publicação. Novas páginas da plataforma podem compartilhar `tokens.css`, `themes.css` e `theme.js`. Carregue `theme.js` cedo para aplicar a preferência persistida em `living-studio.appearance`. A ação de configurações chama `SGTheme.open()` após a montagem do documento. Use as folhas do player, seletor de jornadas e narrador nos respectivos componentes.

O motor ativo de onboarding (`onboarding.js` e `onboarding.css`) é compartilhado por Process Studio e Journey Studio. Consulte [GUIDED_ONBOARDING.md](GUIDED_ONBOARDING.md).
