"""Lay out the process catalog and optionally decorate the map with local artwork."""

from collections import defaultdict
from hashlib import sha256
from html import escape
from itertools import product
import json
from math import isfinite
from pathlib import Path, PurePosixPath
import re
from urllib.parse import quote

from tools.process_studio.adapter import (
    array_at, invalid, object_at, reject_constant, text_at, unique_keys,
)
from tools.process_studio.preview import href, paragraph, segment
from tools.process_studio.relationship_graph import PAGE as RELATIONSHIP_MAP_PAGE


PATH_DATA = re.compile(r"[Mm][MmLlHhVvCcSsQqTtAaZz0-9 .,\t\n+\-]*")
COLOR = re.compile(r"#[0-9a-fA-F]{6}")
RIG_MOTIONS = {"gesture", "keys", "sketch"}
EFFECT_MOTIONS = {"lamp", "flame", "trace", "codeLine", "barLight", "scanArc", "led", "radar", "ember"}
SHAPES = {"circle": {"cx", "cy", "r"}, "ellipse": {"cx", "cy", "rx", "ry"}, "path": {"d"}}


def number(value, path, *, positive=False):
    if type(value) not in (int, float) or (type(value) is float and not isfinite(value)) or (positive and value <= 0):
        invalid(path, "número inválido")
    return value


def pair(value, path, *, positive=False):
    values = array_at(value, path)
    if len(values) != 2:
        invalid(path, "esperadas duas coordenadas")
    return tuple(number(v, path, positive=positive) for v in values)


def path_data(value, path):
    if not PATH_DATA.fullmatch(text_at(value, path)):
        invalid(path, "trajetória SVG inválida")


def validate_rig(rig, path, width, height):
    rig = object_at(rig, path)
    pairs = [pair(rig.get("origin"), path + "/origin")]
    polygon = array_at(rig.get("polygon"), path + "/polygon")
    if len(polygon) < 3:
        invalid(path + "/polygon", "recorte exige pelo menos três pontos")
    pairs += [pair(point, path + "/polygon") for point in polygon]
    if any(not (0 <= x <= width and 0 <= y <= height) for x, y in pairs):
        invalid(path, "coordenadas fora da área da ilustração")
    if text_at(rig.get("motion"), path + "/motion") not in RIG_MOTIONS:
        invalid(path + "/motion", "movimento de recorte desconhecido")
    number(rig.get("angle"), path + "/angle")
    number(rig.get("duration"), path + "/duration", positive=True)
    number(rig.get("delay", 0), path + "/delay")


def validate_effect(effect, path):
    effect = object_at(effect, path)
    shape = text_at(effect.get("shape"), path + "/shape")
    if shape not in SHAPES:
        invalid(path + "/shape", "forma não suportada")
    if text_at(effect.get("motion"), path + "/motion") not in EFFECT_MOTIONS:
        invalid(path + "/motion", "efeito desconhecido")
    attrs = object_at(effect.get("attributes"), path + "/attributes")
    required = SHAPES[shape]
    if not required <= attrs.keys() <= required | {"fill", "stroke", "stroke-width"}:
        invalid(path + "/attributes", "atributos incompatíveis com a forma")
    for key, value in attrs.items():
        attr_path = f"{path}/attributes/{key}"
        if key == "d":
            path_data(value, attr_path)
        elif key in ("fill", "stroke"):
            if value != "none" and not COLOR.fullmatch(text_at(value, attr_path)):
                invalid(attr_path, "cor SVG inválida")
        else:
            number(value, attr_path, positive=key in ("r", "rx", "ry", "stroke-width"))
    number(effect.get("delay", 0), path + "/delay")


