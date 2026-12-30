# Fonte de processo do Living Studio

O JSON formal de Desenvolver Software na revisão vigente 26.12.22 está em [26.12.22/process.json](26.12.22/process.json). A mesma pasta contém o [perfil do mapa](26.12.22/map.json) e suas artes. O GitHub Actions lê esses arquivos no checkout para gerar o site, o Markdown e o BPMN.

`releases.json` registra a versão vigente para publicação. O build confere o ID e a versão do JSON e aplica o estado oficial em memória.

Crie uma pasta por revisão e preserve IDs equivalentes. A URL fixa abre a vigente.

```sh
python -m tools.process_studio.adapter process-content/26.12.22/process.json
python tools/build_journey_site.py --registry process-content/releases.json --output /tmp/living-studio
```

A compilação de referência ocorre em Linux por causa do compilador histórico de jornadas.

O mapa usa as faixas declaradas no JSON. As setas inferidas representam a sequência de leitura.

A extensão visual `artifact-types.json` ao lado da fonte formal classifica cada ID do catálogo pela natureza predominante. É versionada com o processo; ao incluir ou remover um artefato, atualize o mapa na mesma revisão. O adaptador confere processo, versão, cobertura e enumeração, e inclui o hash da extensão no relatório. A fonte JSON formal e suas operações permanecem inalteradas. Fontes legadas sem extensão mantêm um ícone neutro.

## Habilitadores estratégicos

A extensão versionada `enablers.json` é parte da fonte de leitura da versão e contém o catálogo, orientações de macroatividades e orientações complementares de atividades por ID. As orientações existentes IA-assisted por atividade são extraídas diretamente dos blocos ativos de `process.json`, preservando as âncoras. O adaptador verifica ID/versão, fichas, referências e orientações, gera os vínculos inversos em memória e registra o hash da extensão. Não mantenha listas de ocorrências duplicadas. Em 0.12, o escopo é IA-assisted e Jataí; não incluir ferramentas operacionais. Benefícios são qualitativos e indicadores são candidatos, não resultados medidos. A extensão não modifica o estado normativo nem exige adoção indiscriminada.

### Orientações do processo e ganhos do Jataí (26.12.18+)

Quando um habilitador distingue dever da equipe e contribuição à produtividade, mantenha as duas relações independentes. No caso do Jataí:
- As ações específicas da equipe são parágrafos ativos da atividade no `process.json`. Em `enablers.json`, `orientacoes_processo` mapeia atividade → habilitador → ID desse bloco; não copie a redação. O adaptador valida que o bloco pertence ao contexto e identifica o habilitador. A ficha deriva as orientações e seus links desses blocos.
- `ganhos` mapeia atividade → habilitador → texto do ganho concreto, qualitativo. Um ganho não cria uma regra do processo. Os badges, destaques, percursos do mapa e vínculos de habilitador nas jornadas representam os ganhos, não os deveres da equipe. Não registre uma associação apenas por causa de um padrão transversal.
- `orientacoes` mantém a semântica das orientações legadas e das orientações macro de IA-assisted; os blocos formais de IA-assisted continuam extraídos sem duplicação. Não misture ganhos e orientação legada para o mesmo habilitador na mesma revisão.
- A ficha e a documentação mostram as duas perspectivas com os mesmos textos de origem. As orientações gerais de utilização permanecem na ficha. Não atribua ao Jataí ferramentas de testes que não disponibiliza nem responsabilidade pela decisão de release; não trate os ganhos como resultados medidos.

Na revisão 26.12.18, a matriz cobre as 32 subatividades: 15 têm orientação específica da equipe, 18 têm ganho concreto, uma tem apenas orientação, quatro têm somente ganho e 13 não têm associação específica. Todas as cinco atividades de Disponibilizar Release permanecem sem associação específica ao Jataí.

## Publicação multiversão

