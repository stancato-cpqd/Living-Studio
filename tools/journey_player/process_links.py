"""Resolve optional journey annotations without changing historical journey contracts."""

from html import escape
import json
from pathlib import Path, PurePosixPath
from urllib.parse import quote, urlencode

from tools.process_studio.adapter import array_at, invalid, object_at, text_at, unique_keys, reject_constant
from tools.process_studio.preview import STATIC, href, asset_href
from tools.process_studio.enablers import enabler_icon
from tools.journey_player.process_validation import FORMAT, validate_formal_links
from tools.journey_player.flow_validation import validate_jira_flow
from tools.journey_player.formal_process_views import activity_contexts, synchronous_map
from tools.journey_player.artifact_trace import trace_data, trace_markup, trace_dialog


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
        if data.get("format") != FORMAT or row.get("activityId") is not None:
            text_at(row.get("activityId"), path + "/activityId")
        artifacts = array_at(row.get("artifactIds"), path + "/artifactIds")
        for j, artifact in enumerate(artifacts):
            text_at(artifact, f"{path}/artifactIds/{j}")
        if len(set(artifacts)) != len(artifacts):
            invalid(path + "/artifactIds", "artefato duplicado na cena")
        guides = array_at(row.get("guideIds", []), path + "/guideIds")
        if any(not isinstance(key, str) or not key for key in guides) or len(set(guides)) != len(guides):
            invalid(path + "/guideIds", "IDs inválidos ou duplicados")
        if guides and (data.get("format") != FORMAT or not row.get("activityId")):
            invalid(path + "/guideIds", "referência requer vínculo formal de atividade")
        enablers = array_at(row.get("enablerIds", []), path + "/enablerIds")
        for j, key in enumerate(enablers):
            text_at(key, f"{path}/enablerIds/{j}")
        if len(set(enablers)) != len(enablers):
            invalid(path + "/enablerIds", "habilitador duplicado na cena")
        if enablers and (data.get("format") != FORMAT or not row.get("activityId")):
            invalid(path + "/enablerIds", "uso efetivo requer vínculo formal de atividade")
    return data


def resolve_scene_links(source, scenario, reader, journey_route, *, flow_reports=None):
    data = read_scene_links(source, scenario)
    if data is None or reader is None:
        if flow_reports is not None:
            flow_reports[scenario["id"]] = validate_jira_flow(scenario, None, (data or {}).get("jiraTransitions"))
        return []
    if hasattr(reader, "resolve"):
        reader = reader.resolve(data, scenario, journey_route)
    expected = (reader.process["id"], reader.process["versao_proposta"])
    selected = (data["processId"], data["processVersion"])
    if selected != expected:
        raise ValueError(f"{source}: processo e versão esperados {selected[0]} v{selected[1]}; "
                         f"o build recebeu {expected[0]} v{expected[1]}")
    flow_report = validate_jira_flow(scenario, reader, data.get("jiraTransitions"))
    if flow_reports is not None:
        flow_reports[scenario["id"]] = flow_report
    formal = data.get("format") == FORMAT
    findings = []
    if data.get("format") is not None and not formal:
        raise ValueError("Formato de vínculos desconhecido")
    if formal:
        # Only this existing, explicitly reviewed pilot may publish declared gaps.
        findings = validate_formal_links(data, scenario, reader,
            allow_review=bool(reader.presentation.get("reviews")))
        for finding in findings:
            print(f"REVISAR {scenario['id']} {finding['eventId']}: {finding['message']} — {finding['reason']}")
    beats = {beat["id"]: beat for beat in scenario.get("beats", [])}
    chapters = {chapter["id"]: chapter["title"] for chapter in scenario.get("chapters", [])}
    resolved = []
    for row in data["scenes"]:
        beat_id, activity = row["beatId"], row["activityId"]
        if formal and activity is None:
            continue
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
        for key in row.get("guideIds", []):
            if key not in reader.guide_links.get(activity, ()):
                raise ValueError(f"{source}: {beat_id}: guia {key} não associado à atividade {activity} na versão vinculada")
        for key in row.get("enablerIds", []):
            if key not in reader.enabler_guidance.get(activity, {}):
                raise ValueError(f"{source}: {beat_id}: habilitador {key} não declarado na atividade {activity}")
            reader.journey_enablers[key].append((journey_route, query, label))
        reader.add_journey_reference(activity, tuple(key for key, _, _ in artifacts), journey_route, query, label)
        resolved.append((beat_id, activity, reader.section_pages[section_id], anchor, activity_row["nome"], artifacts))
    if formal:
        labels = reader.presentation.get("shortTitles", {})
        return {"entry": reader.index, "rows": resolved, "data": data, "findings": findings,
                "macros": [(key, row["nome"], labels.get(key, row["nome"])) for key, row in reader.macros.items()],
                "activityMacros": {a["id"]: m for m, row in reader.macros.items() for a in row["subatividades"]},
                "flow": reader.main_map_flow, "map": reader.map_page,
                "contexts": activity_contexts(reader, data, journey_route),
                "trace": trace_data(reader, data, scenario, findings, journey_route),
                "mapDialog": synchronous_map(reader, data, journey_route),
                "roleNames": {key: role["nome"] for key, role in reader.roles.items()},
                "guides": {key: (row, reader.guide_pages[key]) for key, row in reader.guides.items()},
                "enablers": {key: (row, reader.enabler_pages[key]) for key, row in reader.enablers.items()}}
    return resolved


