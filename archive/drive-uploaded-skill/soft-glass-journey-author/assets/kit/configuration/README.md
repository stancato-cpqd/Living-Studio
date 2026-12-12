# Configuration Foundation — v2.4.1

Configurações administrativas declarativas, confiáveis e externas ao código do player.

- `platform.json`: nome e tagline da biblioteca, textos editoriais, categorias autorizadas e referências padrão. Alterações requerem novo build da biblioteca. O idioma e logo gráfico ainda não são configuráveis.
- `registry.json`: referências versionadas para workflows e terminologias locais. Para cadastrar workflow, adicione arquivo confiável conforme `contracts/workflow.schema.json` e inclua nova chave no registro. O importador nunca aceita caminhos de arquivos indicados pelo autor. Preserve referências de versões publicadas; crie nova chave para alterações incompatíveis.
- `*.terminology.json`: títulos do processo e conversa, nome do sistema, nome do nível, título do plano, alguns rótulos e tipos de itens. Ainda não cobre toda a microcopy do player, todos os tipos semânticos nem os KPIs.
- O pacote opcional `options` seleciona referências do registro, categoria e capa a partir dos assets de cena existentes. Pacotes antigos sem options mantêm os padrões CPQD. Não permite incorporar imagens novas ou HTML.
- O HTML compilado contém uma cópia dos dados de workflow e terminologia, preservando a versão reproduzida mesmo se configurações administrativas mudarem. O registro de importação guarda as referências; ainda não há controle de imutabilidade ou hash de perfis no registro.

Exemplo: `library/samples/single-level.journey.json`, fluxo sintético de atendimento/reserva com nível OPS, terminologia genérica, categoria Atendimento e capa architecture. Usa o mesmo runtime; não é a validação comercial completa da v2.4.4.

```bash
python library/package.py export scenarios/single-level.demo.json minha.journey.json --options library/samples/single-level.options.json
python library/build.py
python library/serve.py
```

Acesse http://127.0.0.1:8765. Importe o arquivo. Os perfis não são editados pelo navegador nesta etapa. Workflow Studio ainda não registra automaticamente novos workflows; seu JSON exportado deve passar pelo cadastro local confiável.

## v2.4.2 — Presentation Configuration

The optional `options.presentation` reference selects a registered presentation profile. Omission retains `soft-glass@1`. `narrative@1` hides chat, board and metric panels; `operational@1` places the board and metrics before the stage, hides chat and defaults to Kanban. The stage and transport remain available, including mandatory notices. `layout.hidden` supports process, chat, board and metrics; `layout.order` is an ordered permutation of process, narrative, board, metrics. Browser view preferences take precedence over `layout.initialView`.

`onboarding.steps` accepts an allowlisted UI target (or null), title and description. Hidden targets are skipped. `onboarding.autoStart` controls automatic launch; help remains available. `sound.events` and `sound.frames` map events/intro/summary to existing cues or null (mute). Existing sound priority and playback rules are retained.

`assetCatalog` references a trusted JSON catalog inside `runtime/assets/catalogs`. Entries add character IDs/roles/avatar/body and scene IDs/files to the built-in manifest. Register the profile in `configuration/registry.json`, add anchors and use the IDs in the scenario. Only local PNG/WebP assets within the assets directory are accepted; package authors cannot supply paths or executable code. The sample catalog demonstrates new IDs by reusing existing artwork; it does not include newly drawn characters. Profiles are installed by platform maintainers, not uploaded through the library. For version stability, register new IDs when changing profiles or their assets rather than overwriting published versions.

Examples: `library/samples/{single-level,narrative,operational}.journey.json` and `examples/presentation-{complete,narrative,operational}-v2.4.2.html`. These three variants share the same business events. Metric formulas, summary layout, and visual art production remain out of scope.

## Metrics & Outcomes (2.4.3)
Optional Journey Package `options.metrics: "service@1"` selects a trusted registry entry. Omit to retain legacy cards, dialogs and summary. Profiles are validated against `contracts/metrics-profile.schema.json`; register additional versioned files in `configuration/registry.json`. `cards` and `summary` each contain 1–8 entries with label, source, optional unit/icon/tone/soft/precision/target. Sources are an allowlist of existing reducer metrics and summary counts. `target` is a positive meter reference, not a performance judgment. No arbitrary formulas or executable configuration. Configured summary tiles require a scenario summary. Observations remain displayed in the summary outcome section; observation-to-card projection and new calculation primitives are not implemented. Legacy defaults remain in the runtime as compatibility fallback.

Example: `library/samples/metrics.journey.json`. Use `python library/serve.py` to serve the library and compiler locally; `examples/metrics-v2.4.3.html` is a standalone demonstration.

## v2.4.4 — Commercial validation
Four trusted `commercial@1` profiles define a single CRM level with five columns, a human proposal gate, new role/scene IDs (existing artwork), and four commercial KPIs using the existing reducer. Import `library/samples/commercial.journey.json` or use the built-in commercial journey. No runtime/src changes. The contract value is an observed outcome, not a calculated revenue KPI. Remaining genericity limits: some microcopy and version labels are hardcoded, new metric operations require engine development, and catalogs are maintained by trusted administrators.
