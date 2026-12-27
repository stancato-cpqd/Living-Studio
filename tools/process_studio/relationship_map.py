"""Render the opt-in map separately from public process pages."""
import json
from html import escape
from pathlib import Path, PurePosixPath
from string import Template

from tools.process_studio.preview import href
from tools.process_studio.relationship_projection import PAGE, project
from tools.process_studio.relationship_visuals import mascot_assets, write_symbols

ASSETS = Path(__file__).with_name("relationship_map")
STATIC = PurePosixPath("processes/static/relationship-map")


def write_preview(output, catalog):
    template = Template((ASSETS / "index.html").read_text(encoding="utf-8"))
    static = output / STATIC
    static.mkdir(parents=True, exist_ok=True)
    for asset in ASSETS.iterdir():
        if asset.suffix in (".js", ".css"):
            (static / asset.name).write_bytes(asset.read_bytes())
    write_symbols(static / "symbols")
    for family in catalog.registries.values():
        for version, reader in family.readers.items():
            route = reader.index.with_name(PAGE)
            for target, source in mascot_assets(reader).values():
                asset = output / target
                if not asset.exists():
                    asset.parent.mkdir(parents=True, exist_ok=True)
                    asset.write_bytes(source.read_bytes())
            editions = []
            for edition, other in family.readers.items():
                label = f"{edition} · {'Vigente' if edition == family.current else 'Histórica'}"
                url = href(route, other.index.with_name(PAGE))
                selected = " selected" if edition == version else ""
                editions.append(f'<option value="{escape(url)}"{selected}>{escape(label)}</option>')
            graph = json.dumps(project(reader), ensure_ascii=False).replace("<", r"\u003c")
            (output / route).write_text(template.substitute(
                process=escape(reader.process["nome"]), editions="".join(editions), graph=graph,
                assets=escape(href(route, STATIC)), back=escape(href(route, reader.index)),
            ), encoding="utf-8")
