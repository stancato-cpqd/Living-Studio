# Create — protótipo CE-01 / CE-02 e modelagem visual (#127)

Aplicação experimental React + TypeScript / Vite, incluída no pacote oficial em `/create/`. A entrada do Living Studio oferece acesso ao editor; o link Explorar versão publicada abre a revisão vigente em outra aba sem descartar a minuta. O build do site recebe o bundle Vite por `--create-dist`; as prévias continuam isoladas no navegador, sem promover a minuta. Rodar com Node 22.18+ ou 24:

```sh
npm ci
npm test
npm run build
npm run dev
```

A fixture fictícia de manutenção de bicicletas é um exemplo reduzido criado para o formato experimental deste protótipo, não o pacote normativo da #189. Não há escrita no Git ou no core pela interface. A edição fica em memória; use Salvar neste navegador para guardar explicitamente uma minuta local, Restaurar minuta para recuperá-la ou exporte o JSON para transportar a minuta. JSONs normativos não são aceitos. A importação valida estritamente formato, propriedades, IDs, limites e referências. Os formatos experimentais /1 e /2 são migrados para /3 sem inferir novos nós, relações ou posições; /1 recebe lista de transições vazia. CSS provisório a alinhar com design system e frontend da #181 antes da integração.

## Operações

CE-01: minuta vazia, exemplo, seleção por árvore/canvas, editar nome/descrição, criar macros/atividades, desfazer/refazer, listar mudanças, validar estrutura experimental, importar/exportar.

CE-02 (recorte): visões independentes Estrutura e Fluxo. O grafo usa React Flow (@xyflow/react, dependência fixada), nós arrastáveis com zoom/pan e setas explícitas; clique em Conectar atividades e escolha origem/destino, arraste da saída para a entrada, ou use o formulário de transição. Selecione uma seta ou a listagem lateral para editar origem, destino, tipo e condição ou remover. O tipo sem condição, condicional (texto obrigatório) ou Senão (alternativa) tem distinção visual; ciclos entre atividades são permitidos. IDs de transições estáveis, alterações, remoção e histórico; a posição no canvas é persistível na minuta e não altera a semântica. Não se permite auto-loop, mais de uma seta na mesma direção para o mesmo par ou mais de um Senão por origem no protótipo. Alertas: Senão sem condição alternativa, saída sem condição combinada com demais saídas. Não representa lógica de execução de paralelismo ou avaliação automática de condições.

Modelagem visual ampliada (/3): eventos de início e fim, pontos de decisão, abertura e reunião de paralelismo, avisos estruturais e edição dos respectivos nós/transições. Atividades podem mudar de macroatividade mantendo seus IDs e relações, ser reordenadas, duplicadas (sem duplicar transições), ou excluídas; a exclusão em cascata exige confirmação e pode ser desfeita. Macros e controles também podem ser excluídos. Layout automático determinístico, compacto e tolerante a ciclos, com roteamento orientado pela geometria dos nós; cruzamentos ainda são possíveis. Posições manuais são armazenadas no JSON e na minuta local quando salva. O paralelismo e os eventos são representação visual, não execução BPMN. 

Catálogos, RACI, validação canônica Python, publicação e governança não estão implementados. A minuta não é um pacote publicável.

## Evidência local

- 15 testes automatizados aprovados: operações originais, migrações, round trip /3, integridade de transições, controles, movimentação e reordenação, duplicação, exclusão em cascata, desfazer e refazer, layout determinístico e posições persistidas.
- Typecheck e build Vite aprovados (aviso de bundler sobre diretiva use client da biblioteca, sem falha).
- Chromium: criação de decisão, movimentação, reordenação, duplicação, exclusão e desfazer; posição arrastada de (320,0) para (403,133), salva, recarregada e recuperada. Canvas final do exemplo com 14 nós e 17 transições renderizadas. Matriz mobile/teclado e regressão geral ainda pendentes.

## Integração de autoria oficial — etapas 2 e 3

A homologação abre o processo Desenvolver Software a partir da revisão vigente no checkout do PR (26.12.22; 7 macroatividades, 31 atividades). Não confundir a base fixa da minuta com a vigência de uma main que avançou depois do ponto de origem da branch. A ferramenta usa a fonte oficial `process-content/releases.json`, o `process.json` da revisão e extensões, sem alterá-las.

