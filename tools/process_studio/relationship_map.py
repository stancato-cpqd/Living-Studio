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


def write_preview(output, catalog, *, runtime_explore=False):
    template = Template((ASSETS / "index.html").read_text(encoding="utf-8"))
    write_static(output)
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
                process=escape(reader.process["nome"]), editions="".join(editions),
                assets=escape(href(route, STATIC)), back=escape(href(route, reader.index)),
                shared="../../static", favicon="../../../favicon.png", script="relationship-map.js",
                back_label="Voltar ao mapa ilustrado",
                extra_actions=(f'<a href="{href(route, PurePosixPath("explore-3d.html"))}?process={reader.process["id"]}&amp;version={version}">Mapa dinâmico (piloto)</a>'
                               if runtime_explore else ""),
                status="", workspace_attrs="", placeholder="Ex. PRD, DEV ou D.1",
                graph_data=f'<script id="graph-data" type="application/json">{graph}</script>',
            ), encoding="utf-8")

    # One shell, independent of family and revision. The same renderer handles
    # the validated graph from the catalog, including newly published data.
    if runtime_explore:
        write_shell(output)


def write_static(output):
    static = output / STATIC
    static.mkdir(parents=True, exist_ok=True)
    for asset in ASSETS.iterdir():
        if asset.suffix in (".js", ".css"):
            (static / asset.name).write_bytes(asset.read_bytes())
    write_symbols(static / "symbols")


def write_shell(output):
    write_static(output)
    template = Template((ASSETS / "index.html").read_text(encoding="utf-8"))
    (output / "explore-3d.html").write_text(template.substitute(
        process="Processos", editions="", assets=STATIC.as_posix(),
        shared="processes/static", favicon="favicon.png", script="runtime-map.js",
        back="index.html", back_label="Voltar ao início",
        extra_actions='<label>Processo <select id="process" disabled></select></label>',
        status='<p id="runtime-status" class="map-header" role="status">Carregando catálogo…</p>',
        workspace_attrs=' hidden', graph_data="", placeholder="Nome, ID ou camada",
    ), encoding="utf-8")
