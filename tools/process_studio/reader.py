"""Render an adapted process as a local, linked reference."""

import argparse
import base64
from collections import defaultdict
from html import escape
import json
import re
from pathlib import Path, PurePosixPath
from posixpath import relpath
import unicodedata
from urllib.parse import quote

from tools.process_studio.artifact_types import artifact_icon, KINDS
from tools.process_studio.classic import contain_links, macro_blocks, process_index
from tools.process_studio.activity_focus import activity_focus, RESULT_OPERATIONS, DECISION_TYPES
from tools.process_studio.responsibilities import LABELS, badges as responsibility_badges
from tools.process_studio.adapter import ProcessInputError, read_process
from tools.character_library import LIBRARY, asset_path, process_role_characters
from tools.process_studio.exports import ProcessExports
from tools.process_studio.flow_management import context_html as flow_context, backlinks as flow_backlinks
from tools.process_studio.guides import catalog_html as guides_catalog, detail_html as guide_detail, context_html as guide_context, links_html as guide_links_html
from tools.process_studio.enablers import catalog_html, detail_html, guidance_html, guidance_group, title_link, AI_PREFIX, method_context
from tools.process_studio.playbook import (
    artifact_cards, document_dialog, enabler_dialog, entity_dialog, glossary_dialog, header_for, map_layout, phase_detail, phase_navigation, role_dialog, role_profile, search_dialog, search_navigation,
    sidebar, sidebar_header, station_labels, RELATED_DOCUMENTATION,
)
from tools.process_studio.map_mascots import mascot_markup
from tools.process_studio.process_map import build_map, main_flow_body, map_body, read_portraits, relationship_map_link
from tools.process_studio.raci import matrix_body
from tools.process_studio.preview import (
    ARTIFACT_STATES, PROCESS_STATES, artifact_body, card, artifact_actions, artifact_action_badges, artifact_condition_legend, badge_context, artifact_input_context, artifact_result_context, artifact_action_details, RESULT_ACTION_LABELS,
    href, label, ordered_activity_artifacts, ordered_macro_artifacts, page_html, paragraph, section, segment, text_list, write_preview,
)


IMAGE_SUFFIXES = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp", "image/gif": ".gif"}
HEADING_TAGS = {"Title": "h2", "Heading1": "h2", "Heading2": "h3", "Heading3": "h4"}
CATALOG_LABELS = {
    "ia": "IA",
    "modelo_aplicabilidade": "Modelo de aplicabilidade",
    "metadados_comuns": "Metadados comuns",
    "referencias_externas_reutilizaveis": "Referências externas reutilizáveis",
    "regras_evidencias_seguranca": "Regras de evidências de segurança",
    "resultados_verificacao": "Resultados de verificação",
    "controle_transformacao_release": "Controle de transformação da release",
    "contrato_consumo_playbooks": "Contrato de consumo dos playbooks",
    "organizacao_referencias": "Organização das referências",
    "referencias_processo": "Referências do processo",
    "regra": "Regra",
    "papel_id": "Papel",
    "operacao": "Operação",
    "referencia": "Referência",
}


def by_id(rows):
    return {row["id"]: row for row in rows}


def fold(text):
    return "".join(ch for ch in unicodedata.normalize("NFD", text) if not unicodedata.combining(ch)).casefold()


def title_for(key):
    return CATALOG_LABELS.get(key, key.replace("_", " ").capitalize())


def fragment(page, target, identifier):
    return f"{href(page, target)}#{quote(identifier, safe='')}"


def record_list(rows):
    return '<ul class="cards">' + "".join(rows) + "</ul>"


def linked(page, target, name):
    return f'<a href="{href(page, target)}">{escape(name)}</a>'


def data_html(value):
    """Render structured catalog values as readable HTML without allowing source markup."""
    if isinstance(value, dict):
        rows = "".join(
            f"<dt>{escape(title_for(key))}</dt><dd>{data_html(item)}</dd>"
            for key, item in value.items() if item not in (None, "", [], {})
        )
        return f'<dl class="data-list">{rows}</dl>' if rows else ""
    if isinstance(value, list):
        return "<ul>" + "".join(f"<li>{data_html(item)}</li>" for item in value) + "</ul>" if value else ""
    if isinstance(value, bool):
        return "Sim" if value else "Não"
    return escape(str(value)) if value is not None else ""


def contextual_role_descriptions(catalog, macro_index, blocks, roles):
    """Recover the active narrative responsibility tables, without redefining roles."""
    names = {fold(row["nome"]).strip(): (key,) for key, row in roles.items()}
    # The source also uses combined labels and short names for these canonical roles.
    aliases = {
        "arquiteto e desenvolvedor": ("AR", "DEV"),
        "product designer / ux e analista de negocio": ("UX", "AN"),
        "seguranca": ("SEG",),
        "equipe de implantacao": ("IMP",),
    }
    for name, keys in aliases.items():
        names.setdefault(name, tuple(key for key in keys if key in roles))

    def cell_text(cell):
        return " ".join(blocks[key].get("texto", "").strip()
                        for key in cell.get("bloco_ids", ()) if key in blocks).strip()

    result = {key: dict(values)
              for key, values in catalog.get("responsabilidades_contextuais_macro", {}).items()}
    for macro_key, macro in macro_index.items():
        for block_id in macro.get("responsabilidades_contextuais_bloco_ids", ()):
            block = blocks.get(block_id, {})
            if block.get("tipo") != "tabela":
                continue
            rows = [tuple(cell_text(cell) for cell in row.get("celulas", ()))
                    for row in block.get("linhas", ())]
            if not rows or len(rows[0]) != 2 or not (
                fold(rows[0][0]).startswith("perfil ou papel")
                and fold(rows[0][1]) == "contribuicao esperada"
            ):
                continue
            for row in rows[1:]:
                if len(row) != 2 or not row[1]:
                    continue
                for key in names.get(fold(row[0]), ()):
                    # Explicit catalog descriptions take precedence where present.
                    result.setdefault(macro_key, {}).setdefault(key, row[1])
    return result


