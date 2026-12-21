"""Version-bound didactic guides. The process owns applicability, never the renderer."""
from collections import defaultdict
import base64
from html import escape
from pathlib import Path, PurePosixPath
import json
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator
from markdown_it import MarkdownIt
from tools.process_studio.preview import href, section
from tools.process_studio.process_map import rule_card


def _index(rows, label):
    indexed = {row["id"]: row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError(f"ID duplicado em {label}")
    return indexed


def _file(root, relative):
    path = root / relative
    if not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"Arquivo de guia inválido: {relative}")
    return path


def _children(tokens):
    for token in tokens:
        yield token
        if token.children:
            yield from _children(token.children)


def load_guides(model, source, data):
    contract = Path(__file__).resolve().parents[2] / "contracts/process-guides.schema.json"
    Draft202012Validator(json.loads(contract.read_text())).validate(data)
    process, catalog = model["processo"], model["catalogo"]
    if (data["processId"], data["processVersion"]) != (process["id"], process["versao_proposta"]):
        raise ValueError("Catálogo de guias de outra versão")
    categories = _index(data["categories"], "categorias")
    guides = _index(data["guides"], "guias")
    contexts = {m["id"]: m for m in catalog["macroatividades"]}
    contexts.update({a["id"]: a for m in catalog["macroatividades"] for a in m["subatividades"]})
    inverse = defaultdict(list)
    links = {}
    for key, row in contexts.items():
        ids = row.get("guias", [])
        if not isinstance(ids, list) or any(not isinstance(x, str) or x not in guides for x in ids) or len(ids) != len(set(ids)):
            raise ValueError(f"Guias inválidos em {key}")
        links[key] = ids
        for guide in ids:
            inverse[guide].append(key)
    valid_roles = {r["id"] for r in catalog.get("papeis", [])}
    valid_artifacts = {r["id"] for r in catalog["artefatos"]}
    files = {}
    markdown = MarkdownIt("commonmark", {"html": False}).enable("table")
    paths = set()
    for key, row in guides.items():
        if row["category"] not in categories or not inverse[key]:
            raise ValueError(f"Categoria ou contexto inexistente: {key}")
        if not set(row.get("roleIds", [])) <= valid_roles or not set(row.get("artifactIds", [])) <= valid_artifacts:
            raise ValueError(f"Referência de papel/artefato inválida: {key}")
        if row["content"] in paths:
            raise ValueError("Conteúdo compartilhado entre guias")
        paths.add(row["content"])
        path = _file(source.parent, row["content"])
        text = path.read_text(encoding="utf8")
        if not text.strip():
            raise ValueError(f"Guia vazio: {key}")
        tokens = markdown.parse(text)
        for token in _children(tokens):
            if token.type == "heading_open" and token.tag == "h1":
                raise ValueError(f"Use títulos a partir de ##: {key}")
            if token.type == "link_open":
                url = urlsplit(token.attrGet("href") or "")
                if url.scheme != "https" or not url.netloc:
                    raise ValueError(f"Link não HTTPS em {key}")
            if token.type == "image":
                image = token.attrGet("src") or ""
                rel = PurePosixPath(image)
                if not image.startswith("assets/") or rel.is_absolute() or ".." in rel.parts or rel.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"} or urlsplit(image).query or urlsplit(image).fragment or not token.content.strip():
                    raise ValueError(f"Imagem inválida ou sem alternativa em {key}")
                img = _file(path.parent, image)
                dest = f"{key}/{image}"
                files[dest] = base64.b64encode(img.read_bytes()).decode("ascii")
                token.attrSet("src", image)
        row["markdown"] = text
        row["html"] = markdown.renderer.render(tokens, markdown.options, {})
    return {"categories": categories, "guides": guides, "links": links,
            "inverse": dict(inverse), "files": files}


def links_html(reader, page, ids, *, level=3):
    items = "".join(f'<li><a data-document-navigation href="{href(page, reader.guide_pages[key])}">{escape(reader.guides[key]["title"])}</a></li>' for key in ids)
    return f'<section class="guide-links"><h{level}>Guias e técnicas</h{level}><ul>{items}</ul></section>' if items else ""


def context_html(reader, page, key, *, level=3):
    return links_html(reader, page, reader.guide_links.get(key, ()), level=level)


