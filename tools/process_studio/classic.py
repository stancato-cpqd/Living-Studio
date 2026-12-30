"""Focused documentation projection, independent of the interactive map."""
from collections import defaultdict
from html import escape
from html.parser import HTMLParser
from pathlib import PurePosixPath
from posixpath import normpath
from urllib.parse import urlsplit, unquote, quote
import re

from tools.process_studio.flow_management import context_html as flow_context
from tools.process_studio.playbook import phase_enabler_badges
from tools.process_studio.activity_focus import inline_activity_groups
from tools.process_studio.relevance import inline_disclosure
from tools.process_studio.preview import artifact_condition_legend, badge_context, href, paragraph
from tools.process_studio.guides import context_html
from tools.process_studio.responsibilities import LABELS


def disclosure(title, body, *, local=False):
    css = "classic-detail classic-overflow" if local else "classic-detail"
    return f'<details class="{css}"><summary>{escape(title)}</summary>{body}</details>' if body else ""


def process_index(reader, route):
    """One responsive index built from the existing version-specific activity registry."""
    groups = []
    for key, macro in reader.macro_index.items():
        target = reader.section_pages[macro["secao_id"]]
        selected = ' aria-current="page"' if route == target else ''
        items = []
        for activity in macro["subatividades"]:
            aid = activity["atividade_id"]
            anchor = activity["heading_bloco_id"]
            items.append(f'<li><a data-classic-target="{escape(anchor, quote=True)}" '
                         f'href="{href(route, target)}#{quote(anchor, safe="")}">{escape(reader.activities[aid]["nome"])}</a></li>')
        groups.append(f'<li><a class="classic-macro-link" href="{href(route, target)}"{selected}>'
                      f'{escape(reader.macros[key]["nome"])}</a><ul>{"".join(items)}</ul></li>')
    return ('<aside class="classic-index"><details open><summary>Índice do processo</summary>'
            '<nav aria-label="Índice do processo"><p class="classic-index-title">Índice do processo</p>'
            f'<ul>{"".join(groups)}</ul></nav></details></aside>') if groups else ""



def grouped_exceptions(reader, route, aid):
    groups = defaultdict(list)
    for rule in reader.exceptions_by_activity.get(aid, ()):
        # Different triggers remain separate. Only identical shared metadata is grouped.
        key = (rule["contexto"], rule["evidencia"], tuple(rule["retornos"]),
               tuple((r["papel_id"], r["tipo"]) for r in rule["responsabilidades"]))
        groups[key].append(rule)
    items = []
    for (context, evidence, returns, roles), rules in groups.items():
        operations = "".join(
            f'<li id="{escape(rule["id"], quote=True)}"><a href="{href(route, reader.artifact_pages[rule["artefato_id"]])}">'
            f'{escape(reader.artifacts[rule["artefato_id"]]["nome"])}</a> · '
            f'{escape(reader.operations[rule["operacao"]]["nome"])}'
            f'<p><strong>Quando</strong> {escape(rule["gatilho"])}</p></li>' for rule in rules)
        role_links = " · ".join(f'<a href="{href(route, reader.role_pages[r])}">{escape(reader.roles[r]["nome"])}</a>'
                               f' ({escape(LABELS.get(kind, kind.replace("_", " ")))})' for r, kind in roles)
        targets = " · ".join(reader.activity_link(route, target) for target in returns)
        items.append(f'<li>{paragraph(context)}<ul>{operations}</ul><p><strong>Papéis</strong> {role_links}</p>'
                     f'<p><strong>Evidência</strong> {escape(evidence)}</p>'
                     + (f'<p><strong>Encaminhamento</strong> {targets}</p>' if targets else "") + '</li>')
    return '<ul class="exception-rules">' + "".join(items) + '</ul>' if items else ""


