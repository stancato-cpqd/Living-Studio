"""Reuse the validated playbook view for the data-only illustrated map pilot.

The renderer stays canonical in Python, including its existing station/entity
fragments. This is a presentation projection, not a new normative source.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from tools.process_studio.playbook import header_for
from tools.process_studio.preview import segment
from tools.studio_navigation import theme_button

# Include assets even when the first published family doesn't use them.
STYLES = ("reader.css", "artifact-conditions.css", "process-map.css", "playbook.css",
          "playbook-search.css", "playbook-library.css", "flow-management.css", "flow-live.css")
SCRIPTS = ("process-reading.js", "artifact-conditions.js", "runtime-fragments.js",
           "process-map.js", "playbook-search.js", "playbook-library.js", "map-mascots.js",
           "flow-live.js", "playbook-terms.js", "process-onboarding.js")
STATIC_ASSETS = (*STYLES, *SCRIPTS, "role-team.webp", "artifact-gallery.webp",
                 "fonts/inter.woff2", "fonts/jetbrains-mono.woff2",
                 "fonts/inter-OFL.txt", "fonts/jetbrains-mono-OFL.txt")


def projection(reader, root, *, relationships=False):
    from tools.process_studio.runtime_data import encode, store

    if reader.map_page is None:
        return None
    identity = segment(reader.process["id"])
    version = segment(reader.process["versao_proposta"])
    prefix = f"{identity}/{version}"

    def resource(kind, data):
        content = encode(data)
        digest = sha256(content).hexdigest()
        path = f"{kind}/{prefix}/{digest}.json"
        store(root, path, content)
        return {"url": path, "sha256": digest, "bytes": len(content)}

    # Rendering writes fragment/mascot assets and tracks glossary references.
    # Keep that state isolated so the legacy build behaves exactly as before.
    files, details, occurrences = reader.files, reader.runtime_details, reader.glossary_occurrences
    reader.files, reader.runtime_details = dict(files), True
    reader.glossary_occurrences = deepcopy(occurrences)
    try:
        body = reader.playbook_body(relationship_map=relationships)
        header = header_for(reader)("", theme_button())
        search = resource("illustrated-search", reader.search_rows())
        assets = {}
        for route, content in reader.files.items():
            relative = route.relative_to(reader.index.parent).as_posix()
            if relative.startswith("fragments/"):
                # Existing fragments already carry revision identity and a SHA.
                digest = sha256(content).hexdigest()
                if relative != f"fragments/{digest}.json":
                    raise ValueError(f"Fragmento de mapa inválido: {relative}")
                store(root, f"illustrated-fragments/{prefix}/{digest}.json", content)
            elif isinstance(content, bytes):
                digest = sha256(content).hexdigest()
                path = f"assets/{digest}{route.suffix.lower()}"
                store(root, path, content)
                assets[relative] = path
        return resource("illustrated", {
            "schemaVersion": 1, "processId": identity, "processVersion": version,
            "title": reader.process["nome"], "header": header, "body": body,
            "assets": assets, "search": search,
            "relationships": relationships,
        })
    finally:
        reader.files, reader.runtime_details = files, details
        reader.glossary_occurrences = occurrences


def write_shell(output):
    """One shell (no process or revision embedded)."""
    shell = Path(__file__).with_name("runtime-illustrated.html")
    (output / "explore-2d.html").write_bytes(shell.read_bytes())
    (output / "runtime-illustrated.mjs").write_bytes(
        Path(__file__).with_name("runtime-illustrated.mjs").read_bytes())
