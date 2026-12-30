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
from tools.process_studio.preview import PROCESS_STATES, href, segment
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
    normalized = set()
    for row in data["versions"]:
        v = segment(row["version"])
        if v.casefold() in normalized or v.casefold() == "index.html":
            raise ValueError("Versão repetida ou reservada: " + v)
        normalized.add(v.casefold())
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




def validate_raci_continuity(versions, directory):
    """Never silently drop an approved RACI in a published successor."""
    for version, row in versions.items():
        previous = row.get("previousVersion")
        if not previous:
            continue
        previous_profile = directory / "raci" / f"{previous}.json"
        successor_profile = directory / "raci" / f"{version}.json"
        if previous_profile.is_file() and not successor_profile.is_file():
            raise ValueError(
                f"{version}: falta raci/{version}.json; a predecessora {previous} possui RACI. "
                "Revise e cadastre um perfil explícito para a sucessora antes de publicar."
            )


def release_states(versions, current):
    editions = list(versions)
    position = editions.index(current)
    return {
        **dict.fromkeys(editions[:position], "published"),
        current: "processo_vigente",
        **dict.fromkeys(editions[position + 1:], "historical"),
    }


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
    home = current.document_index if reader.is_classic(page) else current.index
    destination = candidate if candidate in anchors else home
    fallback = href(page, home)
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
    displayed_version = "" if reader.is_classic(page) else f"v{version} · "
    return (
        f'<aside class="release-notice" aria-label="Versão anterior" data-release-notice '
        f'data-release-index="{fallback}" data-release-target="{target}" '
        f'data-release-fragments="{mapping}" data-release-family="{href(page, current.index.parent.parent / "index.html")}">'
        '<svg aria-hidden="true" viewBox="0 0 24 24" width="23" height="23" fill="none" stroke="currentColor" stroke-width="1.8">'
        '<path d="M12 3 2 20h20L12 3Z" stroke-linejoin="round"/><path d="M12 9v5m0 3v1" stroke-linecap="round"/></svg>'
        '<div class="release-notice-copy"><strong>Você está consultando uma versão anterior</strong>'
        f'<span>{displayed_version}Versão vigente: v{escape(registry.current)}</span></div>'
        f'<a class="release-notice-action" data-document-navigation href="{target}">Acessar versão vigente <span aria-hidden="true">→</span></a>'
        '<button type="button" class="release-notice-close" aria-label="Dispensar aviso de versão anterior">×</button></aside>'
    )


# Workers inherit the already validated, journey-linked registry on POSIX.
# They never write to the output directory or share mutable reader state.
_render_registry = None


def _init_render_worker(registry):
    global _render_registry
    _render_registry = registry


def _render_version(task):
    version, relationship_map = task
    return _render_registry.readers[version].render_bundle(relationship_map=relationship_map)


