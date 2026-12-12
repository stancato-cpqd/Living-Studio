# Action Chips — v1.9 (incremento)

Projeção exclusivamente visual dos eventos já registrados no reducer. Nenhum novo evento de negócio é necessário; a configuração visual opcional `actionPresentation` permite controlar prioridades. Para cada fala, derive o intervalo de eventos entre o cursor anterior e `throughEvent`, excluindo `dialogue`. Não use o estado final para descrever uma transição histórica: consulte os snapshots imediatamente antes e depois do evento. A identidade é `event.actor.id`, com mapeamento visual opcional em `actorAvatars`. Se o executor divergir do falante, explicite no chip.

- Palco: até dois chips compactos em desktop, um até 480 px e contador +N; o contador abre todas as ações daquele quadro.
- Histórico: lista completa, com executor e detalhes, incluindo origem e destino de transições.
- Os chips aparecem somente no ponto de commit da fala, sincronizados com o estado; a opacidade deriva do relógio virtual (180 ms, instantânea com movimento reduzido).
- Retrocesso antes do commit remove os chips atuais. Saltos e revisitas recompõem o histórico.
- Clique em ticket, defeito, solução ou documento abre o visualizador de detalhes existente, no estado do cursor atual; o chip conserva o contexto histórico. Gates e outcomes abrem seus painéis.
- Não altere o workflow, métricas ou reducer para implementar chips. O schema do cenário valida apenas a configuração visual opcional.

A referência executável deste incremento é `examples/journey-v1.9.11.html`. Os demais HTMLs são builds históricos preservados. Para gerar outros cenários com a versão atual, utilize `runtime/build.py`. O aceite visual, testes de autoplay, regressão integral e demais refinamentos permanecem pendentes.

## Prioridade declarativa — v1.9.11

A prioridade é resolvida por evento: `overrides[event.id]` > `defaults[event.type]` do cenário > `presentation/action-priorities.json` > `subtle`. Valores aceitos: `featured`, `normal`, `subtle`. O arquivo padrão destaca criação de tickets, criação de artefatos, abertura e decisão de gates humanos. A cor de sucesso ou alerta continua dependente do resultado real, não da prioridade.

```json
{"actionPresentation":{"defaults":{"issue.create":"featured","artifact.create":"featured","gate.open":"featured","gate.decide":"featured","issue.move":"subtle"},"overrides":{"EV-042":"normal"}}}
```

O ID acima é ilustrativo; use um ID existente de evento com Action Chip. Tipos desconhecidos, prioridades inválidas e referências a eventos inexistentes ou sem chip são rejeitados pelo compilador. A configuração não altera os eventos ou métricas. Palco e histórico usam a mesma prioridade: featured, normal, subtle; dentro de cada classe, ordem de evento. O palco conserva o limite de dois chips em desktop e um no mobile, com contador para todas as demais ações. O histórico e o painel de ações preservam todos os eventos individuais. O espaço dos chips do palco continua reservado antes do commit. Não há agrupamento de vários tickets em um card nesta versão.


## v1.9.12 — Agrupamento e animação por prioridade
Criações de tickets na mesma fala, com mesmo executor e prioridade, formam um grupo clicável; cada ticket continua acessível individualmente. A entrada é derivada do relógio virtual: featured 420 ms (opacidade, deslocamento de 5 px e escala 0,96–1), normal 260 ms (opacidade e deslocamento de 2 px), subtle 180 ms (opacidade). Movimento reduzido usa o estado final. O palco reserva o espaço dos grupos antes do commit. A lista de detalhes permanece individual.