def read_artwork(source, process_id, macros):
    """Load WebPs and animation data for matching IDs from the legacy profile."""
    profile = object_at(json.loads(
        source.read_text(encoding="utf-8-sig"),
        object_pairs_hook=unique_keys, parse_constant=reject_constant,
    ), "")
    if type(profile.get("schema_version")) is not int or profile["schema_version"] != 1:
        invalid("/schema_version", "esperado perfil de apresentação versão 1")
    reference = object_at(profile.get("processo"), "/processo")
    if reference.get("id") != process_id:
        invalid("/processo", "o perfil pertence a outro processo")
    rig_width, rig_height = pair(profile.get("rig_artboard"), "/rig_artboard", positive=True)
    effects_artboard = pair(profile.get("effects_artboard"), "/effects_artboard", positive=True)
    artwork, animations = {}, {}
    root = source.parent.resolve()
    seen = set()
    for i, station in enumerate(array_at(profile.get("stations"), "/stations")):
        path = f"/stations/{i}"
        station = object_at(station, path)
        identifier = text_at(station.get("macroatividade_id"), path + "/macroatividade_id")
        if identifier not in macros:
            continue
        if identifier in seen:
            invalid(path, f"estação duplicada: {identifier}")
        seen.add(identifier)
        if station.get("illustration") is None:
            continue
        illustration = Path(text_at(station["illustration"], path + "/illustration"))
        resolved = (root / illustration).resolve()
        if illustration.anchor or not resolved.is_relative_to(root) or resolved.suffix.lower() != ".webp":
            invalid(path + "/illustration", "esperado arquivo WebP relativo dentro da pasta do perfil")
        try:
            art = resolved.read_bytes()
        except FileNotFoundError:
            continue
        if art[:4] != b"RIFF" or art[8:12] != b"WEBP" or sha256(art).hexdigest() != station.get("sha256"):
            invalid(path + "/illustration", "WebP inválido ou hash diferente do inventário")
        rigs = array_at(station.get("rigs", []), path + "/rigs")
        for j, rig in enumerate(rigs):
            validate_rig(rig, f"{path}/rigs/{j}", rig_width, rig_height)
        effects = array_at(station.get("effects", []), path + "/effects")
        for j, effect in enumerate(effects):
            validate_effect(effect, f"{path}/effects/{j}")
        segment(identifier)
        artwork[identifier] = art
        animations[identifier] = {"rigs": rigs, "effects": effects}

    return artwork, animations, (rig_width, rig_height), effects_artboard


def read_portraits(source, roles):
    if source is None:
        return {}
    profile = object_at(json.loads(source.read_text(encoding="utf-8-sig"),
                                   object_pairs_hook=unique_keys, parse_constant=reject_constant), "")
    entries = object_at(profile.get("role_portraits", {}), "/role_portraits")
    images = {}
    root = source.parent.resolve()
    for role in roles.keys() & entries.keys():
        segment(role)
        path = f"/role_portraits/{role}"
        item = object_at(entries[role], path)
        illustration = Path(text_at(item.get("illustration"), path))
        resolved = (root / illustration).resolve()
        if illustration.anchor or not resolved.is_relative_to(root) or resolved.suffix.lower() != ".webp":
            invalid(path, "esperado arquivo WebP relativo dentro da pasta do perfil")
        art = resolved.read_bytes()
        if art[:4] != b"RIFF" or art[8:12] != b"WEBP" or sha256(art).hexdigest() != item.get("sha256"):
            invalid(path, "WebP inválido ou hash diferente do inventário")
        images[role] = art
    return images


def station_rows(macros, parallel_groups):
    """Place each group at its earliest member and retain catalog order within the row."""
    positions = {key: i for i, key in enumerate(macros)}
    groups = [tuple(sorted(group, key=positions.__getitem__)) for group in parallel_groups]
    grouped = {key: group for group in groups for key in group}
    return [grouped.get(key, (key,)) for key in macros if key not in grouped or key == grouped[key][0]]


def plan_connections(rows, transitions):
    """Allocate separate gutters for skips and returns that span the same rows."""
    positions = {key: i for i, row in enumerate(rows) for key in row}
    pairs = transitions
    if pairs is None:
        pairs = (pair for first, last in zip(rows, rows[1:]) for pair in product(first, last))
    gutters = {"left": [], "right": []}
    connections = []
    for source, target in pairs:
        first, last = positions[source], positions[target]
        side, lane = None, None
        if last != first + 1:
            side = "right" if last > first else "left"
            start, end = sorted((first, last))
            lanes = gutters[side]
            for lane, occupied in enumerate(lanes):
                if all(end < a or start > b for a, b in occupied):
                    occupied.append((start, end))
                    break
            else:
                lane = len(lanes)
                lanes.append([(start, end)])
        connections.append((source, target, side, lane, last < first or source == target))
    return connections, gutters


