# Retirada das revisões experimentais — #218

Decisão do responsável: manter exclusivamente a revisão vigente de Desenvolver
Software (26.12.22), retirar 0.12 e 26.12.13–26.12.21 e arquivar a jornada fictícia
Reserva de salas, sem alterar o seu vínculo formal. A fonte original e a jornada
podem ser recuperadas do commit `220fff7530dcf0e4a42cb3b2ec21274b485a7b64`.
Os dados não são movidos para outra pasta publicada nem o histórico Git reescrito.

A publicação aceita um catálogo sem jornadas. A ausência é explícita; URLs das
revisões e jornadas retiradas deixam de existir (404), sem redirecionamento para
uma revisão que não corresponde à referência original. A jornada não é migrada
porque usa a atividade A.5 e um catálogo/replay que não existem na vigente.

## Compatibilidade e arquitetura

- Removidos: diretórios de versões antigas, perfis editoriais e de configuração
  exclusivos, registro singular de 0.12, perfis de experiência sem revisão e
  catálogos/replay FLSA sem vínculo ativo.
- Preservados: arquivos da revisão vigente, contratos genéricos de versão/replay,
  papéis, RACI, catálogos, aliases da revisão vigente, capacidade multiprocesso,
  publicação de sucessoras e comparação futura. O gate de integridade tem uma
  autorização estreita para retirar exatamente o registro experimental congelado;
  não libera exclusões normais.
- Regressões que exercitam as revisões experimentais materializam as fontes
  congeladas a partir do Git, em diretório temporário separado, nunca no
  artefato público. Os testes da publicação vigente usam as fontes ativas.
- A geração de HTML canônico continua sendo usada para exportações, projeções
  dinâmicas, links diretos e navegação atual. Não eliminar esses renderizadores
  antes de homologar o Explore dinâmico como padrão, inclusive URLs, busca,
  mapa 2D/3D, clássico, exportação e Create. A consolidação fica na #218.
- A compatibilidade do compilador/player e de versões de contratos é independente
  da retirada de conteúdo experimental. Não substituir regras do replay por
  aliases nem migrar vínculos automaticamente.

Medição local de tamanho da saída (sem bundle Create): aproximadamente 303 MiB
e 2.597 arquivos antes; 25 MiB e 387 arquivos depois (build de uma revisão,
catálogo sem jornadas). O tempo de CI deve ser medido no runner, incluindo setup
e regressões; estes números não são promessa de duração do gate.