### Contrato e reprodução

- `scripts/generate_official.py` usa `adapter.adapt`, classificação de artefatos, correções editoriais e `activity_focus` do core Python para validar a fonte inteira e projetar dados de autoria, sem imagens Base64, blocos históricos nem credenciais. Inclui extensão RACI, ganhos e orientações de habilitadores, métodos, guias (Markdown fonte), FLSA, relevância e classificação de operações.
- `npm run prepare:official` gera o pacote de consumo em `public/official/` a partir do checkout do Living Studio; `npm test` e `npm run build` preparam a fonte automaticamente. Em checkout isolado da homologação, o pacote gerado acompanha o Site. Não manter cópia derivada no repositório principal.
- Versão do contrato, processo, revisão, hashes SHA-256 por arquivo de origem e hash do pacote verificado pelo adaptador TypeScript estático. A interface `OfficialRepository` permite substituir a porta de leitura por API futura. Um manifesto inconsistente ou arquivo adulterado falha fechado; o exemplo fictício permanece disponível.
- O BPMN oficial (23 nós, 24 conexões) é referência visual. O fluxo da minuta é diferente e inicia sem transições entre subatividades; não inferimos fluxo a partir de ordenação, artefatos ou do BPMN macro. Relações formais macro podem ser propostas no inspetor, mas não reescrevem o BPMN automaticamente.

### Propriedades

- Inspeção das 32 atividades com aplicabilidade, referências contextuais, orientações em blocos de origem, RACI (A e nota editáveis; R/R* da projeção canônica, não fabricamos C/I), vínculos de artefatos, direção informacional, ocorrências, operações, condições e responsabilidades, ganhos de habilitadores, guias e contextos Jira/FLSA.
- Fichas de catálogo de papéis, artefatos, habilitadores e seus métodos, guias e técnicas (incluindo texto Markdown) e entidades de gestão de fluxo. Campos de referência estrutural do catálogo FLSA ficam protegidos; vínculos de contexto são editáveis. Jataí: ganho e orientação do processo permanecem separados, por referência ao bloco original.
- Minuta mantém somente alterações editoriais sobre o pacote de origem, identidade/revisão/hash, hierarquia e fluxo de trabalho experimental; undo/redo, diff, salvar local e exportar/importar. Rejeita revisão divergente, referências inválidas e exclusão de registros oficiais sem resolução de dependências. Não materializa um pacote normativo, nem altera fontes, vigência, workflow Jira ou core.
- Limites: catálogo e registros oficiais existentes editáveis no recorte descrito; criação de definições completas de novas entidades, C/I não formalizados, materialização bidirecional, recálculo Python de RACI após edição, edição integral de regras/workflows, prévia canônica e autorização/persistência compartilhada ficam para incrementos próprios. Posições e fluxos da minuta não reconstroem o BPMN original. Validação das alterações é experimental, não aprovação normativa.

### Evidências

- 22 testes Node aprovados: regressão anterior (15) e 7 adicionais para integridade de manifesto, 32 inspetores e catálogos, alteração/undo/redo, round-trip, RACI, artefatos, guia, FLSA, rejeição de referências e bases inválidas, defesa de exclusão oficial e adaptador estático.
- Fonte real passou no adaptador Python do repositório; typecheck e build Vite aprovados. Chromium confirmou carregamento, edição de A na RACI e recuperação após recarga, edição de ganho Jataí, catálogo, ficha do guia e renderização BPMN com 23 nós/24 arestas. Regressão completa e matriz mobile/teclado não verificadas localmente.

## Cadastros e associações — incremento do PR 204

