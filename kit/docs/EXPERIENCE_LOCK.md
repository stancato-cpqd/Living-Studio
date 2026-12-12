# Experience Lock — contrato obrigatório v2.5.5

O runtime, os assets, os contratos e os HTMLs congelados continuam os mesmos da v2.5.4. O acréscimo desta distribuição é proteção, não funcionalidade. O Codex deve reutilizar a implementação funcional e manter a experiência, sem redesenhar nem simplificar por conveniência. Este documento complementa EXPERIENCE_PRESERVATION.md e prevalece sobre qualquer orientação anterior que permita descaracterização.

## Política de mudança

- Não modificar intencionalmente cores, tipografia, proporções, layout, materiais, profundidade, personagens, transições, curvas, duração, trajetória, animação de cards, ritmo de digitação, balões, microinterações, áudio, sincronismo ou comportamento responsivo sem aprovação explícita do responsável pelo produto. Mudança percebida pelo usuário, inclusive uma suposta melhoria, precisa de comparativo e aceite. Correções necessárias de segurança/acessibilidade devem ser documentadas, testadas e encaminhadas para aceite quando perceptíveis; não postergar correção crítica para mascarar um risco.
- Reutilizar CSS, componentes, clock, narrativa, reducer, motion primitives, sound e assets antes de considerar substituir. Refatorar incrementalmente, com branch/commit de retorno. Não substituir animações por transições genéricas, mudar easing/timing para facilitar implementação, redesenhar telas ou gerar arte nova.
- Manter os arquivos de referência originais em árvore imutável fora da implementação. Hashes são checagem de integridade, não assinatura criptográfica da autoria. Guardar o ZIP original separadamente. Nunca recapturar, ajustar tolerância, remover casos ou alterar a referência para tornar a CI verde. Uma evolução visual intencional autorizada exige ADR, antes/depois, nova versão de referência e testes de compatibilidade, preservando esta.
- Toda alteração que toque a experiência, direta ou indiretamente, deve passar os gates abaixo antes de merge. Não aceitar um gate bloqueado como aprovado. Quando a mudança de stack inviabilizar os seletores ou o harness, implementar adaptador de QA para expor os equivalentes sem reduzir cobertura; o adaptador não pode devolver valores fixos ou modificar o comportamento da aplicação. Testar o artefato candidato efetivamente produzido, não os HTMLs originais como substituto do candidato.

## Gates adicionais

| ID | Evidência exigida | Bloqueio |
|---|---|---|
| G13 | 56 capturas: três jornadas (8 estados × 2 viewports) e biblioteca/Studio (4 estados × 2 viewports); comparar pixels, dimensões e regiões | Qualquer desvio fora de tolerância ou perceptível sem autorização |
| G14 | 1.474 amostras temporais (três jornadas, 2 viewports, movimento habilitado), planos de frames, commit, fala, transformações, opacidade, geometria, indicadores, cauda e chat; vídeo de card comercial; reprodução real 1× em trechos | Desvio de timing, trajetória, estado, texto, sincronismo ou pausa; evidência ausente |
| G15 | Oito cues de áudio offline gerados pelo Sound System, waveform/spec; testar também interação real de desbloqueio, mute, volume, pausa e áudio nos dispositivos físicos | Mudança sonora não autorizada, perda de cue, áudio em seek ou áudio não validado no alvo |
| G16 | Verificação dos hashes das novas evidências + testes de conformidade, histórico de before/after, rollback, negativa de regressão | Goldens editados, gate não executado, regressão material ou rollback inexistente |

G00–G12 permanecem obrigatórios; esses gates são complementares, não substitutos. Os números de referência são cobertura desta distribuição, não contagem universal de animações ou páginas. A aprovação automatizada não substitui review visual e funcional nem o teste de performance e acessibilidade em dispositivos reais.

## Execução

