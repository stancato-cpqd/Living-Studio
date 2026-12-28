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
- Ran 3 desktop and 3 mobile navigations using Chromium headless, loopback HTTP,
  HTTP cache disabled, no CPU/network throttling. Every run measured 41 requests
  and 4,557,356 CDP encoded bytes. Serialized HTML is 3,068,405 bytes; connected
  DOM is 10,584 elements plus 25,638 descendants held in 132 templates.
- Navigation `duration` medians: desktop 354.7 ms, mobile 332.1 ms. These are
  local load-event timings, not functional readiness or p95.
- Raw output: `_bmad-output/measurement.json`. Detailed protocol, findings, and
  limitations are recorded in `docs/ADR004_BASELINE_INICIAL.md`.

## Concerns / limitations

The Windows build omitted journeys because the full build encounters the
existing `artifactDocuments` backslash-path schema failure documented in the
baseline. Three samples/configuration are below the 10-run protocol target.
Loopback, disabled cache, no throttling, and CDP encoded byte accounting do not
represent production CDN compression or mobile network conditions. No tests
were added or run; the measurement diagnostic itself was run.