class ProcessReader:
    def __init__(self, model, map_profile=None, *, journeys_entry=None, include_role_assets=True):
        self.registry = None
        self.runtime_details = False
        self.flow_management = None
        self.presentation = model.get("presentation", {})
        self.experience = model.get("experience", {})
        self.mascot_profiles = self.experience.get("mascots", {})
        self.process = model["processo"]
        self.source_sha256 = model.get("sha256_origem")
        self.structure = model["estrutura"]
        self.catalog = model["catalogo"]
        self.map_rules = self.catalog.get("regras_mapa_macroatividades", ())
        self.main_map_flow = self.catalog.get("fluxo_principal_mapa")
        self.semantic = model["indices_semanticos"]
        self.blocks = self.structure["blocos"]
        self.sections = by_id(self.structure["secoes"])
        self.macros = by_id(self.catalog["macroatividades"])
        self.artifacts = by_id(self.catalog["artefatos"])
        self.roles = by_id(self.catalog.get("papeis", []))
        self.role_descriptions = model.get("role_descriptions", {})
        self.operations = by_id(self.catalog.get("operacoes", []))
        self.activities = {
            row["id"]: row for macro in self.macros.values() for row in macro["subatividades"]
        } | by_id(self.catalog.get("contextos_adicionais", []))
        self.macro_index = {row["macroatividade_id"]: row for row in self.semantic.get("macroatividades", [])}
        self.activity_index = {
            row["atividade_id"]: (macro["secao_id"], row["heading_bloco_id"])
            for macro in self.macro_index.values() for row in macro["subatividades"]
        }
        self.enabler_ai_blocks = model.get("habilitadores", {}).get("blocos_ia", {})
        self.activity_detail_ids = set()
        for macro in self.macro_index.values():
            for activity in macro["subatividades"]:
                narrative, _, _, flows = self.activity_parts(activity.get("conteudo_bloco_ids", ()))
                if flows and len(narrative) > 1 and self.blocks[narrative[0]].get("tipo") == "paragrafo":
                    self.activity_detail_ids.update(
                        key for key in narrative[1:]
                        if self.blocks[key].get("tipo") == "paragrafo"
                        and self.blocks[key].get("estilo") == "Normal"
                    )
        root = PurePosixPath("processes", segment(self.process["id"].lower()), segment(self.process["versao_proposta"]))
        self.index = root / "index.html"
        self.document_index = root / "indice.html" if self.macros else self.index
        raci = model.get("raci", {})
        self.accountable = raci.get("accountable", {})
        self.raci_notes = raci.get("notes", {})
        self.raci_consulted = raci.get("consulted", {})
        self.consulted = self.raci_consulted
        self.informed = raci.get("informed", {})
        self.raci_page = root / "raci.html" if self.accountable else None
        self.section_pages = {key: root / "secoes" / (segment(key) + ".html") for key in self.sections}
        self.section_pages[self.structure["abertura"]["id"]] = self.document_index
        self.activity_anchors = {heading: key for key, (_, heading) in self.activity_index.items()}
        self.journey_activities = defaultdict(list)
        self.journey_artifacts = defaultdict(list)
        self.journey_enablers = defaultdict(list)
        enablers = model.get("habilitadores", {})
        self.enablers = enablers.get("catalogo", {})
        self.enabler_methods = model.get("enabler_methods", {})
        self.enabler_guidance = enablers.get("orientacoes", {})
        self.enabler_inverse = enablers.get("inverso", {})
        self.enabler_gains = enablers.get("ganhos", {})
        self.enabler_process_guidance = enablers.get("orientacoes_processo", {})
        self.enabler_index = root / "habilitadores" / "index.html"
        self.enabler_pages = {key: self.enabler_index.parent / (segment(key) + ".html") for key in self.enablers}
        # Insert new orientations immediately after the original IA block, or before
        # artifact flow if a future activity has no IA guidance. No source blocks are duplicated.
        self.enabler_after = {}
        for macro, record in self.macro_index.items():
            objectives = record.get("objetivo_bloco_ids", [])
            if objectives and self.enablers:
                self.enabler_after[objectives[-1]] = (macro, True)
            for activity in record["subatividades"]:
                aid = activity["atividade_id"]
                narrative, applicability, assisted, flows = self.activity_parts(activity.get("conteudo_bloco_ids", []))
                candidates = assisted or applicability or narrative or [activity["heading_bloco_id"]]
                if self.enabler_guidance.get(aid):
                    self.enabler_after[candidates[-1]] = (aid, False)

        guide_model = model.get("guides", {})
        self.guides = guide_model.get("guides", {})
        self.guide_categories = guide_model.get("categories", {})
        self.guide_links = guide_model.get("links", {})
        self.guide_inverse = guide_model.get("inverse", {})
        self.guide_index = root / "guias" / "index.html"
        self.guide_pages = {key: self.guide_index.parent / key / "index.html" for key in self.guides}
        self.guide_after = {}
        for macro, record in self.macro_index.items():
            if self.guide_links.get(macro) and record.get("objetivo_bloco_ids"):
                self.guide_after[record["objetivo_bloco_ids"][-1]] = macro
            for activity in record["subatividades"]:
                aid = activity["atividade_id"]
                if self.guide_links.get(aid):
                    ids = self.activity_block_order(activity.get("conteudo_bloco_ids", ()))
                    self.guide_after[ids[-1] if ids else activity["heading_bloco_id"]] = aid
        self.artifact_index = root / "artefatos" / "index.html"
        self.artifact_pages = {key: self.artifact_index.parent / (segment(key) + ".html") for key in self.artifacts}
        self.role_index = root / "papeis" / "index.html"
        self.role_pages = {key: self.role_index.parent / (segment(key) + ".html") for key in self.roles}
        self.glossary = root / "glossario.html"
        self.search = root / "busca.html"
        self.overview = root / "visao-geral.html"
        self.exports = ProcessExports(root, self.catalog, self.macros)
        self.map_page = root / "mapa.html" if self.macros else None
        self.navigation = (
            ("Índice", self.document_index), ("Artefatos", self.artifact_index),
            ("Papéis", self.role_index), ("Glossário", self.glossary), ("Buscar", self.search),
        )
        if self.raci_page is not None:
            self.navigation = (*self.navigation[:3], ("RACI", self.raci_page), *self.navigation[3:])
        if self.enablers:
            self.navigation += (("Habilitadores", self.enabler_index),)
        if self.guides:
            self.navigation += (("Guias e técnicas", self.guide_index),)
        if journeys_entry is not None:
            self.navigation += (("Jornadas", journeys_entry),)
        if self.map_page is not None:
            self.map_profile, map_assets = build_map(
                self.macros, self.process["id"], map_profile,
                transitions=self.catalog.get("transicoes_macroatividades"),
                parallel_groups=self.catalog.get("grupos_paralelos_macroatividades", ()),
                rules=self.map_rules,
            )
            self.map_title = "Mapa ilustrado do processo" if map_assets else "Mapa do processo"
        else:
            map_assets = {}
        self.images = {}
        self.files = {root / "mapa-assets" / f"{key}.webp": content for key, content in map_assets.items()}
        for name, data in guide_model.get("files", {}).items():
            self.files[self.guide_index.parent / name] = base64.b64decode(data)
        for key, row in self.guides.items():
            self.files[self.guide_pages[key].with_name("index.md")] = row["markdown"]
        self.portraits = {}
        for key, art in read_portraits(map_profile, self.roles).items():
            route = self.role_index.parent / "retratos" / f"{key}.webp"
            self.portraits[key] = [(route, "")]
            self.files[route] = art
        # Prefer approved shared identities for the exact process revision.
        # Keep legacy profile URLs available for backward compatibility.
        self.role_characters = process_role_characters(self.process, self.roles, mapping=model.get("role-map"))
        if not include_role_assets:
            self.role_characters = {}
        for key, characters in self.role_characters.items():
            self.portraits[key] = []
            for character in characters:
                route = self.role_index.parent / "personagens" / f"{segment(character['id'])}.webp"
                self.files[route] = asset_path(LIBRARY, character["avatar"]).read_bytes()
                self.portraits[key].append((route, character["role"]))
        for image in model["recursos"]["imagens"]:
            suffix = IMAGE_SUFFIXES.get(image["mime_type"])
            if suffix is None:
                raise ProcessInputError(f'Tipo de imagem não suportado: {image["mime_type"]}')
            key = image["id"]
            route = root / "imagens" / (segment(key) + suffix)
            self.images[key] = (route, image["nome"])
            self.files[route] = base64.b64decode(image["conteudo_base64"])
        self.glossary_terms = {
            row["termo"].casefold(): row for row in self.semantic.get("glossario", [])
        }
        self.glossary_pattern = re.compile(
            r"(?<!\w)(?:" + "|".join(re.escape(row) for row in sorted(self.glossary_terms, key=len, reverse=True)) + r")(?!\w)",
            re.IGNORECASE,
        ) if self.glossary_terms else None
        self.glossary_occurrences = defaultdict(set)
        self.context_roles = contextual_role_descriptions(self.catalog, self.macro_index, self.blocks, self.roles)
        self.role_operations = defaultdict(lambda: defaultdict(set))
        self.role_activity_contexts = defaultdict(lambda: defaultdict(dict))
        self.role_badges = defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))
        self.exceptions_by_activity = defaultdict(list)
        self.exceptions_by_artifact = defaultdict(list)
        self.show_responsibility_badges = "excecoes_operacionais" in self.catalog
        for rule in self.catalog.get("excecoes_operacionais", ()):
            self.exceptions_by_activity[rule["atividade_id"]].append(rule)
            self.exceptions_by_artifact[rule["artefato_id"]].append(rule)
        for artifact in self.artifacts.values():
            for interaction in artifact.get("interacoes", []):
                for occurrence in interaction.get("ocorrencias", []):
                    for operation in occurrence.get("por_operacao", []):
                        name = self.operations.get(operation["operacao"], {}).get("nome", operation["operacao"])
                        for role in operation.get("responsabilidades", []):
                            role_id, activity_id = role["papel_id"], interaction["atividade_id"]
                            responsibility = (name, label(role["tipo"], {}))
                            self.role_operations[role_id][activity_id].add(responsibility)
                            context = (occurrence.get("contexto") or "").strip()
                            if self.show_responsibility_badges:
                                kinds = self.role_badges[role_id][activity_id][artifact["id"]]
                                details = kinds.setdefault(role["tipo"], [])
                                detail = {
                                    "operation": name,
                                    "description": role.get("descricao", ""),
                                    "condition": role.get("condicao") or operation.get("condicao", ""),
                                    "context": "" if role.get("descricao") else context,
                                }
                                if detail not in details:
                                    details.append(detail)
                            if context:
                                self.role_activity_contexts[role_id][activity_id].setdefault(
                                    (artifact["id"], context), set()
                                ).add(responsibility)

        self.relevance = {}

    def add_journey_reference(self, activity, artifacts, journey, query, label):
        entry = (journey, query, label)
        self.journey_activities[activity].append(entry)
        for key in artifacts:
            self.journey_artifacts[key].append(entry)

    def journey_backlinks(self, route, references):
        if not references:
            return ""
        links = "".join(f'<li><a href="{href(route, path)}?{escape(query, quote=True)}">{escape(label)}</a></li>'
                        for path, query, label in references)
        return f'<details class="journey-backlinks"><summary>Cenas relacionadas na Jornada</summary><ul>{links}</ul></details>'

    def version_menu(self, route, *, compact=False):
        return self.registry.menu(self, route, compact=compact) if self.registry else ""

    def is_classic(self, route):
        flow = self.flow_management
        return (self.map_page is not None and route not in (self.index, self.map_page)
                and not (flow and route.is_relative_to(flow.index.parent)))

    def page(self, route, title, body, ancestors=(), identifier="", states=(), scripts=(), stylesheets=(), header=None):
        if route in self.files:
            raise ProcessInputError(f"Rota repetida: {route}")
        classic = self.is_classic(route)
        classic_version = self.version_menu(route, compact=True) if classic else ""
        if route != self.index and not classic:
            body = self.version_menu(route) + body
        if classic:
            ancestors = tuple((name, self.document_index if target == self.index else target)
                              for name, target in ancestors)
        if self.flow_management and "flow-management.css" not in stylesheets:
            stylesheets = (*stylesheets, "flow-management.css")
        if classic:
            scripts = (*scripts, "classic.js")
            stylesheets = (*stylesheets, "classic.css")
        markup = page_html(
            route, self.index, self.process, title, body, ancestors, identifier,
            states or (label(self.process["estado"], PROCESS_STATES),),
            navigation=self.navigation, stylesheets=("reader.css", "artifact-conditions.css", *stylesheets), scripts=("process-reading.js", "artifact-conditions.js", *scripts),
            header=header, map_return=self.map_page is not None and route != self.index,
            classic_index=self.document_index if classic else None,
            classic_navigation=process_index(self, route) if classic else "",
            classic_version=classic_version,
        )
        self.files[route] = contain_links(self, route, markup) if classic else markup

    def search_form(self, page, *, filters=False):
        kinds = ("Seção", "Trecho", "Atividade", "Artefato", "Papel", "Glossário") + (("Habilitador",) if self.enablers else ()) + (("Guia",) if self.guides else ())
        if self.flow_management:
            kinds += (self.flow_management.data["title"],)
            if any(row.get("itemType") == "ticket" for row in self.flow_management.entities.values()):
                kinds += ("Ticket",)
        options = "".join(f"<option>{escape(kind)}</option>" for kind in kinds)
        select = (
            '<div class="search-filter"><label for="kind">Tipo de resultado</label>'
            f'<select id="kind" name="tipo"><option value="">Todos</option>{options}</select></div>'
            if filters else ""
        )
        return f"""
<form class="search-form" action="{href(page, self.search)}" role="search">
  <div class="search-field"><label for="query">Buscar no processo</label>
  <input id="query" name="q" type="search" placeholder="Atividade, artefato, papel, guia ou termo"></div>
  {select}
  <button class="theme-button" type="submit">Buscar</button>
</form>"""

    def block_target(self, key):
        return self.section_pages[self.blocks[key]["secao_id"]]

    def block_link(self, page, key):
        if page in (self.exports.markdown, self.exports.view):
            return "#" + quote(key, safe="")
        return fragment(page, self.block_target(key), key)

    def activity_link(self, page, identifier):
        name = f'{identifier} · {self.activities[identifier]["nome"]}'
        if identifier in self.activity_index:
            section_id, heading_id = self.activity_index[identifier]
            return f'<a href="{fragment(page, self.section_pages[section_id], heading_id)}">{escape(name)}</a>'
        return escape(name)

    def exception_link(self, page, rule):
        activity = rule["atividade_id"]
        section_id, _ = self.activity_index[activity]
        target = fragment(page, self.section_pages[section_id], rule["id"])
        return f'<a href="{target}">{escape(self.activities[activity]["nome"])}</a>'

    def exception_details(self, page, activity_id, *, prefix=""):
        items = []
        for rule in self.exceptions_by_activity.get(activity_id, ()):
            artifact = self.artifacts[rule["artefato_id"]]
            action = self.operations[rule["operacao"]]["nome"]
            roles = " · ".join(
                f'{linked(page, self.role_pages[row["papel_id"]], self.roles[row["papel_id"]]["nome"])} '
                f'({escape(LABELS.get(row["tipo"], label(row["tipo"], {})))})'
                for row in rule["responsabilidades"])
            targets = " · ".join(self.activity_link(page, target) for target in rule["retornos"])
            returns = f'<p><strong>Encaminhamento</strong> {targets}</p>' if targets else ""
            art_link = linked(page, self.artifact_pages[artifact["id"]], artifact["nome"])
            items.append(f'<li id="{escape(prefix + rule["id"], quote=True)}"><strong>{art_link} · {escape(action)}</strong>'
                         f'<p>{escape(rule["contexto"])}</p><p><strong>Quando</strong> {escape(rule["gatilho"])}</p>'
                         f'<p><strong>Papéis</strong> {roles}</p>'
                         f'<p><strong>Evidência</strong> {escape(rule["evidencia"])}</p>{returns}</li>')
        return '<ul class="exception-rules">' + "".join(items) + '</ul>' if items else ""

    def flow_html(self, page, activity, *, heading=True, artifact_ids=None, result_text=False, input_text=False, context_text=False, secondary_ids=()):
        rows = []
        keys = ([row["artefato_id"] for row in ordered_activity_artifacts(activity, self.artifacts, self.operations)]
                if artifact_ids is None else artifact_ids)
        keys = list(dict.fromkeys([*keys, *secondary_ids]))
        for key in keys:
            artifact = self.artifacts[key]
            if result_text or input_text or context_text:
                link = href(page, self.artifact_pages[key])
                kind = artifact.get("tipo_visual", "outro")
                kind = kind if kind in KINDS else "outro"
                actions = artifact_action_details(artifact, activity["id"], self.operations)
                creation = not (input_text or context_text) and any(item["tone"] == "created" for item in actions)
                essential = self.experience.get("essentialOnly", False)
                if essential:
                    # Keep the card clean; expose formal contextual operations on demand.
                    # The formal fiche retains the complete explanation.
                    context = (artifact_input_context(artifact, activity["id"], self.operations)
                               if input_text or context_text else artifact_result_context(
                                   actions, include_consulted=self.experience.get("essentialResultReuse", False)))
                    badges = ""
                elif context_text:
                    context = artifact_input_context(artifact, activity["id"], self.operations)
                    badges = ""
                elif input_text:
                    context = artifact_input_context(artifact, activity["id"], self.operations)
                    badges = artifact_action_badges(artifact, activity["id"], self.operations, input_text=True, compact=True,
                                                    essential_only=self.experience.get("essentialOnly", False))
                else:
                    context = artifact_result_context([item for item in actions if item["tone"] == "created"]
                                                      if self.experience.get("essentialOnly") else actions)
                    badges = ""
                operations = f'<span class="artifact-actions">{badges}</span>' if badges else ""
                link_class = "artifact-context-link" if context_text else "artifact-input-link" if input_text else "artifact-result-link"
                rows.append((key,
                    f'<li class="compact-badge kind-{kind}{" is-filled" if essential else " is-created" if creation else ""}"><span class="artifact-row-content">'
                    f'<a class="{link_class}" href="{link}"{context}>'
                    f'{artifact_icon(artifact)}<span>{escape(artifact["nome"])}</span></a>'
                    f'{operations}</span></li>'))
                continue
            badges = artifact_action_badges(artifact, activity["id"], self.operations)
            rows.append((key,
                f'<li>{artifact_icon(artifact)}<span class="artifact-row-content">'
                f'{linked(page, self.artifact_pages[key], artifact["nome"])}'
                f'<span class="artifact-actions">{badges}</span></span></li>'
            ))
        if not rows:
            return ""
        title = '<h4 class="artifact-heading">Artefatos</h4>' if heading else ""
        def wrap(items):
            return '<ul class="flow-list artifact-flow">' + "".join(items) + "</ul>"
        if secondary_ids:
            from tools.process_studio.relevance import inline_disclosure
            body = inline_disclosure(rows, secondary_ids, wrap, tag="li",
                                     kind="inputs" if input_text else "results",
                                     label="entradas" if input_text else "saídas")
        elif page == self.index and artifact_ids is None:
            from tools.process_studio.relevance import disclosure
            body = disclosure(self, activity["id"], "artifacts", rows, wrap)
        else:
            body = wrap([markup for _, markup in rows])
        return title + body + ("" if result_text or input_text or context_text else artifact_condition_legend(body))

    def activity_artifact_guidance(self, activity_id):
        """Preserve the complete normal-flow guidance in the classic document."""
        if not self.experience.get("essentialOnly"):
            return ""
        items = []
        activity = self.activities[activity_id]
        for flow in activity.get("fluxo_artefatos", ()):
            artifact = self.artifacts[flow["artefato_id"]]
            for action in artifact_action_details(artifact, activity_id, self.operations):
                for condition in action["conditions"]:
                    if condition["flow"] != "normal":
                        continue
                    operation = {"consulted": "Consultar", **RESULT_ACTION_LABELS}.get(action["tone"], action["label"])
                    context = condition["context"]
                    qualifier = condition["condition"]
                    if qualifier == "Sempre no escopo da atividade.":
                        qualifier = ""
                    if condition["conditional"]:
                        qualifier = f"Quando aplicável: {qualifier}" if qualifier else "Quando aplicável."
                    text = " ".join(part for part in (context, qualifier) if part)
                    items.append(f'<li><strong>{escape(artifact["nome"])} — {escape(operation)}</strong>: {escape(text)}</li>')
        if not items:
            return ""
        return '<section class="activity-artifact-guidance"><h5>Operações e condições dos artefatos</h5><ul>' + "".join(dict.fromkeys(items)) + '</ul></section>'

    def activity_parts(self, block_ids):
        """Separate narrative, applicability, AI guidance and artifact references."""
        narrative, applicability, assisted, flows = [], [], [], []
        for key in block_ids:
            block = self.blocks[key]
            text = fold(block.get("texto", "").strip())
            if block.get("modo") == "fluxo_subatividade":
                flows.append(key)
            elif text.startswith("aplicabilidade:"):
                applicability.append(key)
            elif key in self.enabler_ai_blocks:
                assisted.append(key)
            else:
                narrative.append(key)
        return narrative, applicability, assisted, flows

    def activity_block_order(self, block_ids):
        """Keep the description together, then context, then artifacts."""
        ids = list(block_ids)
        narrative, applicability, assisted, flows = self.activity_parts(ids)
        return narrative + applicability + assisted + flows if flows else ids

    def render_blocks(self, page, block_ids, *, id_prefix="", include_enablers=True):
        """Present consecutive execution paragraphs as a real list, preserving anchors."""
        output, items, enabler_items = [], [], []

        def flush():
            if items:
                output.append('<ul class="activity-description">' + "".join(items) + "</ul>")
                items.clear()

        for key in block_ids:
            markup = self.block_html(page, key, id_prefix=id_prefix)
            if key in self.enabler_ai_blocks:
                flush()
                enabler_items.append(markup)
            elif key in self.activity_detail_ids:
                items.append(f"<li>{markup}</li>")
            else:
                flush()
                output.append(markup)
            if include_enablers and key in self.enabler_after:
                flush()
                target, macro = self.enabler_after[key]
                if not (macro and (page == self.index or self.show_responsibility_badges)):
                    exclude = tuple(k for k, entry in self.enabler_guidance.get(target, {}).items() if entry.get("blocos")) if not macro else ()
                    content = guidance_html(self, page, target, exclude=exclude,
                                            macro=macro, prefix=id_prefix)
                    output.append(guidance_group("".join(enabler_items) + content, level=3 if macro else 4))
                    enabler_items.clear()
            if key in self.guide_after and page != self.index and not id_prefix:
                flush()
                ctx = self.guide_after[key]
                if not (self.show_responsibility_badges and ctx in self.macros):
                    output.append(guide_context(self, page, ctx, level=3 if ctx in self.macros else 4))
        if enabler_items:
            output.append(guidance_group("".join(enabler_items)))
        flush()
        return "".join(output)

    def section_block_order(self, row):
        ids = list(row["bloco_ids"])
        macro = self.macro_index.get(row.get("macroatividade_id"), {})
        for activity in macro.get("subatividades", []):
            original = list(activity.get("conteudo_bloco_ids", []))
            # Only reorder within a contiguous, declared activity; never move unrelated blocks.
            if original and original[0] in ids:
                start = ids.index(original[0])
                if ids[start:start + len(original)] == original:
                    ids[start:start + len(original)] = self.activity_block_order(original)
        return ids

    def macro_roles(self, macro_id):
        macro = self.macros[macro_id]
        activity_ids = {activity["id"] for activity in macro["subatividades"]}
        if "papeis_contextuais" in macro:
            activity_ids.update(row["id"] for row in self.catalog.get("contextos_adicionais", ())
                                if macro_id in row.get("macro_ids", ()))
            contextual = set(macro["papeis_contextuais"])
            return [key for key in self.roles if key not in contextual
                    and activity_ids.intersection(self.role_operations[key])]
        return [key for key in self.roles
                if activity_ids.intersection(self.role_operations[key]) or key in self.context_roles.get(macro_id, {})]

    def reference_html(self, page, block):
        mode = block["modo"]
        reference = block["referencia_catalogo"]
        macro_id = reference.get("macroatividade_id")
        macro = self.macros.get(macro_id, {})
        if mode == "mapa_macroatividades":
            if self.map_page is not None:
                return linked(page, self.map_page, "Abrir mapa ilustrado")
            return record_list(
                card(page, self.section_pages[row["secao_id"]], key, self.macros[key]["nome"])
                for key, row in self.macro_index.items()
            )
        if mode == "fluxo_subatividade":
            return self.flow_html(page, self.activities[reference["atividade_id"]])
        if mode == "fluxo_macro":
            return "".join(
                f'<details><summary>{escape(activity["id"] + " · " + activity["nome"])}</summary>'
                f'{self.flow_html(page, activity, heading=False)}</details>' for activity in macro["subatividades"]
                if activity.get("fluxo_artefatos")
            )
        if mode == "artefatos_macro":
            return '<ul class="flow-list">' + "".join(
                f'<li>{linked(page, self.artifact_pages[key], key + " · " + item["nome"])}</li>'
                for key, item in ordered_macro_artifacts(macro, self.artifacts, self.catalog.get("contextos_adicionais", []), self.operations)
            ) + "</ul>"
        if mode == "responsabilidades_macro":
            return '<ul class="flow-list">' + "".join(
                f'<li>{linked(page, self.role_pages[key], self.roles[key]["nome"])}</li>'
                for key in self.macro_roles(macro_id)
            ) + "</ul>"
        if mode == "catalogo":
            return linked(page, self.artifact_index, "Abrir catálogo de artefatos")
        keys = reference.get("chaves", [reference.get("chave")])
        return "".join(
            f'<details><summary>{escape(title_for(key))}</summary>{data_html(self.catalog[key])}</details>'
            for key in keys
        )

    def annotated_text(self, page, block, text, *, link_terms=True):
        if self.glossary_pattern is None or page == self.glossary or block["secao_id"] == "SEC-36":
            return escape(text)
        pieces = []
        end = 0
        for match in self.glossary_pattern.finditer(text):
            term = self.glossary_terms.get(match[0].casefold())
            if term is None:
                continue
            self.glossary_occurrences[term["id"]].add((block["secao_id"], block["id"]))
            if not link_terms:
                continue
            pieces.append(escape(text[end:match.start()]))
            url = fragment(page, self.glossary, term["id"])
            pieces.append(f'<a class="process-term" href="{url}" data-definition="{escape(self.glossary_definition(term), quote=True)}">{escape(match[0])}</a>')
            end = match.end()
        return escape(text) if not link_terms else "".join(pieces) + escape(text[end:])

    def paragraph_html(self, page, block, *, link_terms=True):
        if not block.get("trechos"):
            return self.annotated_text(page, block, block.get("texto", ""), link_terms=link_terms)
        pieces = []
        for run in block["trechos"]:
            if "imagem_id" in run:
                route, name = self.images[run["imagem_id"]]
                pieces.append(f'<img src="{href(page, route)}" alt="{escape(name)}" loading="lazy">')
                continue
            raw = run.get("texto", "")
            text = escape(raw) if run.get("link") else self.annotated_text(page, block, raw, link_terms=link_terms)
            if run.get("negrito"):
                text = f"<strong>{text}</strong>"
            if link := run.get("link"):
                target = self.block_link(page, link["bloco_destino_id"]) if "bloco_destino_id" in link else escape(link["url"])
                text = f'<a href="{target}">{text}</a>'
            pieces.append(text)
        return "".join(pieces)

    def block_html(self, page, identifier, *, id_prefix="", link_terms=True):
        block = self.blocks[identifier]
        anchor = escape(id_prefix + identifier)
        kind = block["tipo"]
        if identifier in self.enabler_ai_blocks:
            # The authoritative IA block remains searchable and keeps its stable anchor.
            target = self.enabler_ai_blocks[identifier]
            ids = self.enabler_guidance[target]["ai-assisted"]["blocos"]
            extra = method_context(self, page, "ai-assisted", target) if identifier == ids[-1] else ""
            return (f'<section class="enabler-guidance" id="{anchor}"><h4>{title_link(self, page, "ai-assisted")}</h4>'
                    f'<p>{escape(AI_PREFIX.sub("", block["texto"].strip()))}</p>{extra}</section>')
        if kind in ("espaco", "quebra_secao"):
            return f'<span class="empty-block" id="{anchor}"></span>'
        if kind == "tabela":
            rows = [
                "<tr>" + "".join(
                    f'<{tag}{" scope=col" if tag == "th" else ""}>' + "".join(
                        self.block_html(page, child, id_prefix=id_prefix, link_terms=link_terms and tag != "th")
                        for child in cell["bloco_ids"]
                    ) + f"</{tag}>"
                    for cell in row["celulas"]
                ) + "</tr>"
                for row, tag in (
                    (row, "th" if i == 0 and block.get("primeira_linha_cabecalho") else "td")
                    for i, row in enumerate(block["linhas"])
                )
            ]
            head = ""
            if rows and block.get("primeira_linha_cabecalho"):
                head = "<thead>" + rows.pop(0) + "</thead>"
            return (f'<div class="table-scroll" id="{anchor}" role="region" tabindex="0" '
                    f'aria-label="Tabela {anchor}"><table>{head}<tbody>{"".join(rows)}</tbody></table></div>')
        if kind == "referencia_estruturada":
            description = block.get("descricao")
            content = self.reference_html(page, block)
            if block["modo"] == "fluxo_subatividade":
                activity_id = block["referencia_catalogo"]["atividade_id"]
                if page != self.index:
                    rules = self.exception_details(page, activity_id)
                    if rules:
                        content += '<h4>Regras de exceção</h4>' + rules
                if description == f"Fluxo informacional e condições aprovados para {activity_id}.":
                    description = None
                if not description and not content:
                    return f'<span id="{anchor}"></span>'
            css_class = "activity-artifacts" if block["modo"] == "fluxo_subatividade" else "structured"
            return (f'<section id="{anchor}" class="{css_class}">'
                    f'{paragraph(description)}{content}</section>')
        tag = HEADING_TAGS.get(block.get("estilo"), "p")
        body = f'<{tag} id="{anchor}">{self.paragraph_html(page, block, link_terms=link_terms and tag == "p")}</{tag}>'
        activity = self.activity_anchors.get(identifier)
        return body + self.journey_backlinks(page, self.journey_activities.get(activity))

    def index_body(self, page=None):
        page = page or self.index
        opening = "".join(
            f'<span id="{escape(key)}"></span>' if self.blocks[key].get("estilo") == "Title"
            else self.block_html(page, key)
            for key in self.structure["abertura"]["bloco_ids"]
        )
        assigned = set()
        groups = []
        for group in self.structure["navegacao"]:
            assigned.update(group["secao_ids"])
            groups.append((group["titulo"], group["secao_ids"]))
        if ungrouped := [key for key in self.sections if key not in assigned]:
            groups.append(("Outras seções", ungrouped))
        exports = '<p>' + linked(page, self.exports.view, "Visualizar e baixar documentação") + '</p>'
        if page == self.document_index and self.map_page is not None:
            # The classic index is a directory, not a second copy of every catalogue.
            # Keep the formal opening anchors but give each resource one destination.
            macro_ids = [self.macro_index[k]["secao_id"] for k in self.macros if k in self.macro_index]
            directory = section("Processo", '<p>' + linked(page, self.overview, "Consultar fluxo operacional completo") + '</p>'
                + '<ul class="directory-grid">' + "".join(
                    card(page, self.section_pages[k], k, self.sections[k]["titulo"]) for k in macro_ids
                ) + '</ul>')
            references = []
            for title, keys in groups:
                remaining = [k for k in keys if k not in macro_ids and k not in ("SEC-12", "SEC-36")]
                if not remaining:
                    continue
                # Canonical routes for the catalogue and glossary; legacy source
                # sections remain available from those destinations and exports.
                references.append('<details><summary>' + escape(title) + '</summary><ul class="directory-grid">'
                    + "".join(card(page, self.section_pages[k], k, self.sections[k]["titulo"])
                              for k in remaining) + '</ul></details>')
            resources = "".join(f'<li>{linked(page, target, title)}</li>'
                                for title, target in self.navigation
                                if title not in ("Índice", "Buscar", "Jornadas"))
            exports = section("Exportar documentação", '<ul><li>'
                + linked(page, self.exports.view, "Visualizar documentação completa")
                + f'</li><li><a href="{href(page, self.exports.markdown)}" download>Baixar Markdown</a></li>'
                + f'<li><a href="{href(page, self.exports.archive)}" download>Baixar pacote completo (ZIP)</a></li>'
                + (f'<li><a href="{href(page, self.exports.bpmn)}" download>Baixar BPMN</a></li>' if self.exports.diagram else '')
                + '</ul>')
            return (self.search_form(page) + opening + directory
                    + section("Catálogos e referências", '<ul class="directory-grid">' + resources + '</ul>')
                    + section("Diretrizes e documentação de referência", "".join(references)) + exports)
        pillars = section("Habilitadores estratégicos", catalog_html(self, page)) if self.enablers else ""
        guides = section("Guias e técnicas", linked(page, self.guide_index, "Explorar catálogo de guias")) if self.guides else ""
        return self.search_form(page) + opening + pillars + guides + exports + "".join(
            section(title, '<ul class="directory-grid">' + "".join(
                card(page, self.section_pages[key], key, self.sections[key]["titulo"]) for key in keys
            ) + "</ul>") for title, keys in groups if keys
        )

    def authoring_records(self):
        return {(r["section"],r["id"]):r for r in self.catalog.get("registros_autoria", ())}

    def authoring_associations(self, route, target):
        """Contextual references not otherwise presented by the native reader."""
        rows = self.authoring_records()
        parts = []
        for association in self.catalog.get("associacoes_autoria", ()):
            if association["targetId"] != target:
                continue
            for link in association.get("links", ()):
                key = (link["section"], link["recordId"])
                if link["section"] == "flowEntities" or key not in rows:
                    continue
                record=rows[key]
                anchor="autoria-"+segment(key[0])+"-"+segment(key[1])
                url=href(route,self.overview.with_name("modelagem.html"))+"#"+anchor
                parts.append(f'<li><a href="{escape(url,quote=True)}">{escape(record["name"])}</a>'
                             + (f' — {escape(link["description"])}' if link.get("description") else "")+'</li>')
            catalogs = {"roles": (self.roles,self.role_pages), "artifacts": (self.artifacts,self.artifact_pages), "guides": (self.guides,self.guide_pages)}
            for note in association.get("notes", ()):
                if note["kind"] not in catalogs or not note.get("description"):
                    continue
                records,pages=catalogs[note["kind"]]
                key=note["entityId"]
                if key in records and key in pages:
                    name=records[key].get("nome",records[key].get("title",key))
                    parts.append(f'<li>{linked(route,pages[key],name)} — {escape(note["description"])}</li>')
        return '<details class="authoring-context"><summary>Associações complementares</summary><ul>'+"".join(parts)+'</ul></details>' if parts else ""

    def authoring_body(self):
        labels={"glossary":"Glossário","playbooks":"Playbooks","guidelines":"Diretrizes","risks":"Riscos","opportunities":"Oportunidades","indicators":"Indicadores","criteria":"Critérios de prontidão e conclusão","policies":"Políticas","principles":"Princípios","templates":"Templates","references":"Referências","flowPolicies":"Gestão do fluxo","macroPresentation":"Apresentação das macroatividades","mapSettings":"Apresentação do mapa","activityDetails":"Propriedades formais","flowGroups":"Grupos de fluxo","flowRelations":"Relações de fluxo","flowReferences":"Referências de fluxo"}
        groups=defaultdict(list)
        for (kind,key), record in self.authoring_records().items():
            anchor="autoria-"+segment(kind)+"-"+segment(key)
            fields=data_html(record["fields"])
            groups[kind].append(f'<details id="{escape(anchor,quote=True)}"><summary>{escape(record["name"])}</summary>{fields}</details>')
        return "".join(section(labels.get(key,title_for(key)), "".join(values)) for key,values in groups.items())

    def document_body(self, route, row):
        ids = self.section_block_order(row)
        macro_index = self.macro_index.get(row.get("macroatividade_id"), {})
        if self.show_responsibility_badges and macro_index:
            # The interactive reader and classic macro document both avoid a
            # second inventory. Preserve deep-link anchors, prose and the source export.
            modes = {"fluxo_macro", "artefatos_macro", "responsabilidades_macro"}
            omit = set()
            aliases_ids = []
            def preserve_anchor(identifier):
                if identifier in omit:
                    return
                omit.add(identifier)
                aliases_ids.append(identifier)
                block = self.blocks[identifier]
                if block.get("tipo") == "tabela":
                    for line in block["linhas"]:
                        for cell in line["celulas"]:
                            for child in cell["bloco_ids"]:
                                preserve_anchor(child)

            # The source also contains legacy role tables beside the structured
            # references. Omit those repeated inventories but keep policy prose.
            groups = []
            for identifier in ids:
                block = self.blocks[identifier]
                if block.get("estilo") == "Heading2":
                    groups.append([identifier])
                elif groups:
                    groups[-1].append(identifier)
            for group in groups:
                if not any(self.blocks[identifier].get("modo") in modes for identifier in group):
                    continue
                preserve_anchor(group[0])
                for identifier in group[1:]:
                    block = self.blocks[identifier]
                    if (block.get("modo") in modes or block.get("tipo") == "tabela"
                            or block.get("texto", "").startswith("Os perfis e papéis abaixo")):
                        preserve_anchor(identifier)
            aliases = "".join(f'<span id="{escape(identifier, quote=True)}" class="empty-block"></span>'
                              for identifier in aliases_ids)
            chunks, pending = [], []
            for identifier in ids:
                if identifier in omit:
                    if pending:
                        chunks.append(macro_blocks(self, route, pending, macro_index))
                        pending = []
                    # Aliases are placed at the activity index, not at an empty inventory.
                    continue
                elif self.blocks[identifier].get("estilo") == "Heading1":
                    if pending:
                        chunks.append(macro_blocks(self, route, pending, macro_index))
                        pending = []
                    chunks.append(f'<span id="{escape(identifier, quote=True)}" class="empty-block"></span>')
                else:
                    pending.append(identifier)
            if pending:
                chunks.append(macro_blocks(self, route, pending, macro_index))
            body = "".join(chunks)
        else:
            aliases = ""
            body = self.render_blocks(route, ids)
        activities = macro_index.get("subatividades", [])
        links = "".join(
            f'<li>{self.activity_link(route, activity["atividade_id"])}</li>' for activity in activities
        )
        toc = section("Atividades nesta seção", f"<ul>{links}</ul>") if links else ""
        if macro_index and self.map_page is not None:
            bpmn = linked(route, self.overview, "Ver BPMN de macroatividades")
            toc = '<p>' + bpmn + '</p>' if self.is_classic(route) else '<p>' + bpmn + '</p>' + toc
        flow = flow_context(self, route, row["macroatividade_id"]) if macro_index else ""
        flow += flow_backlinks(self, route, "section", row["id"])
        extra = self.authoring_associations(route, row["macroatividade_id"]) if macro_index else ""
        if macro_index and not self.show_responsibility_badges:
            for activity in activities:
                aid=activity["atividade_id"]
                if content:=self.authoring_associations(route,aid):
                    extra += '<div class="authoring-activity"><p>'+self.activity_link(route,aid)+'</p>'+content+'</div>'
        return aliases + toc + f'<article class="panel document">{body}{flow}{extra}</article>' 

    def glossary_definition(self, term):
        text = self.blocks[term["bloco_id"]].get("texto", "")
        return text.removeprefix(term["termo"] + " — ")

    def glossary_enabler_link(self, page, term):
        names = self.presentation.get("glossaryLinks", {})
        key = names.get(term["termo"])
        return f'<p>{title_link(self, page, key)} · Ver aplicação no processo</p>' if key in self.enablers else ""

    def glossary_backlinks(self, term):
        items = []
        for section_id, block_id in sorted(self.glossary_occurrences[term["id"]]):
            title = self.sections.get(section_id, {}).get("titulo", self.process["nome"])
            url = self.block_link(self.glossary, block_id)
            items.append(f'<li><a href="{url}">{escape(title)} · {escape(block_id)}</a></li>')
        return f'<details><summary>Ocorrências no processo ({len(items)})</summary><ul>{"".join(items)}</ul></details>' if items else ""

    def glossary_body(self):
        groups = defaultdict(list)
        for term in sorted(self.semantic.get("glossario", []), key=lambda row: fold(row["termo"])):
            groups[fold(term["termo"])[0].upper()].append(term)
        alphabet = " ".join(f'<a href="#letra-{quote(letter, safe="")}">{escape(letter)}</a>' for letter in groups)
        panels = []
        for letter, terms in groups.items():
            entries = "".join(
                f'<dt id="{escape(row["id"])}"><a class="term-anchor" href="#{quote(row["id"], safe="")}">'
                f'{escape(row["termo"])}</a></dt><dd>{escape(self.glossary_definition(row))}'
                f' <a class="source-link" href="{self.block_link(self.glossary, row["bloco_id"])}">Ver na seção</a>{self.glossary_enabler_link(self.glossary, row)}{self.glossary_backlinks(row)}</dd>'
                for row in terms
            )
            panels.append(f'<section class="panel glossary-group" id="letra-{escape(letter)}">'
                          f'<h2>{escape(letter)}</h2><dl>{entries}</dl></section>')
        return f'<nav class="alphabet" aria-label="Índice de letras">{alphabet}</nav>' + "".join(panels)

    def catalog_body(self, route=None):
        route = route or self.artifact_index
        categories = by_id(self.catalog.get("categorias", []))
        groups = defaultdict(list)
        for key, artifact in self.artifacts.items():
            groups[artifact.get("categoria_id")].append(card(
                route, self.artifact_pages[key], key, artifact["nome"],
                artifact.get("finalidade", ""), artifact.get("tipo", ""), icon=artifact_icon(artifact),
            ))
        return "".join(
            section(categories.get(category, {}).get("nome", "Artefatos"),
                    '<ul class="directory-grid">' + "".join(rows) + "</ul>")
            for category, rows in groups.items()
        )

    def result_responsibilities(self, role_id, activity_id, artifact_id, *, input_only=False):
        """Exact, formal result assignments for all three reading perspectives."""
        codes = {"U", "V"} if input_only else RESULT_OPERATIONS
        names = {self.operations.get(code, {}).get("nome", code) for code in codes}
        groups = self.role_badges.get(role_id, {}).get(activity_id, {}).get(artifact_id, {})
        return {
            kind: [row for row in rows if row["operation"] in names]
            for kind, rows in groups.items()
            if (kind == "executa" or kind in DECISION_TYPES)
            and any(row["operation"] in names for row in rows)
        }

    @staticmethod
    def profile_disclosure(title, body):
        return (f'<details class="focus-profile-disclosure"><summary>{escape(title)}</summary>'
                f'<div>{body}</div></details>') if body else ""

    def profile_operations(self, groups, subject, *, input_text=False):
        # Group by exact operation and responsibility, not the artifact's aggregate operations.
        controls = []
        for kind, rows in groups.items():
            operations = dict.fromkeys(row["operation"] for row in rows)
            responsibility = LABELS.get(kind, kind.replace("_", " ").capitalize())
            for operation in operations:
                details = [{**row, "responsibility": responsibility} for row in rows
                           if row["operation"] == operation]
                payload = escape(json.dumps(details, ensure_ascii=False), quote=True)
                name = operation if kind == "executa" else f"{operation} ({responsibility})"
                if input_text and operation == self.operations.get("U", {}).get("nome", "Utilizar"):
                    continue
                aria = escape(f"{name} · {subject}", quote=True)
                controls.append(f'<button type="button" class="focus-profile-operation" '
                                f'data-responsibility="{payload}" aria-label="{aria}">{escape(name)}</button>')
        return ('<span class="focus-profile-operations">' +
                '<span aria-hidden="true"> · </span>'.join(controls) + '</span>') if controls else ""

    def profile_badge_context(self, groups):
        return badge_context([{**row, "responsibility": LABELS.get(kind, kind)}
                              for kind, rows in groups.items() for row in rows])

    def artifact_result_activities(self, route, artifact, *, input_only=False, grouped=False):
        rows = []
        phase_rows = defaultdict(list)
        key = artifact["id"]
        for aid in dict.fromkeys(i["atividade_id"] for i in artifact.get("interacoes", [])):
            focus = self.focus_activity(aid)
            eligible = focus["inputs"] if input_only else focus["results"] + focus["other_results"]
            if key not in eligible:
                continue
            actions = artifact_action_badges(artifact, aid, self.operations,
                                             result_text=not input_only, input_text=input_only)
            if not actions:
                continue
            macro = next((m for m, row in self.macro_index.items()
                          if any(a["atividade_id"] == aid for a in row["subatividades"])), None)
            assignments = []
            for rid in self.roles:
                groups = self.result_responsibilities(rid, aid, key, input_only=input_only)
                if not groups:
                    continue
                role = self.roles[rid]["nome"]
                # For the artifact fiche, the role link opens the same role profile
                # when inside the map reader, and its formal page otherwise.
                context = f' data-role-macro="{escape(macro, quote=True)}"' if macro else ""
                if input_only:
                    context += self.profile_badge_context(groups)
                badge = (f'<a class="focus-profile-badge" data-map-role="{escape(rid, quote=True)}" '
                         f'data-role-activity="{escape(aid, quote=True)}"{context} '
                         f'href="{href(route, self.role_pages[rid])}">{self.role_portrait(route, rid)}'
                         f'<span>{escape(role)}</span></a>')
                assignments.append(f'<li class="compact-badge">{badge}{self.profile_operations(groups, role, input_text=input_only)}</li>')
            detail = ('<ul class="focus-profile-results">' + "".join(assignments) + '</ul>') if assignments else (
                f'<p class="focus-profile-empty">Responsável não especificado na operação.</p>'
                f'<span class="artifact-actions">{actions}</span>')
            attribute = "data-input-activity" if input_only else "data-result-activity"
            row = (f'<li class="artifact-profile-activity focus-profile-activity" {attribute}="{escape(aid, quote=True)}">'
                   f'{self.activity_link(route, aid)}{detail}</li>')
            rows.append(row)
            if grouped:
                phase_rows[macro].append(row)
        if grouped and rows:
            return "".join(
                f'<section class="artifact-fiche-phase"><h4>{escape(self.macros[macro]["nome"] if macro in self.macros else "Outras atividades")}</h4>'
                f'<ul class="focus-profile-activities">{"".join(group)}</ul></section>'
                for macro, group in phase_rows.items())
        return '<ul class="focus-profile-activities">' + "".join(rows) + '</ul>' if rows else (
            "" if input_only else '<p class="focus-profile-empty">Sem atividade de geração ou transformação prevista.</p>')

    def artifact_content(self, route, key, artifact, *, in_dialog=False):
        mapping = self.flow_management.artifact_mapping_html(route, key) if self.flow_management else ""
        formal_name = artifact.get("nome_formal")
        provenance = paragraph(f"Nome na versão formal publicada: {formal_name}.") if formal_name else ""
        back = href(route, self.artifact_index) if not in_dialog else None
        activity_ids = dict.fromkeys(item["atividade_id"] for item in artifact.get("interacoes", []))
        activities = "".join(
            f'<li class="artifact-profile-activity">{self.activity_link(route, item)}'
            f'<div class="artifact-actions">{artifact_action_badges(artifact, item, self.operations)}</div></li>'
            for item in activity_ids)

        related = "".join(
            f'<li>{linked(route, self.artifact_pages[item["artefato_id"]], self.artifacts[item["artefato_id"]]["nome"])}'
            f' — {escape(item["relacao"])}</li>' for item in artifact.get("relacionamentos", [])
            if item["artefato_id"] in self.artifact_pages
        )
        exceptional = "".join(
            f'<li>{self.exception_link(route, rule)} · {escape(self.operations[rule["operacao"]]["nome"])}</li>'
            for rule in self.exceptions_by_artifact.get(key, ()))
        guides = guide_links_html(self, route, [g for g, row in self.guides.items() if key in row.get("artifactIds", [])])
        if self.show_responsibility_badges:
            role_rows = "".join(
                f'<li>{linked(route, self.role_pages[item["papel_id"]], self.roles[item["papel_id"]]["nome"])}'
                f' — {escape(item["contribuicao"])}</li>' for item in artifact.get("papeis", []))
            def items(values):
                return f"<ul>{values}</ul>" if values else ""
            if in_dialog:
                def fiche_section(title, content):
                    return (f'<section class="artifact-fiche-section"><h3>{escape(title)}</h3>'
                            f'{content}</section>') if content else ""

                general = (
                    fiche_section("Conteúdo mínimo", text_list(artifact.get("conteudo_minimo", [])))
                    + fiche_section("Critérios de suficiência", text_list(artifact.get("criterios_suficiencia", [])))
                    + self.profile_disclosure("Aplicabilidade", paragraph(artifact.get("aplicabilidade")))
                    + self.profile_disclosure("Representação na fonte formal" if mapping else "Representação",
                                              paragraph(artifact.get("representacoes")))
                    + mapping + provenance
                )
                process = (
                    fiche_section("Onde é gerado ou transformado", self.artifact_result_activities(route, artifact, grouped=True))
                    + fiche_section("Onde é entrada", self.artifact_result_activities(route, artifact, input_only=True, grouped=True))
                    + self.profile_disclosure("Vínculos e participações completos",
                        items(role_rows) + items(activities) + artifact_condition_legend(activities))
                    + self.profile_disclosure("Regras de exceção", items(exceptional))
                )
                references = (
                    fiche_section("Fonte oficial sugerida", paragraph(artifact.get("fonte_oficial_sugerida", {}).get("orientacao")))
                    + fiche_section("Artefatos relacionados", items(related))
                    + guides + self.journey_backlinks(route, self.journey_artifacts.get(key))
                    + flow_backlinks(self, route, "artifact", key)
                )
                # Only the contextual popup is reorganized. The canonical reader,
                # links, tooltips and formal content retain their existing markup.
                panels = "".join(
                    f'<div class="artifact-fiche-panel" data-artifact-panel="{tab}" data-tab-label="{title}">{content}</div>'
                    for tab, title, content in (("overview", "Visão geral", general),
                                                ("process", "No processo", process),
                                                ("references", "Referências", references))
                    if content)
                return ('<div class="focus-profile artifact-fiche" data-artifact-fiche>'
                        + paragraph(artifact.get("finalidade")) + panels + '</div>')
            more = (
                self.profile_disclosure("Conteúdo mínimo", text_list(artifact.get("conteudo_minimo", [])))
                + self.profile_disclosure("Critérios de suficiência", text_list(artifact.get("criterios_suficiencia", [])))
                + self.profile_disclosure("Aplicabilidade", paragraph(artifact.get("aplicabilidade")))
                + self.profile_disclosure("Representação na fonte formal" if mapping else "Representação", paragraph(artifact.get("representacoes")))
                + self.profile_disclosure("Fonte oficial sugerida", paragraph(artifact.get("fonte_oficial_sugerida", {}).get("orientacao")))
                + self.profile_disclosure("Artefatos relacionados", items(related))
                + self.profile_disclosure("Regras de exceção", items(exceptional))
                + self.profile_disclosure("Guias e técnicas", guides)
                + self.profile_disclosure("Vínculos e participações completos",
                    items(role_rows) + items(activities) + artifact_condition_legend(activities))
                + self.journey_backlinks(route, self.journey_artifacts.get(key))
            )
            body = ('<div class="focus-profile">' + paragraph(artifact.get("finalidade")) + mapping + provenance
                    + section("Onde é gerado ou transformado", self.artifact_result_activities(route, artifact))
                    + section("Onde é entrada", self.artifact_result_activities(route, artifact, input_only=True))
                    + self.profile_disclosure("Mais detalhes", more)
                    + (f'<p><a href="{back}">Voltar ao catálogo</a></p>' if back else "") + '</div>')
        else:
            body = artifact_body(
                artifact, {role_id: role["nome"] for role_id, role in self.roles.items()},
                back, back_label="Voltar ao catálogo",
                linked_roles={role_id: href(route, target) for role_id, target in self.role_pages.items()},
            )
            body += self.journey_backlinks(route, self.journey_artifacts.get(key))
            body += section("Atividades relacionadas", f"<ul>{activities}</ul>" + artifact_condition_legend(activities) if activities else "")
            body += section("Regras de exceção relacionadas", f"<ul>{exceptional}</ul>" if exceptional else "")
            body += section("Artefatos relacionados", f"<ul>{related}</ul>" if related else "")
            body += guides + mapping + provenance
        return body + flow_backlinks(self, route, "artifact", key)

    def artifact_page(self, key, artifact, origin):
        route = self.artifact_pages[key]
        states = tuple(value for value in (
            artifact.get("tipo"), label(artifact.get("status_ficha", ""), ARTIFACT_STATES),
        ) if value)
        self.page(route, artifact["nome"], self.artifact_content(route, key, artifact),
                  (*origin, ("Artefatos", self.artifact_index)), key, states)

    def role_portrait(self, route, key, *, framed=False):
        portraits = []
        for target, name in self.portraits.get(key, ()):
            image = f'<img class="role-portrait" src="{href(route, target)}" alt="{escape(name, quote=True)}" loading="lazy">'
            if framed:
                character = f' data-character="{escape(target.stem, quote=True)}"' if key in self.role_characters else ""
                image = f'<span class="map-role-avatar"{character}>{image}</span>'
            portraits.append(image)
        return "".join(portraits)


    def role_activity_detail(self, route, role_id, activity_id):
        """Show the source context alongside each role's structured operations."""
        if self.show_responsibility_badges:
            rows = []
            for artifact_id, groups in self.role_badges[role_id].get(activity_id, {}).items():
                name = self.artifacts[artifact_id]["nome"]
                title = linked(route, self.artifact_pages[artifact_id], name)
                rows.append(f'<li><strong>{title}</strong>{responsibility_badges(groups, name)}</li>')
            return f'<ul class="role-activity-contexts">{"".join(rows)}</ul>' if rows else ""
        contexts = self.role_activity_contexts[role_id].get(activity_id, {})
        entries = []
        for (artifact_id, context), responsibilities in contexts.items():
            artifact = self.artifacts[artifact_id]
            title = linked(route, self.artifact_pages[artifact_id], artifact["nome"])
            summary = " · ".join(f"{operation} — {kind}" for operation, kind in sorted(responsibilities))
            entries.append(f'<li><strong>{title}</strong>: {escape(context)}'
                           f'<p class="flow-label">{escape(summary)}</p></li>')
        # Keep the original aggregate responsibility, including operations without context.
        covered = set().union(*contexts.values())
        operations = self.role_operations[role_id].get(activity_id, set()) - covered
        summary = " · ".join(f"{operation} — {kind}" for operation, kind in sorted(operations))
        narrative = ('<ul class="role-activity-contexts">' + "".join(entries) + '</ul>') if entries else ""
        return narrative + (f'<p class="flow-label">{escape(summary)}</p>' if summary else "")

    def role_profile_activity_detail(self, route, role_id, activity_id):
        if not self.show_responsibility_badges:
            return self.role_activity_detail(route, role_id, activity_id)
        items = []
        for artifact_id, groups in self.role_badges[role_id].get(activity_id, {}).items():
            artifact = linked(route, self.artifact_pages[artifact_id], self.artifacts[artifact_id]["nome"])
            for kind, rows in groups.items():
                responsibility = LABELS.get(kind, label(kind, {}))
                operations = defaultdict(list)
                for row in rows:
                    description = paragraph(row["description"])
                    context = (f'<p class="map-role-operation-context"><span>Contexto da operação</span>{escape(row["context"])}</p>'
                               if row["context"] else "")
                    condition = (f'<p class="map-role-condition"><strong>Condição</strong> · {escape(row["condition"])}</p>'
                                 if row["condition"] else "")
                    if description or context or condition:
                        operations[row["operation"]].append(f'<div>{description}{context}{condition}</div>')
                    else:
                        operations.setdefault(row["operation"], [])
                for operation, details in operations.items():
                    items.append(f'<li class="map-role-assignment"><div class="map-role-assignment-label">'
                                 f'<strong>{escape(responsibility)} · {escape(operation)}</strong>{artifact}</div>'
                                 f'<div class="map-role-assignment-text">{"".join(details)}</div></li>')
        return f'<ul class="role-activity-contexts">{"".join(items)}</ul>' if items else ""

    def activity_role_details(self, activity_id, role_id):
        """Keep the role's exact participation in the tooltip of its activity link."""
        details = []
        for artifact_id, responsibilities in self.role_badges[role_id].get(activity_id, {}).items():
            artifact_name = self.artifacts[artifact_id]["nome"]
            for kind, rows in responsibilities.items():
                responsibility = LABELS.get(kind, kind.replace("_", " ").capitalize())
                details.extend({**row, "operation": f'{artifact_name} · {row["operation"]}',
                                "responsibility": responsibility} for row in rows)
        return details

    def role_references(self, route, key):
        contributions = "".join(
            f'<li>{linked(route, self.artifact_pages[artifact_id], artifact["nome"])}'
            f'{paragraph(item["contribuicao"])}</li>'
            for artifact_id, artifact in self.artifacts.items() for item in artifact.get("papeis", [])
            if item["papel_id"] == key
        )
        exceptions = "".join(
            f'<li>{self.exception_link(route, rule)} · {escape(self.operations[rule["operacao"]]["nome"])}'
            f' · {linked(route, self.artifact_pages[rule["artefato_id"]], self.artifacts[rule["artefato_id"]]["nome"])}'
            f'<p><strong>{escape(LABELS.get(role["tipo"], label(role["tipo"], {})))}</strong> · '
            f'{escape(rule["contexto"])}</p><p><strong>Condição</strong> · {escape(rule["gatilho"])}</p></li>'
            for rules in self.exceptions_by_activity.values() for rule in rules
            for role in rule["responsabilidades"] if role["papel_id"] == key
        )
        guides = guide_links_html(self, route, [g for g, row in self.guides.items() if key in row.get("roleIds", [])])
        return (
            self.profile_disclosure("Contribuições em artefatos", f"<ul>{contributions}</ul>" if contributions else "")
            + self.profile_disclosure("Participações em exceções", f"<ul>{exceptions}</ul>" if exceptions else "")
            + guides
        )

    def role_page(self, key, role, origin):
        route = self.role_pages[key]
        body, _ = role_profile(self, route, key)
        self.page(route, role["nome"], self.role_portrait(route, key) + body + flow_backlinks(self, route, "role", key),
                  (*origin, ("Papéis", self.role_index)), key,
                  stylesheets=("playbook-library.css",) if self.map_page is not None else ())

    def search_rows(self):
        rows = []
        section_macros = {row["secao_id"]: key for key, row in self.macro_index.items()}
        activity_blocks = {}
        section_topics = {}
        inventory_topics = set()
        for key, macro in self.macro_index.items():
            topic = ""
            for block_id in self.sections[macro["secao_id"]]["bloco_ids"]:
                block = self.blocks[block_id]
                if block.get("estilo") == "Heading2":
                    topic = block.get("texto", "")
                section_topics[block_id] = topic
                if block.get("modo") in {"responsabilidades_macro", "artefatos_macro", "fluxo_macro"}:
                    inventory_topics.add((macro["secao_id"], topic))
            for activity in macro.get("subatividades", ()):
                for block_id in activity.get("conteudo_bloco_ids", ()):
                    activity_blocks[block_id] = activity["atividade_id"]

        def add(kind, identifier, title, text, target, anchor=None, **map_fields):
            url = relpath(target, self.search.parent)
            if anchor is not None:
                url += "#" + quote(anchor, safe="")
            rows.append({"tipo": kind, "id": identifier, "titulo": title, "texto": text, "href": url, "mapa": map_fields})

        def station_fields(section_id):
            key = section_macros.get(section_id)
            return {"estacao": key, "grupo": self.macros[key]["nome"]} if key else {}

        for key, row in self.sections.items():
            fields = station_fields(key)
            if fields:
                macro = self.macro_index[fields["estacao"]]
                fields.update(tipo="Fase", titulo=fields["grupo"], texto=" ".join(
                    self.blocks[block_id].get("texto", "") for block_id in macro.get("objetivo_bloco_ids", ())
                ))
            add("Seção", key, row["titulo"], "", self.section_pages[key], **fields)
        glossary_blocks = {row["bloco_id"] for row in self.semantic.get("glossario", [])}
        for key, block in self.blocks.items():
            if key not in glossary_blocks and block.get("texto"):
                owner = self.sections.get(block["secao_id"], self.process)
                title = owner.get("titulo", self.process["nome"])
                fields = station_fields(block["secao_id"])
                normalized_text = fold(block["texto"]).lstrip()
                if normalized_text.startswith(("apoio ai-assisted", "apoio de ia", "ia:")) or "inteligencia artificial" in fold(title):
                    fields["ia"] = True
                if self.guides and section_topics.get(key, "").strip().casefold() == RELATED_DOCUMENTATION:
                    # The complete document keeps these references and their original anchors.
                    fields = {"titulo": section_topics[key], "tipo": "Trecho"}
                elif self.show_responsibility_badges and (block["secao_id"], section_topics.get(key)) in inventory_topics:
                    # The focused map deliberately omits duplicated inventories; the
                    # original section and its anchors remain available in the reader.
                    fields = {"titulo": section_topics[key], "tipo": "Trecho"}
                elif "estacao" in fields:
                    fields["bloco"] = key
                    if activity := activity_blocks.get(key):
                        fields.update(atividade=activity, tipo="Atividade", titulo=self.activities[activity]["nome"])
                    elif topic := section_topics.get(key):
                        normalized = fold(topic)
                        category = "Critério" if normalized.startswith("criterios") else (
                            "Regra" if "regra" in normalized or "riscos e controles" in normalized else "Trecho")
                        fields.update(titulo=topic, tipo=category)
                add("Trecho", key, title, block["texto"], self.block_target(key), key, **fields)
        for key, (section_id, heading) in self.activity_index.items():
            row = self.activities[key]
            activity_text = " ".join([row.get("resultado_esperado", ""),
                                      *(entry["texto"] for entry in self.enabler_gains.get(key, {}).values())])
            add("Atividade", key, row["nome"], activity_text, self.section_pages[section_id], heading,
                atividade=key, **station_fields(section_id))
            for rule in self.exceptions_by_activity.get(key, ()):
                artifact = self.artifacts[rule["artefato_id"]]["nome"]
                text = " ".join(rule[field] for field in ("contexto", "gatilho", "evidencia"))
                add("Regra", rule["id"], f"{artifact} · {row['nome']}", text,
                    self.section_pages[section_id], rule["id"])
        for key, row in self.artifacts.items():
            content = " ".join((row.get("finalidade", ""), row.get("aplicabilidade", ""),
                                *row.get("conteudo_minimo", []), *row.get("criterios_suficiencia", [])))
            if self.flow_management:
                content += " " + self.flow_management.artifact_search_text(key)
            content += " " + row.get("nome_formal", "")
            add("Artefato", key, row["nome"], content, self.artifact_pages[key])
        for key, row in self.roles.items():
            add("Papel", key, row["nome"], "", self.role_pages[key])
        for key, row in self.enablers.items():
            contexts = [ref[key]["texto"] for index in (self.enabler_gains, self.enabler_process_guidance)
                        for ref in index.values() if key in ref]
            add("Habilitador", key, row["nome"], " ".join([row["descricao"], row["proposito"],
                                                          *row["beneficios"], *contexts]), self.enabler_pages[key])
        for key, row in self.enabler_methods.items():
            add("Habilitador", key, row["nome"], " ".join([
                row["descricao"], row["orientacao"], *row.get("palavras_chave", ()),
                *row.get("como_comecar", ()), *row["orientacoes"].values(),
                *(self.activities[target]["nome"] if target in self.activities else self.macros[target]["nome"]
                  for target in row["orientacoes"]),
            ]),
                self.enabler_pages[row["habilitador"]], "method-" + key)
        for key, row in self.guides.items():
            add("Guia", key, row["title"], " ".join([row["summary"], self.guide_categories[row["category"]]["title"],
                *row.get("keywords", []), row["markdown"]]), self.guide_pages[key])
        for term in self.semantic.get("glossario", []):
            add("Glossário", term["id"], term["termo"], self.glossary_definition(term), self.glossary, term["id"],
                tipo="Definição", grupo="Glossário")
        if self.flow_management:
            rows.extend(self.flow_management.search_rows())
        return rows


    def section_order(self):
        ordered = dict.fromkeys(key for group in self.structure["navegacao"] for key in group["secao_ids"])
        return list(dict.fromkeys((*ordered, *self.sections)))

    def section_neighbors(self, route, before, after):
        links = []
        for key, direction in ((before, "← Seção anterior"), (after, "Próxima seção →")):
            if key is not None:
                links.append(f'<a class="section-neighbor" href="{href(route, self.section_pages[key])}">'
                             f'<span>{direction}</span><strong>{escape(self.sections[key]["titulo"])}</strong></a>')
        return f'<nav class="section-neighbors" aria-label="Percorrer seções">{"".join(links)}</nav>' if links else ""

    def map_nodes(self):
        nodes = {}
        for key, macro in self.macros.items():
            row = self.macro_index.get(key)
            description, target = "", None
            if row is not None:
                description = " ".join(
                    self.blocks[block]["texto"] for block in row.get("objetivo_bloco_ids", [])
                    if self.blocks[block].get("texto")
                )
                target = self.section_pages[row["secao_id"]]
            nodes[key] = (macro["nome"], description, target)
        return nodes

    def playbook_body(self, *, relationship_map=False):
        nodes = self.map_nodes()
        layout = self.presentation
        if layout:
            from tools.process_studio.process_map import path_data, number
            for row in layout["coordinates"].values():
                for value in row:
                    number(value, "coordinates", positive=True)
            for value in layout["world"].values():
                number(value, "world", positive=True)
            for start, end, path, both in layout["paths"]:
                path_data(path, "paths")
                if start not in self.macros or end not in self.macros:
                    layout = {}
            if any(self.catalog.get(k) != v for k,v in self.presentation["topology"].items()):
                layout = {}
        labels = station_labels(nodes, titles=self.presentation.get("shortTitles", {}))
        indexed = [key for key in nodes if key in self.macro_index]
        if self.catalog.get("grafo_execucao"):
            from tools.process_studio.execution_graph import layout_execution
            map_projection = layout_execution(self.map_profile, self.catalog, self.presentation.get("projecao_grafo", {}))
        else:
            map_projection = map_layout(self.map_profile, layout=layout)
        relations = map_projection.get("context_relations", ())
        details = {key: phase_detail(self, key, index, len(nodes))
                   + phase_navigation(key, indexed, nodes, relations)
                   for index, key in enumerate(nodes, start=1) if key in self.macro_index}
        if self.runtime_details:
            from tools.process_studio.runtime_fragments import station_fragment
            details = {key: station_fragment(self, key, content) for key, content in details.items()}
        mascot_controls, mascots = mascot_markup(self, map_projection)
        from tools.process_studio.flow_live import markup as flow_live_markup
        flow_controls, flow_layer, flow_dock, flow_dialog = flow_live_markup(self, map_projection)
        body = map_body(self.index, map_projection, nodes, {},
                        playbook_sidebar=sidebar(self, nodes), station_labels=labels, playbook_details=details,
                        playbook_header=sidebar_header(self), mascot_controls=mascot_controls + flow_controls, mascots=mascots + flow_layer,
                        flow_dock=flow_dock,
                        relationship_map=relationship_map)
        if self.enablers:
            status = ('<div class="enabler-map-status" data-enabler-map-status hidden>'
                      '<span data-enabler-map-label role="status"></span>'
                      '<button type="button" class="theme-button" data-enabler-clear>Limpar destaque</button></div>')
            body = body.replace('<div class="map-viewport"', status + '<div class="map-viewport"', 1)
        return ('<div class="playbook-home">' + search_navigation() + body
                + search_dialog(self) + role_dialog(self) + enabler_dialog(self) + artifact_cards(self)
                + flow_dialog + (self.flow_management.templates() if self.flow_management else "")
                + entity_dialog() + glossary_dialog(self) + document_dialog() + '</div>'
                '<div class="playbook-document" id="documentacao">' + self.index_body() + '</div>')

    def render_map(self, origin):
        nodes = self.map_nodes()
        sources = {row["bloco_id"]: self.block_link(self.map_page, row["bloco_id"]) for row in self.map_rules}
        if self.catalog.get("grafo_execucao"):
            from tools.process_studio.execution_graph import layout_execution
            projection = layout_execution(self.map_profile, self.catalog, self.presentation.get("projecao_grafo", {}))
            body = map_body(self.map_page, projection, nodes, sources)
            scripts = ("process-map.js",)
        elif self.main_map_flow is None:
            body = map_body(self.map_page, self.map_profile, nodes, sources)
            scripts = ("process-map.js",)
        else:
            links = {level["id"]: href(self.map_page, self.section_pages[level["secao_id"]])
                     for level in self.semantic.get("flight_levels", [])}
            body = main_flow_body(self.map_page, self.map_profile, nodes, self.main_map_flow,
                                  self.map_rules, sources, links)
            scripts = ()
        self.page(self.map_page, self.map_title, body, origin, scripts=scripts, stylesheets=("process-map.css",))

    def overview_body(self):
        cards = []
        for key, row in self.macro_index.items():
            objectives = " ".join(self.blocks[block].get("texto", "") for block in row.get("objetivo_bloco_ids", []))
            cards.append(card(self.overview, self.section_pages[row["secao_id"]], key, self.macros[key]["nome"], objectives))
        exports = self.exports.figure(self.overview)
        if not exports:
            exports = '<p>' + linked(self.overview, self.exports.view, "Visualizar e baixar documentação") + '</p>'
        from tools.process_studio.process_map import rule_card
        rules = "".join(rule_card(rule, self.block_link(self.overview, rule["bloco_id"])) for rule in self.map_rules)
        graph = self.catalog.get("grafo_execucao", {})
        policies = "".join(f"<li>{escape(t)}</li>" for t in graph.get("politica", {}).values())
        relations = "".join(f'<li>{linked(self.overview, self.section_pages[self.macro_index[r["origem"]]["secao_id"]], self.macros[r["origem"]]["nome"])} → '
                            f'{linked(self.overview, self.section_pages[self.macro_index[r["destino"]]["secao_id"]], self.macros[r["destino"]]["nome"])}'
                            f' — {escape(r["tipo"])}: {escape(r["condicao"])}</li>' for r in graph.get("relacoes", []))
        operational = section("Regras e relações do processo", ("<ul>" + rules + policies + relations + "</ul>") if rules or policies or relations else "")
        if detailed := graph.get("bpmn_detalhado"):
            from tools.process_studio.bpmn import Diagram
            detailed_catalog = {**self.catalog, "grafo_execucao": {**graph, "bpmn": detailed}}
            diagram = Diagram(detailed_catalog, self.macros)
            xml, svg = diagram.render(self.process["nome"])
            xml_path = self.overview.with_name("fluxo-detalhado.bpmn")
            svg_path = self.overview.with_name("fluxo-detalhado.svg")
            self.files[xml_path] = xml
            self.files[svg_path] = svg
            exports += section("Fluxo detalhado das atividades", f'<figure class="process-bpmn"><div class="process-bpmn-scroll"><img src="{href(self.overview, svg_path)}" alt="Fluxo detalhado"></div></figure><p><a href="{href(self.overview, xml_path)}" download>Baixar BPMN detalhado</a></p>')
        if self.authoring_records():
            exports += "<p>"+linked(self.overview,self.overview.with_name("modelagem.html"),"Consultar modelagem complementar")+"</p>"
        return exports + operational + section("Macroatividades", '<ul class="directory-grid">' + "".join(cards) + "</ul>")

    def focus_activity(self, aid):
        return activity_focus(self.activities[aid], self.artifacts, self.roles,
                              self.relevance.get(aid),
                              policy=self.experience.get("activityFocus", {}).get(aid),
                              essential_only=self.experience.get("essentialOnly", False),
                              essential_inputs=self.experience.get("essentialInputs", {}).get(aid))

    def render(self, *, relationship_map=False):
        origin = ((self.process["nome"], self.index),)
        if self.map_page is not None:
            body = self.playbook_body(relationship_map=relationship_map)
            if self.runtime_details:
                from urllib.parse import urlencode
                url = href(self.index, PurePosixPath("explore-2d.html")) + "?" + escape(urlencode({
                    "process": self.process["id"], "version": self.process["versao_proposta"]}), quote=True)
                body = body.replace('<div class="playbook-directory">', '<div class="playbook-directory">'
                                    f'<p><a data-document-navigation href="{url}">Mapa dinâmico (piloto)</a></p>', 1)
            self.page(self.index, self.process["nome"], body,
                      scripts=(("runtime-fragments.js",) if self.runtime_details else ()) + ("process-map.js", "playbook-search.js", "playbook-library.js", "map-mascots.js", "flow-live.js", "playbook-terms.js", "onboarding.js", "process-onboarding.js"),
                      stylesheets=("process-map.css", "playbook.css", "playbook-search.css", "playbook-library.css", "flow-live.css", "onboarding.css"),
                      header=header_for(self))
        else:
            self.page(self.index, self.process["nome"],
                      (relationship_map_link(self.index) if relationship_map else "") + self.index_body())
        if self.document_index != self.index:
            self.page(self.document_index, "Documentação do processo", self.index_body(self.document_index), origin)
        if self.raci_page is not None:
            self.page(self.raci_page, "Matriz RACI", matrix_body(self),
                      (*origin, ("Documentação do processo", self.document_index)),
                      stylesheets=("raci.css",))
        if self.registry:
            self.registry.history(self)
        if self.authoring_records():
            route=self.overview.with_name("modelagem.html")
            self.page(route,"Modelagem complementar",self.authoring_body(),origin)
        self.page(self.overview, "Visão geral", self.overview_body(), origin)
        if self.map_page is not None:
            self.render_map(origin)
        ordered = self.section_order()
        for position, key in enumerate(ordered):
            row = self.sections[key]
            route = self.section_pages[key]
            before = ordered[position - 1] if position else None
            after = ordered[position + 1] if position + 1 < len(ordered) else None
            body = self.document_body(route, row) + self.section_neighbors(route, before, after)
            self.page(route, row["titulo"], body, origin, key)
        self.exports.write(self)
        self.page(self.artifact_index, "Catálogo de artefatos", self.catalog_body()
                  + ('<p>' + linked(self.artifact_index, self.section_pages["SEC-12"], "Referência formal e templates") + '</p>'
                     if "SEC-12" in self.section_pages else ""), origin)
        self.page(self.role_index, "Papéis e responsabilidades", '<ul class="directory-grid">' + "".join(
            card(self.role_index, self.role_pages[key], key, self.roles[key]["nome"])
            for key in sorted(self.roles, key=lambda key: fold(self.roles[key]["nome"]))
        ) + "</ul>", origin)
        self.page(self.glossary, "Glossário", self.glossary_body(), origin)
        if self.enablers:
            self.page(self.enabler_index, "Habilitadores", catalog_html(self, self.enabler_index), origin)
            for key, row in self.enablers.items():
                self.page(self.enabler_pages[key], row["nome"], detail_html(self, self.enabler_pages[key], key) + flow_backlinks(self, self.enabler_pages[key], "enabler", key),
                          (*origin, ("Habilitadores", self.enabler_index)))
        if self.guides:
            self.page(self.guide_index, "Guias e técnicas", guides_catalog(self, self.guide_index), origin)
            for key, row in self.guides.items():
                route = self.guide_pages[key]
                self.page(route, row["title"], guide_detail(self, route, key) + flow_backlinks(self, route, "guide", key),
                          (*origin, ("Guias e técnicas", self.guide_index)))
        if self.flow_management:
            self.flow_management.render(origin)
        for key, artifact in self.artifacts.items():
            self.artifact_page(key, artifact, origin)
        for key, role in self.roles.items():
            self.role_page(key, role, origin)
        search_body = self.search_form(self.search, filters=True) + """
<div id="search-history"></div>\n<p id="search-status" role="status"></p>
<ol id="search-results" class="cards"></ol>
<button type="button" id="more-results" class="theme-button" hidden>Mais resultados</button>
<noscript><p>A busca local requer JavaScript. As páginas e os links do índice continuam disponíveis.</p></noscript>
"""
        self.page(self.search, "Busca", search_body, origin, scripts=("search.js",))
        self.files[self.search.with_name("indice-busca.json")] = json.dumps(
            self.search_rows(), ensure_ascii=False, separators=(",", ":")
        )
        return self.files


    def render_bundle(self, *, relationship_map=False):
        assets = ("reader.css", "artifact-conditions.css", "artifact-conditions.js", "changelog.css", "changelog.js", "search.js", "process-reading.js")
        if self.flow_management:
            assets += ("flow-management.css",)
        if self.raci_page is not None:
            assets += ("raci.css",)
        if self.map_page is not None:
            assets += ("classic.css", "classic.js", "process-map.css", "process-map.js", "map-mascots.js", "flow-live.js", "flow-live.css", "playbook.css",
                       "playbook-search.js", "playbook-search.css",
                       "playbook-library.js", "playbook-library.css", "playbook-terms.js", "process-onboarding.js",
                       "fonts/inter.woff2", "fonts/jetbrains-mono.woff2",
                       "fonts/inter-OFL.txt", "fonts/jetbrains-mono-OFL.txt")
            if self.runtime_details:
                assets += ("runtime-fragments.js",)
            if self.role_characters:
                assets += ("role-team.webp",)
            if self.artifacts:
                assets += ("artifact-gallery.webp",)
        if self.journey_activities:
            assets += ("journey-process-links.js", "journey-artifact-trace.js")
        return self.index, self.render(relationship_map=relationship_map), assets


def render_reader(source, map_profile=None, *, journeys_entry=None):
    model, _ = read_process(source)
    return ProcessReader(model, map_profile, journeys_entry=journeys_entry).render_bundle()


def build_reader(source, output, map_profile=None):
    index, files, assets = render_reader(source, map_profile)
    write_preview(output, files, extra_assets=assets)
    return output / index


def main():
    parser = argparse.ArgumentParser(description="Gera a prévia local da documentação de um processo.")
    parser.add_argument("source", type=Path, help="JSON do processo")
    parser.add_argument("--output", required=True, type=Path, help="novo diretório de saída")
    parser.add_argument("--map-profile", type=Path, help="perfil local do mapa ilustrado")
    args = parser.parse_args()
    try:
        entry = build_reader(args.source, args.output, args.map_profile)
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(1, f"Prévia indisponível: {exc}\n")
    print(entry.resolve())


if __name__ == "__main__":
    main()