def activity_html(reader, route, record):
    """One projection per activity; source IDs and all artifact operations survive."""
    aid = record["atividade_id"]
    activity = reader.activities[aid]
    narrative, applicability, assisted, flows = reader.activity_parts(record["conteudo_bloco_ids"])
    if len(flows) != 1:
        return (reader.render_blocks(route, [record["heading_bloco_id"], *reader.activity_block_order(record["conteudo_bloco_ids"])])
                + flow_context(reader, route, aid) + reader.authoring_associations(route, aid))
    flow_id = flows[0]
    focus = reader.focus_activity(aid)
    heading = reader.block_html(route, record["heading_bloco_id"])
    description = "".join(reader.block_html(route, k) for k in narrative[:1])
    orientation = "".join(f'<li>{reader.block_html(route, k)}</li>' for k in narrative[1:])
    orientation = f'<ul class="activity-description">{orientation}</ul>' if orientation else ""
    applies = "".join(reader.block_html(route, k) for k in applicability)
    applies = re.sub(r'(<p id="[^"]+">)(?:<strong>Aplicabilidade:?</strong>|Aplicabilidade:)\s*:?\s*', r'\1', applies, flags=re.I)
    def roles(ids, secondary_ids=()):
        rows = [(r, f'<li><a href="{href(route, reader.role_pages[r])}"'
            + badge_context(reader.activity_role_details(aid, r))
            + f'>{escape(reader.roles[r]["nome"])}'
            + (' <strong>(A)</strong>' if r == reader.accountable.get(aid) else '')
            + '</a></li>') for r in dict.fromkeys([*ids, *secondary_ids])]
        def wrap(items):
            css = "flow-list inline-role-list" if inline else "flow-list"
            return f'<ul class="{css}">' + "".join(items) + '</ul>' if items else ""
        return inline_disclosure(rows, secondary_ids, wrap, tag="li", kind="roles", label="papéis")
    accountable = reader.accountable.get(aid)
    inline = reader.experience.get("inlineSecondary", False)
    groups = (inline_activity_groups(activity, reader.artifacts, reader.roles,
                                    reader.relevance.get(aid, {}), focus, accountable) if inline else {})
    main_roles = list(dict.fromkeys(([accountable] if accountable else []) + focus["executors"]))
    decisions = [r for r in focus["decisions"] if r not in main_roles]
    extra_roles = [r for r in focus["other_roles"] if r not in main_roles and r not in decisions]
    heading_roles = '<h5>Quem executa e quem responde</h5>' if accountable else '<h5>Quem executa</h5>'
    if reader.experience.get("essentialOnly"):
        main_roles = list(dict.fromkeys(([accountable] if accountable else []) +
            reader.relevance.get(aid, {}).get("roles", {}).get("primary", [])))
        decisions, extra_roles = [], []
        heading_roles = '<h5>Papéis essenciais</h5>'
        orientation += reader.activity_artifact_guidance(aid)
        if inline:
            main_roles = groups["primary_roles"]
            heading_roles = "<h5>Papéis e Responsabilidades</h5>"
    role_markup = roles(main_roles, groups.get("secondary_roles", ()))
    responsibilities = heading_roles + role_markup if role_markup else ""
    responsibilities += paragraph(reader.raci_notes.get(aid)) if accountable else ""
    responsibilities += '<h5>Revisão e decisões</h5>' + roles(decisions) if decisions else ""
    def artifacts(ids, *, direction=None, secondary_ids=()):
        markup = reader.flow_html(route, activity, heading=False, artifact_ids=ids,
                                  input_text=reader.experience.get("essentialOnly", False) and (direction == "inputs" if inline else ids == focus["inputs"]),
                                  result_text=reader.experience.get("essentialOnly", False) and (direction == "results" if inline else ids == focus["results"]),
                                  secondary_ids=secondary_ids)
        return markup.removesuffix(artifact_condition_legend(markup)) if markup else ""
    inputs = artifacts(focus["inputs"], direction="inputs", secondary_ids=groups.get("inputs", ()))
    results = artifacts(focus["results"], direction="results", secondary_ids=groups.get("results", ()))
    more_inputs = disclosure("Mais entradas, conforme aplicabilidade", artifacts(focus["other_inputs"]), local=True)
    more_results = disclosure("Mais artefatos resultantes", artifacts(focus["other_results"]), local=True)
    references = disclosure("Referências contextuais", artifacts(focus["other_artifacts"]))
    empty_results = ('<p>Nenhum novo artefato previsto.</p>' if reader.experience.get("essentialOnly")
                     else '<p>Sem artefato resultante principal previsto.</p>' if more_results
                     else '<p>Sem artefato resultante previsto.</p>')
    result_title = "Saídas" if inline else "Artefatos resultantes"
    result_body = (f'<section class="classic-artifact-group"><h5>{result_title}</h5>'
                   + (results or empty_results) + more_results + '</section>')
    if inputs or more_inputs:
        result_body = ('<section class="classic-artifact-group"><h5>Entradas</h5>'
                       + inputs + more_inputs + '</section>' + result_body)
    legend = artifact_condition_legend(result_body + references)
    note = reader.blocks[flow_id].get("descricao")
    if note == f"Fluxo informacional e condições aprovados para {aid}.":
        note = None
    # Native tooltips use the existing badge mechanism. No second guidance block.
    badges = phase_enabler_badges(reader, route, aid)
    missing = [k for k in assisted if f'id="{escape(k, quote=True)}"' not in badges]
    ai_fallback = "".join(reader.block_html(route, k) for k in missing)
    guides = context_html(reader, route, aid, level=5)
    guides = re.sub(r"<h5>Guias e técnicas</h5>", "", guides, count=1)
    extras = (disclosure("Aplicabilidade", applies)
              + disclosure("Orientações", paragraph(note) + orientation)
              + disclosure("Regras de exceção", grouped_exceptions(reader, route, aid))
              + disclosure("Guias e técnicas", guides))
    return (f'<section class="classic-activity" data-classic-activity="{escape(aid)}">'
            + heading + description + responsibilities + disclosure("Outras participações", roles(extra_roles))
            + f'<section id="{escape(flow_id, quote=True)}" class="activity-artifacts">'
            + result_body + legend + '</section>' + references + badges + ai_fallback
            + extras + flow_context(reader, route, aid) + reader.authoring_associations(route, aid) + '</section>')