- Aba **Catálogos** disponível também para processos novos: cadastrar, editar e consultar onde cada habilitador, papel, artefato e guia está associado. Fichas oficiais permanecem editáveis por revisão, mas a exclusão é protegida.
- Macroatividades e atividades têm associações por ID estável, com descrição contextual independente do cadastro. Habilitadores usam o ganho específico; orientação do processo continua no bloco de origem. Jataí e IA-assisted são projetados das referências efetivamente registradas, sem inventar ganhos.
- Artefatos preservam direção, ocorrências, operações, condições e responsabilidades. Papéis necessários na RACI ou nas operações não podem ser desassociados antes de resolver os vínculos correspondentes. A projeção R/R* oficial permanece referência até a materialização canônica.
- O campo opcional `catalogs` da minuta experimental /3 contém novos registros e listas de associações editadas (sobreposição explícita por atividade e categoria). Minutas anteriores sem esse campo continuam válidas; seus edits são usados como base quando não há sobreposição. Os JSONs oficiais não são reescritos. Os campos de criação de registros novos são simplificados (nome, descrição, conteúdo complementar); materialização normativa e persistência compartilhada ainda são futuras.
- 26 testes Node aprovados, incluindo projeção das associações oficiais nas 32 atividades, CRUD dos quatro tipos, round-trip, undo/redo, novo processo, integridade de referências, RACI e compatibilidade com minutas anteriores. Build TypeScript/Vite aprovado. Teste no navegador: cadastro, associação e validação de habilitador em D.2.

## Modelagem ampliada — cadastros, governança, fluxo e apresentação

- Navegação do autor em cinco áreas: Estrutura, Catálogos, Governança, Gestão de fluxo e Apresentação. O editor carrega 162 termos, 58 diretrizes, 46 riscos, 14 oportunidades, 5 dimensões de indicadores, 11 critérios, 8 playbooks, 7 templates, 6 referências, categorias, princípios e 2 contextos operacionais da revisão base 26.12.19. As tabelas são projetadas pelas linhas e colunas de origem, sem fabricar conteúdo normativo. FLSA: 70 entidades, 11 grupos, 31 relações, 40 referências, políticas e interações transversais.
- Registros complementares têm identidade estável, formulário estruturado (texto, número, sim/não, listas, seletores de referências e registros aninhados), associações contextuais e visão reversa. A fonte oficial permanece protegida contra exclusão; a minuta admite inclusão/alteração/desassociação. Vínculos existentes de playbooks e FLSA são projetados, com sobreposições explícitas, inclusive desassociação.
- Propriedades complementares para atividades novas, RACI A/C/I propostos, relevância de papéis/artefatos, classificação de operações, complementos de fichas e configurações de apresentação. R/R* canônico permanece como referência até compilação; campos gráficos são configurações de autoria, não regeneração do mapa publicado. A edição de relações/workflows é proposta na minuta, não execução/integração ao Jira.
- `extended` é um campo opcional e validado da minuta experimental /3. O pacote de autoria inclui o hash legado calculado a partir da mesma fonte oficial antes da extensão da projeção; permite importar minutas da homologação anterior, sem aceitar versões diferentes. Undo/redo, export/import e salvamento local preservam alterações.
- **Exportar modelo** gera `living-studio.authoring-model/1` com os registros efetivos, associações, propriedades, proveniência e minuta original. Não é `process.json` normativo ou pacote publicável. A conversão completa ao contrato oficial, validação Python das alterações e prévia canônica ainda são incrementos seguintes; o gerador usa o adaptador Python para validar a fonte, não a edição. Não gravar no core nem no registro de vigência.
- 32 testes Node aprovados: regressão das 26 anteriores, projeção dos registros, criação/associação/edição/exclusão dos novos tipos, processo novo, integridade de workflow e referências, compatibilidade de hash, sobreposição de contextos e exportação completa. Typecheck/build aprovado. Chromium confirmou criação de risco, associação a D.1, validação experimental e navegação nas novas áreas. Matriz mobile/teclado e execução de todos os formulários no navegador não realizadas.

### Geração de pacote candidato (Create)

Em **Novo processo** ou **Processo de teste**, selecione **Gerar JSONs**, informe a versão AA.M.N e execute a validação. O ZIP contém os arquivos de entrada do motor do Living Studio, perfis presentes, relatório, hashes e modelo de autoria completo. O motor Python canônico é empacotado por build e executado localmente em WebAssembly, sem backend ou escrita no repositório. A fixture nasce de `blank()` e utiliza as operações reais do editor; não deriva do processo Desenvolver Software.

