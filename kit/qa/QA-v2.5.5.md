# QA v2.5.5 — Experience Protection

Distribuição de proteção, sem mudança funcional. A referência funcional permanece a v2.5.4. Ambiente de captura e comparação: Chromium 144.0.7559.96 / Linux x86_64, Noto Sans, pt-BR, DPR 1, offline, movimento habilitado, 1440×900 e 390×844.

| Verificação | Resultado nesta etapa |
|---|---|
| Player visual | 48/48 screenshots passaram, nas três jornadas e dois viewports. |
| Library + Workflow Studio | 8/8 screenshots passaram em segunda execução. |
| Trajetória e sincronismo | 1.474 amostras temporais em seis combinações; nenhuma divergência fora das tolerâncias. |
| Playback real 1× | 6/6 trechos: commit, pausa de 250 ms e retomada, duração acumulada comparada. |
| Sound System | 8/8 cues gerados novamente offline; especificação e PCM16 idênticos (delta 0). |
| Negativa de regressão | Cópia temporária da jornada comercial teve #9271E8 trocado por #e84141 e rotate(${tr.rotation||0}deg) substituído por rotate(0deg). O comparador rejeitou ambos os viewports, com diferenças visuais e temporais. Não foi incorporada ao runtime. |
| Node regression | 57/57 testes passaram na nova execução. |
| Integridade | Manifesto anterior de 237 arquivos preservado e validado. Novo manifesto protege evidências e harness de experiência. |

As capturas foram feitas da referência executável e comparadas com uma nova execução, não com uma futura implementação do Codex. Pequenas diferenças de rasterização em mobile ficaram dentro dos limites registrados; não se exige identidade de pixels entre plataformas diferentes. Os relatórios JSON e logs desta etapa estão em `qa/experience-v255/`; os goldens em `experience-protection/`. A primeira tentativa de playback real falhou no critério de comparação instantânea de callbacks RAF, inadequado à ordem de agendamento do browser. O harness foi corrigido para medir o tempo acumulado em trechos contínuos (tolerância max(150 ms, 20%)); a nova execução passou. Nenhuma mudança no relógio ou no runtime. O log inicial foi mantido para rastreabilidade. A negativa foi executada manualmente com as mesmas duas mutações; o wrapper check_experience_negative.py foi incluído para repetição e teve sintaxe verificada.

O MP4 é uma sequência visual de amostras em intervalos virtuais de 100 ms (10 fps), não uma medição de frame rate, nem gravação com som. O WAV reúne os efeitos originais sintetizados em contexto offline, sem voz. Os testes sonoros não comprovam desbloqueio ou reprodução em dispositivos físicos, nem sincronização real de todos os cues. A comparação temporal não mede todos os frames ou garante ausência de jank em hardware alvo. A suíte completa anterior não foi integralmente repetida nesta distribuição; continuam vigentes os resultados e ressalvas da v2.5.4. Gates de persistência nativa/restart, playback integral de jornadas longas, compilação legada, skill instalada, acessibilidade/performance em dispositivos físicos e segurança de produção permanecem abertos. G13–G16 devem ser rodados contra o candidato efetivo e complementados com teste físico; não estão automaticamente aprovados para produção.

Decisões: tolerâncias conservadoras para pequenas diferenças de rasterização e geometria; seis combinações de cenário/viewport, cobertura temporal amostrada; referência adicional congelada em manifesto independente; nenhum arquivo de fonte tipográfica distribuído. Voice System permanece no backlog. O Experience Lock exige autorização explícita para mudanças perceptíveis, comparativo, ADR e rollback; não garante sozinho que o agente siga instruções. Aplicar os gates no processo de merge/CI.
