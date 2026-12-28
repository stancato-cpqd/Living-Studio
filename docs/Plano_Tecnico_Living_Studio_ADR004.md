# Living Studio — Plano técnico de evolução arquitetural incremental

**Documento:** plano de implementação e revisão de arquitetura, v1.0 (proposta)  
**Data de referência:** 28/12/2026  
**Status:** aguardando aprovação; nenhuma alteração no GitHub  
**Escopo imediato:** issue [#181](https://github.com/stancato-cpqd/Living-Studio/issues/181) e piloto de mapa 2D  
**Referência imutável:** [main@57350d4feb9d4d857310a7f78460665de9e849b8](https://github.com/stancato-cpqd/Living-Studio/commit/57350d4feb9d4d857310a7f78460665de9e849b8)  
**ADR:** [ADR 003 — Plataforma](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/docs/ADR-003-PLATAFORMA.md) e minuta do ADR 004 registrada na issue #181, ainda não formalizada como arquivo.

---

## 1. Parecer executivo e decisão solicitada

**Recomendação: aprovar a arquitetura híbrida, orientada a modelos, com frontend modular React + TypeScript e evolução incremental por recortes verticais.** Conservar o core de processo, a validação de domínio, a compilação de jornadas e a publicação estática em Python. Não migrar automaticamente tudo para React nem substituir o compilador de jornadas. O objetivo não é o uso da tecnologia por si só, mas reduzir carga inicial, consolidar os contratos e permitir expansão segura das quatro experiências.

O primeiro resultado deve ser: **um mapa 2D visualmente equivalente, com detalhes e fichas carregados sob demanda, usando um contrato de consumo explícito, tipado e validado; com reversão demonstrável e preservação de todas as versões.** A execução do piloto termina com homologação e decisão própria. Learn, Create, integração real com Sabiá e identidade corporativa são incrementos posteriores, não condições para encerrar #181.

### 1.1 Requisitos invariantes (rastreáveis)

| ID | Invariante |
|---|---|
| INV-01 | Fonte normativa única por família e revisão; nenhum dado oficial mantido manualmente em JSON de consumo ou duplicado entre UI e core. |
| INV-02 | Identidade de processo, revisão exata, IDs, relações, âncoras, URLs e precedência de versões preservadas. Nunca resolver versão desconhecida como vigente. |
| INV-03 | Publicações anteriores intactas e conteúdo da vigente 26.12.19 preservado durante o piloto. Alteração normativa ou de vigência é autorização distinta. |
| INV-04 | Regras semânticas e validações permanecem canônicas em Python; TypeScript não cria regras normativas paralelas. |
| INV-05 | Manter as 32 atividades, macroatividades, contextos, RACI, artefatos, guias, habilitadores, FLSA, glossário, busca, histórico e exportações. Ausência legítima de componente em revisão antiga é preservada. |
| INV-06 | Orientações do processo e ganhos concretos de Jataí/IA-assisted distintos. Padrões transversais não duplicados; não atribuir ferramenta de teste a Jataí. |
| INV-07 | Jornada livre e vinculada à revisão exata, event log/reducer, compiladores 1.0/1.1/1.2, snapshot Git, overlays e assets históricos intactos. |
| INV-08 | Papéis formais, personagens, participantes simulados, usuários reais e permissões de acesso são entidades diferentes. |
| INV-09 | Uma plataforma e design system único; navegação contextual entre experiências, sem redesenho no piloto, sem SPA integral e sem microfrontends prematuros. |
| INV-10 | Novo processo ou revisão não exige código específico, nem herda Jataí, FLSA, mascotes, Jira ou convenções do Desenvolver Software. |
| INV-11 | CI confiável, publicação do mesmo artefato validado; gate crítico e regressões por risco sem mascarar falhas; não modificar goldens para passar. |
| INV-12 | Conteúdo público separado de operações escritas e dados privados. Autorização real, auditável e de menor privilégio. |
| INV-13 | Nenhum merge, promoção de revisão ou publicação oficial por padrão. Cada incremento tem testes, comparação, revisão e rollback. |

### 1.2 Escopo e exclusões

Incluído em #181: formalização da arquitetura e da estratégia de consumo, rebaseline, fundação mínima React/TS, extração restrita de projeções, piloto de detalhes no mapa 2D, paridade e evidências. O piloto começa em um recorte vertical representativo; seu fechamento requer cobertura funcional das 32 atividades e das oito revisões, não uma migração integral do mapa. A exibição de mecanismos legados que não precisem ser migrados continua disponível.

Fora de #181: reescrita do player/Canvas, migração de conteúdo formal, novo modelo de identidade, servidor, banco, editor completo, integração real com Sabiá ou Keycloak, Learning Studio completo, alteração de branding/navegação, reorganização física de repositórios. Não bloquear lançamento institucional pelo roadmap inteiro. A decisão de segurança sobre público autorizado (#33) continua necessária independentemente de React.

## 2. Baseline verificada e avaliação do repositório

### 2.1 Evidências observadas

- Repositório público; branch padrão main; GitHub Pages existente. A consulta de branch retornou `protected=false` e a consulta de rulesets retornou lista vazia. Isso não prova todos os controles organizacionais: verificar efetivamente administradores, required checks, permissões e deploy antes de publicação institucional/colaborativa.
- Cabeça de main confirmada novamente no commit acima; issue #181 inalterada na retomada. A issue contém a minuta inteira do ADR 004 e tem status aberto. Não existe arquivo ADR 004 no inventário verificado.
- Árvore Git: 2.430 entradas (arquivos e pastas), incluindo arquivo histórico. O diretório ativo não contém package.json/lockfile/tsconfig de frontend React; não confundir ferramentas de composição legadas/arquivadas com stack ativa.
- Família publicada: CPQD-DESENVOLVER-SOFTWARE. `process-content/releases.json` é o registro utilizado pelo build público; oito edições publicadas (0.12; 26.12.13 a 26.12.19). `currentVersion=26.12.19`. O legado `process-content/release.json` ainda declara 0.12 como vigente em seu próprio formato; não é o registro operacional do build com --registry. Referências a ele devem ser inventariadas, não removidas sem migração compatível.
- Os 8 process.json somam 32.993.352 bytes, cerca de 33 MB decimais (4,1 MB por revisão; a vigente tem 4.163.842 bytes). Incluem recursos Base64. Isso NÃO é tráfego inicial do usuário. HTML de cerca de 2,8 MiB e 1.061 elementos details no mapa foram reportados na issue como medição de 26/12; não foram reexecutados aqui.
- Jornada ativa em journeys/: Reserva de Salas, ID reserva-salas-flsa, sidecar soft-glass.process-links/2 ligado a 26.12.18, não 26.12.19. Há 36 cenas vinculadas no sidecar. Não modificar esse vínculo por promoção de versão ou migração do frontend.
- CI [52210616721](https://github.com/stancato-cpqd/Living-Studio/actions/runs/52210616721) para o SHA acima: build e todos os grupos aplicáveis consultados, Quality gate e deploy concluídos com sucesso. Tempos históricos informados na #181: gate crítico 54,3 s; build público 34,5 s; smoke 11,2 s; build separado de fixtures históricas 53,3 s; artefato Pages 45,8 MB. São uma observação de CI, não p95 ou latência do usuário.
- CI anterior [52203921645](https://github.com/stancato-cpqd/Living-Studio/actions/runs/52203921645) falhou nos grupos process-ui e artifact e no Quality gate após promoção da .19; [PR #196](https://github.com/stancato-cpqd/Living-Studio/pull/196) corrigiu regressões. Reutilizar os casos de regressão.
- 34 issues abertas consultadas e um PR aberto (#184, roadmap de lançamento), total de 35 itens abertos na contagem do repositório. Vários PRs já mergeados com issues abertas aguardando homologação ou outro incremento. Não concluir por existência do código nem duplicar backlog.
- Não houve novo clone local funcional por certificados do transporte Git; a árvore e os textos dos arquivos foram consultados pelo conector GitHub no SHA exato. A análise é de leitura; não executei novos testes, build, benchmark ou homologação visual. Evidência de CI foi consultada, não gerada nesta tarefa.

### 2.2 Inventário técnico e fronteiras

| Área / arquivos ativos | Estado verificado | Fronteira e ação recomendada |
|---|---|---|
| Orquestração: tools/build_journey_site.py | build() aceita standalone, fonte local ou --registry. ProcessCatalog carrega leitores; jornadas compilam primeiro para registrar referências reversas; depois renderiza processos, atualiza site e redirecionamentos. Registro usa staging e rename de diretório. | Manter CLI e responsabilidades; adicionar projeção/pacotes + integração do bundle em staging, sem publicar saída parcial. Observar que staging local não garante coesão entre respostas HTTP de deploys diferentes. |
| Fonte: process-content/<versão>/process.json, extensões locais e laterais | Fonte schema 1.0.0, blocos, catálogo e índices. Extensões de mapa, apresentação, papéis, artefatos, enablers, RACI, guias, relevância, editorial, operation-flows, experience e gestão do fluxo. | Normalizar/validar no Python; manifesto de procedência efetiva inclui todas as extensões, referências e recursos, não só hash do process.json. |
| adapter.py (~717 linhas) | adapt/read_process validam IDs, referências, estrutura, grafo, aplicações de perfis, duplicidade de chaves e procedência. | Preservar regras, validar dados antes de exposição. Extrair tipos/projeções consumíveis sem duplicar normalização. |
| releases.py / catalog.py | Registry instancia um leitor por edição publicada; ProcessCatalog suporta registro singular e catálogo de famílias, paths seguros e identidade/revisão exata; rejeita colisões e draft/review. Continuidade RACI explícita. | Reusar e estabilizar; separar estado da publicação de conteúdo imutável. Não criar catálogo paralelo. Generalizar CI e consumidores #179. |
| reader.py (~1.447 linhas) | ProcessReader mistura índice, projeção, rotas, imagens, referências, regras de apresentação, cache de dados e HTML. | Decompor por estrangulamento mínimo: extrair read-model de atividade/ficha e resolver rotas; manter fachada compatível. Não criar pacote abstrato gigante antes do piloto. |
| Mapa 2D: process_map.py, execution_graph.py, playbook.py, process-map.js | Modelo gera layout, estações, relações e todos os detalhes; JS gerencia seleção, zoom, hash, animações. playbook_body cria detalhes de todas as estações, diálogos/templates e índice documental. | Preservar SVG/DOM/CSS do mundo, motor de interação e perfis. Montar React somente nas regiões de painel/ficha selecionadas; lazy load de dados secundários. |
| Consulta: playbook-library.js, playbook-search.js, search.js, playbook-terms.js, process-reading.js | Busca já usa fetch de indice-busca.json; leitura contextual por fetch de HTML; fichas usam templates. Busca e destaque dependem de DOM existente. | Integrar pelo evento de seleção/contrato tipado; resolver destinos antes de carregar, esperar renderização, revelar disclosures, restaurar foco e posição. Não quebrar a busca nem criar índice manual. |
| Mapa 3D: relationship_projection.py, relationship_map.py, relationship_map/{graph-view,canvas-view,relationship-map,visual-style}.js | Projeção Python, conteúdo JSON inline, script/canvas independente; seletor por versão, camadas, filtros, 2D/3D. | Manter motor; em incremento separado externalizar grafo e lazy-loading, com mesma projeção e todas as camadas (macroatividades, subatividades, contextos, papéis, artefatos, habilitadores, guias, tickets, fluxo). |
| Clássico: classic.py, classic.js, reader.py, reader.css | HTML estático e regras de contenção de links; seção/documento e fichas têm rotas próprias. | Unificar projeções semânticas; preservar artigo estático e experiências navegacionais próprias; adaptar componentes onde existe benefício, não exigir JS para conteúdo documental. |
| Entidades: activity_focus.py, responsibilities.py, enablers.py, guides.py, artifact_types.py, relevance.py, raci.py, editorial.py, operation_flows.py | Regras de foco, responsabilidades, condições, ganhos e orientações, guias, tipos e textos e perfis derivam da fonte. | Explicitar DTOs por entidade, relações e capacidades; manter contexto de atuação e operações; não inferir obrigatoriedade ou responsabilidade. |
| FLSA: flow_management.py; gestão do fluxo, catálogos e replay/ | Bindings explícitos por revisão (inclusive ausência legítima); catálogo normativo de tickets, FLs, workflows, estados, colunas, transições, referências e relações. | Read-only no piloto, não duplicar catálogo. Distinguir ticket de artefato/checklist, estado de coluna, hipótese de ticket; preservar operações condicionais normais e retornos excepcionais. |
| Exportações: exports.py, bpmn.py, changes.py, releases.py | Markdown, BPMN, SVG, ZIP, histórico/changelog, navegação por revisão e âncoras reais. | Mesma validação e dados. Não substituir por exportar DOM React; URLs, arquivos e semântica continuam. |
| Jornada: engine/compiler.py, engine/v1_1, engine/v1_2, engine/prerendered.py | Seleção por tripla (format, schemaVersion, contractVersion); baseline 5c8c8b1, git archive, hash/equivalência de assets e contracts/v1, overlays 1.1/1.2. | Congelar como motor compatível; preservar snapshots e verificações byte a byte; extensão futura via versão explícita, não reescrever nem migrar jornadas históricas no piloto. |
| tools/journey_player/{build,process_links,process_validation,flow_validation,flow_profile,formal_process_views,artifact_trace}.py | Build de jornada, compilação, decoração do HTML e links exatos, validação de eventos/tickets e contexto. Dependências de marcadores DOM do player. | Interface de leitura e PlayerPort; não depender de seletores internos fora de adaptador; manter replay e precedência dos catálogos; evolução de vínculos multiprocesso separada #187. |
| Experiência de jornada: conversation.js, scene_jira.js, timeline_changes.js, studio_views.js, journey_selector.js, journey_entry.js, onboarding e cenas prerenderizadas | Player atual e complementos ativos. | Não reescrever. Manter timeline, reprodução, estado de simulação, fala, documentos, traces e comportamento offline relativo ao pacote. |
| Entrada: institutional_entry.py, institutional_entry.css, studio_navigation.py | Card por processo da vigente; jornadas por vínculo existente, links diretos, busca, retomada opcional. | Preservar #182, deduplicação por ID da jornada; preparar catálogo para N:N sem inventar vinculação formal. |
| Visual: design-system/, assets/v1, assets/v2, character_library.py | Tokens/temas compartilhados; CSS/JS ativo separado de kit legado. V1 verificado; V2 selecionado explicitamente; papéis/personagens desacoplados. | React reutiliza estilos/tokens, não novo design system. Preservar tema e chave de persistência, avatares, mascotes, fontes/ícones, movimento reduzido e IDs visuais. |
| Autoria: authoring.py, authoring_qa.py, skills/, docs/SKILLS_CONTRACT.md | Preview isolado simula publicação da candidata, protege snapshots históricos e extensões em simulated_registry; oito candidatas de skills. | Reutilizar pipeline para futuros Create e agentes. Evoluir permissões reais, não apenas instruções. |
| CI: ci_pipeline.py, ci_smoke.py, check_publication.py, .github/workflows/journey-pages.yml, prepare-ci/action.yml | Python 3.13; plano por diff, gate crítico, build histórico separado, matrix Chromium/WebKit; modo sombra, Quality gate e deploy do mesmo artefato. | Acoplar Node de forma reproduzível ao build canônico, generalizar registros/capacidades; não ampliar fast path. |
| Legado: archive/kit-v2.5.5, archive/drive-uploaded-skill, archive/journey-regression | Referência congelada / fixtures históricas, não fonte ativa de UI. | Manter isolados, nunca publicar fixtures ou alterar snapshots/goldens para obter aceitação. |

### 2.3 Gaps que influenciam o plano

1. **HTML pesado não é sinônimo de problema de domínio:** as entradas do processo podem ser grandes pelo Base64; medir bytes transferidos, DOM, latência e JS em rede realista. Dado de referência não autoriza promessa de desempenho.
2. **Leitor e apresentação acoplados:** ProcessReader tem tanto comportamento semântico quanto representação de leitura, caminhos e renderização. Separar apenas a projeção piloto e reutilizar funções existentes. Não transportar o acoplamento para React.
3. **Dependências ocultas de DOM:** library/search/map usam templates, data-station-detail, data-search-activity, hashchange, seleção, diálogos e foco; retirar markup antecipado sem adaptador quebra busca, destaque, deep links e navegação por entidade.
4. **Multiprocesso parcialmente generalizado:** ProcessCatalog e fixture de oficina de bicicletas existem; `ci_pipeline.build` usa diretamente process-content/releases.json e pressupõe um processo com mapa 3D, jornadas, relatório FLSA e pelo menos uma jornada validada. `check_publication` aceita catálogo, mas a CI pública fixa o registro singular. Alterar condicionalmente por capacidades, sem enfraquecer checks dos dados reais.
5. **Controle histórico disperso:** check_publication compara metadados/dirs de versões publicadas e política FLSA efetiva; authoring.simulated_registry protege extensões históricas mais amplamente. Unificar a política de integridade efetiva, distinguindo correções editoriais autorizadas e apresentação compartilhada de mudanças normativas. Não inferir que toda extensão lateral é igualmente protegida hoje.
6. **Estado histórico/legado:** RACI existe explicitamente desde 26.12.16; Registry rejeita sucessora sem perfil se predecessora tem RACI. Preservar ausência nas anteriores e continuidade nas posteriores; não retropreencher. A divergência do release.json legado deve ser explicada e coberta por teste antes de qualquer depreciação.
7. **Lançamento ≠ merge ≠ versão vigente:** #194 e #148 registram revisão candidata e critérios; PRs #193/#195/#196 foram mergeados e .19 está vigente. Reconhecer a divergência temporal do texto de issue sem editar ou reabrir estado automaticamente.
8. **Autoria colaborativa não é publicação pública:** CODEOWNERS e instruções são insuficientes para autorização. O repo e deploy públicos não são apropriados para rascunhos/avaliações privados. Separar o gate institucional #33 e autorização de autoria #192.
9. **Build reproduzível:** site-update gera UUID por build e marca páginas; portanto identidade de publicação não deve ser confundida com hash normativo. Manifestos de conteúdo/recursos determinísticos; publicação tem ID próprio. As saídas precisam de política coerente de cache, inclusive abas abertas durante deploy.
10. **Journey lifecycle:** build_journeys varre arquivos da pasta; #38 pede estados explícitos. Estado de publicação de jornada não deve ser deduzido do card do processo, nem migrado implicitamente no piloto.

## 3. Arquitetura-alvo e decisões de tecnologia (propostas)

### 3.1 Vista lógica

```mermaid
flowchart TD
  F["Fontes formais versionadas + perfis + journeys"] --> A["Adaptadores e validação Python"]
  A --> D["Domínio / leitura semântica"]
  D --> P["Projeções de leitura versionadas"]
  D --> L["Renderização estática canônica + exportações"]
  A --> C["Compiladores de jornadas / replay versionado"]
  P --> M["Manifesto + pacotes JSON + assets com hash"]
  M --> R["StaticDataPort / contrato runtime TS"]
  R --> U["Frontend React + TypeScript modular"]
  L --> U
  C --> X["Experience / adapter do player"]
  U --> E["Explore"]
  U --> X
  U -. futuro .-> N["Learn"]
  U -. futuro .-> K["Create"]
  S["API de aplicação (futuro)"] -. mesmo contrato de leitura .-> R
  S --> D
  S --> O["Estado operacional privado / auditoria"]
  I["OIDC / Keycloak (candidato)"] -. sessão / identidade .-> S
  U -. sessão .-> I
  S -. integração por contrato .-> B["Sabiá"]
```

A seta da renderização estática para a UI significa composição/enhancement de páginas, não que a UI precise consumir HTML como fonte normativa. A seta de API para domínio representa execução dos mesmos validadores e projeções em serviço confiável. O core Python não conhece React, OIDC, Sabiá ou uma base operacional. A autorização existe no serviço, não no read-model público.

### 3.2 Estruturas candidatas (nomes para aprovação, não arquivos existentes)

| Localização proposta | Responsabilidade | Dependências permitidas |
|---|---|---|
| contracts/process-read-model/ | JSON Schema de consumo, manifesto e fixtures válidas/inválidas, compatibilidade e changelog de contrato. | Schemas versionados e sem executáveis externos. |
| tools/process_studio/projections/ | Funções puras de projeção do modelo validado para activity/detail/entity summary, rota e referências; reutilizam o domínio/Registry existentes. | Python domain, não renderizador React. |
| tools/process_studio/publishing/ | Escrita de manifestos, assets/index/chunks, hashing e relação com geração estática. | Projeções, filesystem confiável e build. |
| frontend/ | Workspace único npm e TypeScript strict, build modular, tests, lockfile. | React e dependências aprovadas. |
| frontend/src/contracts/ | Tipos TS gerados/verificados contra JSON Schema, validação runtime. | Contrato de consumo. |
| frontend/src/data/ | StaticProcessRepository, cache, lifecycle, endpoints de leitura, erros tipados. | Contratos; abstração de fetch, sem lógica normativa. |
| frontend/src/navigation/ | Routes/RouteRef, link resolver, contexto, bridge de seleção e histórico. | Contratos + navegador. |
| frontend/src/ui/ | Design system, componentes reutilizáveis, dialogs, rich text tipado, estados de loading/error, a11y. | Tokens/CSS atuais. |
| frontend/src/features/explore/ | Explore, ActivityPanel e EntityDialog; adapters de mapa. | UI, navigation, data. |
| frontend/src/features/experience/ | Integração do player, catálogo e contexto (futuras migrações). | PlayerPort estável; não importar reducer legado diretamente. |
| frontend/src/features/learn/ e create/ | Reservar fronteiras conceituais; criar pastas quando existir primeira entrega. | Leitura compartilhada; serviços privados quando necessários. |
| frontend/src/integration/ | Adapters de identidade, Sabiá, futuras APIs; criar interfaces apenas no recorte real, não módulos vazios. | Contratos e portas de aplicação. |

A direção de dependência é UI → portas de leitura → contratos/adaptadores; Python domain → projeções → publicação. Proibir dependências do core em UI. Não mover em massa os diretórios existentes no primeiro PR; usar fachada compatível em ProcessReader, adicionar módulos e migrar chamadas por etapas. Não criar serviços distribuídos, autenticação ou banco apenas para adequar a estrutura.

### 3.3 Escolha de stack

| Decisão | Recomendação | Justificativa / gate |
|---|---|---|
| React + TypeScript | Sim, React como ilhas/painéis incrementais; TS strict. | Alinhamento organizacional, necessidade de UI modular, futura Sabiá. Avaliar compatibilidade da versão de React usada pela organização/Sabiá, sem assumir o número. Fixar versões no spike aprovado. |
| Bundler | Vite candidato preferencial (build de entradas estáticas e base relativa). | Simplicidade para build integrado Python. Comparar com escolha padrão corporativa; fixar Node LTS suportado por ferramenta e CI, npm e lockfile. Não adotar framework de SSR/roteamento complexo sem requisito. |
| Roteamento | Links HTML canônicos e history/hash do navegador, adaptador tipado. | Pages sem rewrite universal; não introduzir React Router por default. Se houver necessidade futura, escolher em ADR específico. |
| Estado | Estado local React + data cache com deduplicação/inflight e AbortSignal. | Não adotar Redux ou biblioteca de query sem necessidade medida. Separar navegação e dados de sessão. |
| Validação TS | JSON Schema Draft 2020-12 com tipos derivados (geração ou checagem) e validador runtime compatível; Ajv candidato, avaliar tamanho. | TypeScript não valida dados recebidos. Python é autoridade; runtime protege contra pacote incompatível/corrompido. Não criar dois schemas manuais. |
| UI | Tokens, temas e CSS existentes; componentes React sem biblioteca visual paralela de início. | Preservar assinatura visual e acessibilidade. Manter SVG/Canvas atuais; não adotar biblioteca 3D, animações ou ícones adicional sem caso concreto. |
| Testes | Vitest/React Testing Library candidatos para unidades/UI; Playwright Python existente para E2E cross-browser. | Um teste por comportamento essencial, sem duplicação de toda suíte em JS. |
| Backend | Sem backend no piloto; futuro monólito modular inicialmente, avaliar API Python/FastAPI ou padrão corporativo. | Reutilização de validação, governança, operações e persistência. Não decidir tecnologia, banco ou topologia sem requisitos. |
| Hospedagem | Pages estático atual; gerar HTML canônico + chunks e JS/CSS locais. | Manter prefixo e deep links. Backend privado/hosting protegido quando houver requisitos aprovados. |

Versões, tamanho de dependências e licenças não foram selecionados na análise. Seleção depende de compatibilidade, inventário de Sabiá, CVEs/licenças, suporte corporativo e medições com Node/React fixados. Não CDN remoto obrigatório: build deve resolver assets locais e funcionar sob prefixos.

### 3.4 Alternativas avaliadas

- **SSG Python puro:** menor complexidade; permite reduzir HTML por fetch de páginas existentes, é bom baseline/controle de experimento. Não entrega a direção React nem compõem-se facilmente as futuras interfaces Create/Learn.
- **SPA integral:** componentes e rotas unificados, mas exige reescrever UI e player, lida mal com deep link estático sem configuração e introduz risco ao histórico. Rejeitar.
- **Híbrido com componentes React incrementais (adotar):** permite manter HTML estático, contratos e layout, medir ganho total e evoluir o modelo. Custos: toolchain, ponte de eventos, compatibilidade, testes e coordenação, mitigados pela sequência.
- **Microfrontends/federação de módulos:** autonomia de deploy multi-equipe, mas complexidade de versões/auth/design system, não justificada hoje. Integração com Sabiá por contrato; só reconsiderar diante de casos de composição realmente independentes.


## 4. Contratos e versionamento — espinha dorsal do ADR 004

### 4.1 Contratos existentes e tratamento

| Contrato / fonte | Regra de evolução |
|---|---|
| Fonte formal process.json (source schema 1.0.0) + perfis locais/laterais | Não alterar no piloto; fontes de revisões publicadas continuam arquivadas. Adapter produz modelo normalizado e valida referências. |
| process-catalog.schema.json (/v1 lógico) | Compõe registros de famílias independentes. Mantém paths relativos e unicidade case-insensitive, sem default arbitrário. |
| process-releases.schema.json (schemaVersion 1) | Registro com currentVersion, CalVer ou legacy e links previousVersion. Draft/review não entra no site. Não alterar a vigência por tecnologia. |
| process-changelog.schema.json | Histórico de conteúdo e transição. Migração técnica não gera revisão normativa; trilha separada de software/publicação. |
| process-experience.schema.json | Bindings explícitos por revisão para foco e mascotes; ausência de perfil é interface genérica. |
| process-guides.schema.json | Guias/técnicas, revisões, categorias, Markdown e referências; conteúdos não adquirem autoridade normativa por renderização. |
| process-flow-management.schema.json + process-flow-replay.schema.json | Catálogo e binding normativos, políticas de replay e exceções explícitas. Preservar distinção estado/coluna e versão por revisão. |
| process-authoring.schema.json | Manifesto, fontes, lacunas, decisões, gates/handoffs, modo create/revise; não se confunde com fonte publicada. |
| process-journey-links.schema.json / soft-glass.process-links/2 (e formatos antigos) | Um par processId/processVersion, scope, papel-ator, instâncias/contextos/cenas e jiraTransitions; manter pelo adaptador. Novo formato só com #187, compatibilidade explícita. |
| contracts/v1 + engine/compiler.py | format soft-glass.journey/1, schemaVersion 1, contractVersion 1.0/1.1/1.2. Snapshot e overlays verificados, não alterados. |
| contracts/JIRA_DELEGATION.md, NARRATOR.md, EVENT_CATALOG / EVENT_MAPPING e workflow/presentation/terminology/metrics | Eventos do replay e perfis específicos por contrato; não confundir com futuros eventos de UI/aprendizagem. |
| contracts/visual-composition/composition.schema.json + snapshots skills | Contratos de composição e bibliotecas de personagens/ambientes preservados, seleção explícita e QA; não substituir hashes de baseline. |
| docs/HANDOFF_SCHEMA.json, CONTRACTS_MANIFEST.json, SKILLS_CONTRACT.md | Handoffs editoriais, compatibilidade e snapshots de skills. Incorporar read-model e preview como saídas derivadas; manter autoria normativa/narrativa distintas. |

### 4.2 Novo contrato de consumo (proposta /1)

Nome indicativo: `living-studio.process-read-model/1`. Não é a nova definição formal do processo. O contrato é gerado, versionado e publicado pelo build canônico a partir da mesma revisão/referência das páginas HTML. Separar:

- **Manifesto de publicação:** publicationId, generator/core commit, versão da interface e registro/famílias publicáveis, revisão vigente por família, revisão histórica disponível, rotas e capacidades. Não conter dados de draft/review, privados ou segredo.
- **Manifesto por revisão:** processId + processVersion + versão de contrato, sourceDigest (hash efetivo da fonte + extensões selecionadas + recursos + configuração relevante), projectionDigest (hash da projeção/contrato), proveniência dos arquivos, URLs, hashes/tamanhos de chunks e recursos; capabilities derivadas e validadas.
- **Mapa inicial:** IDs, rótulos, títulos, resumos necessários, coordenadas/layout/relações de navegação, links canônicos e capacidades. Não transportar texto completo, templates, Base64 e todos os catálogos detalhados. Preservar apresentação/arte existentes.
- **Dados por unidade:** macroatividade/resumo e detalhe de atividade, ficha de papel/artefato/habilitador (posteriormente guias, FLSA/tickets, glossário e RACI quando útil). Referências tipadas, strings normalizadas e rich text estruturado com allowlist. O índice de busca existente permanece ou é adaptado por projeção única. Pacotes podem agrupar por macroatividade quando métricas mostrarem menor custo versus arquivo por entidade.
- **Grafo 3D:** quando migrado, projeção de nós/arestas e metadados por revisão, sem carregar na raiz do mapa 2D.
- **Assets:** binários referenciados pelo manifesto em caminhos relativos validados; evitar Base64 em DTOs. Recursos de fonte e exportações não perdem preservação histórica. Deduplicação por conteúdo é possível depois de medir, nunca alterar IDs/caminhos legados que tenham consumidores.
- **Relatórios:** quantidade por tipo, cobertura da projeção, schema e links válidos, bytes por chunk e por publicação, discrepâncias e erro de segurança. Relatórios completos de validação podem ser artefatos internos de CI; não vazar caminhos ou informações privadas.

Exemplo ilustrativo mínimo (IDs/paths simbólicos, não um artefato produzido):

```json
{
  "format": "living-studio.process-read-model/1",
  "schemaVersion": 1,
  "processId": "CPQD-DESENVOLVER-SOFTWARE",
  "processVersion": "26.12.19",
  "sourceDigest": "sha256:<digest-efetivo>",
  "projectionDigest": "sha256:<digest-projecao>",
  "capabilities": ["map2d", "raci", "enablers", "guides", "flowManagement"],
  "map": {"url": "./<hash>/map-summary.json", "sha256": "<digest>", "sizeBytes": 12345},
  "entities": {
    "activity": {
      "D.1": {"url": "./<hash>/activity/D.1.json", "sha256": "<digest>", "sizeBytes": 1234}
    }
  }
}
```

Valores de tamanho acima ilustrativos, não medidas. A forma final (índices por tipo ou lookup separado) é decisão do spike. O manifesto inicial não precisa listar todos os chunks se isso consumir orçamento; um índice pequeno de bibliotecas pode servir a navegação. URLs devem ser geradas pelo build, relativas ao manifesto ou base explícita; não construir caminhos a partir de IDs não validados.

### 4.3 Portas TypeScript (proposta, pseudocódigo)

```ts
type RevisionRef = Readonly<{ processId: string; processVersion: string }>;
type EntityKind = "macroactivity" | "activity" | "role" | "artifact" |
  "enabler" | "guide" | "flowEntity" | "glossary";
type EntityRef = Readonly<RevisionRef & { kind: EntityKind; entityId: string }>;
type RouteRef = Readonly<{ canonicalPath: string; fragment?: string; query?: string }>;

type ReadError =
  | { kind: "notFound" | "network" | "incompatible" | "integrity" | "invalid" }
  | { kind: "aborted" };

interface ProcessReadPort {
  listPublished(): Promise<PublicationCatalog>;
  getManifest(ref: RevisionRef, signal?: AbortSignal): Promise<RevisionManifest>;
  getMap(ref: RevisionRef, signal?: AbortSignal): Promise<MapSummary>;
  getEntity(ref: EntityRef, signal?: AbortSignal): Promise<EntityDetail>;
  // O índice é resolvido por revisão exata, não pela revisão atual global.
  getSearchIndex(ref: RevisionRef, signal?: AbortSignal): Promise<SearchIndex>;
  resolveRoute(ref: EntityRef): RouteRef;
}
```

Tipar EntityDetail como união discriminada com campos específicos por kind, não como dicionário arbitrário. Relações entre artefato/papel/atividade têm operação, contexto, condição, tipo, responsabilidade e referências; dados de apresentação podem incluir agrupamento e visibilidade inicial, não alterar semântica. Usar tipos discriminados para orientações do processo/ganhos do habilitador, RACI com condição/nota, artefato versus tipo de ticket versus instância de ticket, fluxo normal versus apoio versus exceção. Não preencher ausências históricas com defaults normativos. Erros de fetch/versão não se convertem em resposta vazia.

No piloto, StaticProcessRepository usa fetch para pacotes publicados; testes usam MemoryPort; futuro HttpProcessRepository implementa a mesma interface para leitura autenticada/privada. Escrita tem outra porta, não método save() no repositório público. API futura pode oferecer paginação, ETag e controle de acesso, mas não se exige hoje um servidor.

### 4.4 Política de versões, estabilidade e consistência

| Dimensão | Controle e regra |
|---|---|
| Versão formal do processo | CalVer por família, registro publicado e predecessor. A identidade é par (processId, processVersion). .19 vigente, .18 vinculada à jornada. |
| Contratos de fonte e consumo | Independentes; mudanças aditivas opcionais previsíveis e testadas; consumidor rejeita formato maior/obrigatório desconhecido. Mudança incompatível gera novo major/formato, adaptadores e janela de coexistência. Decidir política de campos desconhecidos no schema efetivo; permissividade só onde não compromete segurança/semântica. |
| Versão da aplicação | Commit/release da plataforma, independente de CalVer de conteúdo. Publicação tem publicationId/manifesto. Não gerar revisão normativa para alterar renderer. |
| Versão do replay | format + schemaVersion + contractVersion + snapshot/compiler + perfil explícito. Futuras extensões de evento/sidecar não alteram replay antigo. |
| Versão pedagógica (futuro) | lessonId + lessonVersion, rubric/decision revision, journey revision/fingerprint e referências exatas de processo. Tentativas retêm essas versões. |
| Cache | Chave (processId, processVersion, contractMajor, projectionDigest, chunkId/hash). Busca, ficha e grafo nunca misturam família/revisão. Sem cache global por ID local. |
| Hash | Computar de forma determinística por bytes canônicos e manifesto de dependências, excluindo o próprio hash do objeto calculado. Hash do source inclui extensões usadas (map, editorial, RACI, enablers, guide assets, experience, flow etc.) e seleção de perfis; não confundir com assinatura/prova de origem. |

Vigência: consultar registro para escolher a vigente *somente* ao ingressar em rota de família intencionalmente sem revisão. Contexto de ficha, busca, jornada, QR/deep link e exportação deve continuar na revisão exata. Não usar currentVersion como fallback de fetch nem persistir vigência obsoleta em sessão. Mudança intencional de versão é gesto explícito.

### 4.5 Publicação e cache durante atualização

- Primeiro montar staging completo, build frontend reproduzível, escrever manifestos e chunks, validar referências; só promover o artefato íntegro.
- Chunks, CSS/JS novos e assets sob caminhos com hash da geração; resolver a partir do manifesto correspondente. Evitar referências à URL mutável `latest` para pacote já selecionado.
- Publicação Pages pode deixar aba antiga pedindo arquivo que já não existe. Tratar 404/integridade/manifesto incompatível como estado de atualização/retry controlado; preservar contexto e oferecer link explícito para página canônica do mesmo processo/revisão. Política de retenção de geração anterior a testar, considerando tamanho e acesso; não presumir suporte a headers/CDN que Pages não oferece.
- Reaproveitar site-update.js e site-version.json para aviso Atualizar agora/Depois (#123), sem auto-refresh, sem roubar foco e preservando URL completa. Não contaminar cache com respostas de erro. Abortar requests e descartar resultado tardio quando usuário troca contexto; deduplicar inflight, cache limitado e sem prefetch irrestrito.
- Cache apenas de leitura pública no piloto. Futuro privado não pode usar cache compartilhado público nem perpetuar dados em localStorage/service worker; definir headers e escopo de usuário/sessão na arquitetura de serviço.
- Links estáticos funcionam mesmo com falha do React. Para reverter o piloto, manter maneira de gerar mapa legado completo no build anterior/flag de build controlada; a comparação não deve entregar DOM legado invisível junto com a implementação React.

## 5. Plano de implementação por incrementos (épicos e PRs propostos)

**Regra:** IDs LS-xx são identificadores deste plano, não novas issues. Um PR pode ser dividido se exceder escopo revisável; não criar ou modificar issues/PRs sem aprovação. Cada mudança deve usar branch curta, referenciar issue existente, ter resultado observável, riscos, testes e reversão. A aprovação do plano não é aprovação de todos os merges ou de promoção de processo.

### A. #181 — piloto de arquitetura (LS-00 a LS-06)

| Incremento / PR proposto | Entrega e tarefas técnicas | Aceite necessário / dependência | Rollback e limite |
|---|---|---|---|
| **LS-00 Base e decisões (PR documental)** | Registrar ADR004 proposto, fronteiras e invariantes; confirmar SHA, versão, inventário das fontes/rotas/consumidores/versões/contratos; matriz de gates e risco. Instrumentar baseline em ambiente isolado, repetir medições e fixar protocolo; spike do stack e orçamento de JS. | Aprovadores aceitam ADR e escopo; inventário e relatórios com pontos de medição e ambiente; critérios de #181 rastreados, matriz de compatibilidade atual, nenhuma edição normativa. | Artefato documental e scripts de diagnóstico apenas; retirar configuração piloto. Não ativar código público nem instalar BMAD no repo sem decisão. |
| **LS-01 Fundar projeções Python (PR core restrito)** | Introduzir estrutura de read-model, extrair funções puras de atividade/papel/artefato/habilitador para fora de ProcessReader; reaproveitar activity_parts/focus, ganhos/orientações, operação/condição e papéis/RACI. Resolver rotas e backlinks após compilação das jornadas. Manter ProcessReader como fachada. | Tests de equivalência de campo, ordenação, relações, ausência de capacidades, fontes, hashes, projeção das 32 atividades. HTML/âncoras/semântica legada permanecem. Full CI; golden não muda sem justificativa de diferença esperada. | Revert do PR retorna funções anteriores; nenhum consumidor externo ainda. Sem reorganização global de módulos. |
| **LS-02 Pacotes de consumo em sombra (PR contratos/build)** | Criar schema e validador runtime; manifestos, DTOs/chunks e assets URL, lookup de versões; integrar geração em staging do build Python; checar hash, erros, referências/links e nomes seguros. Manter HTML intacto (saídas adicionais em prévia). Introduzir tipos TS derivados/verificados. | Python/TS aceitam mesmos casos e rejeitam incompatibilidade, referências órfãs, chaves ambíguas e caminhos perigosos; IDs/links/namespace corretos para todas revisões e fixture multiprocesso; comparar pacote com fonte e HTML. Cache sem colisão. | Desabilitar saída adicional; não mudar o caminho público padrão. Não enviar process.json bruto nem expor rascunhos. |
| **LS-03 Toolchain e ponte de UI (PR frontend mínimo)** | Node LTS escolhido, React + TS strict, Vite candidato, lockfile, build de entradas com base relativa. Mount/unmount idempotente em alvos limitados. Adapter para eventos selection, focus, hash, nav, dialogs, loading e cleanup; usar tokens/CSS atuais. Snapshot do efeito do bundle e script de teste. | Build reproduzível em workspace limpo com npm ci, lint/typecheck/unit, offline de runtime sem CDN; nenhuma mudança perceptível no mapa; ponte testada com UI legada, nos prefixos Pages e raiz. Teste sem JS/falha de bundle mantém conteúdo documental navegável. | Desativar flag de montagem/retirar bundle do build; mapa legado intacto. Não introduzir UI duplicada/SPA. |
| **LS-04 Recorte vertical do piloto (PR homologação parcial)** | Migrar primeiro detalhe de uma macroatividade/atividades representativas (D.1/D.3 e casos com resultados/condições; A.1 sem artefato; I.3 revisão, P.3/R.4 decisão condicional; validar exemplos reais antes de fixar). Implementar ActivityPanel + EntityDialog (papel, artefato, habilitador), StaticDataPort, cache, retry/cancelamento, fallback e deep-link. Dono único de cada região DOM. Reutilizar interface de busca/seleção existente; carregar sob demanda, sem templates de detalhe pré-carregados do recorte. | Ciclo completo seleção → detalhe → ficha → navegação entre fichas → retorno ao foco/rolagem; busca, link direto, histórico, teclado/toque, claro/escuro. Conteúdo e orientação versus ganho de habilitador equivalentes. Testar troca rápida de seleção/revisão, erro 404, timeout, JSON incompatível, XSS, sem vazamento de cache. Demo em homologação separada, sem promoção. | Build switch ao modo legado. Link canônico de mesma revisão se falhar. Não entregar as duas implementações com toda a carga. |
| **LS-05 Expandir piloto e remover antecipação (PR cobertura)** | Generalizar detalhe/fichas para 32 atividades, sete macroatividades, contextos adicionais e oito revisões; migrar as interações necessárias das bibliotecas que referem entidades lazy; manter as demais em apresentação legada ou por rota clássica. Usar stub/resumo de seleção e âncora de fallback. Não alterar gráficos/Canvas/player. Compatibilizar highlight, busca em conteúdo ainda não carregado, mascotes, onboarding, histórico, links e artefatos. | Paridade funcional e semântica em todas as revisões; fixture oficina sem Jataí/IA/FLSA/mascotes herdados; cenários FLSA opcionais. Comparação de HTML inicial (meta proposta ≥60% de redução), total transferido/tempo e abertura de ficha. Não aceitar ganho de HTML se deslocar custo excessivo de carregamento ou JS. | Flag/build alternativo legado, preservar rotas. Se meta falhar, voltar ao último recorte validado ou abortar ativação; não ampliar para 3D/Clássico para compensar. |
| **LS-06 Gate de homologação #181 (PR integração e evidências)** | Comparar base e candidata no mesmo ambiente; reexecutar full CI, regressões #196, Chrome/WebKit, acesso direto/links históricos, acessibilidade, falhas negativas, prefixo, tema e mobile; evidência QA e UX; demonstrar rollback e atualização/abas antigas. Registrar interfaces futuras (Sabiá/OIDC/PlayerPort) em documento. | Todos os critérios da #181, checklist de release, relatório de desempenho (mediana/p95), rollback verificado, aceite humano explícito da interface. Não fechar #181 se houver pendência funcional/critério; PR sem merge ou promoção até autorização. | Reverter a flag ou aplicação/bundle/projeção em ordem inversa (não fontes do processo). Manter artefato estável e política de vigência. |

**Dependências imediatas:** LS-00 → LS-01 → LS-02 → LS-03 → LS-04 → LS-05 → LS-06. LS-02 e LS-03 podem ter preparação paralela após contratos assinados, mas integração depende do manifesto e baseline. Não há necessidade de aguardar #187, #127, #37 ou Keycloak. #179 e #170 devem fornecer os checks necessários de generalização e performance no recorte; consumir infraestrutura já existente, sem duplicar entregas. #128/#134/#131 orientam comportamento atual, não autorizam redesenho do piloto.

### B. Consolidação de Explore, Experience e processos múltiplos

| Incremento | Entrega e limites | Critérios de aceite e reversão |
|---|---|---|
| **LS-07 — Shared read-model e Clássico** (#180, #128, #134, #145, #126, #125) | Extrair projeções completas de entidades, glossário, guias, RACI e ficha FLSA; Clássico passa a consumir a mesma semântica quando útil, mantendo renderização Python e documentos estáticos. Componentes React compartilhados somente para interação que o justifique. | Sem divergência entre leitura de mapa e Clássico; URLs/documentação/navegação isolada, botão Voltar ao mapa, índice fixo, âncoras e exportações; não alterar conteúdo. Reverter consumidor, contrato permanece compatível. |
| **LS-08 — Mapa 3D** (#135) | Externalizar relationship_projection para grafo versionado e lazy load; bridge de dados para motor canvas/2D existente; perfis opcionais, todas camadas, seleção, filtros, zoom, pinça, câmera, tooltip, retorno e a11y. Não colocar biblioteca 3D em bundle inicial. | Todas as relações/nós equivalentes à projeção referência, referências e caminhos por revisão, no-JS oferece caminho documental; 3D não é requisito para mapa 2D. Benchmark e fallback ao grafo inline/rota anterior. |
| **LS-09 — Generalização multiprocesso e CI** (#179/#170/#189) | Publicação escolhida por catálogo/registro parametrizado, sem duplicar registro singular. Remover suposições de software em renderizadores, smoke, critérios de mapa, FLSA, busca, fixtures e redirects. Parametrizar checks por capacidades validadas; manter checks rigorosos da família real. Proteger histórico efetivo. | Duas famílias fictícias/ativos isolados, IDs locais iguais e revisões iguais com namespaces distintos, processo sem FLSA e com fluxo distinto, sem recursos CPQD herdados; build/CI/exportações/rotas/cache. Não publicar nova família real. Retornar config singular compatível. |
| **LS-10 — Experience, ciclo de vida e interface de player** (#38/#174/#182) | Preservar engine, construir fachada de contexto/PlayerPort com eventos observacionais; registro explícito de estados de jornada (draft, review, published, archived) por versão e id estável. Catálogo de jornadas só publicadas; archive/regression separado, reprodutibilidade e restauração. Não inferir mérito de uma jornada pela revisão de processo atual. | Jornada Reserva permanece .18; jornadas livres compatíveis; retirar uma candidata/arquivada do catálogo/site sem perder histórico autorizado. Cursor e replay de cada contrato invariantes; validar transições FLSA reais, métricas e histórico. Feature gate separado. |
| **LS-11 — Jornada multiprocesso** (#187) | Sidecar de nova versão com contexts[] processId/processVersion e contextRef por cena/evento, instances com ownership explícito, handoffs, retornos, paralelismo e externo justificado. Adapter /2 → contexto único no modelo interno, legado sem vínculo → nenhum. Resolver FLSA/workflow por contexto; não mover ticket entre workflows por mera mudança de cena. Catálogo deduplica journeyId, cards N:N. | Fixture inédita de dois processos e revisões exatas, handoff/retorno e colisão de IDs, validação de catálogos conflitantes, links reversos, busca única e mesma URL/replay. Jornadas /2 e 1.x continuam sem migração obrigatória. Desativar suporte novo sem apagar conteúdo; não publicar formatos que cliente antigo não lê até compatibilidade. |
| **LS-12 — Navegação das quatro experiências** (#182, #183 + ADR004) | Preservar marca única e homepage de processos com cards e jornadas; definir entradas Explore/Experience, context links, disponibilidade e estados de Learn/Create. Não expor recurso inexistente como funcional. Design system único, roteamento canônico e retorno contextual. | Homologação específica de informação/navegação, responsiva, acessível, deep links; usuário identifica intenção sem perder processo/revisão; rota antiga permanece. Flag de interface/volta anterior. |

LS-07 e LS-08 depois do piloto podem ser ordenados pelo valor medido. LS-09 é transversal (alguns checks mínimos necessários em LS-02/05 já podem entrar por #179 sem encerrar toda a issue). LS-10/11 são independentes de reescrita React; priorizar #38 e homologação #174 quando exigido pelo lançamento. LS-12 tem aprovação visual separada. Não transformar novos nomes de experiência em renomeação massiva de diretórios/URLs.

### C. Governança, integração futura e experiências operacionais

Ordem de dependência por risco (não uma data de entrega):

- **LS-13 — Governança e segurança, #33/#192**: antes de permitir terceiro autor, separar core versus conteúdo; regras/revisores e privilégios reais, testados com identidade restrita; escolher separação física de repositórios ou mecanismo equivalente após contrato estável. Consultar dados institucionais e público do lançamento. Aceite é teste real negativo de acesso e publicação, restore drill, política de rascunho e responsáveis, não só ADR. Rollback: suspender escrita, revogar tokens, manter consulta autorizada; não reabrir permissões por conveniência.
- **LS-14 — Skills e autoria formal, #189**: incorporar contrato de consumo/preview à coordenação, sem dar acesso ao core. Rodar autoria real de processo inédito (fixture oficina existente não substitui prova de ponta a ponta), revisão de sucessora, jornada opcional e aceites humanos. Preview usa mesma aplicação com pacote isolado e marcado, sem publicar. Se falhar, retornar workflow de handoff/preview Python existente.
- **LS-15 — Interface de integração com Sabiá**: discovery com donos de Sabiá, casos de uso, propriedade de dados/identidade, inventário APIs/design system/versão React, ambiente staging e riscos. Contrato de navegação por IDs e revisão; primeiro provar deep link/contexto em integração de leitura opcional. APIs e compartilhamento de componentes somente se justificado. Rollback: desligar adapter/atalho, Living Studio permanece independente.
- **LS-16 — Serviços de aplicação e identidade**: selecionar hospedagem/API/BD e OIDC Keycloak candidato com segurança corporativa; implementar SessionPort e autorização de domínio confiável, política de acesso e auditoria; migrações expand-contract e recuperação. Aceite: acesso anônimo somente público, identidade autenticada/roles por recurso, falhas e revogação, dados privados indisponíveis fora da sessão; nenhum token/segredo em artefato. Rollback: desativar operações protegidas, manter leitura pública autorizada, restaurar serviço/BD por procedimento verificado; SSO opcional.
- **LS-17 — Create MVP, #127/#192/#189**: editor de um recorte de conteúdo estrutural aprovado (ex.: descrição e orientações da atividade), salvar draft, validar referência/contra conflitos, prévia isolada, submissão, revisão e proposta de publicação por responsável. Expandir depois para papéis, artefatos, habilitadores, guias, glossário, condições, RACI, FLSA e jornadas. Não permitir autor promover sozinho ou escrever no core. Rollback: somente leitura/exportação de rascunhos e serviço estável.
- **LS-18 — Learn MVP, #37**: trilha por papel e prática guiada sobre jornada usando contrato pedagógico opcional, sem alterar roteiro. Primeiro demonstração sem PII/sem resultado oficial (se autorizada); progresso persistente, avaliação e relatórios somente após LS-16, requisitos de privacidade e critérios pedagógicos. Rollback: desativar aprendizado/avaliação mantendo replay; preservar tentativas autorizadas.
- **LS-19 — Operação e expansão, #183/#33**: SLOs, observabilidade, retenção/restore, releases, segurança, expansão de catálogo/editor/trilhas/integrações. Incrementos por requisito, não antecipar multi-tenancy/serviços distribuídos. #36 e #42 são futuros módulos de áudio opcionais, não dependências para React/identidade/learn.

Dependências: LS-13 e LS-14 são pré-requisitos para autoria colaborativa efetiva; LS-16 para qualquer operação persistente/protegida; LS-15 discovery pode ocorrer sem backend. LS-17 depende de LS-13/14/16 e da interface de validação; LS-18 depende de PlayerPort/LS-10 e contrato pedagógico, de LS-16 para estado protegido; #187 só é necessário para cursos que precisem de jornadas multiprocesso. A definição de regras de negócio de #171/#138 não bloqueia a migração da interface, mas o read-model deve poder representar relações/naturezas distintas sem inventar regra. O lançamento institucional #183 tem trilha própria e pode ocorrer antes de LS-06 ou dos futuros módulos se os seus gates forem aprovados; não relaxar #33 por causa da migração.


## 6. Quatro experiências, serviços futuros e integração

### 6.1 Fronteiras de produto, UX e dados

| Experiência | Responsabilidade | Dados e não responsabilidades |
|---|---|---|
| Explore — conheça os processos | Catálogo institucional, mapa ilustrado 2D, mapa de relacionamentos 3D, Clássico, atividades, fichas, busca, versões, RACI, guias, FLSA, exportações e referências às jornadas. | Consulta a modelo oficial publicado/revisão exata. Não é ferramenta de execução real nem histórico pessoal de trabalho. |
| Experience — vivencie as jornadas | Catálogo, roteiro, narrativa, cenas, timeline e replay, artefatos instanciados, Jira simulado, contexto formal e links para Explore. | Roteiro e eventos observados/simulados são do motor; não autorizam mudar norma, estado real de Jira ou versão de processo. |
| Learn — desenvolva competências | Trilhas, prática guiada, exploração de decisões e consequências, feedback, aprofundamentos, avaliação/rubrica, progresso e relatório quando autorizado. | Referências à jornada e processo, contrato pedagógico opcional; estado individual separado de conteúdo. Nem toda jornada é curso, terminar replay não comprova competência. |
| Create — crie e evolua processos | Autoria estruturada, skills/agentes, rascunho, validação, prévia, versionamento, aprovação e proposta de publicação. | Comandos e dados de autoria só com autorização; não editar conteúdo publicado retrospectivamente nem motor, CI, schemas, skills oficiais. |

A marca Living Studio permanece; rótulos técnicos Process Studio/Journey Studio/Learning Studio/Authoring Studio seguem válidos no código/backlog. Explore, Experience, Learn e Create são intenções do usuário. Quando uma ficha aponta para jornada, preservar processo/revisão e cena; quando jornada aponta para atividade, abrir a revisão exata e oferecer, separadamente, consulta à vigente. A navegação institucional continua orientada por um card por família; jornada N:N pode surgir em vários cards, mas aparece uma única vez na busca. Não criar lista isolada redundante.

Design system: reutilizar design-tokens, temas, CSS, fontes, iconografia e comportamento existente. Compatibilizar foco visível, contraste, reduced motion, teclado, toque, tamanho de alvo, escape, aria-live e restauração de foco. Não mudar enquadramento de avatares ou animação de mascotes na migração técnica sem aprovação visual específica (#162).

### 6.2 Sabiá — estratégia de acoplamento mínimo (não implementação)

Hipótese confirmada pelo responsável: Sabiá utiliza React, assim como a direção do Living Studio. Ainda não foram verificados seu código, versão de React, APIs, dados, design system, SSO, modelo de extensibilidade ou infraestrutura. Nada no plano presume Sabiá como proprietário do processo ou um provedor de identidade já configurado.

1. **Discovery e ownership:** listar 2–3 casos de uso concretos, equipes responsáveis, fluxo de usuário, leitura/escrita, dados autorizados, ambiente, SLA e limites. Definir origem oficial de cada dado, IDs, contratos e logs. Aprovar escopo específico antes de código.
2. **Integração por navegação (candidata inicial):** deep links tipados de processo/revisão, entidade e jornada/cena, URL de retorno validada e contexto mínimo. Nenhuma sessão embutida em query. O usuário pode consultar cada plataforma independentemente. Testar links históricos, acesso negado, indisponibilidade de Sabiá e desacoplamento do build.
3. **APIs:** somente quando caso de uso exige sincronização/consulta de dados; versionar schema e identidade, contrato de erro, timeout, retry com idempotência, logs correlacionados, limites e autorização. Se houver eventos, explicitar produtor, consumidor, versão, semântica, deduplicação e compatibilidade; não duplicar registro normativo.
4. **UI compartilhada:** primeiro tokens/padrões acessíveis; avaliar pacotes React versionados e peer dependencies com Sabiá após inventário. Incorporação/iframe/microfrontends exigem decisão própria de segurança, UX e release; não são o default.
5. **SSO:** viabilidade depende de provedor, realm/tenancy, client IDs e autoridades compartilhadas; cada app continua validando audiência e autorização no seu domínio. SSO não fornece autorização cruzada automática.
6. **Gate:** piloto de leitura reversível em ambiente autorizado, sem credenciais no site; contratos e propriedade aprovados por ambos, testes positivos/negativos e fallback independente. Rollback desliga integração; nunca apaga vínculos históricos oficiais.

### 6.3 Identidade, Keycloak e autorização (#33/#192)

Separar os conceitos: Keycloak é candidato de Identity Provider (IdP), OIDC é a fronteira de autenticação. O Living Studio é autoridade de autorização do seu domínio. A autenticação não é automaticamente requisito da leitura pública atual; consultar quem pode ler antes do lançamento.

```text
usuário -> interface web -> SessionPort -> adaptador OIDC/Keycloak (futuro)
interface web -> API/BFF de domínio -> validação de sessão/token + política de autorização
                                  -> validação Python + operações permitidas + auditoria
                                  -> persistência privada ou publicação confiável
```

Limites/decisões:
- Interface `SessionPort` representa anonymous/authenticated/expired/error e usuário real com identificador estável (issuer + subject), sem confundir com papel de processo ou personagem. UI consulta capacidades para experiência, não impõe autorização.
- Quando houver serviço, autorização deny-by-default por ação/recurso: processId, processVersion, journeyId, draft, lesson/attempt e escopo organizacional. Validar toda operação e acesso ao objeto, inclusive IDs manipulados, contexto de processo e eventos emitidos por agentes. Usar perfis/grupos gerais do IdP como insumo, não como política única.
- Arquitetura de sessão a decidir com equipe de segurança: cliente público Authorization Code com PKCE ou aplicação web com BFF/sessão protegida. Validar assinatura, issuer, audience, expiração e escopos; refresh/logout/revogação, rotação de chaves e falha do IdP. Nenhum segredo de client no bundle; não armazenar tokens em URLs. Se BFF/cookies, avaliar proteção CSRF, SameSite/Secure/HttpOnly, CORS restrito. Não compartilhar tokens automaticamente com Sabiá. Definir storage de tokens no desenho aprovado.
- Conteúdo privado em storage/API autorizada; não publicar em Pages/Git público. Login visual sem bloquear acesso ao arquivo original não protege nada. Separar deploy público e ambiente privado; revisão de exposição, classificação, backup, auditoria sem PII indevida e política de logs.
- Não instalar realm, escolher versão do Keycloak, definir infra/assinatura, alterar permissões, criar login ou BD no piloto. Isso exige decisão corporativa, threat model e ambiente próprio.
- Proteger main e workflows/required checks de forma verificável. Separar identidades de autores, agentes, validadores, aprovação e publicação; secrets só em jobs confiáveis. Evitar execução de scripts/workflows de PR de conteúdo não confiável. Definir reviewers da própria política de segurança.

Matriz conceitual de autorização (escopo sobre processo/jornada/recurso, sujeita à política institucional):

| Perfil | Ler publicação permitida | Aprender / ver tentativas | Criar/editar draft | Submeter | Aprovar conteúdo | Promover/publicar | Alterar core / governança |
|---|---|---|---|---|---|---|---|
| Anônimo | Público autorizado | Só conteúdo público sem registro pessoal | Não | Não | Não | Não | Não |
| Leitor autenticado | Escopo atribuído | Conforme permissão | Não | Não | Não | Não | Não |
| Aprendiz | Escopo atribuído | Próprias tentativas/resultados | Não | Não | Não | Não | Não |
| Autor/agent | Escopo atribuído | Se for também aprendiz | Somente escopo permitido | Próprios drafts permitidos | Não sozinho | Não | Não |
| Revisor/aprovador | Escopo atribuído | Somente se necessário/política | Conforme perfil separado | Conforme perfil separado | Escopo, revisão e evidências | Não por aprovação isolada | Não |
| Gestor/publicador autorizado | Escopo atribuído | Relatórios mínimos, se autorizados | Conforme papel | Conforme papel | Se atribuído, respeitar segregação | Somente revisão aprovada, via pipeline confiável | Não |
| Mantenedor de core | Conforme função | Não automaticamente | Não automaticamente | Não automaticamente | Não automaticamente | Conforme função separada | Sim, por PR e controle governado |

Um usuário pode acumular papéis por recurso. A separação de funções deve impedir autoaprovação/publicação indevida (política a validar). Papéis acima não substituem RACI do processo. Agente pode atuar por identidade de serviço restrita e delegação explicitamente auditada; sem credencial privilegiada compartilhada. Test 401, 403, acesso cruzado, IDOR, tentativa de acesso direto ao conteúdo, revogação, mudança de grupo, bypass do UI, paths/symlinks e credencial expirada.

### 6.4 Create (Authoring Studio)

**Arquitetura de operações:** `DraftService` → patch de entidades autorizadas (validar schema, IDs, cross-reference, limite de recursos, conteúdo ativo e caminhos) → `ValidationService` executa os validadores canônicos → isolado `PreviewService` usa o build/read-model e rotas conhecidas → `ReviewService` congela hash da candidata submetida, checklist e decisão → `PublishService` exclusivamente confiável recebe revisão aprovada, reconfirma base/estado, gera pacote, roda CI e promove somente sob autorização.

Ciclo sugerido: Draft → Review → Approved → Published; rejeição devolve Draft com decisão registrada; edição de submissão invalida aprovação; superseded/archived de acordo com tipo do recurso e contrato. Revisões publicadas não são editadas; correções em nova revisão com changelog. Controle otimista (expectedRevision/ETag) e resolução explícita de conflito; nunca last-write-wins silencioso. Idempotência de submissão/publicação; logs de ator, escopo, decisão, hash e correlator. Não conceder acesso de escrita no Git core a partir de UI ou skill.

Autoridade de armazenamento:
- Fonte oficial: conteúdo Git/revisões aprovadas, manifestos e pacotes versionados (hospedagem/controle conforme classificação);
- Estado operacional: rascunhos, revisão e decisões pendentes, identidade e auditoria, dados de acesso, armazenados em serviço confiável privado; escolher persistência relacional ou alternativa após requisitos.
- Preview: temporário, URL isolada com expiração/controle de acesso quando privado; prévia não muta a publicação oficial, nem é indexada.
- Contrato de autoria: reutilizar process-authoring.schema.json e handoffs existentes, evoluir por necessidade versionada, preservando modos formal e editorial.
- Semântica normativa e validação de domínio executadas no serviço, independentemente de client validation. UI descreve erros compreensíveis com referência ao campo/entidade/regra; sugestões de agente são proposta/lacuna até aprovação.

MVP: editar descrição/orientações de atividade em uma família autorizada, criar nova revisão staged, salvar/conciliar draft, prévia comparativa, submeter e aprovar em identidades distintas. Nenhuma mutação retrospectiva de fontes. Expandir por entidades e editar jornadas apenas quando ciclo de vida e semântica de sidecars estiverem prontos.

### 6.5 Learn (Learning Studio)

Separar quatro modos:
1. Assistir (Experience): replay original;
2. Aprender: orientação contextual, glossário, aprofunde-se em entidades de Explore;
3. Praticar: decisões e feedback com cenários/rubricas, aplicação de regras normativas quando explicitadas;
4. Avaliar: objetivos, critérios de evidência, rubricas/versões, resultados e registro (somente quando autorizado).

Contrato pedagógico futuro `lessonId, lessonVersion, journeyId, journeyRevision/fingerprint, linkedContexts[], targetCompetencies[], units[], decisionPoints[], rubricRefs[]`. Não inserir avaliação particular ou dados pessoais no JSON oficial público da jornada. Uma decisão de aprendizagem pode referenciar beat/cena e atividade, mas a narrativa original permanece imutável. Progresso em `LearningAttempt` separado por usuário + tentativa + lesson/rubric version + journey context; respostas privadas, timestamps, evidências, avaliação e política de correção/refazer (sem nota baseada só em reprodução).

PlayerPort candidato (futuro em LS-10): ler estado (chapter/beat/cursor/replaying), navegar a ponto autorizado, observar eventos versionados `scene.entered`, `scene.completed`, `journey.completed`; payload com journeyId, fingerprint/contrato e beatId, eventoId/correlação. Esses eventos são da interface, não do event log normativo do replay. `decision.presented` e `decision.answered` pertencem ao Learn, com attemptId e idempotência; rubrica executada em serviço quando resultado tiver consequência. Tempo, busca/retrocesso, replay repetido e progresso não geram duplicatas nem triunfo automático. Alterar reducer/contrato antigo só mediante novo contrato justificado. Testar reabrir curso em revisão anterior e impedir migração automática de tentativas.

Aceite MVP: uma trilha piloto para papel existente, ao menos uma decisão realista com alternativa/consequência/feedback rastreável, vínculo exato e retorno à documentação, compatível com jornadas não didáticas, acessibilidade, sem exposição de respostas. Progresso persistente, avaliações oficiais e relatórios somente depois de autorização, critérios, retenção, exportação/correção e privacidade aprovados por responsáveis.

### 6.6 Skills e contratos de autoria

| Skill atual (candidata, não instalação automática) | Evolução prevista / responsabilidade |
|---|---|
| Process Author | Coordenar novo processo ou revisão formal, fontes, lacunas, gates, handoffs e preview integrado; não mover core nem promover automaticamente. |
| Process Designer | Modo formal distinto de recorte narrativo; manter grafo, papéis, artefatos, operações condicionais e RACI do processo, sem inferir regra normativa. |
| Workflow Designer | Gestão formal do fluxo revisada e replay declarativo opcional vs quadro de simulação; não impor Jira/FLSA a outro domínio. |
| Guide Author | Catálogo e Markdown versionados, referência contextual, orientar sem fabricar norma ou duplicar padrão transversal. |
| Journey Author | Briefing, coordenação dos handoffs, pacote compilável, revisão exata e evidência de aderência; suportar N:N somente após contrato #187. |
| Story Director | Arco, capítulos, beats e fatos narrados; relato simulado não é evidência de execução formal. |
| Character Studio | Identidades visualmente canônicas, personagem ≠ papel ≠ usuário. Assets aprovados, versões e QA preservados. |
| Scene Studio | Cenas completas e composição, ambientes e assets validados; pre-rendering e motion compatíveis. |

Não criar skill para cada ficha ou nova tecnologia. A futura autoria pedagógica pode justificar Learning Author dentro de #37 com contrato opcional (não no piloto). Skills usam o contrato formal/validadores ativos e a mesma prévia; não compilar read-model manualmente, alterar renderer para acomodar um processo, tocar goldens congelados ou aplicar decisões do Desenvolver Software ao exemplo genérico. Atualizar AGENTS.md/guia/checklist/handoffs apenas em PR autorizado após nova interface consolidada; preservar snapshots autocontidos. Provar execução real colaborativa, não apenas schema válido. Permissions do agente são reais no serviço/repo, não instruções de prompt.

## 7. Estratégia de testes, gates e métricas

### 7.1 Testes obrigatórios durante o piloto

| Camada | Cobertura / ferramentas | Critério |
|---|---|---|
| Core/contrato | Testes unitários Python já existentes: test_adapter, catalog, releases, raci_continuity, execution_graph, enablers, guides, flow_management, authoring, artifact_actions, process_journey_links, bpmn. Adicionar casos do read-model e manifestos só para gaps. | Sem alteração das regras; determinismo e hashes, equivalência de entidade/campo/rel, processo/revisão, invariantes de dados, referências negativas. |
| Tipos e runtime | TS strict, checagem de tipos gerados/derivados, fixtures válidas/inválidas nos dois lados e erro tipado; comparar geração determinística. | Falhar CI por incompatibilidade de contrato, tipo incorreto, pacote com versão errada, ID duplicado, caminho/URL inválido, digest divergente, schema desconhecido. |
| Integração build | Python gera staging + pacotes + bundle local + HTML; check_publication e link audit; comparar catálogo e saídas. | Site em pasta nova, artefato validado é o publicado; nenhum draft/fixture histórico no deploy; manifesto referencia todos os arquivos válidos; recursos fixados, no raw process.json no fetch. |
| UI/estado | Unit/component TS para loading/error, diálogo, estado de navegação e cache, interação por teclado; não duplicar todos os testes E2E. | Um dono de cada DOM, handlers cleanup/idempotentes, nenhuma atualização tardia de contexto, foco/rollback. |
| E2E browser | Playwright Python existente: test_navigation_highlight, test_artifact_conditions, test_artifact_layout, test_guides, versions, classic, relationship map, ci_smoke. Reusar asserts comportamentais e ampliar onde necessário. | Chromium/WebKit; desktop/mobile; claro/escuro; tanto URLs no root quanto prefixo Pages. Links históricos e profundos, busca, painel/ficha retorno, teclado/toque/Escape, conteúdo colapsado e movimento reduzido. |
| Jornadas | smoke de jornadas publicadas; journey-a/b, compiler, test_versions, test_flsa_replay, artifact traces, scene_jira, narrator, shared cast, prerendered, onboarding/selector históricos. | Seleção de compiladores, transições e replay preservados; jornada .18 nunca redirecionada para .19, standalone válido e arquivos frozen imutáveis. |
| Segurança e confiabilidade | Parse/escape/allowlist de rich text; URLs/paths seguros, asset size limits, sem script do conteúdo, erro 404, JSON truncado, mismatch, CORS, stale cache, update prompt. | Nenhuma execução de código malicioso de conteúdo; sem vazamento entre processos/revisões; erro visível com retry e fallback, sem erro JS não tratado. |
| Compatibilidade e lançamento | Verificar arquivos e âncoras reais; 32 atividades*8 em comparação automatizada, histórico/legado, RACI só onde disponível, ficha Jataí e duas informações, FLSA, guias, exportações, mapa 3D/Clássico/entrada. | Todos os destinos continuam válidos; teste de acessibilidade, revisão humana comparativa e QA. Não fabricar igualdade de snapshot HTML na área migrada; comparar conteúdo e comportamento. |

Cenários de referência obrigatórios: atividade sem saída formal (A.1), papel de revisão (I.3), decisão/condições (P.3, R.4), entradas/resultados complementares, orientação e ganho Jataí sem repetição, contextos adicionais (F.1/A.X quando aplicáveis), RACI A versus execução R/R condicional, teste de continuidade .16→.19 e ausência histórica correta; distinção ticket/artefato/instância/checklist, fluxo normal, apoio e retorno excepcional (#194); guias e papéis opcionais; ficha acessada de mapa, busca, outra ficha e Clássico; versão trocada enquanto request lento, hash deep link, back/forward, deploy com aba aberta (Atualizar agora/Depois); falha de rede e sem JavaScript para caminhos canônicos. Na fixture de oficina, incluir ausência de FLSA em revisão sem binding e fluxo próprio quando declarado; não herdar FLs de software.

### 7.2 CI e infraestrutura

**Preservar política de docs/CI.md e AGENTS.md.** Python 3.13, histórico Git para compiler baseline, Playwright Chromium/WebKit, build único por referência, grupos complementares por risco e modo sombra. A nova toolchain deve ser totalmente reproduzível no runner e local/Jenkins; fixar versão Node/npx/npm e lockfile, `npm ci`, typecheck/test/build com cache pela hash do lockfile e toolchain. Dependência/licença/verificação de supply chain; não executar código de conteúdo ou scripts vindos de agentes/PRs não confiáveis em runner privilegiado. Publicar por aprovação e apenas artefato testado. Não substituir esses gates por Node-only.

Pipeline proposto: checkout confiável + história → preparar Python/Node/browsers → plan por diff confiável → validadores Python, types/contract/units TS → build do bundle → build público staging único com mesmo registry → check_publication + manifest/links/hash → smoke crítico Chromium → artefato validado → regressões complementares completas para mudanças de core/contratos/CI/frontend inicial → Quality gate → deploy apenas autorizado. Fixtures históricas continuam em saída separada para regressão, nunca Pages. Checar permissões e proteção do branch realmente aplicadas; distinguir sucesso do check de bloqueio efetivo do merge.

Mudanças em frontend/contratos/lockfile/core/build/CI são de alto impacto até evidência de equivalência; `classify` deve manter fail-closed (caminho desconhecido = complete) e não ampliar apresentação fast path na migração. Grupos existentes: contracts, smoke Chromium/WebKit, process-ui, process-author, artifact, relevance, release, journey-a/b, compiler, versions-chromium/webkit-light/dark. A meta #170 de 60 s é gate em ambiente preparado, não um timeout que permite falhas. Medir pelo menos 10 execuções representativas com mediana/p95, setup separado, wall time relevante e cache frio/quente. Regressão noturna/manual não publica, seguir regra atual. Para CI de catálogo, parametrizar `--registry` e testar capacidades derivadas, mantendo asserções da publicação CPQD e saída .nojekyll.

Comandos atuais de referência (não executados neste plano):
```bash
python tools/ci_pipeline.py plan --base "$LAST_VALIDATED_SHA" --full
python tools/ci_pipeline.py critical /tmp/living-studio-site --base "$LAST_VALIDATED_SHA"
python tools/ci_pipeline.py build-historical /tmp/living-studio-site-historical
python tools/ci_pipeline.py run contracts /tmp/living-studio-site
# Repetir run conforme matriz do plano; usar o mesmo site.
```
Comandos TS (npm ci, typecheck, test/build) serão definidos/introduzidos em LS-03; não alegar que existem hoje. Evitar reconstruir bundle em cada job complementar; gerar uma vez e compartilhar arquivo. Avaliar impacto do build adicional no gate com métricas, não desativar cobertura.

### 7.3 Protocolo de medição (decidir e fixar em LS-00)

Não usar tamanho somado de fontes ou artefato Pages como proxy de experiência de usuário. Comparar mesmo commit base e candidata, mesmo dispositivo/browser, mesmas condições e prefixo, CDN/cache configurado e dados iguais. Registrar buildId, SHA, versões, ambiente, viewport, rede/CPU (desktop e mobile representativo, rede padrão e perfil lento reproduzível), cache frio/quente, número de requests nos cenários. Pelo menos 10 execuções representativas por configuração crítica (preferível 20+ para p95); registrar método de cálculo, variabilidade e amostra, não extrapolar um único run. Medir sem extensões, repetir runs e guardar traces/screenshot/log.

| Métrica | Critério proposto para aprovar LS-05/06 (ajustar só antes da execução, após baseline) |
|---|---|
| HTML inicial descomprimido do mapa | Redução ≥60% sobre baseline revalidada para a vigente; explicar variação em históricas. Se referência antiga de ~2,8 MiB for reconfirmada, alvo ~1,12 MiB ou menor. Não tratar o tamanho antigo como medição atual. |
| Total bytes iniciais transferidos (HTML, CSS, JS, JSON, fontes, imagens e rede comprimida) | Redução material; proposta: pelo menos 20% no cenário frio representativo, sem regressão >5% em outro cenário identificado. Aprovar limiares definitivos e tolerância de ruído em LS-00. Se não atingir, reavaliar chunking/stack, não mascarar custo. |
| DOM inicial | Meta proposta: redução ≥50% de elementos de detalhe/templates no recorte; contabilizar DOM conectado e conteúdo dos templates separadamente. A página só materializa o necessário. |
| Primeira interação com mapa / ready | Medir tempo até operação essencial realmente funcionar, LCP e bloqueio de main thread como auxiliares. Proposta: mediana não piora e p95 não piora >10% (tolerância aprovada). Não depender só de indicador Lighthouse. |
| Abertura fria/quente de detalhe/ficha | Medir clique → conteúdo usável (incluindo fetch, validação, render e foco); proposta rede padrão p95 fria ≤500 ms, quente ≤150 ms, ou orçamento revisado pela baseline e ambiente; rede lenta: estado de carregamento imediato (<100ms proposto), p95 sem degradação perceptível acima de orçamento acordado, fallback/retry. Nunca prometer estes tempos sem medição. |
| Percurso real | Mapa → macro/atividade → três fichas (papel/artefato/habilitador) → busca → retorno; medir bytes cumulativos, requests, p95, cache hits e erros. Proposta: bytes cumulativos não aumentam e tempo p95 não aumenta >10% versus base na rede acordada. Prefetch seletivo somente se melhorar percurso sem sacrificar primeiro acesso. |
| Bundle | Proposta orçamento inicial de JS novo necessário ≤100 KiB gzip e carregamento por demanda de chunk secundário; aferir React/bibliotecas/validador. Se exceder, justificar explicitamente benefício total e revisar requisito antes de avançar. Não confiar só em minificação. |
| CI | ≥10 execuções representativas; meta crítica ≤60 s em ambiente preparado, mediana/p95, setup/cache separados e sem perda de cobertura. O gate observado 54,3 s é uma referência única. |
| Regressões normativas, segurança, URLs, replay | Tolerância zero para divergência de norma, contexto, exposição, erro JS não tratado, alteração de publicado sem aprovação, quebra de acesso essencial ou link histórico. |

Métricas adicionais (sem bloquear por padrão): custo de build por família/revisão, tamanho de artefato, distribuição de chunks e memory peak, cache hits, inovação vs legado, itens arquivados. Instrumentação sem dados pessoais e sem dependência de telemetria externa para validar piloto. A equipe define SLOs antes das fases operacionais, com dados observados.

### 7.4 Definição de pronto (por PR/incremento)

- [ ] Issue existente e requisito/invariante rastreado; escopo e exclusões definidos; decisão aprovada quando normativa/visual.
- [ ] Código/contrato e documentação relevantes revisáveis; teste negativo do risco principal, compatibilidade e ausência de duplicação de regra.
- [ ] Baseline e candidata no mesmo SHA/data de fonte; sem alteração da publicação vigente.
- [ ] Testes unitários/contratos/integração/browser efetivamente executados no perfil adequado, resultados reais e limitações informados.
- [ ] Homologação desktop/mobile, temas e teclas conforme impacto; rollback testado em ambiente de homologação.
- [ ] Diff conferido, dados normativos/snapshots/globals/URLs/CI não alterados indevidamente; nenhuma credencial, dados privados ou fixture no deploy.
- [ ] Gate de CI válido e artefato registrado com origem, hash e comparação; relatório de performance quando aplicável.
- [ ] PR sem merge/publicação/promoção até autorização correspondente. Fechar issue só quando todos os critérios da issue forem aceitos; entrega parcial continua aberta.


## 8. Rastreabilidade do backlog atual (34 issues + 1 PR aberto)

A ordem abaixo expressa dependência técnica, não muda prioridade oficial. Issues abertas com trabalho mergeado requerem conferência de critérios/aceite, não nova implementação idêntica. A contagem de 35 itens inclui PR aberto #184, não 35 issues de produto. Os números são links para consulta; nenhuma issue foi alterada.

| Issue | Relação e tratamento |
|---|---|
| [#181](https://github.com/stancato-cpqd/Living-Studio/issues/181) Arquitetura híbrida | Central; LS-00 a LS-06; aprovação ADR, recorte, baseline, piloto, paridade. Não condicionar fechamento à migração completa. |
| [#170](https://github.com/stancato-cpqd/Living-Studio/issues/170) Gate crítico | PR #172 mergeado. Coordenar as 10+ medições, modo sombra, required checks e adaptação Node/TS; não encerrar pela última execução verde. |
| [#179](https://github.com/stancato-cpqd/Living-Studio/issues/179) Multiprocesso | PR #190 mergeado com fundação de catálogo; restante generalização, CI, perfis e validação de nova família; LS-02/05/09. |
| [#189](https://github.com/stancato-cpqd/Living-Studio/issues/189) Skills e processos | PR #191 mergeado, Process Author/preview/fixture oficina; comprovar autoria real, gates e ausência de herança de software; LS-09/14. |
| [#192](https://github.com/stancato-cpqd/Living-Studio/issues/192) Proteção de core | P0 para colaboração; pré-requisito de Create e agentes de terceiros. LS-13/14/16/17. Não conceder acessos agora. |
| [#33](https://github.com/stancato-cpqd/Living-Studio/issues/33) Segurança/operação | Pendente institucional; governança, público permitido, deploy/rollback, isolamento; identidade corporativa no roadmap. LS-13/16/19. |
| [#183](https://github.com/stancato-cpqd/Living-Studio/issues/183) Lançamento | Trilha própria de homologação; PR #184 aberto é documentação do roadmap. Lançamento pode preceder #181 se critérios próprios atendidos; não duplicar backlog. |
| [#182](https://github.com/stancato-cpqd/Living-Studio/issues/182) Entrada catálogo | PR #188 mergeado. Preservar um card por família e associação não exclusiva de jornadas; verificar #38/187 e aceite; LS-10/12. |
| [#180](https://github.com/stancato-cpqd/Living-Studio/issues/180) Clássico | PR #186 mergeado. Preservar compactação, hierarquia e links próprios; consumo comum em LS-07 apenas quando demonstrar benefício. |
| [#135](https://github.com/stancato-cpqd/Living-Studio/issues/135) Mapa 3D | PR #157 mergeado. Externalizar grafo depois, sem reescrever Canvas, e homologar todas as camadas e alternativa 2D; LS-08. |
| [#174](https://github.com/stancato-cpqd/Living-Studio/issues/174) Replay FLSA | PR #185 mergeado; jornada exemplo atual ligada .18. Revalidar critérios, transições e distinção ticket/coluna; LS-06/10. |
| [#187](https://github.com/stancato-cpqd/Living-Studio/issues/187) Jornadas N:N | Evoluir contrato/contexto e replay separado, preservar /2 e legados; LS-11. Não bloquear piloto ou lançamento. |
| [#38](https://github.com/stancato-cpqd/Living-Studio/issues/38) Ciclo de vida jornada | Estados publicação/arquivamento e restauração; catálogo respeita disponibilidade. Prioridade de lançamento a validar (não elevar automaticamente); LS-10. |
| [#127](https://github.com/stancato-cpqd/Living-Studio/issues/127) Editor | Create MVP e evolução estruturada com #192/#33, não parte do piloto; LS-17. |
| [#37](https://github.com/stancato-cpqd/Living-Studio/issues/37) Learning & Practice | Learn, contratos didáticos, trilhas, decisões e resultados; LS-18. |
| [#176](https://github.com/stancato-cpqd/Living-Studio/issues/176) Ticket como entidade | PR #177 mergeado; manter badges e fichas, entidade distinta de artefato, instância, hipótese sem ticket próprio; homologação LS-05/07. |
| [#171](https://github.com/stancato-cpqd/Living-Studio/issues/171) Agentes como papéis | Evolução normativa futura, responsabilidade humana separada do executor; contrato aceita extensão versionada sem inferir autonomia. Não confundir usuário/serviço com papel e habilitador. |
| [#138](https://github.com/stancato-cpqd/Living-Studio/issues/138) Simplificar relações | Não remover relações por razões de apresentação/volume, validar autoridade e semântica em nova revisão; projeção derivada. |
| [#194](https://github.com/stancato-cpqd/Living-Studio/issues/194) Ciclos e exceções | PR #195 mergeado; manter ciclos normais de desenvolver item vs retornos excepcionais, apoio, critérios/gatilhos, projeções. Revalidar a .19 e #196, sem nova revisão. |
| [#148](https://github.com/stancato-cpqd/Living-Studio/issues/148) QA validação | PR #193 mergeado; aprovação normativa dos 14 pontos e testes de casos; preservar e revalidar .19, não reclassificar durante piloto. |
| [#145](https://github.com/stancato-cpqd/Living-Studio/issues/145) RACI | PR #161 restaurou continuidade; distinguir A/R/R condicional e ausência histórica legítima, QA e aceite visual. LS-05/07. |
| [#128](https://github.com/stancato-cpqd/Living-Studio/issues/128) Fichas e navegação | Piloto preserva padrão, voltar um nível/fechar, origem, contexto, ficha e Clássico; LS-04/05/07. |
| [#134](https://github.com/stancato-cpqd/Living-Studio/issues/134) Leitura orientada a resultados | Manter foco, resultados complementares, condições e acesso a tudo; LS-04/05. |
| [#131](https://github.com/stancato-cpqd/Living-Studio/issues/131) Tooltip atuação papel | Preservar operação, atuação contextual, condições, teclado/toque e links; LS-04/05. |
| [#130](https://github.com/stancato-cpqd/Living-Studio/issues/130) Jataí orientações | Distinguir uso, contribuição, capacidade, padrões e ganho; não criar redação normativa por migração. LS-05/07. |
| [#103](https://github.com/stancato-cpqd/Living-Studio/issues/103) Habilitadores | Orientação IA, ganho concreto, inverso, aplicação narrativa, ficha/glossário e revisão exata; preservar #160/#165. |
| [#125](https://github.com/stancato-cpqd/Living-Studio/issues/125) Links históricos | Auditar rota global vs histórica, preservação intencional de revisão exata, query/hash e prefixo. LS-02/05/07. |
| [#123](https://github.com/stancato-cpqd/Living-Studio/issues/123) Atualização do site | Reutilizar site-update.js e política de geração/cache; sem reload automático; LS-02/05/06. |
| [#126](https://github.com/stancato-cpqd/Living-Studio/issues/126) Papéis no Clássico | Preservar listagem compacta e retratos onde adequados; LS-07, sem mexer na biblioteca. |
| [#133](https://github.com/stancato-cpqd/Living-Studio/issues/133) Linguagem | Revisão editorial independente, não mudar conteúdo no refactor; integração futura nas skills. |
| [#151](https://github.com/stancato-cpqd/Living-Studio/issues/151) Cabeçalhos | Preservar comportamento fixo/compacto e seletor mobile (PR #158), QA separado para melhorias. |
| [#162](https://github.com/stancato-cpqd/Living-Studio/issues/162) Avatares | PR #164 ajustou apenas imagens; conservar enquadramento aprovado e Arquiteto como referência, não mexer em telas por correção visual. |
| [#36](https://github.com/stancato-cpqd/Living-Studio/issues/36) Voice System | Futuro, prova isolada de voz/sincronismo/fallback e privacidade; não acoplar ao piloto. |
| [#42](https://github.com/stancato-cpqd/Living-Studio/issues/42) Podcast | Futuro, áudio opcional versionado à jornada/capítulos, controles independentes; #36 relacionado, não dependência de React. |

Histórico a respeitar: #118 portabilidade e CI, #107 versionamento e histórico, #97 URL fixa, #117 aviso histórico, #93 exportações BPMN/Markdown, #166 isolamento Clássico, #141 FLSA (PR #173), #110 guias, #77 plataforma, #45 kit legado e séries de contratos/autoria originais. Evidências de PRs relevantes: #160/#165 Jataí, #161 RACI, #167 seletor móvel, #168/#169 documentação, #175 alinhamento, #178 movimentos orgânicos; preservá-los nos testes (não reabrir issues fechadas apenas porque tecnologia mudou).

Não usar esta tabela para criar 20 novas issues. #181 é issue de coordenação e piloto; mapear entregas futuras nas existentes e abrir eventual issue realmente nova (ex.: integração Sabiá após discovery/interface de identidade se #33 não comportar) somente mediante decisão do responsável. #183 e #184 devem manter distinção lançamento versus roadmap de longo prazo.

## 9. Registro de riscos, mitigação, gatilhos e rollback

Probabilidade/impacto são estimativas qualitativas, não dados medidos. Classificação alta exige evidência de mitigação prévia ao corte; incidentes de integridade/privacidade têm tolerância zero.

| Risco | Prob. / Impacto | Mitigação e gatilho de bloqueio | Dono proposto |
|---|---|---|---|
| R01 — Regra reimplementada no React diverge da fonte | Alta/Alta | DTOs de projeção Python, testes equivalência e revisão domínio. Qualquer divergência de regra/condição opõe veto ao merge. | Arquiteto + responsável processo |
| R02 — Mistura de .18/.19 ou famílias/entidades com IDs iguais | Alta/Alta | Namespace e cache de revisão/hash, links resolvidos por contrato e testes de colisão/requests tardios. Erro de contexto bloqueia. | Dev + QA |
| R03 — Quebra de DOM/foco/diálogo/busca/deep links | Alta/Alta | Ponte de eventos e owner único do DOM, testes do percurso e hash, parser de busca e a11y. Nenhuma quebra de caminho essencial. | UX + Dev + QA |
| R04 — HTML menor, bundle ou waterfall pior | Alta/Alta | Medição bytes/DOM/first interaction/ficha fria quente, budget e agrupamento seletivo. Não cortar se métricas acordadas falharem. | Arquiteto + Dev + QA |
| R05 — Histórico/replay alterados inadvertidamente | Média/Alta | Snapshot/overlays 1.x, fontes imutáveis, check_history ampliado e fixture histórica, regressão #196. Qualquer alteração não autorizada bloqueia. | Mantenedor core |
| R06 — CI excede 60s ou vira superficial | Alta/Alta | Build único, setup separado, lockfile/cache, modo sombra, 10+ runs; manter regressão completa; negociar budget sem mascarar falha. | DevOps + QA |
| R07 — App e manifestos de deploys diferentes / aba velha | Alta/Alta | Hashes/geração/URL, atualização #123, retry/fallback revisão exata, simular deploy no meio da sessão e rollback. | DevOps + Dev |
| R08 — RACI, Jataí, FLSA/artefatos esquecidos em revisão histórica | Alta/Alta | Testes por capacidades, perfis opcionais, matriz 8 edições, não default da vigente, preservar critérios #145/#176/#194. | Processo + QA |
| R09 — XSS/caminhos/asset malicioso a partir de autoria | Média/Alta | Rich text allowlist sem execução, validação paths/symlinks/recursos, limites, CI isolada. Conteúdo não é código. Gate de segurança. | Segurança + Arquiteto |
| R10 — Autoria em repo público ou permissão de core indevida | Alta/Crítica (antes de Create) | #192, isolamento real, roles por recurso, deny-by-default, branch protection, testes de bypass e revisão; sem escrita até prova. | Segurança + gestores |
| R11 — Exposição de rascunhos/trilhas/PII/segredos | Alta/Crítica (serviços) | Separar storage privado e fluxo público; autenticação não basta se arquivo público; test 401/403, revogação, classificação, logs mínimos. | Segurança + produto |
| R12 — Acoplamento Sabiá/Keycloak prematuro | Média/Alta | Portas independentes, discovery/APIs/identidade aprovados; desligar integration adapter e manter leitura. | Arquiteto + equipes Sabiá/identidade |
| R13 — Learn altera estado do replay ou aprova competência por assistir | Média/Alta | Eventos observacionais e rubrica versionada, tentativa separada, dedup/replay, aceite pedagógico. | Learning + QA |
| R14 — Migração interfere na publicação prevista | Alta/Alta | #183 independente, pilot em preview; nenhum merge/promoção automática, decisão de launch separada. | Produto + release |
| R15 — Duplicação prolongada de UI ou contratos | Média/Alta | Vertical slice, cada região tem owner definitivo, remover caminho morto somente após paridade; fallback legado na publicação separada, não DOM invisível. | Arquiteto + Dev |
| R16 — Evolução do schema incompatível / pacote que leitor antigo não entende | Média/Alta | Major/formato explícito, adapters/coexistência, teste de versões, sem downgrade para vigente. | Arquiteto |
| R17 — Cadeia de dependências Node e build não reproduzível | Média/Alta | Pin Node/npm/lockfile, licenças e análise dependências, cache isolado, npm ci, verificação do bundle emitido. | DevOps + segurança |
| R18 — Reorganização de fontes quebra check_history | Média/Alta | Não mover famílias antes de contrato compatível, migração de referência autorizada/dual-read e integridade efetiva; restore. | Arquiteto + DevOps |
| R19 — Metadados antigos e critérios de issues desatualizados | Média/Média | Registry operacional e SHA/CI como fonte técnica, critérios issue como requisito; aceitar por evidência, não merge. Sem editar texto agora. | PO |
| R20 — Falta de evidência de benchmark/Sabiá/segurança | Alta/Alta | LS-00 baseline e aprovações de dependência futura; não declarar desempenho ou integração final antecipadamente. | PO + Arquiteto |

### 9.1 Rollback/cutover concreto

**Plano de homologação, sem mudança na publicação vigente:**
1. Congelar base de comparação por código SHA e fontes/registro (hashes efetivos, artefato anterior, CI e geração). Guardar artefato validado e manifestos, referência de implantação, hashes e rotas.
2. Gerar modos legado e candidato em diretórios/ambientes diferentes, com mesmo registro. Preferir configuração de build ou implantação separada (não query com templates duplicados no DOM). Testar features mínimas, falhas, rede e recuperação em ambos. Mostrar comparação lado a lado e obter aceite.
3. Após aprovação futura da ativação: só publicar o artefato de candidato validado por gate, confirmar publicação/rotas e métricas; monitorar erros de carregamento e links (sem PII). Não mudar currentVersion na ativação técnica.
4. Gatilhos de NO-GO antes da publicação: qualquer quebra normativa, histórico/replay/URL essencial, isolamento, vulnerabilidade, testes obrigatórios falhos, regressão de métricas além do acordado ou ausência de homologação. Gatilhos após ativação: erro generalizado em seleção/fichas, mistura de versões, regressão de acesso, indisponibilidade/integridade de pacotes ou problema de segurança.
5. Reverter preferencialmente manifest/bundle/flag ou renderer de aplicação sem tocar fontes oficiais. Se necessário, redeploy do artefato anterior validado **somente se sua revisão oficial e política de acesso ainda forem autorizadas**. Se novo conteúdo oficial foi publicado independentemente, reverter app sobre conteúdo atual e reconstruir/testar artefato, nunca restaurar versão antiga de processo por acidente.
6. Garantir que aba aberta do candidato encontre caminho de atualização/fallback para URL/revisão exata; invalidar cache por geração, não apagar dados/recursos arbitrariamente. Validar mapa, Clássico, busca, versão, jornada/replay, exportações e ausência de dados privados após rollback.
7. Registrar causa, duração medida, publicação/artefato restaurado e regressões; manter issue aberta até mitigação. Não falsificar relatório ou alterar goldens. Qualquer alteração de vigência exige autorização separada.

**Fases posteriores:** integração Sabiá desativável via adapter/config, serviço de leitura independente; suspender escrita/editor/avaliação em falha de autorização. Migração de dados futura expand-contract com backup criptografado/teste de restore, versionar interfaces e migrações, compatibilidade de leitura anterior, idempotência, auditoria e janela de cutover. Não rollback cego de base de dados com perda de rascunho/tentativa nem downgrade de regra de acesso. Definir RPO/RTO, retenção e responsáveis após criticidade e requisitos corporativos; provar recuperação antes de liberar uso protegido. Conteúdo privado não fica público nem no fallback.

## 10. Governança de execução e gates de aprovação

### 10.1 Sequência e status

- **G0 (agora):** aprovação deste plano e decisões propostas; somente leitura. Nenhuma alteração de código, ADR, issue, PR, configuração, versionamento ou publicação.
- **G1 (LS-00):** aprovar formalização do ADR 004 (arquivo em docs/ a definir), política de contratos, stack/versões/lockfile, baseline/limiares, owners, recorte. PR documental aprovado separadamente.
- **G2 (LS-01 a LS-03):** contrato, projeção em sombra, tipos e bundle comprovados. No-go se duplicar regra ou alterar fonte histórica.
- **G3 (LS-04):** aceite visual/funcional do recorte em ambiente isolado. Decidir go/no-go para expandir.
- **G4 (LS-05/06):** paridade, métricas, CI/revisão, rollback/homologação. Autorizar ou não merge e promoção técnica do artefato (não promoção de CalVer).
- **G5 (Explore/Experience):** cada entrega separada (LS-07–12), sem condicionar lançamento inteiro a longo prazo. Homologação de navegação própria.
- **G6 (governança e operacional):** #33/192, segurança, authZ testada, API/infra e política de acesso, restore. Só depois habilitar escrita de terceiros/estado privado.
- **G7 (Create/Learn/Sabiá):** casos de uso, escopo de MVP, validação real, integração protegida, feedback e dados pessoais conforme autorização; não prometer disponibilidade antecipada.

### 10.2 Papéis de execução propostos (não designação de pessoas)

Produto/PO decide escopo/valor, coordena #183/181 e aprova interface; responsável pelo processo decide semântica, orientações, perfis e alterações normativas; arquiteto mantém ADR/contratos, limites e revisões; dev implementa etapas e testes técnicos; UX homologa navegação, acessibilidade e identidade; QA revisa paridade, regressões, cenários negativos e métricas; DevOps garante pipeline, artefatos e restauração; Segurança/Identity valida controle de acesso/privacidade, Sabiá e Keycloak com donos dos sistemas; mantenedor do core faz revisão independente do motor e regras de publicação. Aprovação de release, promoção de revisão e aprovação normativa são decisões explícitas distintas.

### 10.3 Estimativa de esforço (qualitativa, não compromisso de calendário)

| Bloco | Complexidade relativa | Principal incerteza |
|---|---|---|
| LS-00 | S/M | Baseline reproduzível e decisões de stack |
| LS-01/02 | M/L | Fronteira de extração sem duplicar regra, integridade real de extensões |
| LS-03/04 | M/L | Bridge DOM e dependências de busca/foco |
| LS-05/06 | L | Cobertura oito revisões e métricas na rede |
| LS-07/08/09 | M/L por incremento | Paridade de Clássico/Canvas e CI generalizada |
| LS-10/11/12 | L por incremento | Replay/lifecycle, contextos N:N, revisão UX |
| LS-13–19 | Discovery e estimativa própria | Segurança, integração corporativa, backend, autoria e dados pessoais |

Princípio: não iniciar simultaneamente reescrita de mapa, Clássico, player e editor. Obter velocidade por PRs pequenos, verificação paralela quando apropriada e decisões reversíveis, não por diminuir segurança ou testes.

## 11. Revisão final pelo BMAD Method (aplicação assistida)

Utilizei as orientações de BMAD para enquadrar a iniciativa e revisá-la: Mary (Business Analyst), John (Product Manager), Winston (System Architect), Sofia (Product Owner), Sally (UX), perspectivas de desenvolvimento/QA e revisão crítica. Separei análise, requisitos/invariantes, decisões arquiteturais, decomposição de épicos/entregas, dependências, critérios de aceitação, verificação e operações. O repositório não possui _bmad/ na árvore consultada e o workflow automatizado bmad-facilitate/bmad não estava disponível entre as skills instaladas do ambiente; não instalei nem alterei nada no repositório. Portanto, esta é uma aplicação **manual e explícita** das perspectivas e práticas BMAD sobre evidências do código/issue, não alegação de execução do motor formal ou de revisão independente por agentes externos.

### 11.1 Revisão crítica estruturada (findings → tratamento → verificação)

| Perspectiva | Achado que exigiu revisão do plano | Tratamento incorporado | Verificação pendente |
|---|---|---|---|
| Mary — problema/valor | Reescrever por tecnologia não prova valor; 33 MB de fonte não é tráfego. | Objetivo de mapa responsivo, métricas de HTML/DOM/bytes/first interaction/ficha e comparador SSG. | LS-00 baseline e LS-06 medida. |
| John — escopo/PRD | Roadmap Learn/Create/SSO poderia impedir fechamento do piloto e lançamento. | Escopo estrito LS-00–06; roadmap posterior e lançamento #183 independentes. Invariantes e critérios mensuráveis. | Aprovação do PO e G3/G4. |
| Winston — arquitetura/contratos | Separar domínio apenas em pastas e carregar JSON bruto para React perpetuaria acoplamento. | Contrato read-model v1 derivado, extração de funções puras, façade, portas, runtime validation e hashes coerentes. | LS-01/02: paridade, contrato e segurança. |
| Winston — compatibilidade | Multiprocesso já existe parcialmente; fontes .18/.19 e registro legado não podem ser confundidos. | Namespace revisão, adaptação do catálogo/CI, proteção extensões, preservar RACI e replay 1.x e /2. | LS-02/05/09/11, regression. |
| Sally — UX | Busca/foco/diálogo dependem dos templates antecipados; roteamento SPA pode romper links. | Dono único DOM, bridge, conteúdo canônico e feedback/loading, teclado/toque, no-JS e link de mesma revisão. | LS-04/05, homologação específica sem redesign. |
| Sofia — backlog | Issues com implementação mergeada mas abertas podem duplicar trabalho; #184 é outro PR. | 34 issues rastreadas, identificar PRs anteriores e critérios pendentes, IDs LS apenas para planejar. | Conferir critérios da issue antes de cada PR e fechar só após aceite. |
| Desenvolvimento — viabilidade | React novo sem Node ativo, Python e histórico Git necessários; reescrita de player alto risco. | Toolchain candidata com lockfile e build integrado, compatível Jenkins/Pages; adapter do motor e versões intactas. | LS-03 spike, dependências aprovadas, CI. |
| QA — regressão | Pipeline anterior quebrou após promoção .19, CI verde não prova aceite. | Casos #196, 32*8, fixture multiprocesso, cross-browser, falhas negativas, performance e rollback verificado. | LS-05/06 evidências novas. |
| Segurança/operacional | Login no site público não protege conteúdo; autor/agente com acesso ao repo pode alterar core. | #33/#192, controle real, IdP separado de autorização, conteúdo privado fora de Pages, negar por padrão, auditoria e recovery. | G6, testes com identidades reais, revisão de administrador. |
| Learning/Experience | Evento de player não é evidência normativa nem aprendizado, contexto pode ser N:N. | PlayerPort observacional e contrato pedagógico opcional separado; tentativas e rubrica versionadas; LS-11 separado. | LS-10/11/18 teste de replay, decisões e competência. |
| Operações — change management | Hashes e deploy atomic local não garantem HTTP coeso, rollback de artefato pode involuntariamente retroceder processo. | Geração por hash, aviso #123, fallback, retenção medida, rollback de app vs conteúdo e autorização de vigência. | Teste de aba antiga, rollback drill e validação de vigência. |

### 11.2 Checklist de prontidão do plano

| Pergunta | Parecer da revisão |
|---|---|
| O problema, valor e limites estão explícitos? | Sim: foco inicial em carga do mapa e preparação modular, sem reescrever player. |
| Contratos/fontes/versões e responsáveis estão delimitados? | Sim em proposta; schema final, versões de stack e donos precisam de LS-00. |
| Há recortes realizáveis e rastreáveis sem duplicação do backlog? | Sim: LS-00–19, imediato LS-00–06 e dependências existentes. |
| Cada incremento permite teste e rollback? | Sim como desenho; execução/resultado de teste é pendente. |
| Compatibilidade histórica e segurança são requisitos, não apenas riscos? | Sim: INV e gates de veto. |
| Métricas têm unidade e critérios? | Sim, alvos propostos e condicionados a baseline repetida; não são resultados/compromisso de performance já validado. |
| A integração Sabiá/Keycloak é viável sem suposições não verificadas? | A fronteira é viável como proposta; conectividade, identidade, APIs e tecnologia do serviço dependem de discovery e arquitetura de segurança. |
| Pode começar a codificar agora? | Não pela autorização atual. A aprovação deste documento autoriza apenas a decisão definida pelo usuário; G1 formalização/baseline ainda deve preceder código. |

**Parecer BMAD final: APROVÁVEL COM CONDIÇÕES.** A direção atende aos objetivos e reduz risco versus SPA integral. O plano está completo para decisão de início do programa, não para autorização automática de todos os PRs futuros. As condições para passar a execução são baseline, aprovação do ADR e contratos, seleção de stack, responsáveis e o recorte de piloto. As condições para ativação são métricas, paridade, regressões e rollback. Segurança de autoria e identidade, integrações e aprendizagem recebem gates próprios.

### 11.3 Matriz de aceite específica da issue #181

| Critério da issue (resumido sem reduzir o requisito) | Etapa | Evidência esperada |
|---|---|---|
| ADR/contrato, limites, versões, cache, fallback e reversão | LS-00/02/06 | ADR revisto, schema/fixtures e relatório de rollback. |
| Baseline reproduzível bytes (compressão quando aplicável), DOM, abertura, interação e ficha fria/quente | LS-00/05/06 | Scripts, traces e tabela comparável desktop/mobile/rede lenta. |
| Redução material de HTML (proposta 60%), sem deslocar custo injustificado | LS-05/06 | Resultado medido de HTML e total de transferência/latência. |
| Extração de dados sem regra duplicada, contrato tipado e validado, adaptador substituível | LS-01/02/03 | Tests de equivalência e schema, Memory/Static port, desenho de HTTP port. |
| React/TS, typecheck, build reproduzível, dependências fixadas e alinhamento visual | LS-03/04/05 | Lockfile/toolchain, bundle report, QA, sem migração player/Canvas. |
| Limites Explore/Experience/Learn/Create, Sabiá, PlayerPort, OIDC/Keycloak e autorização | LS-00/06 | ADR e interfaces conceituais, sem servidor, login, editor ou integração no piloto. |
| Preservar 32 atividades, 8 revisões, vigência, RACI, habilitadores, artefatos, guias e FLSA | LS-01/02/05/06 | Comparação semântica, fixtures/relatórios, vigência .19 e RACI por revisão. |
| Preservar mapa, animações, busca, foco, scroll, links, temas, teclado, mobile e falhas de rede | LS-04/05/06 | Testes de fluxo e a11y cross-browser, snapshots comparativos e teste de falha. |
| Preservar Clássico, exportações, jornadas/replay e revisão exata | LS-05/06 | Check de publicação e regressão; Reserva .18, contratos 1.x, SVG/Markdown/BPMN/ZIP conforme saídas existentes. |
| Segundo processo fictício sem herdar regras/mascotes/Jataí/FLSA de Software | LS-02/05/06 | Fixture autoria oficina (com e sem capacidades), links e namespaces. |
| Gate crítico/complete, métricas mediana/p95 (10+), meta 60 s | LS-05/06 | Relatório #170, CI completa, casos negativos e nenhum teste suprimido. |
| Homologação e aceite explícito, sem merge/promoção automática | LS-06 | Comparativo prévia, assinatura/decisão registrada e runbook de rollback. |

## 12. Decisões solicitadas ao responsável (aprovar / ajustar)

1. **Arquitetura:** manter Python como autoridade de validação e publicação; React/TS como interface modular híbrida; conservar HTML canônico, motor de mapa e replay.
2. **Escopo do #181:** LS-00–06, começando por projeção/pacote e recorte representativo de atividade/fichas. Fechar piloto somente com paridade 32 atividades/8 revisões e métricas/rollback; não exigir 3D, Clássico React integral, editor, Learn, Sabiá ou Keycloak.
3. **Contrato de consumo:** novo read-model de leitura versionado, gerado do modelo formal e perfis, manifesto por família/revisão/hash, validação Python/TS, rotas e fallback histórico. Aprovar conceito, não a forma literal do JSON de exemplo.
4. **Tecnologia:** React + TypeScript, Vite como candidato preferencial, npm lockfile e Node LTS suportado selecionados após spike; sem framework SSR ou roteador obrigatório, sem novos serviços no piloto.
5. **Metas propostas:** 60% menos HTML inicial e demais budgets do item 7.3; os limiares finais são fixados antes do piloto, após baseline repetida. Não converter meta em promessa.
6. **Roadmap:** consolidar Explore/Experience preservando APIs e lançamento; #192 antes de autoria colaborativa real; futura integração Sabiá por contrato, OIDC/Keycloak como candidato; Learn e Create via serviço quando necessário.
7. **Gates:** um incremento por PR revisável, testes completos quando aplicáveis e homologação explícita; sem merge/promoção/publicação por autorização implícita.
8. **Próximo passo:** se aprovado, autorizar somente LS-00 (formalização proposta do ADR/issue/plano e benchmark inicial, em PR sem merge) ou manter a proposta em arquivo até decisão. Nenhuma alteração deve ocorrer sob esta solicitação atual.

## 13. Fontes principais (GitHub, leitura ancorada no SHA)

As fontes abaixo foram consultadas na análise ou estão identificadas pela árvore Git e backlog. Links para arquivos imutáveis usam a revisão analisada; links de issues/PRs refletem itens vivos. Nenhuma fonte externa de Sabiá/Keycloak foi fornecida ou presumida.

- [Issue #181 e minuta ADR 004](https://github.com/stancato-cpqd/Living-Studio/issues/181), [ADR 003](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/docs/ADR-003-PLATAFORMA.md), [AGENTS.md](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/AGENTS.md), [backlog](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/docs/BACKLOG.md).
- [Process content](https://github.com/stancato-cpqd/Living-Studio/tree/57350d4feb9d4d857310a7f78460665de9e849b8/process-content), [releases.json](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/process-content/releases.json), [release.json legado](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/process-content/release.json), [contratos](https://github.com/stancato-cpqd/Living-Studio/tree/57350d4feb9d4d857310a7f78460665de9e849b8/contracts).
- [build_journey_site.py](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/tools/build_journey_site.py), [adapter.py](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/tools/process_studio/adapter.py), [reader.py](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/tools/process_studio/reader.py), [catalog.py](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/tools/process_studio/catalog.py), [releases.py](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/tools/process_studio/releases.py).
- [Process Studio](https://github.com/stancato-cpqd/Living-Studio/tree/57350d4feb9d4d857310a7f78460665de9e849b8/tools/process_studio), [playbook.py](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/tools/process_studio/playbook.py), [process_map.py](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/tools/process_studio/process_map.py), [relationship_projection.py](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/tools/process_studio/relationship_projection.py), [design-system](https://github.com/stancato-cpqd/Living-Studio/tree/57350d4feb9d4d857310a7f78460665de9e849b8/design-system).
- [engine/compiler.py](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/engine/compiler.py), [Journey Player](https://github.com/stancato-cpqd/Living-Studio/tree/57350d4feb9d4d857310a7f78460665de9e849b8/tools/journey_player), [process_links.py](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/tools/journey_player/process_links.py), [sidecar Reserva de Salas](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/journeys/reserva-salas-flsa.process-links.json), [FLSA implementação](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/docs/FLSA-IMPLEMENTACAO.md).
- [skills](https://github.com/stancato-cpqd/Living-Studio/tree/57350d4feb9d4d857310a7f78460665de9e849b8/skills), [authoring.py](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/tools/process_studio/authoring.py), [authoring_qa.py](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/tools/process_studio/authoring_qa.py).
- [CI.md](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/docs/CI.md), [ci_pipeline.py](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/tools/ci_pipeline.py), [check_publication.py](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/tools/process_studio/check_publication.py), [journey-pages.yml](https://github.com/stancato-cpqd/Living-Studio/blob/57350d4feb9d4d857310a7f78460665de9e849b8/.github/workflows/journey-pages.yml).
- [CI verde do SHA analisado](https://github.com/stancato-cpqd/Living-Studio/actions/runs/52210616721), [CI anterior com falha](https://github.com/stancato-cpqd/Living-Studio/actions/runs/52203921645), [PR correção #196](https://github.com/stancato-cpqd/Living-Studio/pull/196), [PR aberto #184](https://github.com/stancato-cpqd/Living-Studio/pull/184), [issues abertas](https://github.com/stancato-cpqd/Living-Studio/issues?q=is%3Aissue%20is%3Aopen).

---

**Conclusão:** manter a direção do ADR 004 e lançar uma migração controlada por contratos e evidências. A aprovação deste plano é uma decisão sobre a proposta; não houve execução de código, novos testes ou medição de performance, nem revisão/promoção/publicação/alteração no GitHub.
