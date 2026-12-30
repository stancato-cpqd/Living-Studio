# Guided Onboarding — plataforma ativa

O tour ensina a operar a plataforma, não o processo. É independente do Narrative Notice e não pertence à timeline narrativa. Não modifica schemas nem gera eventos de negócio.

## Etapas históricas do Journey Studio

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
- Salvar conclusão ou dispensa na chave local `soft-glass.onboarding.v2` (com sufixo do perfil customizado quando aplicável). Se a origem do navegador não permitir armazenamento, não interromper o Player; o tour pode reaparecer numa nova visita. Não é uma preferência sincronizada entre dispositivos.
- O ícone Ajuda da barra global (`studio-help`), imediatamente antes de Configurações, reabre o tour do módulo atual sempre que solicitado. Não há botão duplicado na barra contextual das jornadas. O build mantém os seletores históricos de cada adaptador. O parâmetro `skipTour` na URL permite desativar somente a abertura inicial (útil em automação de QA).
- Não depende de áudio, rede, timers narrativos ou novos campos JSON. O tour apenas demonstra a navegação: não busca cenas, não aplica eventos de negócio nem altera o conteúdo formal.

## Arquivos

`runtime/src/onboarding.js`, `runtime/src/app.css`, integração em `runtime/src/app.js` e `runtime/build.py`. Exemplo atual: `examples/guided-onboarding.html`. Evidências em `QA-v1.9.5.md`.


## Process Studio

Exibe boas-vindas, mapa e zoom, prévia de uma macroatividade, papéis, artefatos, habilitadores, Gestão de Fluxo (prévia da simulação quando disponível e acesso ao catálogo), referências, busca, acesso a jornadas e ajuda. Etapas de funcionalidades ausentes são omitidas. O tour retorna ao estado anterior do mapa, sem inserir histórico de navegação; a simulação conserva visibilidade, quadro, filtro, cursor e reprodução anteriores. O tour suspende as transições de layout do mapa e acompanha o alvo durante a estabilização. A chave independente é `living-studio.onboarding.process.v1`. Links diretos com fragmento preservam o destino e não iniciam o tour automaticamente; o botão de ajuda sempre permite reabri-lo.

Na publicação, o build substitui o motor histórico pelo motor ativo e o adaptador das jornadas, mantendo o compilador e o HTML standalone congelados. O leitor do processo carrega o mesmo motor e CSS, com configuração própria. A prévia de navegação do processo permanece no módulo de processos. Não incluir dados de onboarding nos JSONs normativos nem narrativos.