releases.json segue contracts/process-releases.schema.json. As revisões experimentais foram retiradas conforme [#218](../docs/PROCESS_REVISION_RETIREMENT.md); novas revisões oficiais devem manter seu histórico. Use AA.M.N, mês sem zero inicial e revisão mensal desde zero. A primeira transição pode manter o sequencial de dezembro. Cadastre previousVersion apontando para a predecessora publicada. Apenas published autoriza gerar páginas. Draft e review ficam fora do site. Mantenha minutas restritas fora do repositório público.

1. Revise identidade e versão de process.json, map.json, role-map.json, artifact-types.json e enablers.json. Declare em required as extensões obrigatórias. Confira imagens, hashes e IDs.
2. Em presentation.json configure títulos curtos, geometria, associações do glossário e tipos de registros. A assinatura topology identifica o fluxo compatível com o desenho. Se mudar, revise o desenho antes de atualizar a assinatura. O motor usa disposição automática em caso de divergência. Limpe reviews ao criar sucessoras.
3. Preencha changelog.json conforme contracts/process-changelog.schema.json com título curto (`title`, opcional), resumo (`summary`), motivação (`motivation`), destaques (`highlights`, opcional), impactos e orientações de transição. A camada editorial explica o porquê da revisão; a camada automática de diferenças é calculada de forma determinística pelo motor semântico usando IDs estáveis, relacionamentos e textos ativos normalizados. IDs alterados aparecem como remoção e inclusão. Impactos potenciais nas jornadas exigem revisão humana e não invalidam jornadas históricas.
4. Simule a promoção em cópia temporária. Execute o build acima, os testes de tools/process_studio e tools/journey_player/test_versions.py sobre o site. Confira histórico, documentação, temas e jornadas.
5. Após aprovação, marque publicationStatus como published, registre publishedAt em data ISO para disponibilizar a revisão no seletor. Altere currentVersion para escolher a versão que abre por padrão ou para voltar a uma versão publicada. O CI compara pastas publicadas com a revisão anterior. O antigo --process-release aceita registros singulares para prévia local.

## Relevância de papéis e artefatos no mapa

`relevance/<versão>.json` é um perfil editorial de apresentação, externo às pastas publicadas imutáveis. Identifique o processo e sua versão exata; em cada macroatividade e atividade classifique todos os vínculos de papéis e artefatos em `primary` ou `secondary`, sem duplicação. Priorize quem atua diretamente e os insumos/resultados que explicam o propósito daquele contexto, inclusive insumos consultados; não deduza relevância apenas do RACI ou da frequência. A lista secundária continua obrigatória quando aplicável; não indica participação dispensável. Revise o perfil a cada nova versão e mantenha pelo menos um principal em cada lista não vazia. O mapa exibe principais e “Outros” com contador, preserva ordem em cada grupo e abre resultados ocultos na busca. Documentação, galerias, índices e rastreabilidade permanecem completos. Sem perfil, versões legadas exibem tudo; o registro valida cobertura integral dos perfis existentes.

## Correções editoriais de leitura

`editorial/<versão>.json` é um perfil externo às pastas publicadas imutáveis, como o de relevância. Corrige exclusivamente notas de apresentação que não constituem regra do processo. Identifique `processId` e `processVersion`; cada entrada contém `id`, `expected` (texto integral de origem) e `replacement` (texto operacional ou `null` para omitir uma descrição redundante). Os grupos são `descriptions` (descrições de referências estruturadas), `paragraphs` (parágrafos simples, sem links ou formatação) e `templateReferences` (referências dos templates). Não use para alterar IDs, operações, autoridade, aplicabilidade, condições nem conteúdo normativo; mudanças substantivas exigem nova versão CalVer. O adaptador rejeita divergência e duplicação e registra o hash do perfil. Revise também versões vinculadas a jornadas sem reescrever suas fontes; preserve procedência e histórico, e confira mapa, documentação, Markdown e busca.

## Guias e técnicas (a partir de 26.12.14)

`guides.json` segue `contracts/process-guides.schema.json` e declara categorias, IDs estáveis, resumos, fontes, palavras-chave e vínculos complementares a papéis e artefatos. Cada macroatividade/subatividade em `process.json` pode listar `guias` (IDs); o motor calcula ocorrências inversas. Cada guia tem `guides/<id>/index.md` e imagens locais opcionais em `assets/`; use Markdown a partir de H2, HTML desabilitado, imagens PNG/JPEG/WebP com texto alternativo e links HTTPS. Não inclua regras novas em guias. O FLSA usa o grafo e o BPMN da mesma revisão; exemplos não definem estados Jira normativos. Declare guides.json como required na versão, inclua mudanças no changelog e preserve as revisões já publicadas. A busca, documentação e pacote Markdown incluem os guias. A associação de uma jornada é opcional e limitada à revisão exata.

### Relevância e operações condicionais (26.12.15+)

Todo artefato com ação Criar prevista deve ser principal na atividade e na macroatividade, mesmo quando a criação for condicional. Use schemaVersion 2 no perfil de relevância para novas revisões; perfis históricos v1 continuam legíveis. Priorize também insumos essenciais e resultados centrais atualizados, validados ou publicados. Condicional não significa secundário nem dispensa controle obrigatório. Diferencie criação se inexistente, atualização se impactado, consulta/reúso quando suficiente e validação quando houver avaliação efetiva; evite operação implícita. Preserve a condição específica em por_operacao, com responsabilidade e contexto. Mostre o badge condicional com contorno tracejado + ícone de ramificação na cor da operação; clique/toque/teclado abre condição e contexto derivados da fonte, com foco restaurado. Se a mesma ação tiver ocorrências condicionais e não condicionais, exponha ambas. Use a mesma simbologia na atividade, inventário de macroatividade, ficha e operações previstas na jornada, nunca em eventos observados. Valide criação principal, cobertura e ambos os temas, desktop/mobile e jornadas sem reescrever referências versionadas.

### Responsabilidades e exceções na revisão 26.12.16

As operações regulares ficam em `interacoes` e os vínculos informacionais em `fluxo_artefatos`. `excecoes_operacionais` declara registros com ID estável, atividade, artefato, operação, gatilho, responsabilidades, evidência e possíveis retornos. O leitor projeta essas regras na atividade, na ficha do artefato, na busca e na documentação. A criação regular continua principal quando condicional. Uma relação exclusivamente excepcional usa a regra correspondente.

`papeis_contextuais` identifica participações fora da lista regular consolidada. Conserve as interações materiais na atividade pertinente. Nas subatividades, exiba somente os papéis; o tooltip do próprio papel reúne a atuação derivada de `por_operacao.responsabilidades`, as operações, condições e explicações. Na ficha do papel, os rótulos de responsabilidade por artefato continuam consultáveis. Use `descricao` na responsabilidade quando o papel precisar de uma descrição própria. A classificação do fluxo continua independente da responsabilidade do papel.

## Métodos opcionais de habilitadores

`enabler-methods/<versão>.json` é um complemento editorial não normativo, externo às fontes publicadas imutáveis. Cada método declara ID próprio, habilitador pai existente, descrição, orientação, fontes HTTPS e contextos aplicáveis na revisão exata. O leitor valida cada vínculo com o habilitador pai e deriva a perspectiva inversa. Não crie um novo pilar nem registre o método como `enablerId` no sidecar de jornada. A primeira aplicação é BMAD Method sob IA-assisted em 26.12.15, com perfil próprio revisado para 26.12.16 (responsabilidades por operação e exceções preservadas); o método é opcional e não altera critérios, papéis, Jira, artefatos ou autoridade de decisão. Revise o perfil para novas versões; não o propague implicitamente a revisões históricas.

Use `como_comecar` para um exemplo de adoção a partir dos insumos oficiais e `palavras_chave` para termos de busca. Liste em `apoio_complementar` os IDs de orientação em que o método oferece apoio indireto, incluindo disponibilização de release para BMAD. O campo `artefatos` liga IDs de orientações aos IDs existentes no catálogo da mesma versão, sem acrescentar operações ou obrigações. A ficha do habilitador expõe a âncora geral do método e âncoras por contexto com links para a macroatividade ou atividade de origem.
## Matriz RACI por versão

O perfil opcional `raci/<versão>.json` registra exatamente um papel A por atividade ou contexto. A versão deve corresponder à fonte do processo. O Process Studio deriva os executores R e suas condições das responsabilidades por operação e usa o mesmo A na atividade e na matriz da documentação clássica. As notas do perfil registram ressalvas de autoridade. C e I seguem a definir na matriz aprovada a partir de 26.12.16.

A presença de RACI é opcional apenas para versões cuja predecessora publicada ainda não possui a matriz. Após sua introdução, cada sucessora publicada deve ter um perfil explícito em `raci/<versão>.json`; o registro de publicação bloqueia a ausência. Não use fallback para a matriz de outra versão. Compare os IDs de atividades/contextos e papéis, as responsabilidades por operação, os executores R/R* e as condições de autoridade. Quando não houver mudança de responsabilidade, preserve os A e as notas aprovados, alterando somente a identidade de versão. Se houver mudança, submeta a matriz atualizada à autoridade responsável pelo processo antes de publicar. Os perfis ficam fora dos diretórios históricos imutáveis; revisões anteriores à introdução da matriz não ganham RACI retroativamente.

## Gestão do fluxo de trabalho (referência FLSA)

O catálogo documental compartilhado `flow-management/catalogs/<catalogId>.json` segue
`contracts/process-flow-management.schema.json`. Cada revisão habilitada declara
explicitamente `flow-management/<versão>.json`, com identidade da revisão e ID do
catálogo. A ausência de vínculo mantém a experiência anterior. Não inferir herança
ou alterar as pastas publicadas: esse complemento consultivo não muda a semântica
formal, o Jira, o grafo de execução nem o registro de releases.

O catálogo descreve perfis, níveis, quadros, colunas em ordem, tipos de itens,
estados e transições por workflow, mapeamentos por coluna, critérios, políticas,
classes, cadências, métricas, técnicas, fontes e diferenças. IDs de estados são
locais ao workflow. Relações e vínculos com atividades têm uma única origem; o
leitor deriva inversas, agregações, busca e a projeção `gestao-fluxo/relacoes.json`.
Referências de seções, artefatos e guias resolvem o conteúdo canônico da edição,
sem copiar seus textos. Antes de reutilizar o catálogo em outra edição, revise
todos os vínculos e diferenças e adicione o registro explícito.

A referência histórica de 2026 distingue produtos e demais projetos; não
representa configuração Jira em uso comprovada. Critérios e decisões divergentes
dependem de aprovação normativa. Manter perfis separados e marcar registos não
confirmados. Não acrescentar dados de negócio aos renderizadores.

### Representação de artefatos no Jira (#176)

As referências a artefatos podem declarar a representação Jira em `representation`:
`direct` (ticket), `subtask` (subtarefa com `parentId` e relação explícita no
catálogo) ou `description` (informação na descrição do ticket, sem ticket
próprio). Os vínculos inversos e a seção Representação no Jira são derivados
dessas referências. O ícone de ticket é reservado ao tipo Jira no contexto
da Gestão do Fluxo; os registros formais mapeados mantêm o ícone de registro.
`artifactPresentation` permite uma denominação de leitura com nome formal
esperado e descrição, sem reescrever a fonte publicada ou seus IDs. A ficha
identifica o nome formal quando difere. Uma denominação normativa nova exige
revisão CalVer própria. `legacyIds` preserva rotas removidas sem cadastrar um
tipo de ticket duplicado. A fonte complementar de esclarecimentos explícitos
pode ser registrada em `sourceNote` sem atribuir páginas não documentadas.

## Catálogo de processos independentes (fundação #179)

Para homologação local, `--registry` aceita um manifesto separado conforme
`contracts/process-catalog.schema.json`. Exemplo de estrutura (o segundo
registro é apenas ilustrativo):

```json
{
  "schemaVersion": 1,
  "processes": [
    {"processId": "CPQD-DESENVOLVER-SOFTWARE", "registry": "releases.json"},
    {"processId": "EXEMPLO", "registry": "families/exemplo/releases.json"}
  ]
}
```

Cada registro mantém o schema v1 de releases, sua própria pasta de versões e
perfis externos (`raci/`, `relevance/`, `flow-management/`, etc.). A primeira
família mantém a pasta, os IDs e URLs históricos. Não mover seus snapshots.
A lista contém somente famílias com ao menos uma revisão publicada e vigente;
cadastre uma minuta inicial fora do manifesto até a aprovação. Não compartilhe
a mesma raiz de conteúdo entre famílias; perfis são resolvidos pela raiz da
família e revisão vinculada. A fonte formal, changelog e extensões declaradas seguem os contratos
existentes. O mapa pode usar estações sem arte; o perfil visual é opcional
conforme o incremento descrito abaixo.

```sh
python tools/build_journey_site.py --registry process-content/catalog.json --output /tmp/living-studio-multi
python -m tools.process_studio.check_publication /tmp/living-studio-multi --registry process-content/catalog.json
python -m unittest tools.process_studio.test_catalog
```

O exemplo não é um manifesto público ativo. O CI de publicação continua
partindo de `process-content/releases.json`; ativar o catálogo real depende
dos incrementos restantes da #179 (generalização semântica/presentation,
homologação de segundo domínio e CI) e de aprovação. O check com base Git
protege as famílias previamente publicadas, sem alterar vigências. O build
local não equivale à autorização de publicação.

