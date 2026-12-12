# Narrative Motion — v1.2

The renderer derives a variable-length timeline from existing scenario beats and an optional presentation profile. All timing is virtual, not wall-clock. The reducer, clock, tokens, assets and existing event types remain unchanged.

## Defaults
- Reveal at 30 graphemes/s (Intl.Segmenter; Unicode code-point fallback).
- Extra pauses: comma/semicolon/colon 100 ms; period/question/exclamation/ellipsis 230 ms.
- Entry 350 ms (at least 650 ms after Chapter Intro); completed text held at least 1500 ms; final fade 250 ms. Allow at least 900 ms after event application for board motion.
- Text and chat reveal the same prefix; invisible suffix reserves final text dimensions. Existing anchor geometry and character imagery remain.
- Clicking the bubble or its » button seeks to reveal completion, preserving play/pause state. This also applies any event batches due by that time. It does not skip the reading hold.
- Reduced motion shows complete text immediately while preserving the timeline and event schedule. Playback speeds apply globally. Manual previous/next navigate to the beginning of the selected dialogue (intro navigation remains as before).

## Contract (backward-compatible extension)
Scenario `beats[].narrative` is optional: `trigger`, `charactersPerSecond` (10–80), `holdMs` (0–15000, may extend the profile minimum). Existing files remain valid. Profile `narrative` optionally supplies `charactersPerSecond`, `commaPauseMs`, `sentencePauseMs`, `enterMs`, `holdMs`, `exitMs`, `actionMs`; see schema bounds. Legacy `dialogueMs` remains required for compatibility but is no longer the fixed dialogue duration. It is used only as a settled board-motion time. No business event changes.

```json
{"id":"B-004","chapter":"discovery","speaker":"product-lead","text":"Vou registrar a iniciativa.","throughEvent":"EV-004","narrative":{"trigger":"onTypingComplete","holdMs":2000}}
```

## Choreography
The entire contiguous batch between the preceding and current `throughEvent` is committed atomically at the selected trigger; the reducer is not duplicated. Default `onTypingComplete`. `onEnter` commits at frame start; `onTypingStart` and `parallel` commit when the typing phase starts; `onExit` commits after typing and reading hold, then gives the action time to settle before the final fade. Before commit, the board, metrics, details and day show the previous committed state. After commit, card transitions and indicators use elapsed time relative to commit. Seeking backward restores previous state and text prefix deterministically. Intro frames apply no business events. Per-event scheduling inside a single beat is not implemented; split into additional beats if independent actions need different triggers.

The text and trigger are authored in the scenario; timing defaults and visual appearance belong to presentation. The implementation remains an offline HTML reference compiled from external JSON; dynamic scenario loading is a Codex integration responsibility. The optional profile timing affects narrative scheduling; existing bubble spring and crossfade use the previously approved motion constants.

### Manual playback (v1.9.9)
A manual step runs the same virtual clock as automatic playback until the current dialogue's exitStart, allowing text, event commitment and action animations to complete. It remains visible and paused until the next manual step. Clicking Continue in a chapter preserves the existing automatic/manual intent. Timeline seeks remain instantaneous. Action chip interactions do not advance the dialogue.
