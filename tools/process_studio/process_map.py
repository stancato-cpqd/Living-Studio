"""Load a local presentation profile and render a document-linked process map."""

from hashlib import sha256
from html import escape
import json
from math import isfinite
from pathlib import Path, PurePosixPath
import re

from tools.process_studio.adapter import (
    ProcessInputError, array_at, by_id, invalid, object_at, reject_constant,
    resolve_ids, text_at, unique_keys,
)
from tools.process_studio.preview import href, paragraph, segment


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


def read_profile(source, process, macro_ids):
    """Validate geometry and load only the artwork named by this profile."""
    profile = object_at(json.loads(
        source.read_text(encoding="utf-8-sig"),
        object_pairs_hook=unique_keys, parse_constant=reject_constant,
    ), "")
    if type(profile.get("schema_version")) is not int or profile["schema_version"] != 1:
        invalid("/schema_version", "esperado perfil de apresentação versão 1")
    reference = object_at(profile.get("processo"), "/processo")
    if reference.get("id") != process["id"] or reference.get("versao") != process["versao_proposta"]:
        invalid("/processo", "o perfil pertence a outro processo ou versão")
    provenance = object_at(profile.get("proveniencia"), "/proveniencia")
    text_at(provenance.get("origem"), "/proveniencia/origem")
    text_at(provenance.get("nota"), "/proveniencia/nota")
    world = object_at(profile.get("world"), "/world")
    width = number(world.get("width"), "/world/width", positive=True)
    height = number(world.get("height"), "/world/height", positive=True)
    rig_width, rig_height = pair(profile.get("rig_artboard"), "/rig_artboard", positive=True)
    pair(profile.get("effects_artboard"), "/effects_artboard", positive=True)

    stations = array_at(profile.get("stations"), "/stations")
    if not stations:
        invalid("/stations", "esperada pelo menos uma estação")
    assets = {}
    root = source.parent.resolve()
    for i, station in enumerate(stations):
        path = f"/stations/{i}"
        station = object_at(station, path)
        identifier = text_at(station.get("macroatividade_id"), path + "/macroatividade_id")
        resolve_ids([identifier], macro_ids, path + "/macroatividade_id")
        segment(identifier)
        if identifier in assets:
            invalid(path, f"estação duplicada: {identifier}")
        text_at(station.get("label"), path + "/label")
        x = number(station.get("x"), path + "/x")
        y = number(station.get("y"), path + "/y")
        size = number(station.get("width"), path + "/width", positive=True)
        if not (size / 2 <= x <= width - size / 2 and 0 < y <= height):
            invalid(path, "estação fora da superfície do mapa")

        illustration = Path(text_at(station.get("illustration"), path + "/illustration"))
        resolved = (root / illustration).resolve()
        if illustration.anchor or not resolved.is_relative_to(root) or resolved.suffix.lower() != ".webp":
            invalid(path + "/illustration", "esperado arquivo WebP relativo dentro da pasta do perfil")
        art = resolved.read_bytes()
        if art[:4] != b"RIFF" or art[8:12] != b"WEBP" or sha256(art).hexdigest() != station.get("sha256"):
            invalid(path + "/illustration", "WebP inválido ou hash diferente do inventário")
        assets[identifier] = art
        for j, rig in enumerate(array_at(station.get("rigs", []), path + "/rigs")):
            validate_rig(rig, f"{path}/rigs/{j}", rig_width, rig_height)
        for j, effect in enumerate(array_at(station.get("effects", []), path + "/effects")):
            validate_effect(effect, f"{path}/effects/{j}")

    connections = set()
    for i, edge in enumerate(array_at(profile.get("edges"), "/edges")):
        path = f"/edges/{i}"
        edge = object_at(edge, path)
        left, right = edge.get("from"), edge.get("to")
        resolve_ids([left, right], assets, path)
        bidirectional = edge.get("bidirectional", False)
        if not isinstance(bidirectional, bool):
            invalid(path + "/bidirectional", "esperado booleano")
        pairs = {(left, right), (right, left)} if bidirectional else {(left, right)}
        if pairs & connections:
            invalid(path, "conexão duplicada")
        connections.update(pairs)
        path_data(edge.get("path"), path + "/path")
    return profile, assets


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


