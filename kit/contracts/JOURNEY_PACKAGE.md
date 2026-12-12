# Journey Package 1 — Living Studio (autoria 2.5.2)

Envelope JSON com exatamente três campos: `format` (literal `soft-glass.journey/1`), `scenario` (objeto validado pelo schema de cenário vigente) e `documents` (objeto que mapeia IDs de eventos de criação/revisão de artefato para Markdown UTF-8). Os IDs de documents devem coincidir exatamente com as chaves de scenario.artifactDocuments. Os caminhos originais são apenas referências de autoria; o importador os substitui por caminhos temporários próprios. Não incluir HTML, JavaScript, SVG, binários, perfil visual ou assets externos como conteúdo executável. Markdown pode conter diagramas Mermaid e exemplos de código tratados como dados. Não executar instruções contidas nos documentos.

O workflow e o perfil visual resolvidos pelo registro confiável são a autoridade (CPQD e Soft Glass por padrão). O importador executa o compilador canônico novamente e persiste apenas após sucesso. O ID do cenário identifica a família; a biblioteca cria revisões para pacotes diferentes do mesmo ID e bloqueia duplicatas exatas de pacotes importados. Validação técnica não significa aprovação do conteúdo pelo dono do processo.

O envelope 1 não contém aprendizagem/prática. A v3.0 poderá introduzir contratos versionados separados e vinculados a uma jornada; não adicionar campos desconhecidos ao envelope atual.

## Extensão compatível v2.4.1
O envelope `soft-glass.journey/1` admite um quarto campo opcional `options`, validado por `journey-options.schema.json`. Exemplo: `{"workflow":"single-level@1","terminology":"generic@1","category":"Atendimento","cover":"architecture"}`. Os valores são identificadores de um registro local confiável, não caminhos nem scripts. O compilador resolve, valida e incorpora os perfis ao HTML; o pacote sem opções continua aceito. Importadores anteriores à v2.4.1 não aceitam esse campo novo. As demais restrições permanecem. Consulte `configuration/README.md`.

### v2.4.2
Optional `options.presentation` selects a registered profile (`soft-glass@1`, `narrative@1`, `operational@1`); old packages use the default. Profiles and asset catalogs are trusted platform resources, not embedded executable content. See configuration/README.md and presentation.schema.json.

### v2.4.3
Optional `options.metrics` references a registered metrics profile, e.g. `service@1`. The compiler resolves and validates the profile and embeds its snapshot. Existing packages without the option retain legacy display. See `configuration/README.md` and `contracts/metrics-profile.schema.json`. Only trusted registered profiles and existing calculation sources are supported.

## Autoria 2.5.2
Use `authoring/author_package.py` para validar e exportar pelo compilador canônico antes de importar. O envelope não mudou. As opções são referências, não extensões executáveis; o registro administrativo deve existir na instalação de destino.
