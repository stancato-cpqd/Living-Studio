# Living Studio — orientações para agentes

## Uso do BMAD

- No início de cada tarefa, verifique se há skills e workflows BMAD disponíveis no ambiente e se os pré-requisitos da versão instalada estão atendidos. Se houver um workflow pertinente, use-o proativamente, sem exigir invocação manual do usuário, respeitando suas instruções de ativação e execução. Não acione automaticamente workflows que exigem invocação explícita.
- Selecione o apoio conforme a natureza do trabalho: análise e requisitos, produto, arquitetura, UX, implementação, correção, testes ou revisão de código. Ajuste a profundidade ao escopo e ao risco: tarefas pequenas não exigem um ciclo completo nem artefatos desnecessários.
- BMAD complementa, não substitui, as skills próprias do Living Studio, seus contratos, o backlog oficial, a política de CI e os gates de aprovação humana. Preserve os limites de autorização para alterações, publicação e merge.
- Se BMAD não estiver disponível, não for aplicável ou tiver pré-requisitos ausentes, siga as instruções próprias do Living Studio quando permitido; não simule execução, não contorne um bloqueio de workflow já iniciado e não instale ou atualize BMAD sem autorização.
- Nas entregas de trabalho de engenharia, informe quais skills/workflows BMAD foram efetivamente utilizados ou, quando não utilizados, o motivo.

## Backlog e mudanças

- GitHub Issues é a fonte oficial do backlog operacional. Leia [docs/BACKLOG.md](docs/BACKLOG.md) como índice estratégico e consulte as issues atuais antes de propor ou implementar mudanças.
- Pesquise issues por ID e assunto para evitar duplicidade. Reutilize a issue existente; se não houver, registre o trabalho autorizado com contexto, prioridade, critérios de aceite e dependências. Não crie issues retroativas de PRs já mergeados.
- Atualize o índice estratégico quando houver nova frente ou novo item de roadmap, sem replicar estados e prioridades das issues.
- Trabalhe em branch e PR. Referencie a issue no PR; use `Closes #N` somente se todos os critérios de aceite forem atendidos. Para entregas parciais, mantenha a issue aberta e registre evidências e trabalho restante. Não trate merge, build ou existência de um artefato como aceite visual ou funcional.
- Ao concluir, informe links, validações realizadas e limitações. Não declare testes que não foram executados.

## Arquitetura e experiência

- Consulte o [ADR da plataforma](docs/ADR-003-PLATAFORMA.md) para posicionar mudanças. O build do site é o ponto de integração dos módulos. O player e o catálogo de jornadas ficam em `tools/journey_player/`; o [plano de Process Studio](tools/process_studio/README.md) orienta a futura integração com o JSON formal.
- Use a biblioteca visual versionada em `assets/` com IDs de personagens independentes de papéis e participantes. Organize autoria e validação pelos escopos do [guia das skills](skills/README.md).

- Leia o [README](README.md), [guia das skills](skills/README.md), [checklist](docs/SKILLS_CHECKLIST.md) e contratos aplicáveis. Use o [design system ativo](design-system/) para alterações visuais; o kit congelado é referência, não alvo de mudanças de apresentação.
- Preserve compatibilidade por versão do contrato, seleção do compilador e jornadas publicadas. Não altere goldens para fazer testes passarem.
- Distinga rascunho editorial, pacote validado, compilação, reprodução/importação e aceite visual. Execute validações pertinentes à mudança, inclusive regressão e acessibilidade quando aplicável.
- Siga o [fluxo de publicação](journeys/README.md). Não publique conteúdo não autorizado ou confidencial; o repositório é público.

## Política de CI e publicação

Use a política única em [docs/CI.md](docs/CI.md) (CI: `python tools/ci_pipeline.py plan` e `critical`). Todo PR/push exige contratos, integridade histórica, build único e smoke de todas as jornadas e versões em Chromium, incluindo temas e desktop/mobile. Execute a regressão complementar por impacto; diante de impacto desconhecido, motor, contrato, design system, versão nova ou alteração de CI, execute a regressão completa, inclusive WebKit, também noturna. Não dispense testes por mensagem de commit. Adicione testes somente para contratos, regras de negócio, segurança, integridade, compatibilidade, acessibilidade ou comportamento essencial. Prefira ampliar um teste existente, usar fixtures pequenas e reutilizar o build. Detalhes cosméticos não justificam novas suítes sem risco funcional. Durante a transição mantenha o modo sombra até homologação. A publicação depende do gate crítico e de todos os grupos aplicáveis; não recompile o artefato testado. Informe perfil, validações efetivamente executadas e limitações; não confunda aceite visual e aprovação do gate.

Para CI, não use regressão histórica completa como padrão para módulos isolados: consulte a matriz de impacto em `tools/ci_pipeline.py`, mantenha o smoke funcional, execute testes e build do Create quando alterado e reserve a matriz cosmética completa para o perfil integral/noturno. Reutilize a saída validada e justifique novos builds ou capturas obrigatórias. Mudanças no workflow e no classificador exigem testes de seleção e compatibilidade com o gate agregado.
