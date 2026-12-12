# Matriz de conformidade — gates do produto

O resultado anterior é evidência de referência, não aprovação automática do código futuro. Cada gate precisa de execução, versão/ambiente, evidência, status e responsável. `tools/run_gate.py` fornece comandos reproducíveis para o baseline; adicionar testes do produto sem enfraquecer os anteriores.

| ID | Critério verificável | Estado de referência / ação |
|---|---|---|
| G00 | Hashes intactos; ambiente e versão identificados | verificar antes de editar |
| G01 | Schema + replay + workflows + ownership + roadmap + métricas + sound | Node/Python selecionados passaram; repetir no novo código |
| G02 | Três jornadas: 118/32/18 eventos, mesmos estados em frames e resumo | frame seek passou; golden snapshots fornecidos |
| G03 | Biblioteca, filtros, detalhes, player, retorno e Studio em 1440/390 | smoke passou; repetir e comparar visual |
| G04 | Importar JSON válido, rejeitar inválido/duplicata, editar capa, criar/excluir revisão | API real + adapters controlados passaram; nativo pendente |
| G05 | Native IndexedDB/localStorage, reload e fechamento/reabertura completa, mesma origem; sem perda ou mistura de revisões | bloqueado no ambiente de referência; obrigatório antes de release |
| G06 | Mermaid compilado de fontes Markdown e exibido offline, zoom/source/rewind; pacote legado sem options | viewer passou; compilação legada lenta pendente; executar test_old_package |
| G07 | Reprodução contínua integral, pausa/retomada, avisos obrigatórios, velocidades, áudio e seek; comparar estados finais | comercial a 4x passou; Antifraude e planejamento integrais pendentes |
| G08 | Perfil de apresentação alternativo, comercial e métrica por registro; novo pacote não requer alteração de renderer | testes de referência passaram; repetir e verificar compatibilidade |
| G09 | Skill instalada em nova conversa, discussão → roteiro → compilação → importação → revisão | skill CLI e API real passaram; instalação e uso conversacional pendentes |
| G10 | Segurança, isolamento, limites, backup/restauração, migração e rollback | requisitos em SECURITY_AND_PERSISTENCE; revisão de produção pendente |
| G11 | Desktop/mobile físicos, navegadores alvo, teclado/foco, movimento reduzido, áudio real e revisão visual | QA automatizado em Chromium não substitui dispositivos; pendente |
| G12 | Ausência de regressões materiais, decisões registradas, instruções e backlog preservados | handoff; aceite funcional por confiança nos testes, não execução pessoal |

Bloquear release de produção em G05/G06/G07/G09/G10/G11 abertos; aceitar apenas com decisão explícita e risco registrado quando aplicável, nunca marcar pass por suposição. G00–G04/G08/G12 igualmente devem passar na implementação. Não misturar evidência simulada com execução real. Perfis atuais e 3.x fora de escopo conforme backlog.

## Gates G13–G16 (v2.5.5)
Obrigatórios e detalhados em [EXPERIENCE_LOCK.md](EXPERIENCE_LOCK.md): G13 visual; G14 temporal/motion; G15 áudio; G16 integridade, evidência e rollback. Não concluir aceite sem executar contra o candidato.
