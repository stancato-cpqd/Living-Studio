# Jornadas orientadas pelo processo — vínculo /2

A fonte é o JSON formal da versão selecionada em `process-content/<versão>/process.json`, não o mapa editorial nem o kit histórico. O vínculo é um arquivo separado `<id>.process-links.json` ou `journey.process-links.json` ao lado do pacote. O formato legado sem `format` continua válido e mantém sua apresentação. Jornadas ilustrativas/livres não precisam do arquivo. Nenhuma mudança no contrato de replay.

## Autoria

1. Journey Author identifica processo e versão exatos, verifica o release e a procedência, e pergunta apenas o objetivo, recorte e decisões materiais. Process Designer seleciona atividades pelo ID, com justificativas de escopo (representada, planejada, omitida). Atividades não selecionadas não são automaticamente não aplicáveis. Preserve paralelismo, retornos e condicionais; não imponha sequência artificial.
2. Story Director associa cada beat ao ID de atividade e papel formal (IA/narrador não é papel), ou a contexto externo com razão. O papel de quem fala não substitui o papel de quem realiza a ação. Use o mapa visual de papéis da versão. Separe instância concreta do tipo de artefato; documentos auxiliares sem equivalência formal têm justificativa em `contextualInstances`.
3. Relacione operações realmente executadas a eventos no intervalo do cursor daquele beat. `artifactIds` são referências de contexto, não afirmam execução. `actions` são ações observadas suportadas: C/A/V dos eventos conhecidos no validador; as demais operações podem exigir suporte adicional. Não converta mudança de status, solicitação ou revisão rotineira em operação formal. Consultas narradas sem evento continuam referências, não evidência de replay. Autoridade humana e condição são revisadas editorialmente; AI-Assisted exige solicitação humana quando a IA executa uma ação formal simulada.
4. Compile com o engine ativo e execute o build integrado. Para validação formal isolada:

```bash
python -m tools.journey_player.validate_process_links journeys/<id>/journey.json --process-source process-content/26.12.22/process.json
```

Um erro bloqueia a nova jornada formal. O piloto preexistente Jataí mantém dois desvios de atualização anteriormente roteirizados, explicitamente revisáveis, sem alterar replay; o build aceita somente esses dois avisos documentados. A validação estrita do piloto sinaliza as divergências; para relatório do piloto use `--pilot-review`. Não use esse modo em novas jornadas. A validação automatizada cobre IDs, versão, escopo, papéis/identidades, operações mapeadas, autoridade de decisões, delegação e cursores; não homologa o processo, aplicabilidade, intenção de texto ou exceções de negócio.

## Apresentação

A barra formal substitui visualmente a barra editorial somente para vínculos /2. O recorte deriva do processo formal (inclui grupos paralelos, ciclo por incremento e apoio condicional); a navegação por macro leva ao primeiro beat representado e acompanha reprodução, pausa e seek. Macrovisitada não significa concluída. A atividade atual abre um painel contextual com abas Atividade (descrição, aplicabilidade, AI-Assisted e recorte), Papéis (responsabilidades previstas e papel associado ao beat) e Artefatos (operações previstas com ícones e badges da versão, separadas das ações observadas no beat). O mapa interativo usa a topologia e as ilustrações da mesma versão, apresenta a atividade atual, o caminho percorrido até o cursor (inclusive retornos) e distingue atividades a percorrer, planejadas, omitidas e fora do recorte. Abri-lo pausa a reprodução; selecionar atividade representada leva ao primeiro beat correspondente. O mapa não afirma conclusão ou aderência, e o Process Studio permanece acessível por link. Se a versão não tiver topologia publicada, não invente um fluxo. Não duplique o conteúdo formal em roteiros ou sidecars. Os links reversos continuam apontando para beats. Sem processo carregado ou com formato antigo, preserve a apresentação anterior. O registro resolve cada vínculo pela revisão exata no mesmo build.


## Rastreabilidade de artefatos

Para vínculos /2, o player reutiliza o destino Artefatos da navegação e o painel contextual. A visão consolidada separa instâncias observadas das ainda a percorrer e dos tipos previstos sem instância vinculada (inclusive atividades planejadas). A linha do tempo é compartilhada e deriva os eventos do intervalo de cada beat, não da fala ou de uma lista manual. O cursor é o beat **efetivamente aplicado** pelo reducer, incluindo a fase anterior ao commit de uma fala, abertura de capítulo, resumo, seek e reinício. Eventos futuros não integram o histórico observado. Cada evento observado leva à cena no instante do commit.

Identifique instâncias com IDs estáveis no sidecar, usando `instances` para equivalentes formais e `contextualInstances` com justificativa para registros/documentos auxiliares. Na linha do tempo, ações formais vêm exclusivamente de `actions` validadas e do evento correspondente; ações complementares (solicitação, status, atribuição, evidência, revisão contextual) são rotuladas separadamente. A última ação observada não é status de workflow nem conclusão do processo. Preserve ator, solicitação humana quando delegada, decisão explícita e achados de aderência sem ocultar divergências. Relações entre instâncias vêm de referências explícitas nos eventos já aplicados, não de proximidade narrativa. A aprovação de um documento contextual não representa validação de uma hipótese.

Tipos previstos, ícones, operações e atividades vêm da versão oficial; não crie instâncias fictícias para tipos sem evento. Não simule U/P/F quando o contrato de replay não oferece evento correspondente. A visão mantém acesso ao visualizador original de documentos/decisões e aos registros. Não altere o reducer, os eventos já publicados nem a apresentação legada sem vínculo /2. O seguimento integral entre incrementos, handoffs e transições FLSA depende de evidências estruturadas em jornadas que os representem.

