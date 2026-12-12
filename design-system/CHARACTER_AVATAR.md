# Character Avatar — v1.3

Reusable identity component. Always use the original avatar from the cast manifest. Never create a substitute face or infer a person's identity from a ticket status.

| Context | Desktop | Mobile |
|---|---:|---:|
| Speech bubble | 40 px | 30 px |
| Conversation history | 32 px | 32 px |
| Actor detail | 48 px | 40 px |

Human: lavender ring. AI: teal ring. The current dialogue's avatar in both views has a subtle halo driven by virtual time during character revelation. Pause freezes its phase; completion, chapter intro and reduced motion remove it. Previous dialogue avatars remain static. No character body animation. Role names accompany dialogue avatars; decorative images use empty alt text.

Business identities use optional `actorAvatars` in the scenario JSON, mapping event actor IDs to cast IDs. Direct cast IDs are also accepted. Unmapped actors without a matching cast ID retain their textual ID without a portrait. The generic `dev` actor in the Antifraude example is intentionally not mapped to a single character because it spans frontend and backend.

Artifact author and reviewer use current reducer fields; gate decision/opening, solution proposal/decision and defect registration/resolution use the latest matching committed event, never future events. These are participants in recorded actions, not inferred ticket owners.