O teste exercita `read_process` (inclusive enablers, guides e RACI) e `apply_operation_flows`, e cobre rejeição de RACI incompleta, inconsistência de operações e revisão oficial. Não modifica `releases.json`, nem declara versão vigente. Revisões de processos oficiais são bloqueadas até a materialização preservadora dos arquivos de origem; informações sem correspondência completa no contrato (grafo detalhado, FLSA, relevância, associações complementares, C/I) permanecem na autoria e são sinalizadas. O pacote candidato não garante aprovação editorial, renderização integral ou publicação.

O runtime é versionado via npm e os wheels são verificados por SHA-256 no build. A validação também pode ser executada no checkout do Living Studio com `PYTHONPATH=../.. python scripts/materialize.py modelo.json 26.12.1 candidato.zip` (a partir de prototypes/create, com as dependências Python do projeto instaladas).

### Revisões e Explore (PR 204)

O compilador aceita uma minuta nova ou derivada da fonte oficial gerada no build. A fonte integral é vinculada ao hash do pacote de autoria e aos hashes de arquivos originais; uma versão já registrada é recusada. Os arquivos históricos, imagens e perfis existentes são preservados; somente o candidato é escrito. A exportação inclui o grafo detalhado em `catalogo.grafo_execucao.bpmn_detalhado`, BPMN e SVG, relevância versionada, RACI com C/I, e um catálogo FLSA específico da versão quando presente. Os registros e associações adicionais também ficam estruturados no catálogo; nem todos os leitores apresentam todos os campos adicionais. Edições de parágrafos com links/imagens e mapeamentos incompletos são bloqueadas para evitar perda de dados.

A fixture independente de manutenção predial passa pelo `ProcessReader.render_bundle` original e gera o Explore real com suas páginas e assets. Após gerar um novo processo, **Abrir no Explore** mantém os arquivos em cache local do navegador (Service Worker, escopo isolado); nada é enviado ao servidor. O ZIP inclui o Explore estático completo. Revisões oficiais passam pelo adaptador, perfil de mapa e verificadores de relevância/FLSA; a prévia integral é disponibilizada para processos novos nesta etapa. Nenhum registro de versão vigente é reescrito.

### Consolidação Create → Explore (sincronização com main)

- A projeção usa a revisão vigente do registro, não uma versão fixa; o pacote foi validado em 26.12.21, candidata 26.12.22. A fonte continua somente para leitura.
- **Importar minuta / ZIP** aceita a minuta experimental, o modelo completo de autoria e o ZIP produzido pelo compilador. O ZIP passa pela verificação de inventário, caminhos, limites de tamanho e SHA-256 de todos os arquivos, e o modelo derivado deve corresponder exatamente à minuta e à fonte disponível. O pacote não é promovido. A importação de revisão requer a base original correspondente; não importa ZIP normativo externo sem modelo de autoria.
- Orientações com trechos ricos são editadas por segmento de texto. As referências, imagens e formatação de cada segmento são preservadas; a troca do destino de links e dos arquivos de imagem continua fora deste protótipo.
- Explore renderiza tanto processos novos quanto revisões candidatas, incluindo mapa, perfil de experiência, papéis, mascotes, RACI, relevância, FLSA e BPMN detalhado quando declarados. As associações não cobertas por seções nativas aparecem através de referências contextuais, com a modelagem complementar no leitor; registros de governança divergentes das tabelas históricas ficam explícitos nessa projeção, sem reescrever tabelas complexas.
- O teste de ida e volta valida todos os hashes do subconjunto normativo após reimportação do ZIP, preservação dos blocos não editados, imagens incorporadas e histórico, edição de trecho rico e rejeição de arquivo adulterado. O retorno ao editor restaura a minuta nesta sessão, sem publicação.

### Integridade da materialização e reabertura (7A / #127)

- Novos processos materializam ganhos de subatividades separadamente da
  orientação contextual macro e incluem métodos de habilitadores no perfil
  versionado. Revisões preservam orientação legada não alterada e as referências
  aos blocos formais; desassociação que deixaria referência inválida é bloqueada.
- Uma alteração explícita de modelo de execução não é revertida pelo texto
  geral da minuta. Novas macros materializam orientações e associações
  contextuais; campos opcionais de guias preservam showFlow.
