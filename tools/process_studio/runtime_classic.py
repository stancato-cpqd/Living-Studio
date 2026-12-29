"""Data-only Classic projection, using the existing renderer and routes."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from io import BytesIO

from tools.process_studio.preview import segment

STYLES = ("reader.css", "artifact-conditions.css", "classic.css", "flow-management.css", "raci.css",
          "changelog.css", "playbook-library.css")
SCRIPTS = ("process-reading.js", "artifact-conditions.js", "classic.js", "search.js", "changelog.js",
           "journey-process-links.js", "journey-artifact-trace.js")
STATIC_ASSETS = (*STYLES, *SCRIPTS)


def projection(reader, root):
    from tools.process_studio.runtime_data import encode, store

    identity = segment(reader.process["id"])
    version = segment(reader.process["versao_proposta"])
    prefix = f"{identity}/{version}"

    def resource(kind, data):
        content = encode(data)
        digest = sha256(content).hexdigest()
        path = f"{kind}/{prefix}/{digest}.json"
        store(root, path, content)
        return {"url": path, "sha256": digest, "bytes": len(content)}

    def asset(relative, content):
        if relative.endswith(".zip"):
            # The legacy ZIP uses wall-clock timestamps. Keep files/paths intact,
            # but make the data-only download reproducible.
            out = BytesIO()
            with ZipFile(BytesIO(content)) as source, ZipFile(out, "w") as target:
                for name in source.namelist():
                    target.writestr(ZipInfo(name), source.read(name), ZIP_DEFLATED)
            content = out.getvalue()
        if isinstance(content, str):
            content = content.encode("utf-8")
        path = f"assets/{sha256(content).hexdigest()}{Path(relative).suffix.lower()}"
        store(root, path, content)
        return path

    files, details, occurrences = reader.files, reader.runtime_details, reader.glossary_occurrences
    reader.files, reader.runtime_details = dict(files), True
    reader.glossary_occurrences = deepcopy(occurrences)
    try:
        reader.render()
        pages, assets = {}, {}
        snapshot = None
        search = None
        for route, content in reader.files.items():
            relative = route.relative_to(reader.index.parent).as_posix()
            if relative.startswith("fragments/"):
                continue
            if relative == "changelog-snapshot.js":
                payload = content.removeprefix("window.__livingStudioSnapshot&&window.__livingStudioSnapshot(").removesuffix(");\n")
                snapshot = resource("classic-snapshot", json.loads(payload))
            elif relative == "indice-busca.json":
                search = resource("illustrated-search", json.loads(content))
            elif route.suffix == ".html":
                if reader.map_page is not None and route in (reader.index, reader.map_page):
                    continue
                # The history is a family-wide timeline; publish once, for the
                # vigente, and route historical history links to that document.
                if relative == "historico.html" and reader.registry and version != reader.registry.current:
                    continue
                head, body = content.split("<body", 1)
                body_class, body = body.split(">", 1)
                body = body.rsplit("<script>", 1)[0]
                title = re.search(r"<title>(.*?)</title>", head).group(1)
                scripts = [Path(urlsplit(url).path).name for url in re.findall(r'<script defer src="([^"]+)"', head)]
                styles = [Path(urlsplit(url).path).name for url in re.findall(r'<link rel="stylesheet" href="([^"]+)"', head)]
                if not set(scripts) <= set(SCRIPTS) or not set(styles) <= set(STYLES) | {"tokens.css", "themes.css", "preview.css", "studio_navigation.css"}:
                    raise ValueError(f"Controlador clássico inesperado: {relative}: {scripts}, {styles}")
                pages[relative] = resource("classic-pages", {
                    "schemaVersion": 1, "processId": identity, "processVersion": version,
                    "page": relative, "title": title, "classic": 'class="classic-reader"' in body_class,
                    "body": body, "scripts": scripts, "styles": styles,
                })
            else:
                assets[relative] = asset(relative, content)
        return resource("classic", {
            "schemaVersion": 1, "processId": identity, "processVersion": version,
            "index": reader.document_index.relative_to(reader.index.parent).as_posix(),
            "pages": pages, "assets": assets, "search": search, "snapshot": snapshot,
        })
    finally:
        reader.files, reader.runtime_details, reader.glossary_occurrences = files, details, occurrences


def write_shell(output):
    for target, source in (("explore-classic.html", "runtime-classic.html"),
                           ("runtime-classic.mjs", "runtime-classic.mjs"),
                           ("runtime-classic-links.mjs", "runtime-classic-links.mjs")):
        (output / target).write_bytes(Path(__file__).with_name(source).read_bytes())
