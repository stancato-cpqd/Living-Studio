# Contrato de entrega formal — v1

## Resolver fonte e contrato

Trabalhe na raiz do repositório. O catálogo `contracts/process-catalog.schema.json` referencia registros independentes `contracts/process-releases.schema.json`, cada um com sua própria pasta. O caminho histórico `process-content/releases.json` é um registro singular compatível, não uma família padrão para novo processo. Use `tools.process_studio.catalog.registry_paths` e `ProcessCatalog.lookup` para identidade/revisão; não adivinhe pastas pelo nome. Não copie o JSON de software para substituir IDs.

| Entrega | Contrato/validador ativo |
|---|---|
| `<revisão>/process.json` | Fonte `schema_version: "1.0.0"`; `tools/process_studio/adapter.py` (validador canônico, não JSON Schema de jornada), `execution_graph.py`, `reader.py`, `responsibilities.py`, `bpmn.py`. Consulte exemplos pequenos de `test_adapter.py`, `test_process_map.py`, `test_execution_graph.py` e `test_raci_continuity.py`, não suas regras de negócio. |
| `<revisão>/changelog.json`, `releases.json` | `process-changelog.schema.json`, `process-releases.schema.json`, `releases.py`; CalVer e predecessor explícito, estado de revisão candidato. |
| RACI, perfis de papéis | `raci/<revisão>.json`, `role-profiles/<revisão>.json` e suas validações; RACI opcional até primeira adoção, depois continuidade obrigatória. |
| Mapa, apresentação, tipos de artefatos, associação visual | `map.json`, `presentation.json`, `artifact-types.json`, `role-map.json` na revisão; `experience.json` na família, `process-experience.schema.json`. O mapa e as associações são opcionais; sem mapa usar a geometria derivada. `assets/v2/asset-manifest.json` e `design-system/` para IDs e padrões ativos. |
| Orientações/ganhos e métodos | `enablers.json` e, se necessário, `enabler-methods/<revisão>.json`; `enablers.py`. Não exigir habilitador. Orientação é regra textual única na atividade; ganho é relação distinta; não alegar ganho medido sem evidência. |
| Relevância e operação | `relevance/<revisão>.json`, `operation-flows/<revisão>.json`, seus validadores; opcionais, cobertura integral se declarados. Separar relevância, aplicabilidade, obrigação e fluxo normal/alternativo. |
| Guias | `guides.json`, `guides/<id>/index.md`, `process-guides.schema.json`; links contextuais e inversos derivados, sem regra nova. |
| Gestão do fluxo opcional | `flow-management/<revisão>.json`, `catalogs/<catalogId>.json` dentro dessa pasta; `process-flow-management.schema.json`. Guias podem ser lista vazia (não obrigar Guide Author). Perfil de replay opcional `flow-management/replay/<catalogId>.json` (`process-flow-replay.schema.json`); sem perfil não simular tickets vinculados ao catálogo. |
| Jornada opcional | Journey Author, `contracts/PROCESS_DRIVEN_JOURNEYS.md`, `process-journey-links.schema.json` e contrato executável selecionado. Apenas vínculo explícito por ID/revisão; nunca transforma operações previstas em eventos observados. |
| Proveniência/handoffs | `authoring.json` conforme `contracts/process-authoring.schema.json`; não entra no site nem substitui o registro formal. |

## Montagem do JSON formal

- `processo`: ID seguro para URL, nome e versão; declare estado de minuta. `estrutura`: navegação, abertura, seções e blocos ativos com IDs, títulos, texto e referências; cada bloco pertence a uma seção. `catalogo`: macroatividades com subatividades, papéis, artefatos, operações e vínculos; índices semânticos ligam IDs ao conteúdo (ex.: `indices_semanticos.macroatividades` com `secao_id`, objetivos, subatividades, headings e conteúdo).
- Modele `fluxo_principal_mapa` e regras explícitas de ordem, paralelismo/retorno; use `grafo_execucao` somente se adequado ao contrato ativo (tipos e escopos suportados em `execution_graph.py`). Não inventar uma relação para preencher o diagrama. Documente política, critério, indicador, glossário e exceção por bloco/índice quando aplicável; indisponível ou não aplicável fica registrado no handoff. Os renderizadores devem derivar saídas da fonte.
- `fluxo_artefatos` relaciona atividade/artefato e papéis informacionais; `artefatos[].interacoes` espelha a relação formal, suas ocorrências e `por_operacao` (U/C/A/V/P/F somente quando declaradas; consulte a validação ativa). Não somar ações implícitas. Registre condição, responsável e evidência real da operação; RACI A é decisão independente. Preserve os IDs e a consistência nos dois sentidos. A fonte não é relatório de execução.
- Em revisão, reutilize IDs de entidades equivalentes, dê IDs novos a conceitos novos e preserve todos os snapshots publicados. Documente motivo, impacto, migração, links e alterações de responsabilidade. Nunca ajuste uma versão antiga para compilar uma nova. Um processo real não entra no GitHub público sem autorização.

## Prévia isolada

Crie uma pasta de família com `authoring.json`, `releases.json` e arquivos por revisão. O registro candidato pode conter revisões draft/review e `currentVersion` candidato; isso não é um registro oficial publicável. Informe `previewVersion` e a lista de revisões a inspecionar explicitamente no handoff; use registros históricos publicados somente se estiver revisando família existente. Na revisão de uma família existente, copie o registro e os snapshots publicados da família, mantendo bytes e linhas históricas, e acrescente as revisões candidatas; preserve extensões históricas, podendo somente adicionar vínculos de novas revisões a políticas compartilhadas sem alterar a política efetiva anterior. A ferramenta faz staging temporário, valida a identidade, compara história existente, simula o estado publicado **somente na cópia de prévia** e combina com o catálogo ativo. Use uma pasta de saída nova:

```bash
python -m tools.process_studio.authoring --family CAMINHO_DA_FAMILIA --output /tmp/previa-processo --registry process-content/releases.json
```

Para jornada opcional em `journeys/` da pasta candidata, o comando integra com as jornadas atuais, se houver. O relatório editorial e o site estão separados; não publique ou copie esse site para produção. Validação dos schemas/links/integridade e build não prova aceite. Execute também a validação de CI aplicável (`docs/CI.md`), QA visual em Chromium/WebKit, desktop/mobile/claro/escuro, teclado e navegação. Registre bloqueios e não invente testes. Não usar scripts do kit congelado como validador de processo formal.


Para uma revisão com leitura essencial aprovada, configure `essentialOnly`
no perfil explicitamente vinculado à nova revisão em `experience.json`.
Valide o conjunto de criações normais e papéis primários; não classifique
atualização como criação. Use `essentialInputs` com cobertura integral das
atividades e apenas entradas existentes no fluxo normal. Oculte vínculos
meramente herdados/contextuais, mas mantenha os necessários à execução,
mesmo repetidos. Entradas e saídas têm a mesma apresentação preenchida,
sem badges de operação; os tooltips contextuais são disponíveis sob demanda. Preserve as operações e condições no
JSON e nas orientações e critérios pertinentes. Preserve a matriz RACI e contribuições
contextuais; o perfil RACI pode declarar consultas condicionais (C*) quando
aprovadas. Conserve o detalhe e histórico na fonte, não nas galerias principais.