- Registros e vínculos complementares do leitor já existentes são recuperados
  na projeção de uma revisão candidata usada como nova base, sem depender do
  ZIP original. A conversão de tabelas e blocos normativos complexos continua
  na etapa 7C; não se declara equivalência entre o registro complementar
  e sua tabela de origem.
- Testes cobrem o motor real e a reabertura por projeção de um pacote candidato
  em registro fictício temporário; não escrevem nas fontes oficiais.

### Cadastro e vínculos completos (7B / #127)

- Os quatro cadastros principais podem ser preenchidos de uma vez, inclusive
  informações complementares e relações com outros catálogos; um único
  salvamento registra a ficha e suas propriedades na minuta (um passo de
  desfazer). Campos de método têm fontes e contexto por atividade, com seleção
  de atividades e artefatos; os personagens disponíveis vêm do manifesto v2.
- A ficha permite associar, editar o contexto/operações e desassociar uma
  atividade ou macroatividade sem voltar à árvore. O vínculo macro de artefato
  é informacional e preservado como associação de autoria, sem inferir
  operações de subatividades. A matriz RACI e as orientações formais continuam
  protegidas; remoções de cadastros novos checam responsabilidades, operações,
  relevância, métodos, guias e demais referências complementares efetivas.
- A exclusão de registros novos exige confirmação; a exclusão de registros
  da revisão oficial continua bloqueada até análise de referências formais,
  inclusive conteúdo histórico. Nenhum artefato oficial é removido ou
  modificado pela interface. A edição de governança em tabelas normativas
  complexas, BPMN macro/FLSA integral, apresentação e histórico ficam nas
  próximas etapas. A validação de exportação continua sendo canônica.

### Tabelas e vínculos de governança (7C / #127)

- Diretrizes (58 regras e 34 controles na base atual), riscos, oportunidades,
  dimensões de indicadores e critérios DoR/DoD utilizam os cabeçalhos das
  tabelas de origem. A edição de linhas existentes preserva IDs de tabela,
  linha, células e blocos; novas linhas recebem índices semânticos e blocos
  canônicos também em processos criados do zero.
- Glossário e playbooks materializam texto e índices semânticos. O contexto
  de playbook é atualizado pelos vínculos do editor, com descrição no
  contrato complementar; os demais vínculos sem campo equivalente no
  modelo original permanecem em associações versionadas de autoria.
- A edição é conservadora: cabeçalhos, grupo de diretriz existente e exclusão
  de registros oficiais permanecem protegidos. Mudanças que exigiriam
  substituir links/imagens ou alterar a estrutura de múltiplos parágrafos
  são recusadas; a mensagem identifica o limite. Políticas novas recebem
  seção documental e registro de autoria, sem inventar contrato normativo.
- Teste de materialização verifica fonte nativa, preservação dos blocos não
  editados, controle de diretriz, reabertura por projeção e contexto de
  playbook. A publicação continua exclusiva de revisão aprovada.

### BPMN macro e Gestão do Fluxo (7D / #127)

- O canvas macro é editável: arraste os elementos ou conecte nós explicitamente;
  o inspetor permite editar nós, eventos, decisões, direções de paralelismo,
  condições, referências às macros e notas. O grafo macro é independente do
  fluxo detalhado de subatividades e das relações formais do mapa. Nenhum fluxo
  é deduzido do ordenamento editorial. A geração valida os nós e as conexões
  e exporta BPMN/SVG; remoção de todas as conexões detalhadas não restaura
  arestas antigas. O BPMN é documental, não executável.
- FLSA usa os tipos e campos do contrato canônico: perfis, níveis, quadros,
  colunas e mapeamentos de estados, tickets/checklists, workflows e demais
  entidades documentais. Alterações explícitas de títulos, listas vazias,
  relações, referências e contextos são reconciliadas; a validação de quadro,
  workflow, ticket pai e mapeamentos permanece no motor de Gestão do Fluxo.
  Políticas novas podem virar seções formais ou apontar para guias existentes.
  Interações transversais são materializadas na revisão.