1. Instalar dependências de referência e `python -m pip install -r requirements-experience.txt`; Chromium de referência 144.0.7559.96, Linux x86_64, Noto Sans disponível, locale pt-BR, timezone America/Sao_Paulo, DPR 1, viewports 1440×900 e 390×844, movimento habilitado, modo offline. Usar ambiente equivalente para comparação pixel a pixel; não empacotamos fontes. Mudança de engine/OS/fonte requer análise de portabilidade, não relaxamento unilateral de tolerâncias.
2. Executar `python tools/verify_frozen.py` e `python tools/verify_experience.py`. Rodar `python tools/run_gate.py experience` na cópia descartável; esta etapa verifica a referência e o harness, não o produto futuro.
3. Gerar outputs do código candidato em outro diretório, com os mesmos nomes das fixtures. Executar:

```bash
python tools/check_experience.py --candidate-dir /path/to/candidate --out /path/to/evidence/player
python tools/check_library_visual.py --candidate /path/to/candidate/journey-library-v2.5.3.html --out /path/to/evidence/library
python tools/check_sound_reference.py --candidate /path/to/candidate/commercial-v2.4.4.html --out /path/to/evidence/sound
python tools/check_realtime_motion.py --candidate-dir /path/to/candidate --out /path/to/evidence/realtime.json
python tools/check_golden.py --candidate-dir /path/to/candidate
```

Para aplicação servida em HTTP, adaptar o harness para o endpoint real, preservando controles, dados, tempos e oráculos. Não reduzir a aplicação a uma reprodução fake dos snapshots. `--case` é útil para diagnóstico, não para aprovação do conjunto. Não executar `--capture` no Codex ou CI; existe somente para auditoria do processo de captura e recusa sobrescrever diretórios existentes. Preservar o manifesto e referência originais.

## Critérios de comparação

- Screenshots completos em posições de tempo fixas, incluindo introdução, fala parcial, commit, ação, saída, transição, final e Roadmap; biblioteca, pesquisa, detalhe e Studio. Diferença por canal >12/255, fração global ≤0,2%, MAE ≤0,35/255 e máximo de pixels alterados por bloco 128×128 ≤2,5%; dimensões iguais. Os limiares são calibrados para tolerar variações mínimas do ambiente de referência, não autorização de alteração estética. Relatório JSON e imagem de diferença quando reprovado. Não há máscara para áreas dinâmicas.
- Amostras temporais coletadas do DOM real com relógio virtual, comparadas em timestamps absolutos; plano, índices, texto e semântica iguais; geometria ±1 CSS px, opacidade ±0,01, matrizes CSS ±0,01 por componente; propriedades restantes exatas. Comprova comportamento nos pontos amostrados, não todos os instantes nem frame rate físico. Playback real é complementar: duração acumulada por trecho, commit observado, pausa congelada por 250 ms, retomada. Jitter registrado como diagnóstico, não garantia de FPS.
- O vídeo `motion-reference.mp4` representa amostras de 100 ms do relógio virtual, reproduzidas a 10 fps. Não é uma captura de performance real nem contém áudio. A trilha `all-cues.wav` contém os efeitos existentes sintetizados offline, em sequência, com silêncio entre cues. Não há voz ou API. Comparar especificação e forma de onda PCM (delta máximo de 2 unidades de amplitude PCM16) no ambiente fixo; a renderização usa OfflineAudioContext com adapter de contexto, não comprova saída física nem timing de cues durante playback.
- Validação negativa: uma cópia descartável com troca do tom lavanda e remoção da rotação dos cards é rejeitada. Não adicionar a cópia alterada à árvore ativa. Para repetir a negativa: `python tools/check_experience_negative.py --out /path/to/new-negative-evidence`. Os testes precisam continuar detectando regressão intencional, não apenas passar com a mesma implementação.

## Rollback

Registrar commit base, artefatos, dados e evidência antes da mudança. Se qualquer gate falhar, interromper avanço, conservar diff e relatório, isolar a causa, reverter o incremento ou corrigi-lo, executar novamente todos os gates afetados. Não sobrescrever dados nem goldens; em migração de persistência, testar restauração a partir de backup. Somente o responsável pelo produto pode autorizar mudança perceptível e nova baseline; registrar a decisão com antes/depois e impacto nos usuários. Voice System continua no backlog.