def connection_path(source, target, gutter=None):
    x1, y1 = source["x"], source["y"] + 6
    x2, y2 = target["x"], target["y"] - 214
    if gutter is None:
        middle = (y1 + y2) // 2
        return f"M{x1} {y1} C{x1} {middle} {x2} {middle} {x2} {y2}"
    # Start and end curves stay in row gaps. The long segment bypasses the artwork.
    launch, approach = y1 + 24, y2 - 24
    return (f"M{x1} {y1} C{x1} {launch} {gutter} {launch} {gutter} {launch}"
            f" L{gutter} {approach} C{gutter} {approach} {x2} {approach} {x2} {y2}")


def build_map(macros, process_id, artwork_profile=None, *, transitions=None, parallel_groups=(), rules=()):
    """Generate station geometry in catalog order and route the selected connections."""
    artwork, animations, rig_artboard, effects_artboard = {}, {}, (1, 1), (1, 1)
    if artwork_profile is not None:
        artwork, animations, rig_artboard, effects_artboard = read_artwork(artwork_profile, process_id, macros)
    rules_by_station = defaultdict(list)
    conditional = set()
    declared_returns = set()
    for rule in rules:
        key, kind = rule["macroatividade_id"], rule["tipo"]
        rules_by_station[key].append(rule)
        if kind == "condicional":
            conditional.add(key)
        elif kind == "retorno":
            declared_returns.update((key, target) for target in rule["macro_ids"])
    rows = station_rows(macros, parallel_groups)
    connections, gutters = plan_connections(rows, transitions)
    columns = max(map(len, rows))
    lane_spacing = 16
    left_padding = max(0, len(gutters["left"]) - 3) * lane_spacing
    right_padding = max(0, len(gutters["right"]) - 3) * lane_spacing
    station_width, column_spacing = 230, 264
    content_width = 420 + (columns - 1) * column_spacing
    width = content_width + left_padding + right_padding
    center = left_padding + content_width // 2
    stations = {}
    parallel_rows = []
    for i, row in enumerate(rows):
        y = 248 + 276 * i
        if len(row) > 1:
            parallel_rows.append({"members": row, "y": y})
        for j, key in enumerate(row):
            if columns == 1:
                x = center + (-34 if i % 2 == 0 else 34)
            else:
                x = center + (2 * j - len(row) + 1) * column_spacing // 2
            stations[key] = {
                "macroatividade_id": key, "label": macros[key]["nome"],
                "x": x, "y": y, "width": station_width, "illustrated": key in artwork,
                "rules": rules_by_station.get(key, ()),
                **animations.get(key, {}),
            }

    edges = []
    for source, target, side, lane, returning in connections:
        gutter = None
        if side == "left":
            gutter = left_padding + 40 - lane_spacing * lane
        elif side == "right":
            gutter = left_padding + content_width - 40 + lane_spacing * lane
        edges.append({
            "from": source, "to": target,
            "return": returning or (source, target) in declared_returns,
            "conditional": source in conditional or target in conditional,
            "path": connection_path(stations[source], stations[target], gutter),
        })
    station_list = list(stations.values())
    return {
        "world": {"width": width, "height": station_list[-1]["y"] + 32},
        "rig_artboard": rig_artboard, "effects_artboard": effects_artboard,
        "stations": station_list, "edges": edges, "explicit_transitions": transitions is not None,
        "parallel_rows": parallel_rows, "has_rules": bool(rules),
    }, artwork


