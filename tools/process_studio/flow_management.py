"""Reference-only workflow catalog, independent of the formal execution graph."""
from collections import defaultdict
from html import escape
import json
from pathlib import Path
from posixpath import relpath
import re
from urllib.parse import quote

from jsonschema import Draft202012Validator

CONTRACT = Path(__file__).resolve().parents[2] / "contracts/process-flow-management.schema.json"


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Chave duplicada: {key}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique_keys)


def schema_validate(data):
    Draft202012Validator(read_json(CONTRACT)).validate(data)


def indexed(rows, name):
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"IDs duplicados: {name}")
    return result


def url(page, target):
    return escape(relpath(target, page.parent), quote=True)


def link(page, target, title):
    return f'<a href="{url(page, target)}">{escape(title)}</a>'


class FlowManagement:
    """Validate referential integrity and derive all cross-links from a single catalog."""

    def __init__(self, reader, binding, catalog):
        schema_validate(binding)
        schema_validate(catalog)
        if (binding["processId"], binding["processVersion"], binding["catalogId"]) != (
                reader.process["id"], reader.process["versao_proposta"], catalog["catalogId"]):
            raise ValueError("Catálogo de gestão do fluxo incompatível com a revisão")
        self.reader, self.data = reader, catalog
        self.groups = indexed(catalog["groups"], "grupos")
        self.entities = indexed(catalog["entities"], "entidades")
        self.index = reader.index.parent / "gestao-fluxo" / "index.html"
        folded = {key.casefold() for key in self.entities}
        if "index" in folded or len(folded) != len(self.entities):
            raise ValueError("ID reservado ou em conflito de maiúsculas/minúsculas")
        self.pages = {key: self.index.parent / f"{key}.html" for key in self.entities}
        self.legacy_pages = {}
        for key, entity in self.entities.items():
            for alias in entity.get("legacyIds", ()):
                if alias.casefold() in folded or alias.casefold() == "index":
                    raise ValueError(f"ID legado em conflito: {alias}")
                folded.add(alias.casefold())
                self.legacy_pages[alias] = key
        self.artifact_mappings = defaultdict(list)
        self.by_kind = defaultdict(list)
        self.boards_by_profile = defaultdict(list)
        self.column_board = {}
        self.states = {}
        self.relationships = defaultdict(list)
        self.contexts = defaultdict(list)
        self.inverse = defaultdict(list)
        self.refs = defaultdict(list)
        self.ref_inverse = defaultdict(list)
        for key, entity in self.entities.items():
            kind = entity["kind"]
            if kind not in self.groups:
                raise ValueError(f"Grupo não declarado: {kind}")
            self.by_kind[kind].append(key)
            if kind == "workflow":
                sd = indexed(entity["states"], key)
                self.states[key] = sd
                for edge in entity["transitions"]:
                    if (edge["from"] not in sd and edge["from"] != "*") or edge["to"] not in sd:
                        raise ValueError(f"Transição sem estado: {key}")
        for key in self.by_kind["board"]:
            board = self.entities[key]
            self.require(board["profileId"], "profile")
            self.require(board["levelId"], "level")
            self.boards_by_profile[board["profileId"]].append(key)
            for item in board["itemIds"]:
                self.require(item, "item")
            for item in board.get("relatedItemIds", ()):
                related = self.require(item, "item")
                if item in board["itemIds"] or related.get("itemType") != "ticket":
                    raise ValueError(f"Ticket relacionado incompatível com o quadro: {key}/{item}")
            for column in board["columnIds"]:
                self.require(column, "column")
                if column in self.column_board:
                    raise ValueError(f"Coluna pertence a mais de um quadro: {column}")
                self.column_board[column] = key
                seen = set()
                for mapping in self.entities[column]["statusMappings"]:
                    workflow = mapping["workflowId"]
                    wf = self.require(workflow, "workflow")
                    if workflow in seen or not set(wf["itemIds"]) <= set(board["itemIds"]):
                        raise ValueError(f"Mapeamento incompatível com o quadro: {column}")
                    seen.add(workflow)
                    if not set(mapping["stateIds"]) <= self.states[workflow].keys():
                        raise ValueError(f"Estado não declarado: {column}")
        if set(self.column_board) != set(self.by_kind["column"]):
            raise ValueError("Coluna sem quadro")
        for key in self.by_kind["workflow"]:
            for item in self.entities[key]["itemIds"]:
                self.require(item, "item")
        for profile, boards in self.boards_by_profile.items():
            order = self.by_kind["level"]
            boards.sort(key=lambda k: order.index(self.entities[k]["levelId"]))
        for rel in catalog["relations"]:
            a, b = rel["sourceId"], rel["targetId"]
            self.require(a)
            self.require(b)
            if a == b:
                raise ValueError(f"Relação reflexiva: {a}")
            self.relationships[a].append((b, rel["label"]))
            self.relationships[b].append((a, rel["label"] + " (relação inversa)"))
        seen_contexts = set()
        for row in catalog["contexts"]:
            activity, entity = row["activityId"], row["entityId"]
            if activity not in reader.macros and activity not in reader.activity_index:
                raise ValueError(f"Contexto desconhecido: {activity}")
            self.require(entity)
            pair = (activity, entity)
            if pair in seen_contexts:
                raise ValueError(f"Vínculo contextual duplicado: {pair}")
            seen_contexts.add(pair)
            self.contexts[activity].append(row)
            self.inverse[entity].append(row)
        for key in catalog["formalSections"]:
            self.reference("section", key)
        for key in catalog["guides"]:
            self.reference("guide", key)
        for row in catalog["references"]:
            self.require(row["entityId"])
            self.reference(row["targetKind"], row["targetId"])
            self.refs[row["entityId"]].append(row)
            self.ref_inverse[(row["targetKind"], row["targetId"])].append(row["entityId"])
            if representation := row.get("representation"):
                if not self.is_ticket(row["entityId"]):
                    raise ValueError("Representação Jira exige ticket")
                if representation == "subtask":
                    parent = row["parentId"]
                    if not self.is_ticket(self.require(parent, "item")["id"]) or parent == row["entityId"]:
                        raise ValueError("Subtarefa exige ticket pai distinto")
                    if not any(rel["sourceId"] == parent and rel["targetId"] == row["entityId"]
                               for rel in catalog["relations"]):
                        raise ValueError("Subtarefa sem relação com o ticket pai")
                mappings = self.artifact_mappings[row["targetId"]]
                if any(old["entityId"] == row["entityId"] for old in mappings):
                    raise ValueError("Representação Jira duplicada")
                mappings.append(row)
        # Read-time presentation only: keep the published formal catalog and IDs intact.
        for key, rows in self.artifact_mappings.items():
            artifact = reader.artifacts[key]
            if artifact.get("tipo_visual") == "ticket":
                reader.artifacts[key] = dict(artifact, tipo_visual="registro")
        for key, profile in catalog.get("artifactPresentation", {}).items():
            self.reference("artifact", key)
            artifact = reader.artifacts[key]
            if key not in self.artifact_mappings or artifact["nome"] != profile["expectedName"]:
                raise ValueError(f"Apresentação de artefato incompatível: {key}")
            reader.artifacts[key] = dict(artifact, nome=profile["name"], finalidade=profile["description"],
                                         nome_formal=artifact["nome"])

    def require(self, key, kind=None):
        entity = self.entities.get(key)
        if entity is None or (kind is not None and entity["kind"] != kind):
            raise ValueError(f"Entidade inexistente ou incompatível: {key} ({kind})")
        return entity

    def reference(self, kind, key):
        r = self.reader
        stores = {"section": (r.sections, r.section_pages, "titulo"),
                  "guide": (r.guides, r.guide_pages, "title"),
                  "artifact": (r.artifacts, r.artifact_pages, "nome"),
                  "role": (r.roles, r.role_pages, "nome"),
                  "enabler": (r.enablers, r.enabler_pages, "nome")}
        rows, pages, label = stores[kind]
        if key not in rows or key not in pages:
            raise ValueError(f"Referência formal desconhecida: {kind}/{key}")
        return pages[key], rows[key][label]

    def entity_label(self, row):
        if row.get("itemType") == "ticket":
            return "Ticket"
        if row.get("itemType") == "checklist":
            return "Checklist"
        return self.groups[row["kind"]]["itemLabel"]

    def entity_link(self, page, key, *, title=None, details=None):
        entity = self.entities[key]
        if title is None and entity["kind"] == "board":
            title = f'{entity["title"]} · {self.entities[entity["profileId"]]["title"]}'
        if entity.get("itemType") == "ticket":
            from tools.process_studio.artifact_types import artifact_icon
            from tools.process_studio.preview import badge_context
            context = details or [{"operation": entity["title"], "description": entity["description"]}]
            return (f'<a class="flow-ticket-badge" href="{url(page, self.pages[key])}"{badge_context(context)}>'
                    + artifact_icon({"tipo_visual": "ticket"}, decorative=True)
                    + f'<span>{escape(title or entity["title"])}</span></a>')
        return link(page, self.pages[key], title or entity["title"])

    def reference_link(self, page, kind, key):
        target, name = self.reference(kind, key)
        return link(page, target, name)

    def activity_link(self, page, key):
        r = self.reader
        if key in r.macros:
            macro, activity = key, None
            name = r.macros[key]["nome"]
        else:
            section, _ = r.activity_index[key]
            macro = next((m for m, row in r.macro_index.items() if row["secao_id"] == section), None)
            activity = key
            name = r.activities[key]["nome"]
        if page == r.index and macro is not None:
            from tools.process_studio.playbook import map_link
            return map_link(r, macro, name, activity=activity, route=page)
        if activity is None:
            return link(page, r.section_pages[r.macro_index[key]["secao_id"]], name)
        return r.activity_link(page, activity)

    def is_ticket(self, key):
        return self.entities[key].get("itemType") == "ticket"

    def ticket_level_ids(self, key, activity):
        """Resolve levels from visible and related board items, not activity names."""
        levels = list(dict.fromkeys(self.entities[board]["levelId"]
                                    for board in self.by_kind["board"]
                                    if key in self.entities[board]["itemIds"]
                                    or key in self.entities[board].get("relatedItemIds", ())))
        if len(levels) <= 1:
            return levels
        # Generic ticket types can appear on several levels. Use the explicit
        # activity level (or its macro context) only to disambiguate a match.
        def declared(identifier):
            return {row["entityId"] for row in self.contexts.get(identifier, ())
                    if self.entities[row["entityId"]]["kind"] == "level"}

        scope = declared(activity)
        if not scope:
            parent = next((macro for macro, data in self.reader.macros.items()
                           if any(child["id"] == activity for child in data["subatividades"])), None)
            scope = declared(parent)
        return [level for level in levels if level in scope] or levels

    def level_badge(self, page, key):
        entity = self.entities[key]
        title = entity["title"]
        prefix = re.match(r"^FL\s*\d+\b", title, flags=re.IGNORECASE)
        label = prefix.group() if prefix else title
        from tools.process_studio.preview import badge_context
        context = badge_context([{"operation": title, "description": entity["description"]}])
        return (f'<a class="flow-ticket-level" href="{url(page, self.pages[key])}"'
                f' aria-label="{escape(title, quote=True)}"{context}>{escape(label)}</a>')

    def ticket_list(self, page, keys, *, details=None, levels=None):
        links = []
        for key in dict.fromkeys(keys):
            ticket = self.entity_link(page, key, details=(details or {}).get(key))
            if levels is not None:
                badges = "".join(self.level_badge(page, level) for level in levels.get(key, ()))
                if badges:
                    ticket = f'<span class="flow-ticket-with-level">{ticket}{badges}</span>'
            links.append(ticket)
        return self.list_html(links, css="flow-ticket-list") if links else ""

    def entity_list(self, page, keys):
        keys = list(keys)
        tickets = [key for key in keys if self.is_ticket(key)]
        other = [key for key in keys if not self.is_ticket(key)]
        return (self.ticket_list(page, tickets)
                + (self.list_html(self.entity_link(page, key) for key in other) if other else ""))

    def context_html(self, page, activity, *, render_section=None):
        direct = self.contexts.get(activity, ())
        ticket_details = {}
        direct_other = []
        child_other = {}
        for row in direct:
            key = row["entityId"]
            if self.is_ticket(key):
                ticket_details.setdefault(key, []).append({"operation": activity, "description": row["description"]})
            else:
                direct_other.append(row)
        seen = {row["entityId"] for row in direct}
        if activity in self.reader.macros:
            for child in self.reader.macros[activity]["subatividades"]:
                for row in self.contexts.get(child["id"], ()):
                    key = row["entityId"]
                    if self.is_ticket(key):
                        ticket_details.setdefault(key, []).append({"operation": child["id"], "description": row["description"]})
                    elif key not in seen:
                        child_other.setdefault(key, None)
        parts = []
        if render_section is not None:
            # The interactive reading puts operational ticket references first.
            # Keep the explanatory context and secondary links, without turning
            # each reference into another full-size list item.
            if ticket_details:
                levels = {key: list(dict.fromkeys(level for detail in details
                                                for level in self.ticket_level_ids(key, detail["operation"])))
                          for key, details in ticket_details.items()}
                parts.append(self.ticket_list(page, ticket_details, details=ticket_details, levels=levels))
            if direct_other:
                parts.append('<div class="flow-context-guidance">' + "".join(
                    '<div class="flow-context-note"><p class="flow-context-note-title">'
                    + self.entity_link(page, row["entityId"]) + '</p><p>'
                    + escape(row["description"]) + '</p></div>' for row in direct_other) + '</div>')
            if child_other:
                parts.append('<div class="flow-context-related"><p>Vínculos das subatividades</p>'
                             + self.list_html((self.entity_link(page, key) for key in child_other),
                                              css="flow-context-links") + '</div>')
        else:
            if direct_other:
                parts.append(self.list_html(self.entity_link(page, row["entityId"]) + " — " + escape(row["description"])
                                            for row in direct_other))
            if ticket_details:
                parts.append('<p><strong>Tickets relacionados</strong></p>' + self.ticket_list(page, ticket_details, details=ticket_details))
            if child_other:
                parts.append('<p>Vínculos das subatividades</p>' + self.entity_list(page, child_other))
        if not parts:
            return ""
        body = "".join(parts)
        if render_section is not None:
            return render_section(self.data["title"], '<div class="flow-context-compact">' + body + '</div>')
        body = f'<p><small>{escape(self.data["referenceStatus"])}</small></p>' + body
        return (f'<details class="flow-context"><summary>{escape(self.data["title"])}</summary>'
                + body + '</details>')

    @staticmethod
    def list_html(items, *, css=None):
        attr = f' class="{escape(css, quote=True)}"' if css else ""
        return f'<ul{attr}>' + "".join(f"<li>{item}</li>" for item in items) + '</ul>'

    def representation_label(self, row):
        mode = row["representation"]
        return {"direct": "Representado por", "subtask": "Registrado como subtarefa de",
                "description": "Registrado na descrição de"}[mode]

    def artifact_mapping_html(self, page, key):
        rows = self.artifact_mappings.get(key, ())
        if not rows:
            return ""
        items = []
        for row in rows:
            badge = self.entity_link(page, row["entityId"])
            if row["representation"] == "subtask":
                items.append(badge + " — subtarefa de " + self.entity_link(page, row["parentId"]))
            elif row["representation"] == "description":
                items.append("Na descrição de " + badge + " — sem ticket próprio")
            else:
                items.append(badge)
        return '<section class="flow-context"><h3>Representação no Jira</h3>' + self.list_html(items, css="flow-ticket-list") + "</section>"

    def artifact_search_text(self, key):
        return " ".join(self.entities[row["entityId"]]["title"] + " — " +
                        (("subtarefa de " + self.entities[row["parentId"]]["title"]) if "parentId" in row
                         else self.representation_label(row))
                        for row in self.artifact_mappings.get(key, ()))

    def backlinks(self, page, kind, key):
        related = self.ref_inverse.get((kind, key), ())
        if kind == "artifact":
            mapped = {row["entityId"] for row in self.artifact_mappings.get(key, ())}
            related = [item for item in related if item not in mapped]
        return (f'<section class="flow-context"><h3>{escape(self.data["title"])}</h3>'
                + self.entity_list(page, related) + "</section>") if related else ""

    def board_items_html(self, page, board):
        visible = self.entity_list(page, board["itemIds"])
        related = self.entity_list(page, board.get("relatedItemIds", ()))
        return ('<p><strong>Itens visíveis</strong></p>' + visible
                + ('<p><strong>Tickets relacionados, não exibidos como cartões independentes</strong></p>' + related
                   if related else ""))

    def source_html(self, entity):
        source = self.data["source"]
        pages = ", ".join(map(str, entity["sourcePages"]))
        citation = (f'{escape(source["title"])} · pp. {pages}' if pages else "")
        note = escape(entity.get("sourceNote", ""))
        return f'<small class="flow-source">{" · ".join(filter(None, (citation, note)))}</small>'

    def status_html(self, page, column):
        rows = []
        for mapping in column["statusMappings"]:
            workflow = mapping["workflowId"]
            labels = ", ".join(self.states[workflow][key]["title"] for key in mapping["stateIds"])
            rows.append(self.entity_link(page, workflow) + ": " + escape(labels))
        return ('<p><strong>Estados Jira de referência</strong></p>' + self.list_html(rows)
                if rows else '<p><small>De-para de estados não documentado ou pendente de validação.</small></p>')

    def board_html(self, page, key):
        board = self.entities[key]
        items = self.board_items_html(page, board)
        columns = []
        for column in board["columnIds"]:
            row = self.entities[column]
            markers = "".join(f'<p class="flow-marker">{escape(marker)}</p>' for marker in row["markers"])
            criteria = "".join(f'<p><strong>{escape(f["label"])}</strong>: {escape(f["text"])}</p>'
                               for f in row.get("fields", ()))
            columns.append(f'<li class="flow-column"><h4>{self.entity_link(page, column)}</h4>'
                           + markers + f'<p>{escape(row["description"])}</p>' + criteria
                           + self.status_html(page, row) + '</li>')
        return (f'<section class="flow-board"><h3>{self.entity_link(page, key)}</h3>'
                f'<p>{escape(board["description"])}</p>{items}'
                '<p class="flow-board-hint">Colunas em ordem de leitura; em telas pequenas, leia a lista vertical.</p>'
                f'<ol class="flow-columns">{"".join(columns)}</ol></section>')

    def overview(self, page):
        data = self.data
        formal = self.list_html(self.reference_link(page, "section", key) for key in data["formalSections"])
        # Formal process policy belongs to the exact revision, not the shared
        # Jira catalog or its replay rules.
        cycle_policy = getattr(self.reader, "catalog", {}).get("grafo_execucao", {}).get("politica", {}).get("ciclos")
        if cycle_policy:
            formal += f'<p>{escape(cycle_policy)}</p>'
        profiles = "".join(
            f'<li class="flow-profile"><h3>{self.entity_link(page, key)}</h3>'
            f'<p>{escape(self.entities[key]["description"])}</p>'
            + self.list_html(self.entity_link(page, b, title=self.entities[self.entities[b]["levelId"]]["title"])
                             for b in self.boards_by_profile[key]) + '</li>'
            for key in self.by_kind["profile"])
        groups = []
        for kind, group in self.groups.items():
            if kind in ("profile", "board", "column"):
                continue
            items = self.by_kind[kind]
            if kind == "item":
                tickets = [key for key in items if self.is_ticket(key)]
                others = [key for key in items if not self.is_ticket(key)]
                if tickets:
                    groups.append('<section class="flow-group"><h2>Tipos de ticket</h2>'
                                  + self.ticket_list(page, tickets) + '</section>')
                if others:
                    title = "Outras formas de detalhamento" if tickets else group["title"]
                    groups.append(f'<section class="flow-group"><h2>{escape(title)}</h2>'
                                  + self.entity_list(page, others) + '</section>')
            elif items:
                groups.append(f'<section class="flow-group"><h2>{escape(group["title"])}</h2>'
                              + self.entity_list(page, items) + '</section>')
        guides = self.list_html(self.reference_link(page, "guide", key) for key in data["guides"])
        source = data["source"]
        return (f'<div class="flow-overview"><p>{escape(data["description"])}</p>'
                f'<p class="flow-notice">{escape(data["referenceStatus"])}</p>'
                f'<section class="flow-formal"><h2>{escape(data["formalTitle"])}</h2>{formal}</section>'
                '<h2>Configurações documentadas</h2><ul class="flow-profiles">' + profiles + '</ul>'
                '<section><details class="flow-notice"><summary>Diferenças e validações pendentes</summary>'
                + self.list_html(escape(note) for note in data["reconciliation"]) + '</details></section>'
                '<div class="flow-groups">' + "".join(groups) + '</div>'
                f'<section><h2>Guias e referências</h2>{guides}'
                f'<p>{escape(source["title"])} · pp. {escape(source["pages"])}</p></section></div>')

    def detail(self, page, key, *, in_dialog=False):
        row = self.entities[key]
        kind = row["kind"]
        chunks = [f'<p class="flow-notice">{escape(self.data["referenceStatus"])}</p>',
                  f'<p>{escape(row["description"])}</p>']
        for field in row.get("fields", ()):
            chunks.append(f'<p><strong>{escape(field["label"])}</strong>: {escape(field["text"])}</p>')
        if kind == "profile":
            if in_dialog:
                chunks.append(self.list_html(self.entity_link(page, b) for b in self.boards_by_profile[key]))
            else:
                chunks.extend(self.board_html(page, b) for b in self.boards_by_profile[key])
        elif kind == "board":
            chunks.append('<p>Perfil: ' + self.entity_link(page, row["profileId"]) + ' · '
                          + self.entity_link(page, row["levelId"]) + '</p>')
            if in_dialog:
                chunks.append(self.list_html(self.entity_link(page, c) for c in row["columnIds"]))
                chunks.append(self.board_items_html(page, row))
            else:
                chunks.append(self.board_html(page, key))
        elif kind == "column":
            chunks.append('<p>Quadro: ' + self.entity_link(page, self.column_board[key]) + '</p>')
            chunks.extend(f'<p class="flow-marker">{escape(marker)}</p>' for marker in row["markers"])
            chunks.append(self.status_html(page, row))
        elif kind == "level":
            for board_id in self.by_kind["board"]:
                board = self.entities[board_id]
                if board["levelId"] == key:
                    chunks.append(f'<h3>{self.entity_link(page, board_id)}</h3>' + self.board_items_html(page, board))
        elif kind == "workflow":
            chunks.append('<h3>Tipos aplicáveis</h3>' + self.entity_list(page, row["itemIds"]))
            states = self.states[key]
            chunks.append('<h3>Estados documentados</h3>' + self.list_html(escape(s["title"]) for s in states.values()))
            chunks.append('<h3>Transições ilustradas</h3>' + self.list_html(
                escape(("Todos" if edge["from"] == "*" else states[edge["from"]]["title"]) + " → " + states[edge["to"]]["title"])
                for edge in row["transitions"]))
        elif kind == "item":
            items = [e for k in ("board", "workflow") for e in self.by_kind[k] if key in self.entities[e]["itemIds"]]
            if items:
                chunks.append('<h3>Quadros e workflows</h3>' + self.entity_list(page, items))
            related_boards = [b for b in self.by_kind["board"] if key in self.entities[b].get("relatedItemIds", ())]
            if related_boards:
                chunks.append('<h3>Quadros relacionados (sem cartão independente)</h3>' + self.entity_list(page, related_boards))
        if self.relationships.get(key):
            chunks.append('<h3>Relações</h3>' + self.list_html(
                self.entity_link(page, e) + " — " + escape(label) for e, label in self.relationships[key]))
        if self.inverse.get(key):
            chunks.append('<h3>Contexto no processo</h3>' + self.list_html(
                self.activity_link(page, c["activityId"]) + " — " + escape(c["description"]) for c in self.inverse[key]))
        refs = self.refs.get(key, ())
        mappings = [ref for ref in refs if ref.get("representation")]
        if mappings:
            items = []
            for ref in mappings:
                from tools.process_studio.artifact_types import artifact_icon
                artifact_id = ref["targetId"]
                target, title = self.reference("artifact", artifact_id)
                artifact = (f'<a href="{url(page, target)}">' + artifact_icon(self.reader.artifacts[artifact_id])
                            + f'<span>{escape(title)}</span></a>')
                mode = ref["representation"]
                suffix = (" — registro na descrição deste ticket" if mode == "description" else
                          " — subtarefa de " + self.entity_link(page, ref["parentId"]) if mode == "subtask" else "")
                items.append(artifact + suffix)
            chunks.append('<h3>Artefatos representados</h3>' + self.list_html(items))
        other_refs = [ref for ref in refs if not ref.get("representation")]
        if other_refs:
            chunks.append('<h3>Referências da versão formal</h3>' + self.list_html(
                self.reference_link(page, ref["targetKind"], ref["targetId"]) for ref in other_refs))
        chunks.append(self.source_html(row))
        return '<div class="flow-detail">' + "".join(chunks) + '</div>'

    def search_rows(self):
        rows = []
        for key, row in self.entities.items():
            label = self.entity_label(row)
            # State aliases, descriptions, criteria and contextual terms are indexed from data.
            text = [row["description"], *row.get("aliases", ()), *row.get("markers", ())]
            text.extend(f["text"] for f in row.get("fields", ()))
            text.extend(self.reader.artifacts[ref["targetId"]]["nome"]
                        for ref in self.refs.get(key, ()) if ref.get("representation"))
            if row["kind"] == "column":
                board = self.entities[self.column_board[key]]
                text.extend((self.entities[board["profileId"]]["title"], self.entities[board["levelId"]]["title"]))
                text.extend(self.states[m["workflowId"]][s]["title"] for m in row["statusMappings"] for s in m["stateIds"])
            if row["kind"] == "workflow":
                text.extend(s["title"] for s in row["states"])
            title = row["title"]
            if row["kind"] in ("column", "board"):
                board = self.entities[self.column_board[key]] if row["kind"] == "column" else row
                title = f'{title} · {self.entities[board["profileId"]]["title"]} · {self.entities[board["levelId"]]["title"]}'
            rows.append({"tipo": "Ticket" if row.get("itemType") == "ticket" else self.data["title"], "id": "flow-" + key, "titulo": title,
                         "texto": label + " · " + " ".join(text), "href": relpath(self.pages[key], self.reader.index.parent),
                         "grupoFluxo": self.data["title"], "mapa": {"grupo": self.data["title"]}})
        return rows

    def relationship_graph(self):
        """Optional future relation layer (#135); not the execution graph."""
        nodes = [{"id": key, "kind": row["kind"], "title": row["title"]}
                 for key, row in self.entities.items()]
        edges = [dict(row, kind="reference") for row in self.data["relations"]]
        for key in self.by_kind["board"]:
            board = self.entities[key]
            for target in (board["profileId"], board["levelId"], *board["itemIds"], *board["columnIds"]):
                edges.append({"sourceId": key, "targetId": target, "kind": "contains"})
            for target in board.get("relatedItemIds", ()):
                edges.append({"sourceId": key, "targetId": target, "kind": "related-item"})
        for key in self.by_kind["workflow"]:
            for target in self.entities[key]["itemIds"]:
                edges.append({"sourceId": key, "targetId": target, "kind": "item"})
        for key in self.by_kind["column"]:
            for mapping in self.entities[key]["statusMappings"]:
                edges.append({"sourceId": key, "targetId": mapping["workflowId"], "kind": "state-mapping"})
        contexts = [{"activityId": row["activityId"], "entityId": row["entityId"],
                     "description": row["description"]} for row in self.data["contexts"]]
        return {"artifactRepresentations": [dict(row) for rows in self.artifact_mappings.values() for row in rows],
                "processId": self.reader.process["id"], "processVersion": self.reader.process["versao_proposta"],
                "nodes": nodes, "edges": edges, "contexts": contexts}

    def templates(self):
        from tools.process_studio.playbook import entity_card, icon
        from tools.process_studio.artifact_types import artifact_icon
        return "".join(entity_card(self.reader, escape(self.entity_label(row)), key, row["title"],
                                   url(self.reader.index, self.pages[key]),
                                   artifact_icon({"tipo_visual": "ticket"}) if row.get("itemType") == "ticket" else icon("flow"),
                                   self.detail(self.reader.index, key, in_dialog=True),
                                   reference_label="Abrir ficha completa")
                       for key, row in self.entities.items())

    def render(self, origin):
        r = self.reader
        r.page(self.index, self.data["title"], self.overview(self.index), origin,
               stylesheets=("flow-management.css",))
        r.files[self.index.with_name("relacoes.json")] = json.dumps(self.relationship_graph(), ensure_ascii=False)
        for alias, key in self.legacy_pages.items():
            page = self.index.parent / f"{alias}.html"
            r.page(page, self.entities[key]["title"],
                   '<p>Consulte a ficha do tipo de ticket correspondente.</p>' + self.entity_link(page, key),
                   (*origin, (self.data["title"], self.index)), stylesheets=("flow-management.css",))
        for key, page in self.pages.items():
            r.page(page, self.entities[key]["title"], self.detail(page, key),
                   (*origin, (self.data["title"], self.index)), stylesheets=("flow-management.css",))


def attach_flow_management(reader, binding_path):
    """Exact-version opt-in. Never inherit another revision's catalog implicitly."""
    binding = read_json(binding_path)
    schema_validate(binding)
    catalog_path = binding_path.parent / "catalogs" / (binding["catalogId"] + ".json")
    flow = FlowManagement(reader, binding, read_json(catalog_path))
    from tools.journey_player.flow_profile import load_replay_policy
    flow.replay_policy = load_replay_policy(flow, binding_path)
    from tools.process_studio.flow_live import load_demo
    flow.demo = load_demo(flow, binding_path)
    reader.flow_management = flow
    reader.navigation += ((flow.data["title"], flow.index),)
    return flow


def context_html(reader, page, activity, *, render_section=None):
    flow = getattr(reader, "flow_management", None)
    return flow.context_html(page, activity, render_section=render_section) if flow else ""


def backlinks(reader, page, kind, key):
    flow = getattr(reader, "flow_management", None)
    return flow.backlinks(page, kind, key) if flow else ""