class Registry:
    def __init__(self, path):
        data = load(path, "process-releases")
        self.current = data["currentVersion"]
        self.identity = segment(data["processId"])
        if self.identity.casefold() == "static":
            raise ValueError("Identidade de processo reservada: " + self.identity)
        self.rows = published(data)
        validate_raci_continuity(self.rows, path.parent)
        self.states = release_states(self.rows, self.current)
        self.readers, self.notes, self.linked, self.references = {}, {}, {}, {}
        for v, row in self.rows.items():
            root = path.parent / v
            if not root.resolve().is_relative_to(path.parent.resolve()):
                raise ValueError("Pasta fora do registro")
            model, _ = read_process(root / "process.json")
            process = model["processo"]
            profile = root / "map.json"
            has_map = profile.is_file()
            ref = load(profile).get("processo") if has_map else None
            expected = self.identity, v
            if (process["id"], process["versao_proposta"]) != expected or (has_map and (
                    not isinstance(ref, dict) or (ref.get("id"), ref.get("versao")) != expected)):
                raise ValueError(f"Fonte ou mapa divergente em {v}")
            for file in row.get("required", ()):
                if not (root / file).is_file():
                    raise ValueError(f"{v}: falta {file}")
            process["estado"] = self.states[v]
            reader = ProcessReader(model, profile if has_map else None, journeys_entry=PurePosixPath("index.html"))
            if reader.roles and ("role-map" in model or "role-map.json" in row.get("required", ())) and not reader.role_characters:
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
            flow_binding = path.parent / "flow-management" / f"{v}.json"
            if flow_binding.is_file():
                from tools.process_studio.flow_management import attach_flow_management
                attach_flow_management(reader, flow_binding)
            reader.registry = self
            self.readers[v] = reader
            self.notes[v] = load(root / "changelog.json", "process-changelog")
        self.index = self.readers[self.current].index

    def lookup(self, data):
        v = data["processVersion"]
        if data["processId"] != self.identity or v not in self.readers:
            raise ValueError(f"Processo ou versão indisponível: {data['processId']} {v}")
        return self.readers[v]

    def resolve(self, data, scenario, route):
        reader = self.lookup(data)
        v = data["processVersion"]
        self.linked[scenario["id"]] = v
        self.references[scenario["id"]] = data, scenario, route
        return reader

    def decorate(self, page, key):
        v = self.linked[key]
        route = self.references[key][2]
        url = href(route, self.readers[v].index)
        info = f'<a class="edition-link" href="{url}">Processo v{escape(v)}</a>'
        if v != self.current:
            info += f' {PROCESS_STATES[self.states[v]]} · <a href="{href(route,self.index)}">Vigente v{escape(self.current)}</a>'
        page = page.replace(b'<h2 id="sceneProcessTitle">Processo nesta cena</h2>',
                            ('<h2 id="sceneProcessTitle">Processo nesta cena</h2><div>'+info+'</div>').encode())
        return page.replace('>Processo nesta cena</button>'.encode(),
                            f'>Processo nesta cena · v{escape(v)}</button>'.encode())

    def status_label(self, version):
        return PROCESS_STATES[self.states[version]].removeprefix("Versão ").capitalize()

    def menu(self, reader, page, *, compact=False):
        version = reader.process["versao_proposta"]
        current_status = self.status_label(version)
        target = reader.index.with_name("historico.html")
        switch = ""
        if compact or len(self.readers) > 1:
            options = []
            for edition, other in self.readers.items():
                status = self.status_label(edition)
                selected = ' aria-current="true"' if edition == version else ''
                description = escape(self.notes[edition]["summary"])
                destination = other.document_index if reader.is_classic(page) else other.index
                source_flow = getattr(reader, "flow_management", None)
                target_flow = getattr(other, "flow_management", None)
                if source_flow and target_flow and page.is_relative_to(source_flow.index.parent):
                    entity = next((k for k, route in source_flow.pages.items() if route == page), None)
                    destination = target_flow.pages.get(entity, target_flow.index)
                options.append(
                    f'<li><a data-document-navigation data-release-switch href="{href(page, destination)}"{selected}>'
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
        back = f'<a data-document-navigation href="{href(page, self.readers[self.current].document_index if reader.is_classic(page) else self.index)}">Ir para a vigente v{escape(self.current)}</a>' if self.current != version else ''
        return (f'<nav class="release-nav" aria-label="Versões">{switch}{back}'
                f'<a data-document-navigation href="{href(page, target)}#v-{escape(version)}">Histórico de versões</a></nav>')

    def history(self, reader):
        from tools.process_studio.changes import (
            build_snapshot, comparison_model, render_comparison_html, snapshot_script,
        )
        page = reader.index.with_name("historico.html")
        # Emit this version's normalized snapshot once for on-demand arbitrary comparisons.
        snaps = getattr(self, "_snapshots", None)
        if snaps is None:
            snaps = self._snapshots = {}
        ver = reader.process["versao_proposta"]
        if ver not in snaps:
            snaps[ver] = build_snapshot(reader)
        reader.files[reader.index.with_name("changelog-snapshot.js")] = snapshot_script(snaps[ver])

        models = getattr(self, "_comparison_models", None)
        if models is None:
            models = self._comparison_models = {}

        rendered = getattr(self, "_comparison_html", None)
        if rendered is None:
            rendered = self._comparison_html = {}

        versions_list = list(self.readers.keys())
        cards = []
        for v, other in self.readers.items():
            row, notes = self.rows[v], self.notes[v]
            is_current = v == self.current
            status = self.status_label(v)
            state_cls = "cl-version-state--current" if is_current else "cl-version-state--historical"
            previous = row.get("previousVersion")
            links = [f'<a href="{href(page, route)}">{escape(scenario["title"])}</a>'
                     for data, scenario, route in self.references.values() if data["processVersion"] == v]

            headline = notes.get("title") or notes.get("summary") or ""
            subtitle = notes.get("summary") if notes.get("title") else notes.get("motivation")
            extra_motivation = notes.get("motivation") if notes.get("title") else ""
            highlights = [t for t in notes.get("highlights", ()) if t]
            impacts = [t for t in notes.get("impacts", ()) if t]
            transition = [t for t in notes.get("transition", ()) if t]

            model = None
            if previous:
                cache_key = (previous, v)
                if cache_key not in models:
                    models[cache_key] = comparison_model(self, previous, v, page)
                model = models[cache_key]
                if cache_key not in rendered:
                    rendered[cache_key] = render_comparison_html(model)

            if not headline and model:
                c = model["counts"]
                headline = (
                    f"{c['total']} alterações semânticas registradas"
                    if c["total"] else "Sem alterações semânticas em relação à versão anterior."
                )

            editorial_parts = []
            if headline:
                editorial_parts.append(f'<p class="cl-card-headline">{escape(headline)}</p>')
            if subtitle:
                editorial_parts.append(f'<p class="cl-card-motivation">{escape(subtitle)}</p>')
            if extra_motivation:
                editorial_parts.append(f'<p class="cl-card-motivation">{escape(extra_motivation)}</p>')

            editorial_blocks = []
            if highlights:
                editorial_blocks.append(
                    '<div><h3>Destaques</h3><ul>' + ''.join(f'<li>{escape(t)}</li>' for t in highlights) + '</ul></div>'
                )
            if impacts:
                editorial_blocks.append(
                    '<div><h3>Impactos editoriais</h3><ul>' + ''.join(f'<li>{escape(t)}</li>' for t in impacts) + '</ul></div>'
                )
            if transition:
                editorial_blocks.append(
                    '<div><h3>Orientações de transição</h3><ul>' + ''.join(f'<li>{escape(t)}</li>' for t in transition) + '</ul></div>'
                )
            if editorial_blocks:
                editorial_parts.append(
                    '<details class="cl-editorial-more"><summary>Resumo editorial e orientações</summary>'
                    f'<div class="cl-editorial-grid">{"".join(editorial_blocks)}</div></details>'
                )

            metrics_html = ""
            details_html = ""
            if model:
                c = model["counts"]
                metrics_html = (
                    '<div class="cl-metrics">'
                    f'<span class="cl-metric cl-metric--added">+ {c["added"]} adicionados</span>'
                    f'<span class="cl-metric cl-metric--changed">~ {c["changed"]} alterados</span>'
                    f'<span class="cl-metric cl-metric--removed">− {c["removed"]} removidos</span>'
                    f'<span class="cl-base-note">Comparação com v{escape(previous)}</span>'
                    '</div>'
                )
                details_html = (
                    f'<details class="cl-release-details">'
                    f'<summary>Ver alterações ({c["total"]})</summary>'
                    f'{rendered[cache_key]}'
                    '</details>'
                )
            else:
                metrics_html = '<div class="cl-metrics"><span class="cl-base-note">Versão inicial publicada no histórico.</span></div>'

            journeys_html = (
                '<p class="cl-journeys-inline">Jornadas vinculadas · ' + ' · '.join(links) + '</p>'
                if links else ''
            )

            card_cls = "release-card is-current" if is_current else "release-card"
            cards.append(
                f'<article class="{card_cls}" id="v-{escape(v)}">'
                '<div class="cl-card-head">'
                f'<div class="cl-card-title-group"><h2>v{escape(v)}</h2>'
                f'<span class="cl-version-state {state_cls}">{status}</span></div>'
                f'<time class="cl-card-date" datetime="{escape(row["publishedAt"])}">{date.fromisoformat(row["publishedAt"]):%d/%m/%Y}</time>'
                '</div>'
                f'{"".join(editorial_parts)}'
                f'{metrics_html}'
                f'{journeys_html}'
                '<div class="cl-card-actions">'
                f'<a class="cl-btn" data-release-switch href="{href(page, other.document_index)}">Abrir versão</a>'
                '</div>'
                f'{details_html}'
                '</article>'
            )

        compare_bar = ""
        if len(versions_list) > 1:
            default_to = self.current
            default_from = self.rows[default_to].get("previousVersion") or versions_list[-1]
            from_opts = ''.join(
                f'<option value="{escape(v, quote=True)}"{" selected" if v == default_from else ""}>v{escape(v)}</option>'
                for v in versions_list
            )
            to_opts = ''.join(
                f'<option value="{escape(v, quote=True)}"{" selected" if v == default_to else ""}>v{escape(v)}</option>'
                for v in versions_list
            )
            compare_bar = (
                '<section class="cl-compare-bar" aria-label="Comparar quaisquer versões">'
                '<h2>Comparar versões</h2>'
                '<form class="cl-compare-form" data-cl-compare-form>'
                f'<label class="cl-compare-field"><span>Versão de origem</span><select name="de">{from_opts}</select></label>'
                f'<label class="cl-compare-field"><span>Versão de destino</span><select name="para">{to_opts}</select></label>'
                '<div class="cl-compare-actions">'
                '<button type="button" class="cl-btn" data-cl-swap aria-label="Inverter versões">⇄ Inverter</button>'
                '<button type="submit" class="cl-btn cl-btn--primary">Comparar versões</button>'
                '</div>'
                '</form>'
                '</section>'
                '<section class="cl-custom-result" data-cl-custom-result aria-live="polite" hidden></section>'
            )

        journeys_meta = []
        for data, scenario, route in self.references.values():
            used = set(data.get("actorRoles", {}).values()) | set(data.get("instances", {}).values())
            for r in [*data.get("scenes", ()), *data.get("scope", ())]:
                used.update(x for x in (
                    r.get("activityId"), r.get("roleId"),
                    *r.get("artifactIds", ()), *r.get("enablerIds", ()),
                ) if x)
            journeys_meta.append({
                "id": scenario["id"],
                "title": scenario["title"],
                "processVersion": data["processVersion"],
                "url": href(page, route),
                "usedIds": sorted(used),
            })
        meta_json = json.dumps(journeys_meta, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

        intro = (
            '<div class="cl-intro">'
            f'<div class="cl-intro-meta"><strong>{escape(reader.process["nome"])}</strong>'
            f'<span class="cl-intro-current">Versão vigente: v{escape(self.current)}</span>'
            f'<span>{len(versions_list)} {"versão publicada" if len(versions_list) == 1 else "versões publicadas"}</span></div>'
            '</div>'
        )
        body = (
            f'<div class="cl-history" data-cl-history>{intro}{compare_bar}'
            f'<div class="cl-releases">{"".join(cards)}</div>'
            f'<script type="application/json" data-cl-meta>{meta_json}</script>'
            '</div>'
        )
        reader.page(
            page, "Histórico de versões", body, ((reader.process["nome"], reader.index),),
            stylesheets=("changelog.css",), scripts=("changelog.js",),
        )

    def _render_bundles(self, relationship_map, workers):
        if workers <= 1 or len(self.readers) <= 1:
            for reader in self.readers.values():
                yield reader.render_bundle(relationship_map=relationship_map)
            return
        import multiprocessing
        from concurrent.futures import ProcessPoolExecutor
        if "fork" not in multiprocessing.get_all_start_methods():
            for reader in self.readers.values():
                yield reader.render_bundle(relationship_map=relationship_map)
            return
        # Semantic comparison models are shared across version history pages.
        # Compute them once before forking so each worker inherits the same
        # immutable inputs instead of recalculating every comparison.
        from tools.process_studio.changes import comparison_model, render_comparison_html
        self._comparison_models = {}
        self._comparison_html = {}
        page = self.readers[self.current].index.with_name("historico.html")
        for version, row in self.rows.items():
            if previous := row.get("previousVersion"):
                key = (previous, version)
                model = comparison_model(self, previous, version, page)
                self._comparison_models[key] = model
                self._comparison_html[key] = render_comparison_html(model)
        tasks = [(version, relationship_map) for version in self.readers]
        # Explicit fork is opt-in only for the single-threaded CLI build.
        # Map preserves release ordering; child exceptions block publication.
        with ProcessPoolExecutor(max_workers=min(workers, len(tasks)),
                                 mp_context=multiprocessing.get_context("fork"),
                                 initializer=_init_render_worker, initargs=(self,)) as pool:
            for version, result in zip(self.readers, pool.map(_render_version, tasks)):
                self.readers[version].files = result[1]
                yield result

    def render(self, *, relationship_map=False, workers=1):
        files, assets = {}, set()
        for _, bundle, static in self._render_bundles(relationship_map, workers):
            if files.keys() & bundle.keys():
                raise ValueError("Rotas duplicadas no registro")
            files.update(bundle)
            assets.update(static)
        # Notices only resolve destinations/fragments in the current revision.
        # Keep the complete HTML route list for insertion, but parse IDs once
        # for current pages only (never reparse historical copies).
        historical = [reader for version, reader in self.readers.items()
                      if self.states[version] == "historical"]
        if not historical:
            return files, sorted(assets)
        pages = [path for path, html in files.items()
                 if path.suffix == ".html" and isinstance(html, str)]
        current_root = self.readers[self.current].index.parent
        anchors = {path: PageAnchors(files[path]).ids for path in pages
                   if path.is_relative_to(current_root)}
        for reader in historical:
            for page in pages:
                if not page.is_relative_to(reader.index.parent):
                    continue
                html = files[page]
                # Both the original reader and the classic responsive layout
                # use this shell. Keep the historical notice above either.
                shell = re.search(r'<div class="shell(?: classic-shell)?">', html)
                if not shell:
                    continue
                notice = historical_notice(self, reader, page, anchors)
                files[page] = html[:shell.start()] + notice + html[shell.start():]
        return files, sorted(assets)

