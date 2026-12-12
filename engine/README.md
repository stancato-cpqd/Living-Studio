# Engine — compiladores versionados

O contrato 1.0 continua compilado pelo snapshot imutável `5c8c8b14563a28debb5a5d414252a1e588889fe4`. A biblioteca `assets/v1/` e os contratos `contracts/v1/` são cópias exatas desse snapshot, preparadas para integração controlada. Não são ainda a fonte de renderização. Não editar v1 para substituir imagens de jornadas existentes.

A integração deve verificar igualdade da base v1 com o snapshot antes de copiar assets e contratos para a área temporária do compilador. Uma evolução visual deve receber versão própria e seleção explícita; não substituir silenciosamente a base v1. Perfis de apresentação, registros e catálogos estendidos do compilador também fazem parte da compatibilidade. O manifesto visual usa caminhos relativos à raiz `assets/v1/`, como `assets/characters/...`.

A apresentação ativa do site permanece em `tools/journey_player/` e `design-system/`. O próximo passo é centralizar a seleção de compiladores e adicionar testes de integridade, antes de habilitar novas versões de assets.
