# QA v2.5.3 — Final Acceptance candidate

Status: ready for user functional/visual acceptance; native technical gates remain open. The reference service stays at 2.5.1 and authoring at 2.5.2. No new feature.

## Fresh evidence
- 57/57 Node tests passed; `qa/node-v253.log`.
- 8/8 authoring Python tests and 9 subtests passed; `qa/authoring-v253.log`.
- Rebuilt the library from canonical sources. Before the cosmetic correction, its bytes matched the previous library. Corrected only the two stale v2.4.4 textual labels in `library/index.html` to the actual library version v2.5.1. Both current HTML outputs are identical to each other. Historic previews unchanged.
- `python tests/test_acceptance_v253.py`: offline Chromium with set_content; desktop 1440×900 and mobile 390×844; search, all three players opened from the library, direct seek to final state compared to reducer (118, 32, 18 events), return to library and Workflow Studio navigation. 6/6 journey checks, 2/2 library/studio navigation, no captured page errors. See `qa/acceptance-v253.log` and `examples/preview-acceptance-{1440,390}.png`. Direct seek is not continuous playback.
- Compared SHA-256 of 102 runtime files, approved players, Workflow Studio HTML and packaged skill to 2.5.2; all identical. See `qa/freeze-v253.txt`. No runtime change.

## Inherited evidence and unresolved gates
See `QA-v2.5.1.md` and `QA-v2.5.2.md` for prior evidence. Native persistence was not re-run in this increment. Management with controlled adapters, actual import API, offline Mermaid and commercial continuous playback were previously validated; do not claim full native storage, long continuous playback, slow legacy compile, physical-device or installed-skill conversational test. The user's acceptance is not yet given. See `ACEITE-v2.5.3.md` for the precise distinction and checklist.