def effect_markup(station, profile):
    width, height = profile["effects_artboard"]
    parts = []
    for effect in station.get("effects", []):
        shape = effect["shape"]
        attrs = " ".join(f'{key}="{escape(str(value))}"' for key, value in effect["attributes"].items())
        parts.append(f'<{shape} class="{effect["motion"]}" style="--delay:{effect.get("delay", 0)}s" {attrs}/>')
    return (f'<svg class="scene-effects" aria-hidden="true" viewBox="0 0 {width} {height}" '
            f'preserveAspectRatio="none">{"".join(parts)}</svg>') if parts else ""


def rig_markup(station, profile, image):
    width, height = profile["rig_artboard"]
    parts = []
    for rig in station.get("rigs", []):
        polygon = ", ".join(f"{100 * x / width:.6f}% {100 * y / height:.6f}%" for x, y in rig["polygon"])
        x, y = rig["origin"]
        parts.append(
            f'<i class="scene-joint {rig["motion"]}" style="background-image:url({image});'
            f'clip-path:polygon({polygon});transform-origin:{100 * x / width:.6f}% {100 * y / height:.6f}%;'
            f'--angle:{rig["angle"]}deg;--duration:{rig["duration"]}s;--delay:{rig.get("delay", 0)}s"></i>'
        )
    return '<span class="scene-joints" aria-hidden="true">' + "".join(parts) + "</span>" if parts else ""


def station_markup(route, station, profile, title, target, display_label=None):
    width, height = profile["world"]["width"], profile["world"]["height"]
    identifier = station["macroatividade_id"]
    anchor = "estacao-" + quote(identifier, safe="")
    destination = href(route, target) if target is not None else f"#{anchor}"
    scene = '<span class="scene scene-placeholder" aria-hidden="true"></span>'
    if station["illustrated"]:
        image = href(route, route.parent / "mapa-assets" / f"{identifier}.webp")
        scene = (f'<span class="scene"><img src="{image}" alt="" draggable="false">'
                 f'{rig_markup(station, profile, image)}{effect_markup(station, profile)}</span>')
    rules = station["rules"]
    label = " · ".join([identifier, title, *(row["titulo"] for row in rules)])
    tags = ('<span class="station-rules">' + "".join(
        f'<span data-rule-badge="{row["tipo"]}">{escape(row["titulo"])}</span>' for row in rules
    ) + "</span>") if rules else ""
    if display_label is None:
        display_label = f'<b>{escape(identifier)}</b><span class="station-name">{escape(station["label"])}</span>'
    return f"""
<a class="map-station" id="{anchor}" data-station="{escape(identifier)}"
   href="{destination}"
   style="--x:{100 * station['x'] / width:.6f}%;--y:{100 * station['y'] / height:.6f}%;--w:{100 * station['width'] / width:.6f}%"
   aria-label="{escape(label)}" title="{escape(title)}">
  {scene}
  {tags}
  <span class="station-label">{display_label}</span>
</a>"""


def edge_markup(edge, index):
    path = escape(edge["path"])
    kind = ' map-edge--return' if edge['return'] else ''
    if edge["conditional"]:
        kind += " map-edge--conditional"
    marker_start = ' marker-start="url(#map-arrow)"' if edge.get("bidirectional") else ""
    if edge.get("contextual"): kind += " map-edge--contextual"
    if edge.get("kind") == "ciclo": kind += " map-edge--cycle"
    members = f' data-members="{escape(" ".join(edge["members"]))}"' if edge.get("members") else ""
    label = edge.get("label")
    annotation = (f'<text class="map-edge-label" x="{label["x"]}" y="{label["y"]}">{escape(label["text"])}</text>' if label else '')
    return (f'<g class="map-edge{kind}" data-from="{escape(edge["from"])}" data-to="{escape(edge["to"])}"{members}>'
            f'<path d="{path}"{marker_start} marker-end="url(#map-arrow)"/>'
            f'<path d="{path}" class="map-signal" pathLength="100" style="--delay:{-index * .31:.3f}s"/>{annotation}</g>')


def rule_card(rule, source):
    return (f'<li class="map-rule" data-rule-kind="{rule["tipo"]}">'
            f'<strong>{escape(rule["titulo"])}</strong>{paragraph(rule["descricao"])}'
            f'<a href="{source}">Ver referência no processo</a></li>')