- A reabertura da fonte publicada candidata deriva os vínculos e os grafos
  dos JSONs nativos e conserva IDs de novos registros de relação/referência.
  Minutas JSON da projeção 7C com a mesma fonte verificada são reconhecidas.
  A importação de modelos completos exige equivalência com a projeção atual.
- O teste do motor usa processo novo e revisão da fonte oficial, verifica
  listas vazias obrigatórias, IDs nativos, BPMN macro, preservação das demais
  estruturas e reabertura. Nenhuma alteração da fonte vigente ou publicação
  de processo é feita pelo editor.

### Exclusão segura (7F / #127)

- A estrutura e os quatro catálogos possuem ação de exclusão na minuta.
  A análise lista associações, RACI, regras, vínculos e transições que ainda
  impedem a remoção; itens próprios incluídos na exclusão são identificados.
  Não há cascata de dependências de outros registros. O autor deve resolver
  ou substituir referências antes de prosseguir.
- A exclusão de uma fonte oficial exige inventário explícito de IDs na
  autoria, conferência de proveniência, materialização e validação canônica
  prévias (sem publicar nem registrar uma versão de teste). O candidato
  remove a ficha e os índices/blocos próprios, preservando outros registros
  e verificando referências estruturadas restantes. Limitações da edição
  de fontes complementares podem manter uma exclusão bloqueada.
- A revisão de alterações mostra remoções; desfazer, exportar e importar
  conservam a identidade do registro e o inventário de exclusões. As fontes
  históricas e as jornadas vinculadas continuam intactas. A personalização
  visual manual (7E) foi deixada de lado; posicionamento automático permanece
  o padrão para novos processos.

### Seleção de processo e canvas contextual

O menu Processo → Carregar processo oficial lista as famílias vigentes do
mesmo registro (singular ou catálogo de famílias) utilizado no Explore.
O build gera um índice e projeções verificadas por SHA-256; a fonte integral
normalizada de cada processo só é selecionada pelo hash correspondente à
minuta. A publicação de novos processos continua sendo feita pelo fluxo
autorizado do repositório; o editor não grava nas fontes publicadas.

A árvore é o único visualizador da hierarquia. O canvas de processo tem
nível macro e detalhamento por macroatividade. Em Gestão de fluxo, Flight
Levels e boards são organizados pelo catálogo FLSA; o board exibe colunas e
mapeamentos de estados reais, e a ordem pode ser alterada por setas. O
workflow mostra as transições explícitas, inclusive as de qualquer estado;
permite adicionar/remover transições e consultar a lista acessível. Selecionar
uma coluna, workflow ou tipo de ticket abre seu cadastro. Os demais campos
continuam no painel de propriedades. Não há sincronização com Jira nem dados
operacionais simulados.

### Validador integrado (#127)

**Validar minuta** e **Gerar JSONs** abrem o mesmo painel de diagnóstico e
usam o mesmo compilador Python, com versão candidata explícita. Validar
minuta inicia o motor automaticamente quando não há erros locais; o próprio
resultado canônico pode ser baixado ou aberto no Explore, sem recompilar ou
publicar. Alterar a versão proposta invalida o resultado. Fechar o painel
cancela o worker; reabrir avalia a minuta atual.

A pré-validação agrega os erros de estrutura, catálogos, referências,
proveniência, RACI e fluxo, com navegação para elementos identificados.
As seções complementares (guias, métodos, glossário, governança, relevância,
Gestão do Fluxo, apresentação e classificação de operações) passam pelo
validador de registros e pela materialização canônica. O motor verifica os
contratos da fonte, perfis, exclusões e renderização; não substitui aceite
normativo, visual ou publicação. Avisos editoriais não bloqueiam a geração;
processos históricos sem BPMN detalhado não recebem conexões inventadas.
O painel agrega diagnósticos locais e mostra o erro canônico quando o
compilador interrompe a validação; não afirma enumerar todas as falhas
canônicas subsequentes. Indisponibilidade do runtime não equivale à aprovação.

O teste Node inclui minuta vazia, macroatividade vazia, atividade isolada,
responsável A ausente, múltiplos diagnósticos e fixture consistente. A suíte
canônica existente continua verificando RACI, referências, preservação da
fonte, reabertura e materialização de todas as famílias de registros.