## Habilitadores estratégicos (extensão opcional /2)

A versão formal pode disponibilizar `enablers.json`; a IA-assisted por atividade é extraída dos blocos existentes e a Jataí é definida quando aplicável. O campo opcional `scenes[].enablerIds` no sidecar /2 contém somente IDs de uso efetivamente demonstrado na cena. São anotações editoriais, não eventos ou operações do reducer. O validador exige atividade vinculada, IDs únicos e declarados naquela atividade. Ausência do campo é compatível com jornadas antigas. Não inferir uso a partir do título da jornada, do personagem IA ou da mera aplicabilidade. A barra contextual mostra os ícones dos habilitadores anotados e a ficha formal apresenta as orientações; a ficha do habilitador deriva vínculos reversos apenas de cenas anotadas. A aprovação humana continua obrigatória quando prevista.

## Natureza, escopo e conexões (revisões que declaram grafo de execução)

O processo formal pode declarar `natureza` e `escopo_execucao` por macroatividade, `grafo_execucao.relacoes` tipadas e grupos com IDs estáveis. A apresentação agrega relações reais por grupo; a agregação não é uma atividade, execução ou beat. Preserve o vínculo exato de versões anteriores sem migração automática.

Para Desenvolver Software 26.12.13, entendimento do problema e decisão são essenciais, mas INI/SOL/PRD, experimentos e épico não são universais. Setup é capacidade compartilhada acionada por lacuna; demonstrar reutilização sem criar ações ou progresso fictício. QA define estratégia, qualquer executor competente e autorizado pode validar conforme ela; cliente pode participar de V.4 quando aplicável. A release consolida itens selecionados no escopo da candidata, com evidências e autorização de GF, execução técnica de PL/automação autorizada e eventual correção/revalidação. Item validado não dispara release. Encerrar épico após entrega integral do escopo acordado, não após implantação, que é interface externa. Não transformar exceções em bypass de controles.

Em jornadas, conectar beats somente aos IDs reais da versão vinculada, não a agrupamentos ou setas do mapa. Não atribuir REL na sucessora; preservar REL na 0.12. Registre vínculo de instâncias, candidata, decisão e evidência somente quando efetivamente demonstrados.

## Guias opcionais
No sidecar /2, uma cena formal pode declarar `guideIds` (IDs únicos). Cada ID deve estar associado à atividade no `process.json` da versão exata do vínculo, e existir em seu `guides.json`. As páginas de guia são referência didática, não eventos, ações, artefatos ou evidências de utilização. A aba de atividade também oferece guias aplicáveis, sem afirmar que foram utilizados na cena. Não introduzir referências em jornadas históricas sem revisão explícita.

## Validação de gestão do fluxo (FLSA)

O build e o validador formal resolvem o catálogo pelo par `processId` /
`processVersion`, utilizando o mesmo binding de Process Studio. O catálogo
define tipos, workflows, estados, mapeamento de colunas e transições; o
compilador de replay continua selecionado pelo contrato original. Um erro
FLSA bloqueia o build. A ausência de catálogo numa revisão histórica ou de
vínculo formal não herda o catálogo vigente.

`issue.move` aceita a nomenclatura de coluna do replay, resolvida pelo
mapeamento do workflow aplicável; o estado Jira é distinto da coluna.
Cancelamento não é fechamento. A validação não cria cartões para Solução
ou Defeito. Os eventos condensados de decisão de Solução e resolução de
Defeito podem declarar `jiraTransitions` no sidecar, indexado pelo ID do
evento, com a sequência explícita de IDs de estados Jira **após** a origem
até o destino. Não incluir passos que não foram representados no roteiro.
Cada aresta é conferida no catálogo; não existe busca automática de um caminho.
O resultado de um experimento sem ID de ticket identifica o tipo Subtarefa e
o workflow de Experimento, não uma instância ou movimento inventado.

O build gera `journeys/flsa-validation.json` com o resultado de cada jornada
e, quando aplicável, os vínculos de eventos aos IDs do catálogo, estados e
colunas. `not-applicable` indica que a jornada não seleciona revisão com
catálogo ou perfil de replay aplicável, não que tenha sido homologada no FLSA. As jornadas históricas
arquivadas continuam vinculadas às suas revisões originais; migrá-las requer revisão explícita dos
vínculos e das evidências de eventos condensados. O perfil de replay é projetado dos quadros e estados do catálogo resolvido para uma cópia temporária do compilador, mediante política declarativa local [process-flow-replay.schema.json](process-flow-replay.schema.json), explicitamente vinculada à revisão. O nome flsa-validation.json permanece por compatibilidade; o relatório também suporta outros catálogos. A validação por tipo de ticket continua obrigatória, pois a projeção usa colunas compartilhadas. A apresentação preserva as limitações do replay original para estados sem coluna e eventos condensados. Reserva de salas é o exemplo ativo vinculado à revisão 26.12.18.

Para inspecionar a compatibilidade das jornadas existentes antes de uma
migração, sem alterar a revisão vinculada, use:

```bash
python -m tools.journey_player.audit_flows --registry process-content/releases.json --version 26.12.22
```

Em catálogo multiprocesso, acrescente `--process <ID exato>`; a versão isolada não identifica uma família. A auditoria é explicitamente contrafactual: a revisão indicada é a de destino,
não a revisão histórica do roteiro. Ela retorna código não zero se houver
incompatibilidade e informa o primeiro evento a revisar por jornada.
