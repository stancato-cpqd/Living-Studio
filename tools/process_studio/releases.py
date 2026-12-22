"""Resolve publication and journey references without changing editorial sources."""
from datetime import date
from html import escape
from html.parser import HTMLParser
import json
from pathlib import PurePosixPath, Path
from urllib.parse import quote
import re

from jsonschema import Draft202012Validator
from tools.process_studio.adapter import read_process, unique_keys, reject_constant
from tools.process_studio.preview import href, segment
from tools.process_studio.reader import ProcessReader


def load(path, schema=None):
    data = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique_keys,
                      parse_constant=reject_constant)
    if schema:
        contract = Path(__file__).resolve().parents[2] / "contracts" / (schema + ".schema.json")
        for error in Draft202012Validator(load(contract)).iter_errors(data):
            raise ValueError(f"{path} {error.json_path}: {error.message}")
    return data


def published(data):
    rows = {}
    for row in data["versions"]:
        v = segment(row["version"])
        if v in rows:
            raise ValueError("Versão repetida: " + v)
        if data["versioning"] == "calver" and not row.get("legacy"):
            if not re.fullmatch(r"[0-9]{2}\.(?:[1-9]|1[0-2])\.(?:0|[1-9][0-9]*)", v):
                raise ValueError("CalVer inválido: " + v)
        rows[v] = row
    live = {v:r for v,r in rows.items() if r["publicationStatus"] == "published"}
    if data["currentVersion"] not in live:
        raise ValueError("Versão vigente não publicada")
    for v, row in live.items():
        date.fromisoformat(row["publishedAt"])
        seen = set()
        while v:
            if v in seen or v not in live:
                raise ValueError("Predecessora inválida: " + v)
            seen.add(v)
            v = live[v].get("previousVersion")
    if sum("previousVersion" not in r for r in live.values()) != 1:
        raise ValueError("Esperada uma única versão inicial")
    return dict(sorted(live.items(), key=lambda pair: (
        not pair[1].get("legacy"), tuple(map(int,pair[0].split(".")))
        if data["versioning"] == "calver" and not pair[1].get("legacy") else (pair[1]["publishedAt"],)
    ), reverse=True))



class PageAnchors(HTMLParser):
    """Read actual generated destination IDs, not guesses about future routes."""

    def __init__(self, html):
        super().__init__()
        self.ids = set()
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get("id"):
            self.ids.add(values["id"])


def historical_notice(registry, reader, page, anchors):
    current = registry.readers[registry.current]
    candidate = current.index.parent / page.relative_to(reader.index.parent)
    destination = candidate if candidate in anchors else current.index
    fallback = href(page, current.index)
    target = href(page, destination)
    fragments = {}
    if candidate in anchors:
        # Preserve only fragments that actually exist in the published successor.
        fragments = {key: target + "#" + quote(key, safe="") for key in anchors[candidate]}
    # Formal activity headings can move between sections or acquire new block IDs.
    for activity, (section, heading) in reader.activity_index.items():
        if reader.section_pages[section] != page:
            continue
        fragments.pop(heading, None)
        if activity in current.activity_index:
            new_section, new_heading = current.activity_index[activity]
            new_page = current.section_pages[new_section]
            if new_heading in anchors.get(new_page, ()):
                fragments[heading] = href(page, new_page) + "#" + quote(new_heading, safe="")
    mapping = escape(json.dumps(fragments, ensure_ascii=False, sort_keys=True), quote=True)
    version = escape(reader.process["versao_proposta"])
    return (
        f'<aside class="release-notice" aria-label="Versão anterior" data-release-notice '
        f'data-release-index="{fallback}" data-release-target="{target}" '
        f'data-release-fragments="{mapping}" data-release-family="{href(page, current.index.parent.parent / "index.html")}">'
        '<svg aria-hidden="true" viewBox="0 0 24 24" width="23" height="23" fill="none" stroke="currentColor" stroke-width="1.8">'
        '<path d="M12 3 2 20h20L12 3Z" stroke-linejoin="round"/><path d="M12 9v5m0 3v1" stroke-linecap="round"/></svg>'
        '<div class="release-notice-copy"><strong>Você está consultando uma versão anterior</strong>'
        f'<span>v{version} · Versão vigente: v{escape(registry.current)}</span></div>'
        f'<a class="release-notice-action" data-document-navigation href="{target}">Acessar versão vigente <span aria-hidden="true">→</span></a>'
        '<button type="button" class="release-notice-close" aria-label="Dispensar aviso de versão anterior">×</button></aside>'
    )


