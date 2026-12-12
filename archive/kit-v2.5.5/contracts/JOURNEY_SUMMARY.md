# Journey Summary — v1.8

Optional `summary` object in scenario.json. If absent, the historical timeline is unchanged. Example:

```json
{"summary":{"title":"Jornada concluída","text":"Resultados da simulação.","durationMs":12000}}
```

Title required (1–120 characters), optional text (up to 600 characters), optional durationMs (3000–60000, default 12000). No additional properties. Adds one terminal narrative frame, not a business event. The final frame consumes the last beat's complete state; the builder already requires that beat to cover all events. The stage remains visible after playback ends. Manual previous/next, seeking and restarting remain available. Results details pause playback. The summary derives all counts from the reducer and obtains per-level flow measures from SGEngine.metrics; completed and cancelled items are distinct. Counts span all configured levels except metrics explicitly labelled by level. Outcome observations preserve day and unit; the stage presents latest observation per name, the details present the complete observation list. Missing timing samples are labelled Sem amostra. Zero counts do not imply measured performance. No automatic productivity or autonomy inference. All scenario data remain illustrative. Artifact links respect the current event cursor and existing Markdown viewer. The author must not encode duplicate KPI values in the summary text. Long outcome lists scroll inside the panel. No new engine event, no new dependencies. 
