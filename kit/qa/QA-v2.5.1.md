# QA v2.5.1 — Quality & Stability

Status: qualified reference release. No new feature or runtime changes. Native integration remains a release gate, not a pass.

## Evidence from this execution
- 57/57 Node tests passed (engine, workflows, ownership, roadmap, sound). See `qa/node-v251.log`.
- 67 Python tests passed, 9 subtests passed, 1 test deselected (`test_old_package`, legacy package with Mermaid). See `qa/contracts-v251.log`. The initial run including this slow compilation timed out; partial log retained separately. No claim of exhaustive suite completion.
- `tests/test_stability_v251.py --controlled`: desktop 1440×900 and mobile 390×844 pass. Actual loopback HTTP API invoked by Python (health, validation/compilation of valid commercial packages, rejection of invalid workflow); browser uses storage/transport adapters. Imported two revisions, rejected duplicate, edited title/description/PNG cover, reopened player, saved and resumed progress after fresh page, deleted a revision and confirmed absence on fresh page. This is NOT native IndexedDB/localStorage persistence.
- `tests/test_stability_v251.py` (without flag) was attempted; Chromium explicitly rejected navigation with ERR_BLOCKED_BY_ADMINISTRATOR. The same assertions are ready for a normal Chromium environment; no browser policy was modified. See `qa/management-native.log`. Repeat with normal browser and confirm on the same origin; the test opens fresh pages in the same browser context, not a full browser process restart.
- `tests/test_mermaid_browser_v251.py`: 2/2 offline desktop/mobile using the v2.4.3 recompiled artifact player. Rendered two diagrams, zoom, expand/collapse, source toggle, rewind and empty artifact state pass. Initial test timed out because a mandatory global notice correctly intercepted controls at time zero; test now acknowledges the notice before inspecting the first dialogue. No player code changed.
- `tests/test_playback_v251.py`: 6/6 frame-by-frame executions (118 Antifraude, 32 people planning, 18 commercial events at both sizes), with state comparison to reducer at every frame boundary. 2/2 commercial continuous play at 4x, pause/resume, 17/17 frames visited, 18 events and exact final state, no JavaScript errors. Full real-time playback of the longer two journeys, audible quality, physical devices and browser restart remain unverified.
- Binary equality of all runtime/src files and three reference player HTMLs with v2.4.4. See `qa/baseline-sha256.txt`.

## Reproduce
From root with dependencies installed, Node and normal Chromium available:
```
node --test tests/test_engine_regression_v15.cjs tests/test_workflow.cjs tests/test_ownership.cjs tests/test_roadmap.cjs tests/test_sound.cjs
python -m pytest -q tests/test_contract.py tests/test_decoupling.py tests/test_authoring_kit.py tests/test_action_priorities.py tests/test_notice.py tests/test_presentation_v242.py tests/test_metrics_v243.py tests/test_configuration_v241.py
python library/build.py
python tests/test_stability_v251.py
python tests/test_mermaid_browser_v251.py
python tests/test_playback_v251.py
```
Use `CHROMIUM_PATH` to select browser executable for management test (default /usr/bin/chromium or Playwright bundled browser). Port 18765 must be free. Other new browser scripts assume Linux Chromium path. Run these scripts explicitly; older version-specific scripts were not migrated or claimed to pass against the newest server version.

## Decision
No scope expansion. Library and server version identifiers aligned at 2.5.1; approved players unchanged. The next authoring consolidation can proceed without claiming native storage passed. Before final implementation acceptance, run the native test, repeat browser restart persistence and complete the slow regression/long playback checks in Codex environment. Voice System remains backlog (PoC separate); Learning & Practice remains 3.x.