def station_markup(route, station, profile, title, target):
    width, height = profile["world"]["width"], profile["world"]["height"]
    identifier = station["macroatividade_id"]
    image = href(route, route.parent / "mapa-assets" / f"{identifier}.webp")
    return f"""
<a class="map-station" id="estacao-{escape(identifier)}" data-station="{escape(identifier)}"
   href="{href(route, target)}"
   style="--x:{100 * station['x'] / width:.6f}%;--y:{100 * station['y'] / height:.6f}%;--w:{100 * station['width'] / width:.6f}%"
   aria-label="{escape(identifier + ' · ' + title)}" title="{escape(title)}">
  <span class="scene">
    <img src="{image}" alt="" draggable="false">
    {rig_markup(station, profile, image)}
    {effect_markup(station, profile)}
  </span>
  <span class="station-label"><b>{escape(identifier)}</b><span class="station-name">{escape(station["label"])}</span></span>
</a>"""


def edge_markup(edge, index):
    start = ' marker-start="url(#map-arrow)"' if edge.get("bidirectional") else ""
    path = escape(edge["path"])
    return (f'<g class="map-edge" data-from="{escape(edge["from"])}" data-to="{escape(edge["to"])}">'
            f'<path d="{path}" marker-end="url(#map-arrow)"{start}/>'
            f'<path d="{path}" class="map-signal" pathLength="100" style="--delay:{-index * .31:.3f}s"/></g>')


def map_body(route, profile, nodes):
    width, height = profile["world"]["width"], profile["world"]["height"]
    stations, descriptions, links, connections = [], [], [], []
    for station in profile["stations"]:
        key = station["macroatividade_id"]
        title, description, target = nodes[key]
        stations.append(station_markup(route, station, profile, title, target))
        descriptions.append(f'<article data-station-detail="{escape(key)}" hidden>'
                            f'<p class="record-id">{escape(key)}</p><h2>{escape(title)}</h2>'
                            f'{paragraph(description)}'
                            f'<a class="back-link" href="{href(route, target)}">Abrir macroatividade</a></article>')
        links.append(f'<li><a href="{href(route, target)}">{escape(title)}</a></li>')
    for edge in profile["edges"]:
        symbol = "↔" if edge.get("bidirectional") else "→"
        connections.append(f'<li>{escape(nodes[edge["from"]][0])} {symbol} {escape(nodes[edge["to"]][0])}</li>')
    return f"""
<div class="map-layout">
  <section class="map-panel" aria-label="Mapa ilustrado">
    <div class="map-controls" data-map-controls hidden>
      <button class="theme-button" type="button" data-map-action="zoom-in">Ampliar</button>
      <button class="theme-button" type="button" data-map-action="zoom-out">Reduzir</button>
      <button class="theme-button" type="button" data-map-action="fit">Ver mapa inteiro</button>
      <button class="theme-button" type="button" data-map-action="pause" aria-pressed="false">Pausar animações</button>
      <a class="theme-button" data-map-open hidden>Abrir macroatividade</a>
    </div>
    <div class="map-viewport" tabindex="0" role="region" aria-label="Mapa rolável">
      <div class="map-world" style="--width:{width}px;--ratio:{width} / {height}">
        <svg class="map-connections" width="100%" height="100%" viewBox="0 0 {width} {height}" aria-hidden="true">
          <defs><marker id="map-arrow" markerWidth="6" markerHeight="6" refX="4" refY="3" orient="auto-start-reverse">
            <path d="M0 0L4 3L0 6"/></marker></defs>
          {"".join(edge_markup(edge, i) for i, edge in enumerate(profile["edges"]))}
        </svg>
        {"".join(stations)}
      </div>
    </div>
  </section>
  <aside class="map-sidebar" aria-label="Informações do mapa">
    <div class="panel" data-map-selection aria-live="polite" hidden>{"".join(descriptions)}</div>
    <section class="panel">
      <h2>Macroatividades</h2><ul>{"".join(links)}</ul>
      <details><summary>Conexões do mapa</summary><ul>{"".join(connections)}</ul></details>
    </section>
    <p class="map-source">{escape(profile["proveniencia"]["nota"])}</p>
  </aside>
</div>"""
