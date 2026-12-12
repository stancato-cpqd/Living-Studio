# Experience Preservation Contract — obrigatório

Proteja a experiência, não uma tecnologia específica. As referências congeladas em `examples/` e os fontes/perfis associados são o oráculo de comparação. Use as capturas de 1440×900 e 390×844; compare também estados intermediários e interação, não apenas aparência inicial. O manifesto de integridade e os snapshots de conformidade tornam mudanças detectáveis. Golden references jamais devem ser atualizadas automaticamente em CI.

| Superfície | Invariante | Evidência |
|---|---|---|
| Identidade | Soft Glass claro, lavanda, bento editorial, tokens #F3F2FA/#FCFBFF/#9271E8/#7951CB, tipografia, respiro, hierarquia, materiais acrílicos; fallback sem fontes empacotadas | tokens.css, design-system, capturas de aceite |
| Elenco | Arte 3D estática aprovada, identidade e avatar consistentes; robô branco pequeno, flutuante, sem pernas; sem trocar por emoji/SVG genérico, rigging ou lip sync | asset-manifest, catálogos, arquivos originais |
| Palco | Imagem/âncora por cena e falante, cauda aponta para falante, escalonamento correto, layout reserva texto, chat mostra mesmo prefixo; preservar transições/crossfade configurados | presentation, narrative.js, app.js, referências |
| Tempo | Um relógio virtual; typing adaptativo, hold e fade; commit no trigger, animação após commit; pausa congela, seek reconstrói, velocidade global; movimento reduzido; avanço manual e aviso obrigatório | clock.js, narrative.js, motion-system, testes |
| Dimensões | Processo, capítulo, cena, FL e cursor independentes; intros/avisos não alteram estado; navegação por capítulos, timeline e retorno | NARRATIVE_PROCESS_DECOUPLING, NARRATIVE_NOTICE |
| Trabalho | Kanban, Advanced Roadmap, hierarquia, detalhes vinculados, responsáveis/participantes/executor, bloqueios, gates, chips (até 2 desktop/1 mobile no palco), histórico completo, ação humana/IA | engine, roadmap, contratos, screenshots |
| Métricas | Mesmo cálculo por janela e nível, observações explícitas, resumo derivado; nenhuma métrica inventada a partir de duração do diálogo | metrics profiles, reducer, JOURNEY_SUMMARY |
| Artefatos | Markdown original, versões limitadas ao cursor, Mermaid renderizado offline, zoom, expansão, source toggle, rewind | ARTIFACT_VIEWER, fixture Mermaid |
| Som e tour | Sons locais opcionais conforme perfil/preferências, desbloqueio por gesto, nenhuma fala sintetizada; onboarding independente, pausa sem alterar estado | sound.js, onboarding.js, perfis |
| Biblioteca | Pesquisa sem acento, filtro, ordenação, detalhes, player, retorno, Workflow Studio, importação, revisão independente, metadados, exclusão e retomada por versão | library, testes de integração |
| Acessibilidade | Teclado, foco, leitor de tela, contraste, toque, responsividade, reduced motion; melhorar defeitos sem descaracterizar | ACCESSIBILITY, QA |

## Liberdade técnica
Pode modularizar, adaptar ao stack, otimizar cache e deduplicar assets sem mudar arte, migrar armazenamento com backup e equivalência, melhorar sanitização/acessibilidade e substituir dependência interna de Mermaid por distribuição oficial fixada após equivalência. Não alterar layout, cores, narrativa, movimento, rótulos semânticos, políticas, cálculo ou ordem de eventos sem justificativa e aceite explícito quando perceptível. Não confundir perfil configurável com hardcoding por cenário. Não substituir assets por imagens geradas novamente.

## Procedimento de paridade
1. Verificar hashes do pacote original. Executar os golden HTMLs e registrar viewport, fontes efetivamente disponíveis, browser, reduced motion e estado/tempo.
2. Capturar equivalentes do produto em frames e estados selecionados, incluindo início, fala parcial, commit, transição, bloqueio, gate, artefato, resumo e mobile. Comparar overlays e diferenças; não exigir pixel idêntico entre plataformas/fontes. Qualquer desvio significativo deve ter causa e evidência; não ajustar golden para mascarar desvio.
3. Comparar replay e snapshots golden por cursor/frame, contagens, ordem e métricas; manter testes negativos. Para arquitetura diferente, adaptar interface de QA, não reduzir cobertura. Não basta comparar o reducer novo consigo mesmo.
4. Preservar a capacidade de autorar e importar novos pacotes sem editar CSS/renderer. Validar jornada fora de software e perfis alternativos.
5. Registrar decisões em ADR e manter rollback. Mudança visual/material não aprovada bloqueia aceite; correção de segurança e acessibilidade deve ser transparente. O aceite do usuário por confiança nos testes não equivale a avaliação física nem a aceite de uma implementação futura.

## Experience Lock
A política obrigatória de v2.5.5 está em [EXPERIENCE_LOCK.md](EXPERIENCE_LOCK.md). É cumulativa e prevalece sobre permissões anteriores quando envolver alteração intencional perceptível.
