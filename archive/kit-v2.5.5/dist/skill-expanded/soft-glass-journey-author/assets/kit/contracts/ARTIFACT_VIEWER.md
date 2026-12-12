# Artifact Viewer — v1.7.1

Documentation as Code. The Markdown file is the single source of document text. The existing artifact events remain the source of business state, author and approval. The optional scenario property `artifactDocuments` maps event IDs to relative `.md` paths under `scenarios/documents/`.

```json
{"artifactDocuments":{"EV-013":"antifraude/prd.md","EV-026":"antifraude/design-doc.md"}}
```

Only `artifact.create` and `artifact.revise` can introduce document versions. Each such event increments the visible version; `artifact.review` changes approval state without changing document text. Supply a separate file for each revision. A missing mapping is permitted for legacy scenarios and produces a clear empty state, never silently reuses an older revision. Version visibility is restricted to the replay cursor. Author/reviewer/status at the top refer to the current artifact, not the historical version; the selected version shows its event actor and day. Documents are read-only. The viewer pauses playback; closing it does not automatically resume.

The Python build validates paths and event references, caps each document at 256 KiB, and embeds original text plus MarkdownIt-rendered HTML into the offline HTML. Raw HTML is escaped, links and images are inert (no external requests). CommonMark plus tables and strikethrough are supported. Mermaid diagrams are rendered offline during compilation; syntax highlighting, embedded Markdown images, task-list widgets and editing are not implemented. The event shortcut shows the last artifact event in a beat; all other artifacts remain accessible through the catalog. No engine changes or synthetic business events are introduced.

Demo documents are illustrative, not official CPQD documents.

## Build

```
python runtime/build.py --scenario scenarios/antifraude.artifact.demo.json --out examples/artifact-viewer.html
python tests/test_artifact_viewer.py
```

## Mermaid Support — v1.7.1

A fenced code block with language `mermaid` is rendered using Mermaid 11.12.2. Multiple blocks per document and document revisions are supported. Valid SVG is embedded as an inert image data URI; no CDN, remote rendering, or runtime network access. Invalid syntax retains escaped source and displays a diagnostic. The original Markdown remains unchanged in source view. The viewer provides +/- zoom (50–300%) and an expanded overlay with internal scrolling. The Soft Glass theme is configured in `runtime/mermaid_render.py`.

Build prerequisites for diagrams: Python dependencies in `requirements.txt` (including pinned Gradio 6.5.1 and Playwright), Node and Chromium (`CHROMIUM_PATH` can override the default). The adapter uses the locally installed Mermaid distribution in Gradio; Codex should replace it with the official pinned Mermaid dependency rather than depending on Gradio internals in production. Precompiled HTML requires no installation.

Verification: `python tests/test_mermaid.py`, `python tests/test_artifact_revision.py`, `python tests/test_artifact_viewer.py`. See `QA-v1.7.1.md`.
