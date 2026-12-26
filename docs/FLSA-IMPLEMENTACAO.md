# Gestão do Fluxo — #141, candidato para revisão

## Base e inventário

Base analisada: main b233c51f7ce66f178d344c2f5d930c9e99c90826 (CI crítico #172).
Fonte documental: Processo Desenvolver Software Atual - 2026.pdf, pp. 46–65,
SHA-256 5a6fbd4d3bd3d6399319d7b8a51ee28e01ac85a486462cd7b14081e78a5c37d3.
Não incluir o PDF nem capturas internas no repositório.

| Fonte | Entidade / projeção |
| --- | --- |
| 46–48 | níveis, tipos e desdobramentos do fluxo de produto |
| 49 | workflows e de-para Jira |
| 50–55 | práticas, políticas, métricas e técnicas |
| 56–58 | FL1: seis colunas e critérios |
| 59–60 | FL2: dez colunas e critérios |
| 61 | FL3: seis colunas e critérios |
| 62–63 | cadências |
| 64–65 | classes de serviço |

O catálogo usa referências ao formal SEC-19–25 e SEC-11, artefatos e guias
da revisão exata. Os IDs de atividades, seções, artefatos e guias foram conferidos
nas fontes 26.12.16 (vigente) e 26.12.18 (mais recente). Nenhuma pasta publicada
foi reescrita e nenhuma edição foi promovida. O PR continua candidato para revisão.

## Configuração e decisões confirmadas

- Uma configuração única, com FL3, FL2 e FL1: 3 quadros, 22 colunas, 70 entidades
  e 75 vínculos de contexto. Não há perfil alternativo.
- No FL1, História e Tarefa mapeiam Aberta para Backlog e Iniciar para A Fazer.
  Falha começa em Iniciar e pode retornar a Aberta e depois a Iniciar. Falha
  compartilha o Kanban com História e Tarefa e pode existir sem vínculo com Épico.
- Defeito é ticket do tipo subtarefa dentro de História. Seu workflow inclui
  Rejeitado após Em Teste, com retorno a A Fazer. Solução usa o workflow de
  História/Tarefa; Experimento é subtarefa de Solução, com estados Aberta,
  Em Progresso e Fechada.
- A Solução é criada em D.2 e termina em D.4: Fechada se aceita, Cancelada se não
  aceita. Ao fechar Solução, abre-se o Épico. Iniciativa e Épicos ficam vinculados
  diretamente à Solução; Experimentos são subtarefas avaliadas em D.3. Solução usa o workflow de História/Tarefa, mas não é cartão de quadro.
- O vínculo com nível de fluxo aparece somente na macroatividade: D → FL3;
  A e P → FL2; S, I e V → FL1; R → FL2. As subatividades não repetem nível,
  quadro ou coluna/status. As descrições dos itens explicam em linguagem direta
  por que cada ticket ou referência se relaciona àquela atividade, em vez de
  apenas nomear o tipo. Em D.1 aparece Iniciativa; D.2, Solução; D.3,
  Experimento; D.4, Solução e Épico. A.2 mostra Épico, História e Tarefa. O Épico
  pode ser desdobrado em Épicos menores, cada um ligado à mesma Iniciativa e
  Solução do Épico de origem. A.3 mostra somente História; A.4, Épico.
- P.1–P.4 mostram Épico; P.4 também mostra História. Setup pode ser registrado
  como Tarefa em S e S.1–S.5. I e I.1–I.4, e V e V.1–V.5, mostram História,
  Tarefa e Falha; V.3 também mostra Defeito. V.4 depende de participação
  necessária do cliente. R e R.1–R.5 podem mostrar Tarefa.
- FL2: Aberta → Backlog; Iniciar → A Fazer; os demais estados correspondem às
  colunas homônimas. O Épico é considerado comprometido em A Fazer. Homologação
  é com o cliente e opcional; quando não se aplica, o fluxo pode pular para
  Para Produção. Fechar o Épico requer desenvolvimento e validação concluídos
  e release gerada; produção não é pré-requisito.
- FL3: Aberta → Backlog; Iniciar → Para Análise/Discovery; Em Análise →
  Em Análise/Discovery; Aprovado para execução → Para Execução; Em Execução →
  Em Execução. O compromisso ocorre em Em Execução. Antes disso, a Iniciativa
  pode retornar entre etapas anteriores. Para Execução indica discovery
  concluído, Solução e Experimentos fechados e Épicos abertos. Fechar a
  Iniciativa quando todos os Épicos vinculados estiverem Fechados.
- Cancelamento é permitido a partir de qualquer estado. O ticket mantém status
  Cancelado e permanece na coluna Fechado.
- WIP é definido por cada equipe. Classes de serviço, indicadores, técnicas,
  frequências de cadências, facilitadores e participantes correspondem à
  configuração atual. Critérios por coluna são referências que as equipes
  podem complementar.

## Ponto ainda não confirmado

A referência contém um atalho de subtarefa de Em Implementação para Fechado.
Sua presença no Jira atual não foi confirmada; o catálogo não o trata como
regra atual para Defeito.

## Validação

O JSON foi reaberto e seus vínculos de entidades, quadros, relações e contextos
foram conferidos após as alterações; o nível FL aparece na macroatividade,
as subatividades não repetem referências a FL, quadros ou colunas/status e as
75 descrições explicam o vínculo de cada item com o trabalho da atividade. A.2
  também registra o desdobramento de Épicos e a manutenção dos vínculos à mesma
  Iniciativa e Solução. O resultado de 3 testes unitários descrito
na abertura do PR é anterior a esta atualização e não foi repetido. Build
completo, smoke de navegador, revisão visual e CI permanecem pendentes antes
de merge/publicação. Seguir docs/CI.md (#170) e as regressões complementares
da política existente.