class Registry:
    def __init__(self, path):
        data = load(path, "process-releases")
        self.current = data["currentVersion"]
        self.identity = segment(data["processId"])
        self.rows = published(data)
        self.readers, self.notes, self.linked, self.references = {}, {}, {}, {}
        for v, row in self.rows.items():
            root = path.parent / v
            if not root.resolve().is_relative_to(path.parent.resolve()):
                raise ValueError("Pasta fora do registro")
            model, _ = read_process(root / "process.json")
            process = model["processo"]
            profile = root / "map.json"
            ref = load(profile)["processo"]
            expected = self.identity, v
            if (process["id"], process["versao_proposta"]) != expected or (ref["id"], ref["versao"]) != expected:
                raise ValueError(f"Fonte ou mapa divergente em {v}")
            for file in row.get("required", ()):
                if not (root / file).is_file():
                    raise ValueError(f"{v}: falta {file}")
            process["estado"] = "processo_vigente" if v == self.current else "historical"
            reader = ProcessReader(model, profile, journeys_entry=PurePosixPath("index.html"))
            if reader.roles and (not model.get("role-map") or not reader.role_characters):
                raise ValueError(f"{v}: mapa de personagens ausente ou incompatível")
            if not row.get("legacy") and reader.presentation.get("reviews"):
                raise ValueError("Não transportar exceções do piloto")
            relevance = path.parent / "relevance" / f"{v}.json"
            if relevance.is_file():
                from tools.process_studio.relevance import validate_relevance
                reader.relevance = validate_relevance(reader, load(relevance))
            operation_flows = path.parent / "operation-flows" / f"{v}.json"
            if operation_flows.is_file():
                from tools.process_studio.operation_flows import apply_operation_flows
                reader.operation_flows = apply_operation_flows(reader, load(operation_flows))
            reader.registry = self
            self.readers[v] = reader
            self.notes[v] = load(root / "changelog.json", "process-changelog")
        self.index = self.readers[self.current].index

    def resolve(self, data, scenario, route):
        v = data["processVersion"]
        if data["processId"] != self.identity or v not in self.readers:
            raise ValueError(f"{scenario['id']}: processo ou versão indisponível {v}")
        self.linked[scenario["id"]] = v
        self.references[scenario["id"]] = data, scenario, route
        return self.readers[v]

    def decorate(self, page, key):
        v = self.linked[key]
        route = self.references[key][2]
        url = href(route, self.readers[v].index)
        info = f'<a class="edition-link" href="{url}">Processo v{escape(v)}</a>'
        if v != self.current:
            info += f' Versão histórica · <a href="{href(route,self.index)}">Vigente v{escape(self.current)}</a>'
        page = page.replace(b'<h2 id="sceneProcessTitle">Processo nesta cena</h2>',
                            ('<h2 id="sceneProcessTitle">Processo nesta cena</h2><div>'+info+'</div>').encode())
        return page.replace('>Processo nesta cena</button>'.encode(),
                            f'>Processo nesta cena · v{escape(v)}</button>'.encode())

    def menu(self, reader, page, *, compact=False):
        version = reader.process["versao_proposta"]
        current_status = "Vigente" if version == self.current else "Histórica"
        target = reader.index.with_name("historico.html")
        switch = ""
        if compact or len(self.readers) > 1:
            options = []
            for edition, other in self.readers.items():
                status = "Vigente" if edition == self.current else "Histórica"
                selected = ' aria-current="true"' if edition == version else ''
                description = escape(self.notes[edition]["summary"])
                options.append(
                    f'<li><a data-document-navigation data-release-switch href="{href(page, other.index)}"{selected}>'
                    f'<span class="release-label"><strong>v{escape(edition)}</strong> '
                    f'<span class="release-status" data-release-state="{status}">{status}</span></span> '
                    f'<span class="release-description">{description}</span></a></li>'
                )
            if compact:
                options.append(
                    f'<li class="release-history"><a data-document-navigation href="{href(page, target)}#v-{escape(version)}">'
                    f'Histórico de versões <span aria-hidden="true">›</span></a></li>'
                )
            switch = (
                '<details class="release-picker">'
                f'<summary aria-label="Versão em exibição: v{escape(version)}, {current_status}">'
                f'<span class="release-label"><strong>v{escape(version)}</strong> '
                f'<span class="release-status" data-release-state="{current_status}">{current_status}</span></span></summary>'
                f'<ul class="release-options">{"".join(options)}</ul></details>'
            )
        if compact:
            return f'<nav class="release-nav release-nav--compact" aria-label="Versões">{switch}</nav>'
        back = f'<a data-document-navigation href="{href(page, self.index)}">Ir para a vigente v{escape(self.current)}</a>' if self.current != version else ''
        return (f'<nav class="release-nav" aria-label="Versões">{switch}{back}'
                f'<a data-document-navigation href="{href(page, target)}#v-{escape(version)}">Histórico de versões</a></nav>')

    def history(self, reader):
        from tools.process_studio.changes import comparison
        page = reader.index.with_name("historico.html")
        cards = []
        for v, other in self.readers.items():
            row, notes = self.rows[v], self.notes[v]
            status = "Vigente" if v == self.current else "Histórica"
            previous = row.get("previousVersion")
            links = [f'<a href="{href(page,route)}">{escape(scenario["title"])}</a>'
                     for data,scenario,route in self.references.values() if data["processVersion"]==v]
            body = ''.join(f'<p>{escape(t)}</p>' for t in [notes["summary"], notes["motivation"],
                                                          *notes["impacts"], *notes["transition"]] if t)
            if links:
                body += '<p>Jornadas vinculadas · '+ ' · '.join(links)+'</p>'
            if previous:
                body += comparison(self, previous, v, page)
            cards.append(f'<article class="release-card" id="v-{v}"><h2>v{v} · {status}</h2>'
                         f'<p>{date.fromisoformat(row["publishedAt"]):%d/%m/%Y} · '
                         f'<a href="{href(page,other.index)}">Mapa</a> · '
                         f'<a href="{href(page,other.document_index)}">Documentação</a></p>{body}</article>')
        reader.page(page, "Histórico de versões", ''.join(cards), ((reader.process["nome"],reader.index),))

    def render(self):
        files, assets = {}, set()
        for reader in self.readers.values():
            _, bundle, static = reader.render_bundle()
            if files.keys() & bundle.keys():
                raise ValueError("Rotas duplicadas no registro")
            files.update(bundle)
            assets.update(static)
        anchors = {path: PageAnchors(html).ids for path, html in files.items()
                   if path.suffix == ".html" and isinstance(html, str)}
        for version, reader in self.readers.items():
            if version == self.current:
                continue
            for page in anchors:
                if not page.is_relative_to(reader.index.parent):
                    continue
                html = files[page]
                if '<div class="shell">' not in html:
                    continue
                notice = historical_notice(self, reader, page, anchors)
                files[page] = html.replace('<div class="shell">', notice + '<div class="shell">', 1)
        return files, sorted(assets)
