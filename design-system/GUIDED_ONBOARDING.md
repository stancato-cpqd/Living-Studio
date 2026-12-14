# Guided Onboarding — v1.9.5

O tour ensina a operar a plataforma, não o processo. É independente do Narrative Notice e não pertence à timeline narrativa. Não modifica schemas nem gera eventos de negócio.

## Oito passos

1. Barra de processo.
2. Palco narrativo.
3. Histórico e ações.
4. Reprodução, avanço automático, timeline e capítulos.
5. Kanban e Plano.
6. Indicadores.
7. Sons opcionais.
8. Ajuda.

## Comportamento

- Primeira visita: iniciar quando o Player estiver pronto, sem reproduzir a jornada.
- Spotlight com contorno violeta e escurecimento do restante da interface; o alvo é trazido para a área visível por rolagem. A caixa explicativa tenta posicionar-se abaixo ou acima do alvo, com fallback para área visível da janela.
- Avançar, voltar, pular, fechar e concluir. Escape encerra; Tab permanece nos controles do tour. O restante da interface fica inerte enquanto o tour estiver aberto.
- Ao fechar, restaurar a posição de rolagem e o foco quando possível. Manter o Player pausado; não alterar o cursor do motor.
- Salvar conclusão ou dispensa na chave local `soft-glass.onboarding.v1`. Se a origem do navegador não permitir armazenamento, não interromper o Player; o tour pode reaparecer numa nova visita. Não é uma preferência sincronizada entre dispositivos.
- Ícone Ajuda reabre o tour sempre que solicitado. O parâmetro `skipTour` na URL permite desativar somente a abertura inicial (útil em automação de QA).
- Não depende de áudio, rede, timers narrativos ou novos campos JSON. O tour não executa ações pelos usuários; descreve os controles existentes.

## Arquivos

`runtime/src/onboarding.js`, `runtime/src/app.css`, integração em `runtime/src/app.js` e `runtime/build.py`. Exemplo atual: `examples/guided-onboarding.html`. Evidências em `QA-v1.9.5.md`.
