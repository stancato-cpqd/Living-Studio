# Engine — compiladores versionados

O contrato 1.0 continua compilado pelo snapshot imutável `5c8c8b14563a28debb5a5d414252a1e588889fe4`. A biblioteca `assets/v1/` e os contratos `contracts/v1/` são cópias exatas desse snapshot, integradas pelo módulo `compiler.py`, que verifica igualdade byte a byte antes de copiá-las para a área temporária do compilador. Não editar v1 para substituir imagens de jornadas existentes.

A integração verifica igualdade da base v1 com o snapshot antes de copiar assets e contratos para a área temporária do compilador. Uma evolução visual deve receber versão própria e seleção explícita; não substituir silenciosamente a base v1. Perfis de apresentação, registros e catálogos estendidos do compilador também fazem parte da compatibilidade. O manifesto visual usa caminhos relativos à raiz `assets/v1/`, como `assets/characters/...`.

O módulo de jornadas em `tools/journey_player/` usa o compilador e compõe a apresentação com o `design-system/`. A seleção de compiladores está centralizada em `compiler.py`. A validação de regressão é executada pelo workflow de publicação.

O contrato [1.1](../contracts/JIRA_DELEGATION.md) é selecionado explicitamente pelo
pacote. O build verifica a mesma base e prepara uma cópia separada com o schema e
as mudanças versionadas de `v1_1/`. O contrato 1.0 continua usando a revisão original.

O contrato [1.2](../contracts/NARRATOR.md) aplica o overlay 1.1 e um overlay adicional para beats de narração; mantém o reducer 1.1 e não altera os snapshots legados.

Todos os compiladores autorizados aplicam uma adaptação local que serializa em
POSIX os caminhos temporários de documentos de artefato antes da validação
interna. Isso preserva o contrato de caminhos relativos com `/` também em
Windows; os snapshots e schemas versionados permanecem imutáveis.

## Elenco compartilhado adicional

A seleção explícita por IDs de personagem em `speaker`, `actorAvatars` e participantes/eventos de um cenário disponibiliza as novas identidades v2 na área temporária validada do compilador. A seleção não modifica a base v1 nem o contrato. Jornadas sem novos IDs usam a cópia original; cada seleção tem diretório temporário independente. O manifesto confiável é o de `assets/v2/`, nunca caminhos de assets informados pelo pacote.
