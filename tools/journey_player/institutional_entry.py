"""Institutional catalog projection, independent of the versioned replay."""
import json
from html import escape
from pathlib import Path, PurePosixPath
from urllib.parse import urlencode

from tools.studio_navigation import favicon_link, studio_header, theme_button

ROOT = Path(__file__).resolve().parents[2]
DESIGN_SYSTEM = ROOT / "design-system"


def e(text):
    return escape(str(text), quote=True)


def journey_metadata(scenario, links):
    """Index narrative content from published packages, not archives or sidecars."""
    passages = []
    for chapter in scenario.get("chapters", ()):
        passages.append({"text": " ".join(str(chapter.get(k) or "") for k in ("title", "subtitle", "description"))})
    for beat in scenario.get("beats", ()):
        if beat.get("text"):
            passages.append({"text": beat["text"], "query": urlencode({"cena": beat["id"]})})
    def strings(value):
        if isinstance(value, str):
            yield value
        elif isinstance(value, dict):
            for item in value.values():
                yield from strings(item)
        elif isinstance(value, list):
            for item in value:
                yield from strings(item)
    for field in ("artifactDocuments", "summary"):
        if scenario.get(field):
            passages.append({"text": " ".join(strings(scenario[field]))})
    return {"bindings": [{"processId": links["processId"], "processVersion": links["processVersion"]}] if links else [],
            "passages": passages}


def process_description(reader):
    if reader.process.get("descricao"):
        return reader.process["descricao"]
    # Read the objective from the formal source rather than duplicating editorial copy.
    for section in reader.sections.values():
        if section["titulo"] != reader.process["nome"]:
            continue
        objective = False
        for key in section["bloco_ids"]:
            text = reader.blocks[key].get("texto", "").strip()
            if objective and text:
                return text
            objective = text.casefold() in ("objetivo do processo", "objetivo")
    return " · ".join(macro["nome"] for macro in reader.macros.values())


def catalog_model(cards, process_reader):
    # One card for each current reader, independent of the journey bindings.
    if hasattr(process_reader, "current_readers"):
        readers = process_reader.current_readers
    else:
        readers = [] if process_reader is None else [
            process_reader.readers[process_reader.current] if hasattr(process_reader, "readers") else process_reader
        ]
    processes = []
    for reader in readers:
        passages = [{"text": " ".join((row["titulo"], row["texto"])),
                     "title": row["titulo"], "href": f"{reader.index.parent.as_posix()}/{row['href']}"}
                    for row in reader.search_rows()]
        processes.append({"kind": "Processo", "id": reader.process["id"], "title": reader.process["nome"],
                          "description": process_description(reader), "version": reader.process["versao_proposta"],
                          "href": reader.index.as_posix(), "passages": passages})
    journeys = []
    for title, description, key, cover, _theme, source_title, source_description, _version, meta in cards:
        target = f"journeys/{key}.html"
        bindings = meta["bindings"]
        contexts = [{"title": process["title"], "version": binding["processVersion"]}
                    for process in processes for binding in bindings if process["id"] == binding["processId"]]
        journeys.append({"kind": "Jornada", "id": key, "title": title, "description": description,
                         "aliases": f"{source_title} {source_description}", "href": target, "cover": cover,
                         "bindings": bindings, "contexts": contexts,
                         "passages": [{**passage, "href": target + "?" + passage["query"]}
                                      if passage.get("query") else passage for passage in meta["passages"]]})
    return sorted(processes, key=lambda p: p["title"].casefold()), sorted(journeys, key=lambda j: j["title"].casefold())


def journey_row(journey, version=None):
    cover = (f'<img src="{e(journey["cover"])}" loading="lazy" decoding="async" alt="">'
             if journey["cover"] else '<span class="entry-play" aria-hidden="true">▶</span>')
    context = f'<small>Processo v{e(version)}</small>' if version else ""
    description = f'<span>{e(journey["description"])}</span>' if journey["description"] else ""
    return (f'<li><a class="entry-journey" data-entry-journey="{e(journey["id"])}" href="{e(journey["href"])}">'
            f'{cover}<span class="entry-journey-text"><strong>{e(journey["title"])}</strong>{description}{context}</span>'
            '<span aria-hidden="true" class="entry-arrow">›</span></a></li>')