### Perfil de experiência por processo e revisão (#179, incremento 2)

`experience.json`, opcional na raiz de cada família, segue
`contracts/process-experience.schema.json`. Identifica a família e associa
revisões exatas (`revisions`) a políticas nomeadas (`profiles`); revisões sem
associação não herdam política alguma. O mesmo perfil pode ser reutilizado
explicitamente entre revisões. Ao mudar a política para uma revisão nova,
crie outro perfil e associe a revisão; não altere silenciosamente o anterior.

- `activityFocus`: por atividade, lista referências formais de entradas a
  destacar (`inputs`) e resultados a priorizar (`results`). O adaptador
  rejeita referências inexistentes ou de direção incorreta. A política é
  editorial: não cria, remove ou reclassifica operações, condições ou papéis.
  Na ausência dela o algoritmo genérico usa relevância, obrigatoriedade,
  operações declaradas e ordem da fonte.
- `mascots`: opcional por habilitador. Declara personagem da biblioteca
  (`character`), lado da estação (`side`), variantes WebP locais opcionais
  (`travel`, `attention`), movimento (`agile` ou `steady`), escala, atraso de
  animação e cor do destaque. Itinerário é derivado dos vínculos reais do
  habilitador. Um mesmo ID de habilitador em outro processo não ativa
  personagem algum. Sem configuração, não há mascote nem controles.
