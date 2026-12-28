# LS-00 diagnostic result

Status: DONE_WITH_CONCERNS

## Scope

Added `tools/process_studio/diagnose_map_baseline.py`, a local Chromium
diagnostic for serialized HTML tag counts, connected DOM and template contents,
navigation timing, and CDP encoded transfer sizes/request counts. No production
UI, process sources, contracts, goldens, or published rendering were changed.

## Verification

- Built the isolated official registry with `python tools/build_journey_site.py
  --source _bmad-output --registry process-content/releases.json --output
  _bmad-output/site`: 0 journeys, 1 process, 8 versions.
- The 10-run Chromium sample used loopback HTTP, disabled HTTP cache, and no
  CPU/network throttling. Each run measured 41 requests and 4,557,356 CDP
  encoded bytes. Serialized HTML is 3,068,405 bytes; connected DOM is 10,584
  elements plus 25,638 descendants held in 132 templates.
- Navigation `duration` by viewport (ms):

  | Viewport | Samples | Median | p95 (nearest-rank) | Min | Max |
  |---|---|---:|---:|---:|---:|
  | Desktop 1440×900 | 1429.5, 1077.9, 1026.5, 1073.4, 912.5, 930.4, 903.7, 1058.5, 1077.8, 1061.2 | 1059.9 | 1429.5 | 903.7 | 1429.5 |
  | Mobile 390×844 | 938.8, 1053.7, 1009.8, 1067.9, 931.9, 1016.6, 1065.2, 922.1, 1142.8, 989.3 | 1013.2 | 1142.8 | 922.1 | 1142.8 |

  The earlier 3-run summary is superseded by this sample. These are local
  load-event timings, not functional readiness.
- Raw output: `_bmad-output/measurement-10.json`. Detailed protocol, findings,
  and limitations are recorded in `docs/ADR004_BASELINE_INICIAL.md`.

## Concerns / limitations

The Windows build omitted journeys because the full build encounters the
existing `artifactDocuments` backslash-path schema failure documented in the
baseline. Loopback, disabled cache, no throttling, and CDP encoded byte
accounting do not represent production CDN/gzip transfer. Slow-network behavior,
first interaction, hot cache, full journeys, and CI remain unverified. This is
not a complete or accepted performance baseline. No tests were added or run; the
measurement diagnostic itself was run.