def process_card(process, journeys):
    related = [(j, next((b["processVersion"] for b in j["bindings"] if b["processId"] == process["id"]), None))
               for j in journeys]
    rows = "".join(journey_row(j, version) for j, version in related if version is not None)
    contents = f'<ul class="entry-journeys">{rows}</ul>' if rows else '<p class="entry-muted">Nenhuma jornada publicada.</p>'
    return (f'<article class="entry-process" data-entry-process="{e(process["id"])}">'
            '<div class="entry-process-info">'
            f'<div class="entry-process-heading"><span class="entry-process-icon" aria-hidden="true">'
            '<svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><rect x="2" y="3" width="8" height="6" rx="2"/><rect x="14" y="15" width="8" height="6" rx="2"/><path d="M6 9v4a5 5 0 0 0 5 5h3M10 6h8v9"/></svg></span>'
            f'<div><h3>{e(process["title"])}</h3><small>v{e(process["version"])}</small></div></div>'
            f'<p>{e(process["description"])}</p>'
            f'<a class="entry-map" data-entry-map href="{e(process["href"])}">Explorar processo <span aria-hidden="true">→</span></a></div>'
            f'<div class="entry-process-journeys"><h4>Jornadas</h4>{contents}</div></article>')


def write_entry(output, cards, *, process_reader=None, create_enabled=False):
    processes, journeys = catalog_model(cards, process_reader)
    if processes:
        catalog = '<h2 id="catalog-title">Processos</h2><div class="entry-grid">' + "".join(
            process_card(process, journeys) for process in processes) + '</div>'
    else:
        # Standalone build remains useful even without a process registry.
        rows = "".join(journey_row(j) for j in journeys)
        catalog = '<h2 id="catalog-title">Jornadas</h2>' + (f'<ul class="entry-journeys standalone">{rows}</ul>' if rows else '<p>Nenhuma jornada publicada.</p>')
    create_link = ('<a class="entry-map entry-create" data-entry-create href="create/">Create · Editor de processos <span aria-hidden="true">→</span></a>' if create_enabled else "")
    data = json.dumps(processes + journeys, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    for name in ("tokens.css", "themes.css", "studio_navigation.css", "theme.js"):
        (output / name).write_bytes((DESIGN_SYSTEM / name).read_bytes())
    for name in ("institutional_entry.css", "journey_entry.js"):
        (output / name).write_bytes(Path(__file__).with_name(name).read_bytes())
    header = studio_header(PurePosixPath("index.html"), active="Início", settings=theme_button())
    (output / "index.html").write_text(f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Living Studio</title>
{favicon_link(PurePosixPath("index.html"))}
<link rel="stylesheet" href="tokens.css">
<link rel="stylesheet" href="themes.css">
<link rel="stylesheet" href="studio_navigation.css">
<link rel="stylesheet" href="institutional_entry.css">
<script src="theme.js"></script>
<script defer src="journey_entry.js"></script>
</head>
<body>
<a class="entry-skip" href="#journeyEntry">Ir para o conteúdo</a>
{header}
<main id="journeyEntry">
  <div class="entry-intro"><h1>Living Studio</h1><p>Explore os processos e suas jornadas de aplicação.</p>{create_link}</div>
  <form id="entry-search-form" role="search" hidden>
    <label for="entry-search">Buscar no Living Studio</label>
    <div class="entry-search-wrap"><input id="entry-search" name="q" type="search" placeholder="Processo, jornada, atividade…" autocomplete="off"><button type="submit">Buscar</button></div>
  </form>
  <noscript><p>Ative o JavaScript para usar a busca integrada. Os links do catálogo continuam disponíveis.</p></noscript>
  <aside id="entry-resume" hidden><a data-entry-journey id="entry-resume-link"><span>Retomar última jornada</span><strong></strong><span aria-hidden="true">→</span></a></aside>
  <section id="entry-catalog" aria-labelledby="catalog-title">{catalog}</section>
  <section id="entry-results" aria-labelledby="entry-results-title" hidden><h2 id="entry-results-title">Resultados da busca</h2><p id="entry-status" role="status" aria-live="polite"></p><ul id="entry-results-list"></ul></section>
</main>
<script type="application/json" id="entry-data">{data}</script>
</body>
</html>
""", encoding="utf-8")