def main_flow_body(route, layout, nodes, flow, rules, rule_sources, level_links, *, station_renderer=None):
    """Render a sequence with local fork/join branches and nested subprocesses."""
    stations = {row["macroatividade_id"]: row for row in layout["stations"]}

    def render_station(key):
        if station_renderer is not None:
            return station_renderer(key)
        station = stations[key]
        title, _, target = nodes[key]
        art = ""
        if station["illustrated"]:
            image = href(route, route.parent / "mapa-assets" / f"{key}.webp")
            art = f'<img src="{image}" alt="" loading="lazy">'
        label = f'<strong><small>{escape(key)}</small> {escape(title)}</strong>'
        destination = f'<a href="{href(route, target)}">{art}{label}</a>' if target is not None else art + label
        tags = " · ".join(escape(rule["titulo"]) for rule in station["rules"])
        note = f'<p>{tags}</p>' if tags else ""
        return (f'<article class="flow-node" id="estacao-{quote(key, safe="")}" '
                f'data-flow-station="{escape(key)}">{destination}{note}</article>')

    def sequence(items):
        return '<div class="flow-sequence">' + "".join(
            '<div class="flow-step">' + node(item) + "</div>" for item in items
        ) + "</div>"

    def node(item):
        if "macroatividade_id" in item:
            return render_station(item["macroatividade_id"])
        kind = item["tipo"]
        title = escape(item["titulo"])
        children = item["etapas"]
        if kind == "paralelo":
            branches = "".join('<div class="flow-branch">' + node(child) + "</div>" for child in children)
            return (f'<section class="flow-parallel" aria-label="{title}"><h3>{title}</h3>'
                    f'<div class="flow-branches" style="--branches:{len(children)}">{branches}</div></section>')
        level = item.get("flight_level_id")
        badge = f'<a class="flow-level" href="{level_links[level]}">{escape(level)}</a>' if level else ""
        return (f'<section class="flow-group flow-group--{kind}" data-flight-level="{escape(level or "")}">'
                f'<h2>{badge}{title}</h2>{sequence(children)}</section>')

    decisions = "".join(rule_card(rule, rule_sources[rule["bloco_id"]]) for rule in rules)
    support = "".join(render_station(key) for key in flow.get("apoio", []))
    support_panel = f'<section class="panel"><h2>Apoio, quando necessário</h2>{support}</section>' if support else ""
    rules_panel = f'<section class="panel"><h2>Regras do fluxo</h2><ul>{decisions}</ul></section>' if decisions else ""
    connections = []
    for edge in layout["edges"]:
        origin, destination = (escape(nodes[edge[key]][0]) for key in ("from", "to"))
        kinds = [name for key, name in (("return", "retorno"), ("conditional", "condicional")) if edge[key]]
        note = f' ({", ".join(kinds)})' if kinds else ""
        connections.append(f'<li>{origin} → {destination}{note}</li>')
    connections_panel = (
        '<details class="panel"><summary>Conexões do processo</summary><ul>'
        + "".join(connections) + "</ul></details>"
        if connections and layout["explicit_transitions"] else ""
    )
    return f"""
<div class="map-layout">
  <section class="map-panel flow-diagram" aria-label="Fluxo principal">
    {sequence(flow["etapas"])}
  </section>
  <aside class="map-sidebar" aria-label="Apoio e regras">
    {support_panel}
    {rules_panel}
    {connections_panel}
  </aside>
</div>"""


def relationship_map_link(route):
    target = href(route, route.with_name(RELATIONSHIP_MAP_PAGE))
    return (f'<a class="theme-button map-3d-link" data-map-3d-link href="{target}" '
            'data-document-navigation aria-label="Abrir mapa 3D" title="Abrir mapa 3D">3D</a>')