def decorate_scene_links(page, journey_id, rows):
    route = PurePosixPath("journeys", journey_id + ".html")
    formal = rows if isinstance(rows, dict) else None
    if formal:
        rows = formal["rows"]
    entries = []
    annotations = {r["beatId"]: r for r in formal["data"]["scenes"]} if formal else {}
    for beat, activity, target, anchor, title, artifacts in rows:
        fragment = quote(anchor, safe="")
        link = f'<a href="{href(route, target)}#{fragment}">{escape(activity + " · " + title)}</a>'
        items = "".join(f'<li><a href="{href(route, path)}">{escape(key + " · " + name)}</a></li>'
                        for key, path, name in artifacts)
        notes = ""
        if formal:
            row = annotations[beat]
            operations = {"C": "Criado", "A": "Atualizado", "U": "Consultado", "V": "Validado", "P": "Publicado", "F": "Concluído"}
            items += "".join(f'<li><a href="{href(route, formal["guides"][key][1])}">{escape(formal["guides"][key][0]["title"])}</a> · Guia</li>' for key in row.get("guideIds", []))
            notes = "".join(f'<p>{escape(a["instanceId"])} · {operations[a["operation"]]}'
                            + (' <strong>(revisar aderência)</strong>' if a.get("reviewReason") else "") + "</p>"
                            for a in row["actions"])
            notes += "".join(f'<p class="formal-review">{escape(f["message"])}. {escape(f["reason"])}</p>'
                             for f in formal["findings"] if f["beatId"] == beat)
        if formal:
            references = f'<p class="formal-context-note">Referências deste momento</p><ul>{items}</ul>' if items else ""
            observed = f'<div class="formal-observed-actions">{notes}</div>' if notes else '<p>Nenhuma operação formal observada neste momento.</p>'
            if notes:
                observed = f'<div data-trace-observed hidden>{observed}</div><p data-trace-pending>As ações deste momento ainda não ocorreram.</p>'
            entries.append(f'<section data-scene-process-beat="{escape(beat)}" hidden>{references}{observed}</section>')
        else:
            entries.append(f'<section data-scene-process-beat="{escape(beat)}" hidden><p>{link}</p><ul>{items}</ul>{notes}</section>')
    dialog = ('<dialog id="sceneProcessLinks" aria-labelledby="sceneProcessTitle"><div class="scene-process-panel">'
              '<h2 id="sceneProcessTitle">Processo nesta cena</h2><p data-scene-process-empty>'
              'Esta cena não tem referências de processo.</p>' + "".join(entries)
              + '<form method="dialog"><button class="studio-process-link">Fechar</button></form></div></dialog>')
    button = ('<button type="button" id="sceneProcessTrigger" class="studio-process-link" '
              'aria-haspopup="dialog" aria-controls="sceneProcessLinks">Processo nesta cena</button>')
    if formal:
        macro_titles = {m: (name, label) for m, name, label in formal["macros"]}
        data = formal["data"]
        represented = {formal["activityMacros"][r["activityId"]] for r in data["scenes"] if r["activityId"]}
        labels = {r[0]: r[4] for r in rows}
        first = {}
        for row in data["scenes"]:
            if row["activityId"]:
                first.setdefault(formal["activityMacros"][row["activityId"]], row["beatId"])
        def node(key):
            title, label = macro_titles[key]
            target = first.get(key)
            return (f'<button class="formal-macro" data-formal-macro="{escape(key)}" '
                    f'data-target="{escape(target or "")}" title="{escape(title)}" '
                    f'aria-label="{escape(title)}" {"disabled" if key not in represented else ""}>'
                    f'{escape(label)}</button>')
        def group(item):
            if "macroatividade_id" in item:
                return node(item["macroatividade_id"])
            kind = item.get("tipo")
            children = "".join(group(child) for child in item.get("etapas", []))
            if kind == "paralelo":
                return f'<div class="formal-parallel" role="group" aria-label="Em paralelo">{children}</div>'
            if kind == "subprocesso":
                return f'<div class="formal-iteration" role="group" aria-label="Ciclo por incremento">{children}</div>'
            return children
        flow = formal["flow"]
        primary = "".join(group(item) for item in flow["etapas"]) if flow else "".join(node(m) for m in macro_titles)
        support = "".join(node(key) for key in flow.get("apoio", [])) if flow else ""
        if support:
            primary += f'<div class="formal-support" role="group" aria-label="Apoio condicional" title="Apoio condicional">{support}</div>'
        bar_data = [{"beat": row["beatId"], "macro": formal["activityMacros"].get(row["activityId"]),
                     "activity": f'{row["activityId"]} · {labels[row["beatId"]]}' if row["activityId"] else "Fora do processo",
                     "activityId": row["activityId"], "roleId": row.get("roleId"),
                     "roleName": formal["roleNames"].get(row.get("roleId")), "reason": row.get("reason", ""),
                     "enablerIds": row.get("enablerIds", []), "review": any(f["beatId"] == row["beatId"] for f in formal["findings"])}
                    for row in data["scenes"]]
        raw = escape(json.dumps(bar_data, ensure_ascii=False), quote=True)
        map_link = (f'<a class="formal-map-link" href="{href(route, formal["map"])}" title="Abrir mapa completo">Mapa</a>'
                    if formal["map"] else "")
        used = set(key for row in data["scenes"] for key in row.get("enablerIds", []))
        chips = "".join(
            f'<a class="formal-enabler-chip" data-formal-enabler="{key}" hidden href="{href(route, path)}" '
            f'title="Uso demonstrado nesta cena: {escape(row["nome"])}" aria-label="Uso demonstrado nesta cena: {escape(row["nome"])}">'
            f'{enabler_icon(row)}<span class="formal-enabler-name">{escape(row["nome"])}</span></a>'
            for key, (row, path) in formal.get("enablers", {}).items() if key in used)
        button = ""  # The contextual control lives in the original process bar.
        template = (f'<template id="formalProcessTemplate"><div class="formal-process" data-context="{raw}">'
                    f'<div class="formal-macros">{primary}</div><div class="formal-context-row">'
                    '<button type="button" id="sceneProcessTrigger" class="formal-current studio-process-link" '
                    'aria-haspopup="dialog" aria-controls="sceneProcessLinks"><span id="formalCurrentActivity">'
                    'Contexto do processo</span><span aria-hidden="true">⌄</span></button>'
                    f'<div class="formal-enabler-chips" data-formal-enabler-chips hidden>{chips}</div>'
                    f'<div class="formal-process-head"><a class="edition-link" href="{href(route, formal["entry"])}">v{escape(data["processVersion"])}</a>{map_link}</div></div></div></template>')
        tabs = "".join(
            f'<button type="button" role="tab" id="formal-tab-{tab}" data-formal-tab="{tab}" '
            f'aria-selected="{str(tab == "activity").lower()}" tabindex="{0 if tab == "activity" else -1}">{label}</button>'
            for tab, label in (("activity", "Atividade"), ("roles", "Papéis"), ("artifacts", "Artefatos"))
        )
        dialog = (template + '<dialog id="sceneProcessLinks" class="journey-process-dialog journey-context-dialog" aria-labelledby="sceneProcessTitle">'
                  '<header class="journey-process-header"><div><h2 id="sceneProcessTitle">Processo nesta cena</h2>'
                  f'<p>Versão {escape(data["processVersion"])}</p></div>'
                  '<form method="dialog"><button type="submit" class="journey-dialog-close" aria-label="Fechar painel">×</button></form></header>'
                  '<div class="journey-process-body"><p data-scene-process-empty>Esta cena não tem referências de processo.</p>'
                  '<div data-formal-context-content hidden><div data-formal-context-role class="formal-context-role" hidden></div>'
                  '<p class="formal-context-note" data-formal-enabler-note hidden></p>'
                  f'<div class="formal-context-tabs" role="tablist" aria-label="Detalhes da atividade">{tabs}</div>'
                  + formal["contexts"] +
                  '<section class="formal-observed" data-formal-observed hidden><h3>Neste momento da jornada</h3>'
                  + "".join(entries) + '</section></div></div></dialog>' + formal["mapDialog"] + trace_dialog())
    script = f'<script defer src="{href(route, STATIC / "journey-process-links.js")}"></script>'
    if formal:
        script = (f'<link rel="stylesheet" href="{asset_href(route, "artifact-conditions.css")}">'
                  f'<script defer src="{asset_href(route, "artifact-conditions.js")}"></script>'
                  f'<script defer src="{href(route, STATIC / "journey-artifact-trace.js")}"></script>' + script)
        marker = b'<section class="metrics-panel panel studio-secondary"'
        if page.count(marker) != 1:
            raise ValueError("Ponto de integração da visão de artefatos ausente")
        page = page.replace(marker, trace_markup(formal["trace"]).encode() + marker, 1)
    style = (Path(__file__).resolve().parents[2] / "design-system/journey_process_links.css").read_bytes()
    patches = (
        (b'<div class="top-actions">', b'<div class="top-actions">' + button.encode("utf-8")),
        (b'<dialog id="drawer">', dialog.encode("utf-8") + b'<dialog id="drawer">'),
        (b'</head>', b"<style>" + style + b"</style>" + script.encode("utf-8") + b'</head>'),
        (b'currentFrame=fi;if(changed)', b'currentFrame=fi;if(changed){document.dispatchEvent(new CustomEvent("living-studio:process-beat",{detail:f.kind==="dialogue"?DATA.beatIds[i]:null}));document.dispatchEvent(new CustomEvent("living-studio:process-frame",{detail:{index:i,kind:f.kind}}));}if(changed)'),
        (b"$('help').onclick=()=>tour.start();", b"""$('help').onclick=()=>tour.start();
document.addEventListener("living-studio:process-ready", () => {
  document.getElementById("sceneProcessTrigger").addEventListener("click", () => clock.pause());
  document.addEventListener("living-studio:process-pause", () => clock.pause());
  document.addEventListener("living-studio:process-seek", event => {
    const target=frames.find(frame=>frame.kind==="dialogue"&&DATA.beatIds[frame.i]===event.detail);
    if(target){if(tour.active)tour.finish();clock.pause();clock.seek(target.start);}
  });
  const id=new URLSearchParams(location.search).get("cena");
  const target=frames.find(frame=>frame.kind==="dialogue"&&DATA.beatIds[frame.i]===id);
  if(target){if(tour.active)tour.finish();clock.pause();clock.seek(target.start);}
  const frame=frames[currentFrame];
  document.dispatchEvent(new CustomEvent("living-studio:process-beat",{detail:frame.kind==="dialogue"?DATA.beatIds[frame.i]:null}));
  document.dispatchEvent(new CustomEvent("living-studio:process-frame",{detail:{index:frame.i,kind:frame.kind}}));
}, {once:true});"""),
    )
    for marker, replacement in patches:
        if page.count(marker) != 1:
            raise ValueError(f"{journey_id}: ponto de integração de cena ausente ou ambíguo")
        page = page.replace(marker, replacement, 1)
    if formal:
        # The engine commits actions part-way through a dialogue; frame index alone is not evidence.
        marker = b"const pct=100*time/duration;"
        if page.count(marker) != 1:
            raise ValueError("Ponto de integração do cursor de artefatos ausente")
        page = page.replace(marker, b"""if(window.lastTraceCursor!==committedBeat){window.lastTraceCursor=committedBeat;document.dispatchEvent(new CustomEvent('living-studio:trace-cursor',{detail:committedBeat}));}""" + marker, 1)
        # Keep the native document counter available to legacy player only.
        marker = b"$('artifactCount').textContent=ac;$('artifactCount').hidden=!ac;$('openArtifacts').title="
        start = page.index(marker)
        end = page.index(b"if(window.lastTraceCursor", start)
        page = page[:start] + page[end:]
        marker = b'  const id=new URLSearchParams(location.search).get("cena");'
        page = page.replace(marker, b"""
  $('openArtifacts').onclick=()=>showStudioView('artifacts');
  document.addEventListener('living-studio:trace-legacy',()=>{clock.pause();showArtifacts();});
  document.addEventListener('living-studio:trace-record',event=>{
    clock.pause();const {id,kind}=event.detail;
    if(kind==='artifact')showArtifact(id);else if(kind==='solution')showLinked('solution',id);else showIssue(id);
  });
  document.addEventListener('living-studio:trace-seek',event=>{
    const target=frames.find(frame=>frame.kind==='dialogue'&&DATA.beatIds[frame.i]===event.detail);
    if(target){if(tour.active)tour.finish();clock.pause();showStudioView('scene');clock.seek(target.start+target.plan.commit);}
  });
""" + marker, 1)
        marker = b'  const frame=frames[currentFrame];'
        page = page.replace(marker, b"  document.dispatchEvent(new CustomEvent('living-studio:trace-cursor',{detail:committedBeat}));\n" + marker, 1)
    return page
