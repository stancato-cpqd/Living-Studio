# Conversa flutuante no catálogo de jornadas

## Decisão

Na versão publicada pelo catálogo, a cena usa uma coluna de largura total. A
conversa começa recolhida e pode ser aberta pelo botão no canto superior direito
da cena. O painel translúcido mantém o histórico e as ações da conversa. Sua
posição é escolhida a partir do espaço disponível ao redor do balão e da cauda
da fala atual. No passo da conversa, o tour destaca o botão, abre o painel
temporariamente e restaura o estado anterior ao sair do passo.

## Compatibilidade

A compilação e validação das jornadas continuam usando o commit fixado para o
contrato de eventos 1.0. A apresentação é aplicada ao HTML do catálogo depois
da compilação. Os JSONs das jornadas, o reducer, o relógio e os arquivos
congelados do kit permanecem na revisão anterior. Remover a aplicação da
apresentação em `tools/build_journey_site.py` restaura o player de duas colunas.

## Verificação

A referência anterior exibia a conversa ao lado da cena em telas largas e
abaixo em telas estreitas. O teste em `tools/journey_player/test_conversation.py`
exercita as duas jornadas publicadas em quatro larguras, verifica as transições
do tour, o teclado e confere três instantes de cada fala com o painel aberto.
O teste é executado no HTML gerado pelo fluxo de publicação.