def map_body(route, profile, nodes, rule_sources, *, playbook_sidebar=None, station_labels=None, playbook_details=None, playbook_header="", mascot_controls="", mascots="", flow_dock="", relationship_map=False):
    width, height = profile["world"]["width"], profile["world"]["height"]
    stations, descriptions, links, connections, rules = [], [], [], [], []
    for station in profile["stations"]:
        key = station["macroatividade_id"]
        title, description, target = nodes[key]
        display_label = station_labels[key] if station_labels is not None else None
        stations.append(station_markup(route, station, profile, title, target, display_label))
        if target is None:
            link = ""
            item = escape(title)
        else:
            target_url = href(route, target)
            link = f'<a class="back-link" data-station-open href="{target_url}">Abrir macroatividade</a>'
            item = f'<a href="{target_url}">{escape(title)}</a>'
        cards = "".join(rule_card(row, rule_sources[row["bloco_id"]]) for row in station["rules"])
        if cards:
            rules.append(f'<div class="map-rule-group"><h3>{escape(title)}</h3><ul>{cards}</ul></div>')
        selected_rules = f"<ul>{cards}</ul>" if cards else ""
        detail = playbook_details.get(key) if playbook_details is not None else None
        if detail is None:
            detail = (f'<p class="record-id">{escape(key)}</p><h2>{escape(title)}</h2>'
                      f'{paragraph(description)}{selected_rules}{link}')
        relations = [r for r in profile.get("context_relations", ()) if key in (r["origem"], r["destino"])]
        if relations and playbook_details is None:
            def station_link(k):
                return f'<a data-map-select="{escape(k)}" href="#estacao-{escape(k)}">{escape(nodes[k][0])}</a>'
            rows = "".join(f'<li data-relation-other="{escape(r["destino"] if r["origem"] == key else r["origem"])}"><strong>{escape(r["tipo"].capitalize())}:</strong> {station_link(r["origem"])} → {station_link(r["destino"])}. {escape(r["condicao"])}</li>' for r in relations)
            detail += f'<section class="execution-relations"><h3>Conexões no contexto</h3><ul>{rows}</ul></section>'
        descriptions.append(f'<article data-station-detail="{escape(key)}" hidden>{detail}</article>')
        links.append(f'<li>{item}</li>')
    for edge in profile["edges"]:
        kinds = []
        if edge["return"]:
            kinds.append("retorno")
        if edge["conditional"]:
            kinds.append("condicional")
        label = f" ({' e '.join(kinds)})" if kinds else ""
        connections.append(f'<li>{escape(nodes.get(edge["from"], (profile.get("group_titles", {}).get(edge["from"],edge["from"]),))[0])} → {escape(nodes.get(edge["to"], (profile.get("group_titles", {}).get(edge["to"],edge["to"]),))[0])}{label}</li>')
    bands, groups = [], []
    for group in profile.get("groups", ()):
        x, y = group["x"], group["y"]
        bands.append(f'<div class="execution-group" data-wide="{str(group["wide"]).lower()}" style="left:{100*x/width:.5f}%;top:{100*y/height:.5f}%;width:{100*(group["right"]-x)/width:.5f}%;height:{100*(group["bottom"]-y)/height:.5f}%"><span>{escape(group["title"])}</span></div>')
    for group in profile["parallel_rows"]:
        y = group["y"]
        bands.append(f'<div class="map-parallel-band" aria-hidden="true" '
                     f'style="--band-top:{100 * (y - 204) / height:.6f}%;--band-height:{100 * 204 / height:.6f}%">'
                     '<span>Em paralelo</span></div>')
        names = " e ".join(escape(nodes[key][0]) for key in group["members"])
        groups.append(f"<li>{names}</li>")
    group_panel = ('<section class="panel"><h2>Em paralelo</h2><ul>'
                   + "".join(groups) + "</ul></section>") if groups else ""
    explicit = profile["explicit_transitions"]
    note = ("As setas seguem as transições declaradas no JSON. As setas tracejadas indicam retornos ou ciclos."
            if explicit else "As setas indicam a sequência de leitura das estações ou faixas paralelas.")
    rules_panel = ""
    if profile["has_rules"]:
        rules_panel = '<section class="panel" aria-label="Regras do fluxo"><h2>Regras do fluxo</h2>' + "".join(rules) + "</section>"
        introduction = "As setas mostram as relações declaradas no JSON." if explicit else note
        note = (f"{introduction} Linhas pontilhadas indicam caminhos condicionais "
                "e linhas tracejadas indicam retornos. As regras descrevem as decisões do processo.")
    if profile.get("context_relations"):
        note = "Linhas contínuas: sequência ou consolidação de candidata. Linhas pontilhadas: habilitação condicional. Selecione uma estação para ver as relações individuais e retornos."
        if any(r["tipo"] == "ciclo" for r in profile["context_relations"]):
            note = "Linhas contínuas: sequência, ciclo normal e consolidação. Linhas pontilhadas: apoio. Selecione uma estação para consultar retornos excepcionais e seus gatilhos."
    if not connections:
        connections.append("<li>Nenhuma conexão definida.</li>")
    playbook_controls = """
      <button class="theme-button map-sidebar-toggle" type="button" aria-controls="playbook-map-sidebar"
              aria-expanded="true" aria-label="Recolher painel" title="Recolher painel" data-sidebar-toggle>
        <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/>
          <path d="M14 5v14"/></svg>
      </button>
      <button class="theme-button" type="button" data-map-action="index" aria-label="Voltar ao índice"
              title="Voltar ao índice" hidden>‹</button>""" if playbook_sidebar is not None else ""
    sidebar_id = ' id="playbook-map-sidebar"' if playbook_sidebar is not None else ""
    sidebar = playbook_sidebar if playbook_sidebar is not None else f"""
    <section class="panel">
      <h2>Macroatividades</h2><ul>{"".join(links)}</ul>
      <details><summary>Conexões do mapa</summary><ul>{"".join(connections)}</ul></details>
    </section>
    {group_panel}
    {rules_panel}
    <p class="map-source">{note}</p>"""
    return f"""
<div class="map-layout">
  <section class="map-panel" aria-label="Mapa de macroatividades">
    <div class="map-controls" data-map-controls hidden>
      <button class="theme-button" type="button" data-map-action="zoom-in" aria-label="Ampliar" title="Ampliar"><span>Ampliar</span></button>
      <button class="theme-button" type="button" data-map-action="zoom-out" aria-label="Reduzir" title="Reduzir"><span>Reduzir</span></button>
      <button class="theme-button" type="button" data-map-action="fit" aria-label="Ver mapa inteiro" title="Ver mapa inteiro"><span>Ver mapa inteiro</span></button>

      {relationship_map_link(route) if relationship_map else ""}
      {playbook_controls}
      {mascot_controls}
      <a class="theme-button" data-map-open hidden>Abrir macroatividade</a>
    </div>
    <div class="map-viewport" tabindex="0" role="region" aria-label="Mapa rolável">
      <div class="map-stage">
        <div class="map-world{' map-world--execution' if profile.get('context_relations') else ''}" style="--width:{width}px;--ratio:{width} / {height}">
          {"".join(bands)}
          <svg class="map-connections" width="100%" height="100%" viewBox="0 0 {width} {height}" aria-hidden="true">
            <defs><marker id="map-arrow" markerWidth="6" markerHeight="6" refX="4" refY="3" orient="auto-start-reverse">
              <path d="M0 0L4 3L0 6"/></marker></defs>
            {"".join(edge_markup(edge, i) for i, edge in enumerate([*profile["edges"], *profile.get("context_edges", ())]))}
          </svg>
          {"".join(stations)}
          {mascots}
        </div>
      </div>
    </div>
    {flow_dock}
  </section>
  <aside class="map-sidebar"{sidebar_id} aria-label="Informações do mapa">
    {playbook_header}
    {'<article class="map-search-preview" data-find-preview hidden></article>' if playbook_sidebar is not None else ''}
    <div class="panel" data-map-selection aria-live="polite" hidden>{"".join(descriptions)}</div>
    {'<section class="map-sidebar-reader" aria-labelledby="map-reader-title" data-sidebar-reader hidden></section>' if playbook_sidebar is not None else ''}
    {sidebar}
  </aside>
</div>"""