def macro_blocks(reader, route, ids, record):
    """Replace only the declared contiguous activity blocks, not macro policy prose."""
    by_heading = {a["heading_bloco_id"]: a for a in record.get("subatividades", ())}
    output, pending, consumed = [], [], set()
    def flush():
        if pending:
            output.append(reader.render_blocks(route, pending))
            pending.clear()
    for key in ids:
        if key in consumed:
            continue
        if key in by_heading:
            flush()
            a = by_heading[key]
            output.append(activity_html(reader, route, a))
            consumed.update(a["conteudo_bloco_ids"])
        else:
            pending.append(key)
    flush()
    return "".join(output)


class ClassicLinks(HTMLParser):
    """Contain navigation in classic pages, leaving map markup untouched.

    External references retain their text and title, but are not navigation.
    Relative files (downloads, images) and in-document links remain intact.
    """
    def __init__(self, reader, page):
        super().__init__(convert_charrefs=False)
        self.reader, self.page = reader, page
        self.parts, self.anchor_tags = [], []
        self.editions = tuple(reader.registry.readers.values()) if reader.registry else (reader,)
        # Roots are fixed throughout a page. Comparing path component tuples
        # is equivalent to PurePosixPath.is_relative_to, without constructing
        # all ancestor Path objects for every generated anchor.
        self.roots = tuple(edition.index.parent.parts for edition in self.editions)
        self.home = next((target for name, target in reader.navigation if name == "Jornadas"), None)

    def handle_starttag(self, tag, attrs):
        source = self.get_starttag_text()
        if tag == "a":
            values = dict(attrs)
            url = values.get("href")
            if url:
                parsed = urlsplit(url)
                absolute = PurePosixPath(normpath(str(self.page.parent / unquote(parsed.path))))
                parts = absolute.parts
                allowed = any(parts[:len(root)] == root for root in self.roots)
                # Only the dedicated institutional home action may exit to the root.
                # Other external/cross-module narrative links remain inert.
                is_home = "studio-home-link" in values.get("class", "").split()
                allowed = allowed or (is_home and absolute == self.home and not parsed.query and not parsed.fragment)
                # Only the dedicated header action may target the interactive map.
                is_return = "studio-map-return" in values.get("class", "").split()
                destination = None
                if not parsed.scheme and not parsed.netloc and parsed.path:
                    for edition in self.editions:
                        if absolute == edition.index and not (edition is self.reader and is_return):
                            destination = edition.document_index
                        elif absolute == edition.map_page:
                            destination = edition.overview
                        if destination is not None:
                            break
                if destination is not None:
                    new_url = href(self.page, destination)
                    # A map fragment is not an anchor in the classic index.
                    source = re.sub(r'\bhref="[^"]*"', f'href="{escape(new_url, quote=True)}"', source, count=1)
                elif parsed.scheme or parsed.netloc or (parsed.path and not allowed):
                    self.anchor_tags.append("span")
                    self.parts.append(f'<span class="classic-reference" title="{escape(url, quote=True)}">')
                    return
            self.anchor_tags.append("a")
        self.parts.append(source)

    def handle_endtag(self, tag):
        if tag == "a" and self.anchor_tags:
            tag = self.anchor_tags.pop()
        self.parts.append(f'</{tag}>')

    def handle_startendtag(self, tag, attrs):
        self.parts.append(self.get_starttag_text())

    def handle_data(self, data):
        self.parts.append(data)

    def handle_entityref(self, name):
        self.parts.append(f'&{name};')

    def handle_charref(self, name):
        self.parts.append(f'&#{name};')

    def handle_comment(self, data):
        self.parts.append(f'<!--{data}-->')

    def handle_decl(self, decl):
        self.parts.append(f'<!{decl}>')


def contain_links(reader, route, markup):
    parser = ClassicLinks(reader, route)
    parser.feed(markup)
    parser.close()
    return "".join(parser.parts)


