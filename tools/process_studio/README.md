# Process Studio

O Process Studio publica a definição formal de processos no mesmo site estático das jornadas, sob o namespace `processes/`. O registro de versões define a revisão vigente. O [Playbook v0.11](https://playbook-dps-09.workspace-cp-0473.chatgpt.site/) serve como referência histórica de interface e navegação.

A abertura reproduz o mapa e o painel do protótipo para navegar pelo conteúdo da v0.12. O painel do mapa não repete o atalho **Como o processo flui**: o guia FLSA, quando disponível, apresenta a leitura didática; sequência, paralelismos, regras e conexões continuam na documentação formal. **Documentação do processo** abre o índice clássico em `indice.html`, com barra global, retorno ao mapa, busca, BPMN, exportações e tema compartilhado. As rotas históricas de visão geral e fluxo continuam disponíveis; não são atalhos da abertura. Consultas contextuais continuam no leitor sobreposto.

## Estado da versão publicada

`process-content/releases.json` identifica o processo, a versão vigente e seu estado público. O build lê o JSON versionado e aplica o registro ao modelo em memória. A página apresenta o estado como **Versão vigente**.

Para reproduzir a publicação localmente, informe o registro ao build:

```sh
python tools/build_journey_site.py --registry process-content/releases.json --output /tmp/living-studio
```

O adaptador preserva o estado editorial da fonte. Use o registro de publicação para reproduzir o estado oficial na prévia.

## Validar uma minuta local

O adaptador usa o formato de origem `schema_version: "1.0.0"` empregado na minuta v0.12. A versão do processo, o estado editorial e os IDs são preservados. O CLI recebe o caminho do JSON e escreve o resultado em stdout.

```sh
python -m tools.process_studio.adapter /caminho/para/processo.json
python -m tools.process_studio.adapter /caminho/para/processo.json --model
python -m unittest tools.process_studio.test_adapter
```

Por padrão, a saída é um relatório com a cobertura, os vínculos verificados e o SHA-256 da origem. `--model` emite o modelo de leitura local, com os blocos alcançáveis desde a abertura e as seções, incluindo as células das tabelas. O histórico é verificado na origem. Ele fica fora da projeção, junto com os apontadores para blocos substituídos. A projeção mantém os IDs de destino dos links internos e inclui imagens referenciadas por blocos ativos após conferir tamanho e hash.

O modelo inclui conteúdo da origem e deve receber o mesmo tratamento de acesso que a minuta. O adaptador roda sob demanda, separado do build do site. A validação confere estrutura e consistência das referências. A aprovação normativa e a fidelidade visual dependem das respectivas revisões.

## Prévia navegável local

Selecione na linha de comando os IDs de uma macroatividade e de uma subatividade. Para testar Descobrir Solução e D.1 com a minuta v0.12:

```sh
python -m tools.process_studio.preview /caminho/para/processo.json --output /caminho/para/previa --macro D --activity D.1
python -m http.server 8765 --bind 127.0.0.1 --directory /caminho/para/previa
```

Abra `http://127.0.0.1:8765/processes/cpqd-desenvolver-software/0.12/index.html`. O índice leva à macroatividade e à atividade selecionadas. Cada artefato vinculado tem uma página com URL própria e retorno à atividade. O visual usa os tokens e o seletor de tema compartilhados. O tema persiste no navegador entre páginas servidas pela mesma origem.

Use um diretório de saída novo fora da árvore versionada. A prévia contém HTML renderizado a partir da minuta e roda com o servidor restrito ao loopback. A geração da prévia é um comando separado do build de publicação.

```sh
python -m unittest tools.process_studio.test_adapter tools.process_studio.test_preview
```

## Leitor local da documentação

O leitor gera as seções ativas na ordem de navegação do JSON, com links por seção e por bloco. O catálogo, a galeria de papéis e o glossário têm endereços próprios. A busca usa um índice local gerado somente com conteúdo ativo. Uma consulta pode ser reaberta pela URL da busca, e cada resultado aponta para o trecho ou a ficha correspondente.

```sh
python -m tools.process_studio.reader /caminho/para/processo.json --output /caminho/para/leitor
python -m http.server 8765 --bind 127.0.0.1 --directory /caminho/para/leitor
python -m unittest tools.process_studio.test_reader
```

Abra `http://127.0.0.1:8765/processes/cpqd-desenvolver-software/0.12/index.html` para a minuta v0.12. O HTML e o índice de busca contêm material da minuta. Use um diretório novo fora do Git e mantenha o servidor no loopback. As páginas e os links funcionam com JavaScript desativado. O seletor de tema e a busca no índice local usam JavaScript.

## Exportações do leitor

O índice clássico mostra o BPMN e oferece acesso à documentação completa e ao fluxo operacional. A rota histórica de visão geral também permanece válida. O mesmo SVG aparece na visualização da documentação e no arquivo `documentacao.md`. O arquivo `documentacao.zip` inclui o Markdown, as imagens do documento e o BPMN editável para abrir localmente. Os links para fichas e páginas externas ao documento apontam para a navegação do site.

O build gera essas saídas na rota `processes/<id>/<versão>/` a partir do conteúdo ativo. A fonte da versão fica no Git em `process-content/`, e `process-content/releases.json` registra a versão vigente. Cada publicação inclui todas as versões autorizadas.

O `processo.bpmn` inclui geometria BPMN DI e usa `isExecutable="false"`. Se `fluxo_principal_mapa` estiver declarado, usa a sequência e os paralelos desse recorte. Macroatividades de apoio aparecem isoladas. Na ausência desse campo, usa transições explícitas com saída e entrada inequívocas. A ordem de leitura, as relações entre artefatos e regras textuais não estabelecem fluxo de controle. Um BPMN operacional exige a modelagem da sequência entre subatividades, dos eventos, das condições e das responsabilidades de execução.

## Mapa de relacionamentos em 3D

O mapa da [issue #135](https://github.com/stancato-cpqd/Living-Studio/issues/135) usa uma rota por revisão publicada, acessível pelo botão discreto **3D** nos controles do mapa ilustrado. Para testar localmente, gere o site e sirva a saída pelo loopback. Escolha uma pasta de saída nova.

```sh
python tools/build_journey_site.py --registry process-content/releases.json --output /caminho/para/previa
python -m http.server 8765 --bind 127.0.0.1 --directory /caminho/para/previa
```

Abra `/processes/cpqd-desenvolver-software/<versão>/mapa-3d.html`. O seletor permite trocar a revisão dentro da mesma família, e o retorno leva ao mapa ilustrado da revisão exata. O build também aceita um catálogo multiprocesso; cada família recebe rotas próprias e somente revisões publicadas. Comece pelas macroatividades ou busque por um ID como `ART-004`. A ficha permite seguir cada conexão e consultar os registros de origem, inclusive quando uma camada ou um conector estiver oculto. As setas indicam transições, hierarquia, fluxos com entrada ou saída declarada e o sentido do registro nas relações entre artefatos.

Para consultar habilitadores, busque pelo nome ou ID ou use **Exibir todos** com a camada **Habilitadores** ativa. Os conectores distinguem **Orientações de habilitadores** (legado), **Ganhos de habilitadores** e **Orientações do processo**, indicando as fontes reais sem duplicar registros. A ficha do nó leva à documentação do habilitador na mesma revisão.

O build com `--registry` integra o mapa e seu atalho por padrão pelo `ProcessCatalog`, sem alterar o catálogo nem promover versões. A opção `--no-relationship-map` omite ambos; `--preview-relationship-map` permanece compatível. A arquitetura separa modelo e apresentação:

- `relationship_projection.py`: único adaptador do leitor validado por revisão; distingue vínculos declarados de projeções derivadas e preserva operações, contextos, RACI e fontes.
- `relationship_graph.py`: modelo de leitura normalizado (schemaVersion, processId, processVersion, nós com tipo e ID e arestas agrupadas com registros de origem). IDs de nós são locais à revisão; não combinar grafos de famílias diferentes sem qualificação. Não é um novo contrato normativo.
- `relationship_layers.py`: projeção opcional de guias, catálogos FLSA (tickets distintos de artefatos, quadros, workflows, estados, referências) e jornadas vinculadas à revisão exata. Usa os catálogos validados e o mapeamento de eventos do motor de jornadas; não infere vínculos nem altera conteúdo publicado.
- `relationship_visuals.py`: símbolos do design system e retratos da biblioteca versionada (incluindo personagens dos habilitadores somente se configurados); metadados exclusivamente visuais.
- `relationship_map.py` e `relationship_map/`: geração de páginas por revisão e recursos compartilhados; `graph-view.js` calcula layout e visibilidade, `canvas-view.js` projeta/desenha e seleciona por posição, e `relationship-map.js` controla interação, filtros e fichas. Nenhum desses módulos interpreta JSON normativo.

A responsabilidade final tem conector próprio e não implica execução. Ganhos não são obrigações. Relações de artefatos não significam necessariamente dependência causal. Novas camadas podem ser adaptadas ao mesmo modelo sem alterar o motor; os agrupamentos são apenas visuais, sem criar vínculos; análise de impacto normativo permanece fora deste incremento. A issue #138 continua sendo a referência para mudanças normativas.

A barra de visões temáticas, legenda clicável, agrupamentos por tipo e proximidade, foco e zoom semântico permitem alternar entre visão geral e detalhes. Agrupamentos não representam entidades normativas; clique ou amplie para ver seus membros. Os estilos de relações distinguem as famílias, enquanto a seta conserva a direção formal.

A transformação e o isolamento do build são verificados por `python -m unittest tools.process_studio.test_relationship_map`; o grupo complementar process-ui executa a regressão de browser `test_relationship_map_browser` em Chromium/WebKit. O build oficial inclui o mapa e a regressão verifica a navegação de ida e volta na revisão exata.

## Mapa ilustrado local

O leitor gera a aba **Mapa** quando o JSON contém macroatividades. As estações seguem a ordem de `catalogo.macroatividades` e apontam para as seções do índice semântico quando disponíveis. Quando o catálogo declara o campo opcional `transicoes_macroatividades`, o mapa desenha os pares direcionados `[origem, destino]` exatamente como foram declarados, usando IDs de macroatividades. Mais de um destino na mesma origem forma uma ramificação. Arestas para uma estação anterior e ciclos na própria estação são tracejados. Cada par deve ser único e seus dois IDs precisam existir no catálogo.

Por exemplo, `"transicoes_macroatividades": [["D", "A"], ["D", "P"], ["P", "D"]]` cria duas saídas de D e um retorno de P para D. Uma lista vazia deixa as estações sem conexões. Quando o campo está ausente, como no JSON v0.12 original, as setas conectam as estações vizinhas e representam a sequência de leitura.

O campo opcional `catalogo.grupos_paralelos_macroatividades` agrupa dois ou mais IDs em uma faixa. Exemplo para o processo Desenvolver Software: `[["A", "P"], ["I", "V"]]`. Cada macroatividade pode participar de uma faixa. A faixa ocupa a posição do primeiro membro na ordem do catálogo. Sem transições explícitas, as setas de leitura ligam faixas vizinhas e estações individuais. As transições explícitas continuam valendo em mapas com faixas. As faixas descrevem concorrência e as setas inferidas servem para navegação editorial.

```sh
python -m tools.process_studio.reader /caminho/para/processo.json --map-profile /caminho/para/perfil.json --output /caminho/para/previa
python -m http.server 8765 --bind 127.0.0.1 --directory /caminho/para/previa
python -m unittest tools.process_studio.test_process_map
```

O parâmetro opcional `--map-profile` reaproveita as ilustrações e animações do Playbook. O leitor associa o mesmo ID de processo e cada `macroatividade_id` à ilustração WebP relativa e ao SHA-256 do inventário local. Macroatividades sem arte recebem uma estação padrão. A geometria e as conexões do perfil antigo são dispensáveis. Os recortes e efeitos opcionais continuam usando os espaços `rig_artboard` e `effects_artboard`.

O mapa oferece zoom, enquadramento e foco nas estações. A lista de macroatividades abre as mesmas seções pelo teclado ou com JavaScript desativado. As preferências de movimento reduzido do sistema também se aplicam ao mapa.

Mantenha o perfil, as artes do Playbook e a prévia fora do Git enquanto a distribuição estiver em revisão. A geração ocorre no leitor ativado localmente.

O campo opcional `catalogo.regras_mapa_macroatividades` destaca regras com macroatividade, tipo, título, descrição e referência a um bloco ativo do documento. Os tipos cobrem caminho condicional, prontidão, retorno, bloqueio e autorização. Uma regra de retorno lista os IDs de destino e exige a transição correspondente no JSON. Caminhos por uma estação condicional ficam pontilhados. As regras são referências de leitura e decisão humana.

Para diagramas com uma ordem principal, o catálogo pode declarar o campo opcional `fluxo_principal_mapa`. Sua lista `etapas` aceita estações, grupos, ramificações paralelas e subprocessos. Grupos podem referenciar IDs de Flight Level do índice semântico. A lista `apoio` mantém estações condicionais fora da sequência principal. A visão principal exibe apenas as conexões de sequência e de abertura e fechamento do paralelo. O painel ao lado mantém as regras, inclusive retornos e decisões, com links para as referências do processo.

## Prévia integrada local

O comando de build do Living Studio aceita um JSON local de processo e, quando disponível, seu perfil de mapa:

```sh
python tools/build_journey_site.py --process-source /caminho/processo.json --map-profile /caminho/perfil.json --output /caminho/previa/living-studio
python -m http.server 8765 --bind 127.0.0.1 --directory /caminho/previa
```

Abra `http://127.0.0.1:8765/living-studio/`. A raiz apresenta a entrada institucional (#182), com o card do processo, jornadas publicadas vinculadas e busca. O cabeçalho do player oferece **Processos**, e a navegação do mapa oferece **Jornadas**. O retorno explícito ao início pelo cabeçalho também está disponível no leitor clássico; apenas o retorno ao mapa e ao início são exceções à navegação isolada do clássico. A última jornada pode ser retomada opcionalmente. Os links entre módulos são relativos ao mesmo site e funcionam sob um prefixo de URL.

A opção `--process-source` habilita a integração. O build padrão do catálogo de jornadas continua disponível com apenas `--output`. Gere a prévia integrada fora do Git e sirva no loopback. No build de publicação do Pages, o GitHub Actions fornece o JSON, o perfil e o registro de publicação a partir de `process-content/`.

## Integração do conteúdo

1. Revisar o formato e o conteúdo antes de ativar o Process Studio na publicação. Tratar separadamente a identidade do processo, sua versão e a versão do formato. Manter a leitura dos formatos publicados.
2. Renderizar a hierarquia, os fluxos informacionais, os papéis, os artefatos, as entradas, as saídas, os indicadores, as políticas e o glossário com o [Design System e o tema](../../design-system/README.md). Os modos estruturados preservados pelo adaptador orientam a resolução das referências. Quando declaradas no catálogo, as transições também alimentam o mapa.
3. Resolver personagens, cenários e demais referências visuais pelos manifestos da biblioteca compartilhada com versão explícita. Um papel pode referenciar vários personagens. Resolver a identidade visual fora do conteúdo formal mantém estáveis as responsabilidades do processo.
4. Resolver links para jornadas pelo ID do catálogo publicado. Prever vínculos opcionais a uma versão exata de processo e, quando aplicável, a IDs de atividades ou subprocessos. A relação poderá ser mantida como metadado de integração sem migrar o contrato de replay. Validar vínculos e versões sem depender deles para reproduzir uma jornada.
5. Quando houver conteúdo verificável, revisar a ativação da rota de Processos e a navegação para Jornadas e Configurações Gerais. Preservar a entrada institucional da raiz, URLs legadas e preferências armazenadas. Testar links em publicação com prefixo, referências ausentes, versões anteriores e navegação de ida e volta.

O mapa editorial da skill Process Designer continua ligado ao roteiro e ao handoff de autoria. Consulte o [ADR 003](../../docs/ADR-003-PLATAFORMA.md).

## Identidade visual dos papéis

O leitor usa `process-content/<versão>/role-map.json` somente para o processo e revisão exatos, valida a cobertura integral dos papéis e os IDs do manifesto. Cada avatar compartilhado é exportado uma vez por personagem na galeria; papéis com múltiplas opções mostram todos os avatares. Retratos do perfil local permanecem como fallback para outros processos/versões e suas URLs anteriores são preservadas. O mapeamento não altera o JSON formal nem a autoridade dos papéis.

### Ações de artefatos por etapa

No leitor e painel do mapa, o propósito e toda a descrição da execução aparecem juntos antes de Aplicabilidade e Apoio AI-Assisted; os detalhamentos da execução são exibidos em lista quando houver. Artefatos vem por último, com uma divisória discreta antes do subtítulo, sem card interno, divisórias entre itens ou nota redundante, com badges junto ao nome e quebra natural em telas estreitas. Os badges são derivados das operações da interação do artefato com aquela atividade, sem duplicar a classificação nos dados: U (Consultado), C (Criado), A (Atualizado), V (Validado), P (Publicado), e F (Concluído, reservado para versões que declarem explicitamente essa operação). As ações são previstas, não estados observados; continuam sujeitas à aplicabilidade e às condições da ficha. Sem operação declarada, exibir “Ação não especificada”. Preserve `papeis_fluxo` para o fluxo informacional, as referências e a validação bidirecional; nunca infira uma ação de “intermediário”. A v0.12 já registra as ações dos 327 vínculos, incluindo operações condicionais, portanto não requer migração do JSON.

**Fluxos das operações.** Os perfis versionados `process-content/operation-flows/<versão>.json` classificam cada ART/atividade/índice de ocorrência/operação (e interações transversais) como normal ou alternativo; cobertura e valores são verificados no carregamento do registro. A classificação é editorial e não modifica a versão formal nem as condições. O badge padrão mantém sua cor e formato mesmo quando a operação é condicional. Somente desvios reais (Discovery simplificado, acionamento de Setup, correção/reteste) recebem contorno tracejado e símbolo de ramificação; criar/atualizar/reutilizar conforme a necessidade não constitui desvio por si só. Se a mesma operação estiver em ambos os caminhos, mostre dois badges, cada qual com suas próprias condições. Clique/toque/teclado consulta condições e contexto também nos badges normais; os eventos observados nas jornadas continuam sem marcador de fluxo. Fontes sem classificação explícita usam badge normal, sem inferência por condição ou relevância.

A natureza visual de cada artefato é carregada de `artifact-types.json`, extensão versionada do catálogo. O ícone é marcador da lista recuada e é reutilizado no catálogo e na lista da macroatividade, sem substituir o tipo descritivo nem os badges. O adaptador valida a cobertura dos IDs; para fontes anteriores sem extensão, o ícone neutro é exibido. A classificação não altera os 327 vínculos da v0.12.

### Organização do playbook por macroatividade

Na visão interativa, renderize diretamente título e descrição da macroatividade, sem agrupador Visão geral. Os contextos de atividades colaborativas ficam sempre visíveis junto da descrição, com ícone discreto, link para a macroatividade relacionada quando resolvida no catálogo e as âncoras originais, sem título colapsável. Aplicabilidade geral e Critérios de conclusão têm ícones lineares próprios, iniciam recolhidos e precedem Atividades. Mostre a contagem dos critérios a partir dos blocos da fonte. Numere as atividades pela ordem de leitura. Depois delas, apresente Papéis e responsabilidades, Artefatos, Habilitadores, Guias e técnicas, Riscos e controles e Diretrizes transversais no mesmo nível visual, sem o título intermediário Recursos da macroatividade, omitindo seções sem conteúdo e mantendo as divulgações recolhidas. Orientações de responsabilidade ficam recolhidas dentro de Papéis e responsabilidades; orientações sobre artefatos, dentro de Artefatos. Use título menor, ícone discreto, alinhamento com o conteúdo do grupo e preserve as âncoras, a expansão por busca e a navegação por teclado. Separe somente os grandes blocos com divisores. Remova os atalhos redundantes no início da macroatividade, sem remover âncoras, destinos de busca ou links contextuais. Cada card de atividade expandida mantém descrição seguida de Aplicabilidade, Orientações, Papéis envolvidos, Artefatos, Habilitadores e Guias e técnicas somente quando aplicáveis. Todos os títulos têm mesmo nível visual, alinhamento, ícones e recuo; sem divisores internos. Critérios locais só quando explicitamente declarados na fonte. Habilitadores (incluindo IA-assisted e Jataí, quando aplicáveis) e Guias e técnicas ficam em menus recolhíveis. Preserve responsabilidades contextualizadas e badges de operações previstas. A lista consolidada de Artefatos é única por ID e abre o histórico **previsto** de interações por atividade (inclusive contextos colaborativos); mantém o ícone, link para ficha e badges de ações previstas, sem exibir os papéis informacionais (preservados em `papeis_fluxo` no JSON formal) nem inferir fronteiras, ordem obrigatória, conclusão ou execução. A visão interativa não repete `fluxo_macro` como uma lista independente de Entradas e saídas; preserva a semântica no catálogo, os destinos de busca e a documentação completa. Mostre Critérios de conclusão em seção recolhível própria logo após Aplicabilidade, com ícone de checklist e contagem derivada; não invente critérios locais ausentes. Agrupe as orientações de habilitadores em uma seção Habilitadores, somente se houver conteúdo aplicável, preservando os links e âncoras de origem; não codifique nomes de habilitadores na interface. Não duplique conteúdo em novas fontes, não mude IDs/versões nem converta ações previstas em eventos observados nas jornadas. Valide todas as macroatividades, links, temas e regressões integradas de jornadas.

**Leitura focada (26.12.16 e revisões com responsabilidades estruturadas, #134).** Esta projeção substitui o inventário na visão interativa: macroatividade com objetivo e atividades em primeiro plano, sem listas consolidadas de papéis/artefatos nem grupos agregados de Habilitadores ou Guias e técnicas; aplicabilidade, critérios de conclusão, riscos e diretrizes da macroatividade permanecem. Habilitadores e guias ficam nas subatividades pertinentes e nos catálogos; as orientações de nível macro permanecem nas respectivas fichas e fontes formais; a documentação formal continua acessível por link e pela busca. Na atividade, mostre descrição, executores, responsáveis por revisão/decisão, entradas relevantes e até três artefatos resultantes. O artefato é o badge clicável; operações previstas de resultado aparecem no infinitivo, como texto discreto, com botões sem fundo para consultar as mesmas condições/contexto. Preserve o símbolo de fluxo alternativo quando aplicável. Classifique entradas pela direção informacional declarada (não pelo verbo Consultar); validação de uma entrada não a transforma em saída. Priorize relevância editorial, operações não condicionais e handoffs técnicos essenciais identificados em activity_focus.py. Condições permanecem consultáveis; entradas de menor relevância ficam recolhidas. Artefatos de entrada e saída aparecem uma única vez, entre os resultados. Oculte a operação U em artefatos mistos e papéis apenas colaboradores, sem retirar vínculos do catálogo. Entradas e artefatos resultantes complementares são divulgados com controles locais “Mais N” e “Menos”, dentro das respectivas seções. Aplicabilidade, orientações, referências contextuais, exceções e guias têm divulgações independentes, recolhidas por padrão, sem o agrupador “Mais detalhes”. Habilitadores permanecem visíveis em badges. Não apresente categorias vazias nem legendas repetidas; a busca abre os níveis necessários. No leitor clássico da revisão vigente, suprimir as listas consolidadas e manter âncoras e orientações; as jornadas, fontes normativas e layout histórico não mudam.

**Perspectivas inversas (ficha de papel e artefato).** Para a revisão estruturada, a ficha de papel (modal e leitor) mostra atividades com execução/revisão/decisão formal, agrupadas por macroatividade, com badges de artefatos e verbos em texto acionável. A ficha de artefato mostra finalidade e atividades com operações de resultado, exibindo os papéis efetivamente responsáveis **por operação**, e não combinações deduzidas de listas independentes. A.1 preserva o executor da atividade sem resultado formal; consultas/colaboração não aparecem na leitura principal. Condições e responsabilidades exatas são recuperáveis pelo tooltip, incluindo a distinção entre executar e revisar/decidir. Detalhes editoriais, conteúdo mínimo, suficiência, aplicabilidade, vínculos completos (incluindo consulta e colaboração), exceções e guias ficam em divulgações independentes sob Mais detalhes na ficha. Preservar links para o mapa, leitores clássicos, temas, teclado/toque e dados; versões históricas mantêm a projeção anterior.

### Ordem didática de artefatos no Process Studio

- Na atividade, ordenar de forma estável pela primeira ação de maior precedência declarada para aquele artefato: Consultado → Criado → Atualizado → Validado → Publicado ou Concluído (mesma prioridade) → Ação não especificada/ação sem precedência conhecida. Se houver várias ações, usar a de menor posição nessa ordem e preservar todos os badges; empates mantêm a ordem do fluxo de origem.
- Na macroatividade, apresentar cada artefato uma única vez, pela primeira aparição na ordem de leitura das atividades (usando a ordenação acima para desempate). Depois, incluir os vínculos exclusivamente colaborativos na ordem dos contextos e os vínculos da macroatividade sem interação local ou colaborativa, preservando a ordem do catálogo para estes últimos. O detalhe do artefato continua na ordem de leitura das atividades e contextos.
- Essas são projeções de apresentação, não alteram o JSON formal, as condições, as operações, os papéis informacionais, a topologia nem o replay. Não inferir sequência obrigatória de execução, publicação ou conclusão a partir da posição. Validar listas e vínculos de todas as macroatividades/atividades e regressões das jornadas publicadas.

### Navegação inicial por perspectiva e referência

Mantenha Papéis e responsabilidades e Artefatos como os únicos cards ilustrados de Explore por perspectiva: dois cards de mesma largura, altura, proporção de imagem (20:11), tipografia, contador e chevron alinhados. Use ilustrações 3D Soft Glass coordenadas: equipe canônica e composição de documentos/tickets/fluxos na mesma paleta e iluminação; sem texto incorporado. Preserve a arte de papéis existente e use WebP versionado para a arte de artefatos. Abaixo dos dois cards ilustrados, Habilitadores e Guias e técnicas (quando disponíveis) compartilham uma lista compacta, com divisor interno e ícones sem fundo colorido, igual ao estilo de Referências do processo, que agrupa Glossário e Documentação. O fluxo formal permanece acessível via documentação e a leitura didática via guia FLSA. A diferenciação é semântica: perspectivas de atuação e de artefatos versus recursos de consulta. Preserve todos os destinos, diálogos, fallback sem JavaScript, contadores dinâmicos e temas claro/escuro; não mova dados no JSON formal. Verifique a simetria e o carregamento das imagens em mobile, a abertura do glossário, navegação por teclado e o build integrado das jornadas.

## Habilitadores estratégicos

O adaptador carrega a extensão `enablers.json` opcional da versão do processo e deriva as relações nos dois sentidos, extraindo as orientações IA-assisted dos blocos formais. A navegação Habilitadores em Explore por perspectiva oferece galeria, ficha, destaque no mapa e saltos para atividades; a leitura clássica, busca, glossário, exportação e contexto da jornada reutilizam o modelo. As orientações de IA-assisted, Jataí e demais habilitadores aparecem juntas sob Habilitadores apenas quando aplicáveis. Não criar novo passo no fluxo, não inferir reúso a partir da jornada de evolução da Jataí. A partir da revisão 26.12.18, quando a extensão declara `ganhos` e `orientacoes_processo`, a segunda relação referencia os blocos ativos de orientação da atividade, e apenas a primeira é apresentada como contribuição do habilitador (badges, destaque e percurso do personagem). A ficha compartilhada, inclusive no diálogo do mapa, separa Orientações do processo de Ganhos do habilitador. A atividade pode ter um, ambos ou nenhum dos conceitos; não crie badge de ganho para uma orientação de processo isolada. A documentação clássica, a busca e o Markdown usam os mesmos dados, e versões históricas mantêm sua semântica. Ver `process-content/README.md` e `contracts/PROCESS_DRIVEN_JOURNEYS.md`.


## Onboarding compartilhado da plataforma

O tour é uma camada de apresentação, não uma atividade, evento ou beat. Use o motor ativo em `design-system/onboarding.js` e `design-system/onboarding.css`, com adaptadores independentes em `tools/journey_player/journey-onboarding.js` e `tools/process_studio/process-onboarding.js`. Preserve o snapshot do compilador e a chave de conclusão existente das jornadas; o processo possui chave própria. O botão Ajuda usa o mesmo ícone e posição na barra global, imediatamente antes de Configurações, em ambos os módulos; não o duplique na barra contextual da jornada. Ao evoluir menus, painéis ou seletores, revise as etapas, alvos e estados de prévia, mantendo ajuda para repetir, dispensa, foco restaurado, navegação por teclado, temas e mobile. O tour não deve criar eventos, alterar o cursor, mudar o JSON formal nem deixar histórico de navegação de demonstração. Use `skipTour` para QA não dedicado; execute também o teste específico do onboarding e as regressões de jornadas.

### Grafo de execução tipado (revisões opt-in)
Quando `catalogo.grafo_execucao.schema_version` é 1, as macroatividades declaram natureza e escopo; as relações nomeadas distinguem sequência, retorno, acionamento, habilitação e consolidação. IDs de agrupamentos em `fluxo_principal_mapa` são estáveis e não representam macroatividades. `presentation.json.projecao_grafo.agregacoes` referencia relações reais de mesmo tipo e condição, entre membros efetivos dos extremos. O adaptador rejeita apoio compulsório na sequência. A vista inicial agrega conexões de sequência entre grupos visíveis em uma única seta, independentemente das condições individuais (que permanecem intactas na lista contextual). Mantenha o eixo principal centralizado, grupos paralelos simétricos e habilitadores em faixa lateral à direita; o foco revela relações individuais legíveis e a lista contextual oferece os retornos e casos em que o desenho ficaria sobreposto. No mobile, a lista contextual preserva toda a semântica sem exigir linhas adicionais.

O BPMN descritivo pode declarar nós, fluxos, condições e geometria em `grafo_execucao.bpmn`. Ele mantém início e fim independentes para atividades compartilhadas e para o escopo de release, sem converter consolidação visual em fluxo obrigatório. Não se trata de workflow executável. Revisões legadas continuam usando a projeção anterior. Teste com `python -m unittest tools.process_studio.test_execution_graph` e execute o build multiversão e as regressões de jornadas, temas e navegação.

### Relevância editorial por atividade e macroatividade

Consulte/atualize `process-content/relevance/<versão>.json` para a revisão exata do processo. Classifique cada vínculo de papel e artefato como principal ou secundário pelo propósito local, não por RACI, operação ou frequência. Priorize atores diretamente envolvidos e insumos/resultados definidores; preserve todos os demais no grupo “Outros” com contador e expansão local acessível. Nenhuma lista não vazia pode ficar sem principal. Não altere fontes formais publicadas, nem replique a classificação em beats ou sidecars de jornadas; relevância visual não muda responsabilidade, aplicabilidade ou rastreabilidade. Preserve a ordem em cada grupo, busca com expansão automática de ocorrências, leitura formal e galerias completas. Valide cobertura, ambos os temas, desktop/mobile, teclado e todas as jornadas.

### Diagnóstico e custo da CI

O workflow compila a jornada comercial e o catálogo uma única vez, depois verifica a integridade da publicação e executa cada suíte em etapa nomeada com limite de tempo. O deploy depende de todas elas, sem `continue-on-error`. Os testes de relevância percorrem cada grupo de cada estação nas versões publicadas, nos temas claro/escuro e larguras 390/1440; mantêm uma atividade aberta por vez, usam foco sem rolagem e teclas nativas, com progresso por estação e diagnóstico de bloqueio. A verificação de versões registra também o progresso do WebKit. Não substitua a interação real por alterar diretamente o estado do grupo nem reduza a matriz para acelerar. O cache pip usa o manifesto do compilador fixado no Git; as saídas compiladas não são reutilizadas entre commits.

## Guias e técnicas versionados

O adaptador valida `guides.json` e as referências `guias` do catálogo formal; Markdown seguro (markdown-it, HTML desabilitado) e imagens locais são renderizados como páginas estáticas em `guias/<id>/index.html`. O catálogo é agrupado por categoria e possui navegação a partir de mapa, atividades, papéis, artefatos, busca e documentação. `showFlow` é uma capacidade genérica que utiliza as ilustrações e o grafo da revisão, além do BPMN já compilado. Fontes sem guias não exibem a seção. O índice de busca inclui o texto original e o ZIP formal traz o Markdown dos guias associados. Não usar guias para alterar condições, autoridades ou obrigatoriedades. Testes: `python -m unittest tools.process_studio.test_guides`.


### Leitura focada e seletor de versão no Playbook

O índice mantém o mapa em destaque; ao selecionar uma macroatividade, expanda o painel para cerca de 75% no desktop (sobreposição discreta de 10 px) e reencaixe a estação visível durante a transição sincronizada de 440 ms. No mobile, reduza a altura do mapa e preserve toda a largura de leitura; ao voltar ao índice, restaure o enquadramento e tamanho inicial. Respeite movimento reduzido, retorno, links diretos, busca, teclado, onboarding e recolhimento manual. Mantenha nome do processo e seletor compacto de versão no topo do painel em ambos os estados, sem repetir versão/estado; Histórico de versões é a última opção do seletor e mantém a rota original. Derive vigência do registro publicado, preserve as versões históricas e os vínculos das jornadas. Valide Chromium/WebKit, clareza nos dois temas, desktop/mobile, todas as versões e jornadas, sem alterar fontes formais ou replay.

### Perfis de papéis e contexto de origem

Nos perfis de papéis da galeria interativa, use uma hierarquia recolhível em três níveis: macroatividade (ícone e título), atividade (recuo, subtítulo e divulgação própria), responsabilidades contextualizadas por artefato. Os links para saltar ao mapa ficam distintos dos controles de expansão e têm nomes acessíveis. Na abertura a partir de macroatividade ou atividade, transmita ambos os IDs aplicáveis, expanda somente a macroatividade e a atividade de origem quando houver, dê foco ao cabeçalho, posicione a rolagem dentro do diálogo e sinalize o contexto atual com texto e destaque sutil. A partir da galeria, comece com macroatividades recolhidas; ao fechar, restaure foco e rolagem da origem, exceto quando o usuário navegar explicitamente para outro destino. Preserve todas as responsabilidades, links, versões, papéis secundários e fallback formal. Valide os vínculos de todos os papéis, a navegação contextual real, os dois temas, desktop/mobile e jornadas em Chromium e WebKit; não altere JSON formal ou replay.

### Entrada por URL histórica
O registro gera um aviso em todas as páginas HTML históricas do leitor e do mapa, com destino vigente baseado nas rotas realmente compiladas e nos IDs de atividade/fragmento. O navegador diferencia entrada direta/externa, navegação interna e troca deliberada de versão pelo referenciador de mesma origem; a dispensa é temporária à consulta na aba. Sem referenciador, prioriza a segurança e apresenta o aviso. O seletor mantém a sinalização textual e cromática independente da dispensa. Nenhuma jornada ou fonte publicada é reescrita.

### Fichas contextuais (#128)

Papéis, artefatos e habilitadores usam o mesmo popup central, com a escala das fichas de habilitadores. O painel lateral é reservado à leitura da atividade selecionada. O cabeçalho compartilhado apresenta primeiro nome e identidade (tipo, ID e ícone), com fundo lavanda suave; **Voltar** e o breadcrumb aparecem quando há navegação encadeada. O botão X e Escape retornam à atividade, galeria ou resultado de busca de origem. Os links explícitos **Abrir no mapa** e **Abrir na documentação clássica** levam ao destino indicado. Os tooltips dos badges continuam disponíveis por mouse, foco e toque. O perfil de papel apresenta atuação, atividades, contribuições, exceções e guias conforme os vínculos da revisão, com as atribuições completas acessíveis em uma única seção.

Para adicionar um ponto de entrada, use um link para a rota canônica da entidade na revisão renderizada. `entity_card`, em `playbook.py`, gera a estrutura comum e registra a rota em um template. `playbook-library.js` resolve os links da mesma revisão, monta apenas a ficha ativa e preserva histórico, divulgações, foco e rolagem. O contexto do papel vem de `data-role-macro` e `data-role-activity`, ou da atividade de origem. Os fragmentos de método abrem o trecho correspondente. O mapa de relacionamentos (#135) pode reutilizar as rotas e o mesmo componente.

O popup e a URL direta de cada papel renderizam o mesmo perfil. A abertura usa uma descrição geral do papel quando ela consta no catálogo ou em `process-content/role-profiles/<versão>.json`. O complemento editorial identifica a revisão e o papel e resume atribuições documentadas. As contribuições das macroatividades aparecem nas respectivas seções. As atividades recolhíveis mostram em texto o tipo de participação, a ação, o artefato e as condições da fonte. Contribuições em artefatos e exceções ficam em seções próprias.

Busca e galerias usam a escala intermediária do Design System. O leitor genérico continua disponível para referências da documentação. As fichas clássicas e os links diretos das Jornadas apontam para a revisão publicada exata. Valide o percurso e o retorno em Chromium e WebKit, desktop e mobile, temas claro e escuro.

### Histórico visual e changelog semântico

O motor em `tools/process_studio/changes.py` separa a extração normalizada (`build_snapshot`), a comparação semântica determinística (`compare_snapshots` / `comparison_model`) e a apresentação (`render_comparison_html`, `changelog.css`, `changelog.js`). A unidade de contagem é **1 registro canônico alterado por identidade estável `(categoria, id)`** (`Adicionado`, `Alterado`, `Removido`), com deduplicação entre entidades e relacionamentos: interações de artefatos são comparadas em **Operações de artefatos** (sem gerar falsas edições no catálogo de **Artefatos**), RACI e relevância em **Responsabilidades**, e blocos de macroatividades/atividades apenas dentro de seus respectivos elementos. A página `historico.html` pré-renderiza as comparações consecutivas (compatível sem JavaScript e em cache no build) e emite `changelog-snapshot.js` por versão para comparação direta sob demanda entre quaisquer duas versões (inclusive não consecutivas, sem gerar combinações $O(N^2)$ no build). Os dados técnicos em JSON permanecem disponíveis em divulgação secundária recolhida (**Ver dados técnicos**). Testes: `python -m unittest tools.process_studio.test_changelog tools.process_studio.test_releases`.

### Leitura orientada à execução (incremento #134)

Para revisões com responsabilidades operacionais estruturadas e exceções, a visão interativa prioriza objetivo e atividades. Cada atividade mostra descrição, aplicabilidade, executores das operações de resultado (ou executores de consulta quando não há resultado ou decisão), revisão/decisão e até três resultados previstos; a seleção usa a relevância editorial, criação/publicação e a ordem original, sem reclassificar a fonte. Os demais resultados, papéis, consultas, orientações e recursos permanecem em Informações complementares. Os badges de operação mantêm condições e contextos; nenhuma previsão é evidência de execução. A documentação clássica e as versões anteriores sem a estrutura de exceções permanecem inalteradas. Validar a seleção editorial e a experiência de navegação antes do aceite.


### Badges na leitura com foco na execução

Na versão vigente, entradas e artefatos resultantes são badges que quebram de linha de acordo com a largura disponível. A cor deriva do tipo visual existente; somente uma operação de criação prevista recebe preenchimento suave. Os badges de resultado mostram apenas o ícone e o nome; operações previstas, condições e fluxo alternativo ficam no tooltip do próprio link, como já ocorre com o contexto de consulta das entradas (mouse, foco por teclado e toque). O primeiro toque apresenta o contexto e o segundo segue o link. A ficha de papel usa badges de artefatos resultantes com operações e responsabilidades no tooltip; a de artefato agrupa papel e ações sem atribuir cor de tipo de artefato ao papel. Habilitadores aplicáveis aparecem em badges na subatividade, com tooltip contextual e link à ficha ou ao método. Os títulos de Aplicabilidade, Orientações e Guias e técnicas se alinham aos demais títulos da subatividade, mantendo o conteúdo recuado. Não há alteração no JSON formal, em versões históricas ou nos registros de jornadas.

O teste de fluxo verifica a geometria dos ícones, quebra, preenchimento e tooltips nos dois navegadores e temas, em 390 e 1440 px. Quando `PROCESS_BADGE_SCREENSHOTS` está definido, grava capturas PNG do candidato compilado para revisão humana; a CI disponibiliza esse artefato nos PRs.

### Personagens de habilitadores no mapa

A camada de apresentação da abertura usa os IDs da biblioteca v2 `jatai-bee` e `ai-agent`, vinculados aos habilitadores Jataí e IA-assisted. O método BMAD continua dentro de IA-assisted. Cada percurso visita apenas estações com relações aplicáveis conforme o índice inverso da revisão, em ordem aleatória por rodada, sem repetir a estação imediatamente quando houver alternativas. Os deslocamentos são curvos, com ritmo e paradas variáveis; ocasionalmente o personagem contorna uma estação, passando atrás de sua ilustração. Isso não representa uma sequência normativa nem execução observada. A vista lateral/frontal da Jataí é uma troca de imagem; o robô usa o corpo já cadastrado com inclinação ao se deslocar. Não há rig articulado.

Os personagens flutuam discretamente, destacam a estação visitada, mostram orientação contextual e abrem a ficha existente no diálogo central compartilhado ao serem ativados (clicar, tocar ou Enter). Enquanto a ficha está aberta a movimentação é pausada, as relações do personagem são realçadas e a origem do foco é preservada. Ao fechar, a movimentação volta, respeitando foco de teclado, ponteiro e redução de movimento. A camada inicia oculta, sem movimento ou destaque de visitas; o usuário pode ativá-la pelo controle de exibição ou pela galeria de habilitadores. Há controles de exibição e pausa no mapa; sem movimento reduzido são animações de apresentação, nunca eventos formais. Sem relações ou habilitador presente a representação não é criada.

### Ciclos normais e retornos excepcionais (#194)

A partir da candidata 26.12.19, relações de execução podem declarar `ciclo` para iterações normais no mesmo escopo. A relação `retorno` indica reabertura material de definição ou retorno da candidata ao item; `acionamento` solicita capacidade compartilhada. Aplicabilidade e operações condicionais não constituem desvio. Os registros operacionais migrados preservam ID em `regra_origem`, contexto, evidência, encaminhamento e responsabilidade no fluxo de artefatos. O catálogo FLSA e as políticas Jira/replay permanecem compartilhados e imutáveis; o guia e a política formal são específicos da revisão.

### Gestão do Fluxo no mapa (#228)

O Explore abre o catálogo FLSA em um modal nativo com níveis, quadros, colunas,
tickets relacionados, relações e fichas. A documentação clássica permanece um
destino explícito (e fallback sem JavaScript). Não é uma conexão ao Jira.

Opcionalmente, `flow-management/demos/<versão>.json` contém somente um roteiro
didático, vinculado ao ID de processo, revisão e catálogo exatos. Os eventos
referenciam tipos/workflows/estados/atividades/níveis e relações existentes;
`flow_live.py` valida as transições e deriva o de-para de colunas, sem inferir
transição a partir da estação. Tickets sem cartão no quadro aparecem somente no mapa,
mantendo acesso às fichas. O roteiro não altera o JSON formal, nem registra trabalho
real, nem é herdado por outras revisões. O roteiro pode declarar `hiddenBoardColumns`
para omitir colunas não percorridas na simulação; o compilador rejeita omissões
de colunas usadas. Um evento pode declarar `mapActivity` como âncora visual
independente da atividade executada; ambas devem ter vínculo com o tipo de
ticket. Sem âncora explícita, a posição segue a atividade do evento. O quadro
continua refletindo o status formal e o clique foca a âncora exibida. O catálogo
e o modal de referência continuam completos.
O Explore sem roteiro mantém o modal.
O editor não precisa duplicar regras nem importar o roteiro nesta etapa.

A camada é desativada por padrão e inicia pausada; mapa e mini Kanban consomem
o mesmo quadro de estados. A navegação de ticket reutiliza a ficha nativa. O
quadro foca a atividade mapeada ao clicar em um item. Movimento reduzido,
ocultação e modais interrompem ou eliminam movimento automático; o usuário
pode avançar manualmente. O controlador flutuante reserva espaço no mapa e
o quadro compacto mantém cada coluna individual e na ordem original, com
larguras limitadas e colunas vazias mais estreitas; o filtro por segmentos
mantém os níveis selecionados.
Em áreas estreitas, as colunas quebram linha e o quadro usa rolagem vertical,
sem exigir rolagem horizontal. A cobertura de cenários (incluindo caminhos
alternativos) poderá crescer independentemente da definição normativa.

### Gestão do Fluxo no contexto de atividades e macroatividades

A visão interativa usa uma única hierarquia visual: tickets relacionados primeiro,
com nome e níveis FL em um único badge visual, preservando links independentes e
tooltips de contexto; orientações diretas abaixo, com título vinculado e descrição;
vínculos não-ticket de subatividades em lista compacta sem marcadores. Não inferir
níveis ausentes, remover referências ou alterar o catálogo e a documentação clássica.
Usar tokens do tema, quebra natural e suporte a foco e toque.

### Leitura essencial com expansão em linha (#134)

O perfil de experiência `inlineSecondary` (opt-in e dependente de
`essentialOnly`) usa **Entradas**, **Saídas** e **Papéis e Responsabilidades**.
Cada lista mantém essenciais visíveis, em seguida um controle local Mais/Menos
e os secundários na mesma sequência flexível, sem “Demais artefatos”.
Respeite a seleção essencial auditada: vínculos secundários precisam de direção
informacional e operação normal; atualização com saída pode ser resultado
secundário, consulta/validação de entrada permanece entrada. Conteúdo existente
publicado com direção de entrada (por exemplo documentação ou SBOM da release)
é entrada complementar, não criação. Referências contextuais e participações
exclusivamente excepcionais permanecem no modelo formal, nas fichas e no RACI,
não na galeria de execução. O controle existe somente quando há secundários,
com estado acessível e expansão automática por busca. Mapa e leitor clássico
compartilham a mesma classificação; versões históricas sem o opt-in não mudam.
