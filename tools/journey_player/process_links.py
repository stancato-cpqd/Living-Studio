"""Resolve optional journey annotations without changing historical journey contracts."""

from html import escape
import json
from pathlib import Path, PurePosixPath
from urllib.parse import quote, urlencode

from tools.process_studio.adapter import array_at, invalid, object_at, text_at, unique_keys, reject_constant
from tools.process_studio.preview import STATIC, href


def sidecar_path(journey):
    if journey.name == "journey.json":
        return journey.with_name("journey.process-links.json")
    return journey.with_name(journey.name.removesuffix(".journey.json") + ".process-links.json")


def read_scene_links(source, scenario):
    if not source.exists():
        return None
    data = object_at(json.loads(source.read_text(encoding="utf-8-sig"),
                                object_pairs_hook=unique_keys, parse_constant=reject_constant), "")
    text_at(data.get("processId"), "/processId")
    text_at(data.get("processVersion"), "/processVersion")
    seen = set()
    beats = {beat["id"]: beat for beat in scenario.get("beats", [])}
    rows = array_at(data.get("scenes"), "/scenes")
    if not rows:
        invalid("/scenes", "informe ao menos uma cena")
    for i, value in enumerate(rows):
        path = f"/scenes/{i}"
        row = object_at(value, path)
        beat = text_at(row.get("beatId"), path + "/beatId")
        if beat not in beats or beats[beat].get("kind", "dialogue") not in ("dialogue", "narration"):
            invalid(path + "/beatId", f"cena sem destino no player: {beat}")
        if beat in seen:
            invalid(path + "/beatId", f"cena duplicada: {beat}")
        seen.add(beat)
        text_at(row.get("activityId"), path + "/activityId")
        artifacts = array_at(row.get("artifactIds"), path + "/artifactIds")
        for j, artifact in enumerate(artifacts):
            text_at(artifact, f"{path}/artifactIds/{j}")
        if len(set(artifacts)) != len(artifacts):
            invalid(path + "/artifactIds", "artefato duplicado na cena")
    return data


def resolve_scene_links(source, scenario, reader, journey_route):
    data = read_scene_links(source, scenario)
    if data is None or reader is None:
        return []
    expected = (reader.process["id"], reader.process["versao_proposta"])
    selected = (data["processId"], data["processVersion"])
    if selected != expected:
        raise ValueError(f"{source}: processo e versão esperados {selected[0]} v{selected[1]}; "
                         f"o build recebeu {expected[0]} v{expected[1]}")
    beats = {beat["id"]: beat for beat in scenario.get("beats", [])}
    chapters = {chapter["id"]: chapter["title"] for chapter in scenario.get("chapters", [])}
    resolved = []
    for row in data["scenes"]:
        beat_id, activity = row["beatId"], row["activityId"]
        if activity not in reader.activity_index:
            raise ValueError(f"{source}: {beat_id}: atividade sem âncora no processo: {activity}")
        activity_row = reader.activities[activity]
        section_id, anchor = reader.activity_index[activity]
        allowed = {item["artefato_id"] for item in activity_row.get("fluxo_artefatos", [])}
        artifacts = []
        for key in row["artifactIds"]:
            if key not in reader.artifact_pages:
                raise ValueError(f"{source}: {beat_id}: artefato inexistente: {key}")
            if key not in allowed:
                raise ValueError(f"{source}: {beat_id}: artefato {key} fora do fluxo da atividade {activity}")
            artifacts.append((key, reader.artifact_pages[key], reader.artifacts[key]["nome"]))
        chapter = chapters.get(beats[beat_id].get("chapter"), scenario["title"])
        label = f'{scenario["title"]} · {chapter} · {beat_id}'
        query = urlencode({"cena": beat_id, "skipTour": "1"})
        reader.add_journey_reference(activity, tuple(key for key, _, _ in artifacts), journey_route, query, label)
        resolved.append((beat_id, activity, reader.section_pages[section_id], anchor, activity_row["nome"], artifacts))
    return resolved


def decorate_scene_links(page, journey_id, rows):
    route = PurePosixPath("journeys", journey_id + ".html")
    entries = []
    for beat, activity, target, anchor, title, artifacts in rows:
        fragment = quote(anchor, safe="")
        link = f'<a href="{href(route, target)}#{fragment}">{escape(activity + " · " + title)}</a>'
        items = "".join(f'<li><a href="{href(route, path)}">{escape(key + " · " + name)}</a></li>'
                        for key, path, name in artifacts)
        entries.append(f'<section data-scene-process-beat="{escape(beat)}" hidden><p>{link}</p><ul>{items}</ul></section>')
    dialog = ('<dialog id="sceneProcessLinks" aria-labelledby="sceneProcessTitle"><div class="scene-process-panel">'
              '<h2 id="sceneProcessTitle">Processo nesta cena</h2><p data-scene-process-empty>'
              'Esta cena não tem referências de processo.</p>' + "".join(entries)
              + '<form method="dialog"><button class="studio-process-link">Fechar</button></form></div></dialog>')
    button = ('<button type="button" id="sceneProcessTrigger" class="studio-process-link" '
              'aria-haspopup="dialog" aria-controls="sceneProcessLinks">Processo nesta cena</button>')
    script = f'<script defer src="{href(route, STATIC / "journey-process-links.js")}"></script>'
    style = (Path(__file__).resolve().parents[2] / "design-system/journey_process_links.css").read_bytes()
    patches = (
        (b'<div class="top-actions">', b'<div class="top-actions">' + button.encode("utf-8")),
        (b'<dialog id="drawer">', dialog.encode("utf-8") + b'<dialog id="drawer">'),
        (b'</head>', b"<style>" + style + b"</style>" + script.encode("utf-8") + b'</head>'),
        (b'currentFrame=fi;if(changed)', b'currentFrame=fi;if(changed)document.dispatchEvent(new CustomEvent("living-studio:process-beat",{detail:f.kind==="dialogue"?DATA.beatIds[i]:null}));if(changed)'),
        (b"$('help').onclick=()=>tour.start();", b"""$('help').onclick=()=>tour.start();
document.addEventListener("living-studio:process-ready", () => {
  document.getElementById("sceneProcessTrigger").addEventListener("click", () => clock.pause());
  const id=new URLSearchParams(location.search).get("cena");
  const target=frames.find(frame=>frame.kind==="dialogue"&&DATA.beatIds[frame.i]===id);
  if(target){if(tour.active)tour.finish();clock.pause();clock.seek(target.start);}
  const frame=frames[currentFrame];
  document.dispatchEvent(new CustomEvent("living-studio:process-beat",{detail:frame.kind==="dialogue"?DATA.beatIds[frame.i]:null}));
}, {once:true});"""),
    )
    for marker, replacement in patches:
        if page.count(marker) != 1:
            raise ValueError(f"{journey_id}: ponto de integração de cena ausente ou ambíguo")
        page = page.replace(marker, replacement, 1)
    return page
