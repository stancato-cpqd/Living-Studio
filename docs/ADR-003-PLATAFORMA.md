# ADR 003 — Uma plataforma para processos e jornadas

## Diagnóstico

A base de referência é `6c08df3` (PR #76). O [ADR 002](ADR-002-KIT-LEGADO.md) já separou a arquitetura ativa do kit legado. A issue #73 organizou o seletor no player. O PR #75 acrescentou narração no contrato 1.2. O PR #76 manteve os IDs de personagens e introduziu referências de autoria v2 com seleção explícita.

| Área | Implementação de origem e dependências |
| --- | --- |
| Aplicação e rotas | Site estático. `tools/build_journey_site.py` compila conteúdo, adapta o player, monta o catálogo, escreve a raiz e organiza a saída. A raiz abre a última jornada válida ou a jornada padrão, preservando query e fragmento. Links diretos em `journeys/<id>.html` funcionam sem passar pela raiz. |
| Jornada | Compiladores em `engine/`, complemento de apresentação em `tools/journey_player/`. O runtime versionado cuida de reprodução, capítulos, beats, narração, histórico, documentos e estado simulado de Jira. As extensões ativas adaptam pontos de montagem específicos do HTML gerado. |
| Apresentação | `design-system/` é a fonte ativa. Tokens, temas e seletor de tema são compartilháveis. Estilos do player, do narrador e do seletor de jornadas têm consumidores específicos. As configurações de reprodução e a última jornada pertencem ao módulo de jornadas. |
| Assets | `assets/v1/` é uma base verificada contra o snapshot do compilador. `assets/v2/` mantém manifesto próprio e os mesmos IDs para autoria visual. Os pacotes visuais opt-in das jornadas têm suas próprias referências. |
| Conteúdo e contratos | `journeys/` aceita arquivos `*.journey.json` e pastas com `journey.json`. `contracts/` e os overlays versionados em `engine/` preservam a seleção por formato, versão de schema e versão de contrato. O handoff editorial em `docs/` é um contrato de colaboração entre skills. |
| Autoria | Journey Author coordena Process Designer, Workflow Designer, Story Director, Character Studio e Scene Studio. Os handoffs têm snapshots autocontidos com hashes. Character Studio e parte da Scene Studio produzem recursos reutilizáveis. |
| Testes e publicação | O workflow `journey-pages.yml` usa histórico completo, compilação canônica, smoke comercial, Chromium e validações de contratos e assets. Publica um único artefato no Pages quando habilitado em `main`. Workflows de Scene Studio e composição da Journey Author validam e empacotam as respectivas candidatas. |

## Decisão

- Manter a mesma aplicação estática, o repositório e a publicação. O ponto de entrada de build continua em `tools/build_journey_site.py`, responsável pelo caminho de saída, pela porta de entrada do site e pela composição dos módulos.
- Colocar compilação, apresentação, catálogo e redirecionamento de jornadas na fronteira de Journey Studio em `tools/journey_player/`. O módulo mantém os compiladores versionados e delega a eles a fidelidade dos pacotes. O ponto de entrada público continua delegando a experiência da raiz à jornada padrão.
- Usar o Design System ativo, o tema persistido em `living-studio.appearance` e os manifestos de `assets/` como fontes compartilhadas. Cada consumidor seleciona a versão compatível. Recursos de documentos, ícones e representações de Jira podem ser extraídos quando houver um segundo consumidor com requisitos concretos. O reducer, a timeline e as animações disparadas por beats ficam com jornadas.
- Process Studio terá um módulo vizinho, ligado pelo mesmo build quando houver conteúdo publicável. Reservar conceitualmente `processes/` para seu conteúdo e seu espaço de URL. O plano de integração fica em [Process Studio](../tools/process_studio/README.md). A ativação pública de Processos e a navegação entre módulos dependem de revisão.
- Papel identifica uma responsabilidade no processo. Personagem tem ID próprio no catálogo visual. Participante representa a escolha de personagem e, quando aplicável, de papel em uma jornada. Um papel pode ter múltiplas opções de personagem e o mesmo personagem pode aparecer associado a papéis diferentes.
- A futura ligação processo–jornada é opcional e aponta para um ID e uma versão exata do processo. O roteiro publicado continua sendo a fonte do replay. Referências a atividades e subprocessos podem enriquecer a navegação e permitir validação explícita de aderência, sem atualizar o roteiro quando uma definição evoluir.

## Riscos e verificação

- **Player versionado.** A apresentação local depende de marcadores de HTML e JS do snapshot. Manter os pontos de montagem e comparar a saída com a base para todas as jornadas e para o smoke comercial.
- **Links em GitHub Pages.** URLs relativas são importantes quando a publicação fica sob um prefixo. Exercitar raiz, links diretos, memória da última jornada e preservação de query e fragmento.
- **Bibliotecas e pacotes instaláveis.** V1, V2 e snapshots das skills têm garantias distintas. Preservar IDs, manifestos, hashes e caminhos internos dos pacotes. A mudança de biblioteca requer seleção explícita.
- **Dependências sobrepostas.** O build depende do histórico Git e das dependências do snapshot. A semelhança entre o mapa editorial da Process Designer e a futura definição formal pode gerar acoplamento cedo demais. Usar contratos separados e aguardar o contrato formal para implementar leitura, validação e publicação.

## Etapas

- [x] Inventariar arquitetura, contratos, biblioteca, testes, CI e refatorações recentes.
- [x] Delimitar Journey Studio com o build existente e registrar os pontos de extensão de Process Studio.
- [x] Atualizar as convenções de recursos compartilhados, backlog e skills.
- [ ] Comparar a saída dos builds, executar os testes de regressão e conferir os checks do PR.
- [ ] Revisar a estratégia de navegação e ativação pública antes de implementá-la com conteúdo formal.

## Critérios de aceite desta fundação

- Uma aplicação e uma publicação. Processos e jornadas têm responsabilidades próprias, com Design System, tema e fontes visuais compartilháveis.
- Jornadas compilam pelos mesmos contratos e mantêm suas URLs, reprodução, configurações e apresentação desktop/mobile. Nenhum conteúdo existente precisa de migração.
- A documentação orienta a integração de JSON versionado e vínculos opcionais. A implementação do schema, a interface de Processos e as skills de autoria formal aguardam o contrato.
- Evidências de build, regressão e CI ficam vinculadas à issue e ao PR. O PR permanece aberto para revisão antes do merge.

## Revisões de processo (#107)

O build --registry cria um leitor por revisão publicada, compila cada jornada uma vez e registra referências reversas antes de renderizar o conjunto. A entrada global abre currentVersion. Links contextuais preservam processId e processVersion. Versões históricas compartilham apresentação e preservam conteúdo. Veja [publicação](../process-content/README.md).

## Entrada institucional (#182)

A decisão de produto substitui o redirecionamento da raiz descrito na fundação:
`tools/build_journey_site.py` monta uma página institucional com busca e um card por identidade de processo, apontando à revisão vigente. O catálogo de jornadas é uma projeção dos pacotes efetivamente compilados e dos vínculos formais validados, sem duplicar a entidade ou alterar a versão referenciada pelo roteiro. Jornadas livres permanecem acessíveis por busca, seletor do player e URL direta; um build standalone continua apresentando suas jornadas. A busca deriva do índice formal da revisão vigente e do conteúdo narrativo publicado, com um resultado por entidade. A retomada da última jornada publicada é opcional, nunca redirecionamento. Queries e fragmentos de bookmarks da raiz são preservados ao escolher uma jornada (o parâmetro `q` pertence à busca institucional). O retorno explícito ao início no cabeçalho é a única nova exceção ao isolamento da documentação clássica.

A evolução para relacionamento muitos-para-muitos com vínculos de revisão exatos fica na #187. O catálogo não é proprietário do replay e não exige a evolução do motor para o lançamento.

## Catálogo de famílias de processo (#179, incremento 1)

O registro singular de releases v1 continua sendo a fonte de publicação de uma
identidade e de seu histórico. Não é necessário migrar as revisões atuais,
duplicar os JSONs nem modificar o contrato de replay. O novo contrato
[`process-catalog.schema.json`](../contracts/process-catalog.schema.json)
compõe famílias independentes, cada qual referenciada por ID e caminho relativo
ao seu próprio registro v1. O ID deve coincidir exatamente com a fonte; IDs
que gerariam a mesma URL e raízes de conteúdo compartilhadas são rejeitados.
As revisões e os IDs locais podem coincidir entre famílias.

O build aceita ambos os formatos em `--registry`. Para um catálogo, monta
um Registry por família, resolve vínculos de jornadas pelo par exato
processId/processVersion, agrega as projeções sem sobrescrever rotas e gera
um redirecionamento vigente por identidade. A entrada institucional deriva
um card por família; o histórico, busca local e referências reversas são
isolados. Uma jornada livre em catálogo múltiplo tem a entrada institucional
como destino global; uma vinculada mantém a revisão formal na cena e oferece
acesso à vigente de sua própria família.

Somente famílias publicáveis são listadas; minutas iniciais não entram no
catálogo e revisões draft/review da família não são projetadas. O checker de
publicação aceita o mesmo catálogo e verifica as saídas e os históricos
publicados de cada família. O registro público, versões e snapshots atuais
permanecem intactos; o teste do catálogo usa fontes fictícias temporárias.

**Próximos incrementos:** generalizar regras particulares nos renderizadores,
perfis de papel/arte/fluxo e testes de CI/browser para habilitar publicação
multi-processo real, depois alinhar autoria formal (#189). Esta fundação
não habilita uma jornada vinculada a múltiplos processos (#187).

### Generalização da apresentação (incremento 2)

O perfil opcional [de experiência](../contracts/process-experience.schema.json)
separa escolhas editoriais da semântica formal. A raiz de cada família
seleciona explicitamente a política de foco de artefatos e os mascotes por
revisão. Sem associação, o mapa usa apenas o comportamento genérico; os
renderizadores não consultam IDs de negócio para selecionar prioridades,
personagens, ritmos ou cores. O catálogo de habilitadores e o mapeamento
de papéis não impõem os recursos de Desenvolver Software a outras famílias.
Os contratos de replay congelados continuam independentes.

## Projeção do fluxo no replay (#179, incremento 3)

A Gestão do Fluxo é uma referência opcional. Para simular tickets de uma
revisão que a possui, vincule um perfil declarativo local
[`process-flow-replay.schema.json`](../contracts/process-flow-replay.schema.json).
O adaptador seleciona a política pelo processo, catálogo e revisão explícita;
não importa o workflow CPQD como base, não transforma nomes de negócio em
regras implícitas e não altera o compilador congelado. As transições vêm
exclusivamente do catálogo; o perfil fornece IDs/aliases, níveis, requisitos
de replay, estados excluídos de movimentos ordinários, resolução contextual de
workflow e semântica de eventos especializados do contrato existente.

O perfil derivado é instalado somente no compilador temporário com referência
namespaced pelo triplo processo/revisão/catálogo. O perfil FLSA existente
mantém os IDs, colunas, critérios e comportamento prévios; os aliases
históricos de seleção são reconhecidos apenas nas revisões declaradas.
Processos sem catálogo continuam compatíveis; um catálogo de referência sem
perfil não autoriza eventos de tickets vinculados. O contrato 1.x ainda define
os tipos de eventos e as limitações do redutor; novos tipos de eventos, criação
de cartões sem nível, e jornadas multiprocesso não são parte deste incremento.

## Autoria formal independente (#189)

Process Author coordena a definição formal e sua revisão; Journey Author
coordena a narrativa. O handoff `process-authoring.schema.json` separa fontes,
propostas, decisões, lacunas, gates e evidência técnica dos arquivos
publicáveis. A prévia de autoria usa o catálogo ativo e uma cópia isolada do
registro candidato, simulando publicação apenas para testar o build e
checker canônicos. Não é artefato de deploy: relatório fica fora de site,
com autorização de publicação falsa, e nenhuma fonte/registro oficial é
modificado. O fluxo de promoção permanece separado e sujeito a aprovação.
A fixture de oficina de bicicletas sob `tools/process_studio/fixtures/process-author/`
exercita duas revisões e jornada histórica sem ativar nova família real.