def catalog_html(reader, page):
    groups = []
    for category, row in reader.guide_categories.items():
        items = "".join(
            f'<li><a class="card-link guide-card" href="{href(page, reader.guide_pages[key])}"><strong>{escape(g["title"])}</strong>'
            f'<span>{escape(g["summary"])}</span></a></li>'
            for key, g in reader.guides.items() if g["category"] == category
        )
        if items:
            groups.append(section(row["title"], f'<ul class="directory-grid guide-grid">{items}</ul>'))
    form = reader.search_form(page).replace("</form>", '<input type="hidden" name="tipo" value="Guia"></form>')
    return form + "".join(groups)


def detail_html(reader, page, key):
    guide = reader.guides[key]
    links = []
    for ctx in reader.guide_inverse[key]:
        if ctx in reader.macros:
            destination = reader.section_pages[reader.macro_index[ctx]["secao_id"]]
            links.append(f'<li><a href="{href(page, destination)}">{escape(reader.macros[ctx]["nome"])}</a></li>')
        else:
            links.append(f'<li>{reader.activity_link(page, ctx)}</li>')
    def records(ids, pages, rows):
        return "<ul>" + "".join(f'<li><a href="{href(page, pages[x])}">{escape(rows[x]["nome"])}</a></li>' for x in ids) + "</ul>" if ids else ""
    # Existing BPMN comes from the exact revision, not an illustration of a different flow.
    flow = ""
    if guide.get("showFlow") and reader.main_map_flow:
        def node(item):
            if "macroatividade_id" in item:
                mid = item["macroatividade_id"]
                dest = reader.section_pages[reader.macro_index[mid]["secao_id"]]
                art = reader.index.parent / "mapa-assets" / f"{mid}.webp"
                image = f'<img src="{href(page, art)}" alt="" loading="lazy">' if art in reader.files else ""
                return f'<a class="guide-station" href="{href(page, dest)}">{image}<strong>{escape(reader.macros[mid]["nome"])}</strong></a>'
            children = "".join(node(child) for child in item["etapas"])
            typ = " guide-parallel" if item["tipo"] == "paralelo" else ""
            return f'<section class="guide-flow-group{typ}"><h3>{escape(item["titulo"])}</h3><div>{children}</div></section>'
        primary = "".join(node(item) for item in reader.main_map_flow["etapas"])
        support = "".join(node({"macroatividade_id": mid}) for mid in reader.main_map_flow.get("apoio", []))
        flow = section("Visão de coordenação", '<div class="guide-flow">'+primary+'</div>'
                       + (f'<h3>Apoio, quando necessário</h3><div class="guide-support">{support}</div>' if support else ""))
    if guide.get("showFlow"):
        flow += reader.exports.figure(page)
        # Keep the formal rules and semantic connections formerly shown in the map
        # directory available here, projected from the same versioned source.
        graph = reader.catalog.get("grafo_execucao", {})
        rules = "".join(rule_card(rule, reader.block_link(page, rule["bloco_id"])) for rule in reader.map_rules)
        policies = "".join(f'<li>{escape(text)}</li>' for text in graph.get("politica", {}).values())
        def station_link(key):
            return f'<a href="{href(page, reader.section_pages[reader.macro_index[key]["secao_id"]])}">{escape(reader.macros[key]["nome"])}</a>'
        relations = "".join(
            f'<li>{station_link(row["origem"])} → {station_link(row["destino"])} '
            f'<strong>({escape(row["tipo"])})</strong> — {escape(row["condicao"])}</li>'
            for row in graph.get("relacoes", []))
        operational = (f'<h3>Regras operacionais</h3><ul>{rules}</ul>' if rules else "")
        operational += f'<ul>{policies}</ul>' if policies else ""
        operational += f'<details><summary>Relações semânticas</summary><ul>{relations}</ul></details>' if relations else ""
        if reader.map_page:
            operational += f'<p><a href="{href(page, reader.map_page)}">Consultar fluxo operacional completo</a></p>'
        if operational:
            flow += section("Regras e relações do processo", operational)
    sources = "<ul>" + "".join(f"<li>{escape(s)}</li>" for s in guide["sources"]) + "</ul>"
    body = (f'<article class="panel document guide-document"><p class="guide-summary">{escape(guide["summary"])}</p>'
            f'</article>{flow}<article class="panel document guide-document">{guide["html"]}</article>')
    body += f'<p><a href="{href(page, page.with_name("index.md"))}" download>Baixar Markdown deste guia</a></p>'
    return body + section("Onde se aplica", "<ul>" + "".join(links) + "</ul>") + section(
        "Papéis relacionados", records(guide.get("roleIds", []), reader.role_pages, reader.roles)) + section(
        "Artefatos relacionados", records(guide.get("artifactIds", []), reader.artifact_pages, reader.artifacts)) + section(
        "Fontes e procedência", sources)