- Habilitadores não exigem IA-assisted. Qualquer catálogo dedicado usa as
  fichas e relações declaradas; a extração histórica de parágrafos
  AI/IA-assisted do processo requer a ficha correspondente explicitamente
  cadastrada. Ícone `blocks` e tom `neutral` são opções genéricas.
- `map.json` e `role-map.json` são opcionais para novas famílias, salvo quando
  explicitamente declarados em `required`. Sem mapa, use a geometria derivada
  da fonte; sem associação de personagens, papéis continuam consultáveis
  por nome. Identidades e versões de perfis fornecidos são verificadas.
  Os snapshots e as extensões obrigatórias do processo vigente permanecem.

A política de experiência de Desenvolver Software foi extraída da implementação
para as revisões publicadas existentes, sem modificar os JSONs formais. Não ativar o catálogo público antes da homologação.

### Perfil de replay da Gestão do Fluxo

A existência de `flow-management/<versão>.json` não implica que o catálogo
de referência possa ser usado como workflow do player. Para habilitá-lo,
crie `flow-management/replay/<catalogId>.json` na mesma família, conforme
o [schema](../contracts/process-flow-replay.schema.json). Declare o
`processId`, `catalogId` e as revisões exatas em `revisions`. Cada board
precisa de um nível e de metadados de suas colunas: IDs, aliases, requisitos
e flags suportados pelo contrato de workflow v1. Os tipos de ticket,
rótulos, ordem das colunas e transições são derivados do próprio catálogo.
Declare `metricsLevel` e a referência registrada de `terminology`.
`excludedStates`, `workflowByParent`, `createEvents` e
`transitionEvents` são opcionais e representam convenções explícitas.
Sem perfil, um catálogo pode ser consultado na documentação, mas eventos de
ticket vinculados a ele são rejeitados; sem catálogo, os fluxos ilustrativos
do contrato legado continuam disponíveis. Use um novo ID de catálogo/perfil
para evoluir regras de revisões futuras; não reescreva políticas históricas.

O perfil existente de FLSA é específico de Desenvolver Software. Uma família
com o mesmo ID local de catálogo ou de coluna não herda essa política.

## Autoria de uma nova família (#189)

Use a [Process Author](../skills/soft-glass-process-author/SKILL.md) e
[o contrato de autoria](../skills/soft-glass-process-author/references/FORMAL_AUTHORING.md).
A minuta vive fora do registro de publicação com `authoring.json`,
`releases.json` candidato e arquivos por revisão. A prévia executa
`python -m tools.process_studio.authoring --family <pasta> --output <pasta-nova>`;
valida o catálogo integrado usando um registro temporário simulado.
Não se trata de publicação, promoção ou aprovação.
