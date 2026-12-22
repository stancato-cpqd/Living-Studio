"""Projection of validated process links and replay events; no new replay state."""
from html import escape
import json

from tools.process_studio.artifact_types import artifact_icon
from tools.process_studio.preview import ACTION_BADGES, artifact_actions, artifact_action_details, href

# Supplementary actions are never formal operations. Keep labels distinct.
EXTRA = {
    "issue.request": "Solicitação humana", "issue.assign": "Responsável alterado",
    "issue.move": "Status do ticket alterado", "issue.participant.add": "Participante incluído",
    "evidence.record": "Evidência registrada", "artifact.revise": "Revisão de documento",
    "solution.decide": "Decisão sobre solução", "artifact.review": "Documento revisado",
    "issue.create": "Criado", "artifact.create": "Criado", "solution.propose": "Proposta registrada",
    "issue.update": "Atualizado", "artifact.update": "Atualizado",
}


def trace_data(reader, data, scenario, findings, route):
    events = scenario.get("events", [])
    index = {e["id"]: i for i, e in enumerate(events)}
    by_event = {e["id"]: e for e in events}
    instance_types = data["instances"]
    records = {}
    for key, artifact in instance_types.items():
        item = reader.artifacts[artifact]
        records[key] = {"id": key, "type": artifact, "kind": item["nome"],
                        "icon": artifact_icon(item), "source": href(route, reader.artifact_pages[artifact]),
                        "events": [], "activities": [], "reason": ""}
    for key, reason in data["contextualInstances"].items():
        records[key] = {"id": key, "type": None, "kind": "Artefato auxiliar",
                        "icon": artifact_icon({"tipo_visual": "outro"}), "source": None,
                        "events": [], "activities": [], "reason": reason}
    for record in records.values():
        record.update(title=record["kind"], viewer=None)
    issues = {f["eventId"]: f for f in findings}
    actor_roles = data["actorRoles"]

    def actor_label(actor):
        if actor["kind"] == "ai":
            return "Agente de IA · " + actor["id"]
        role = actor_roles.get(actor["id"])
        return reader.roles[role]["nome"] + " · " + actor["id"] if role else actor["id"]

    def detail(event):
        p = event["payload"]
        kind = event["type"]
        if kind == "issue.move":
            return "Destino: " + p["to"]
        if kind in ("artifact.review", "solution.decide"):
            decision = p.get("decision", "")
            return {"approved": "Aprovado", "rejected": "Rejeitado", "changesRequested": "Ajustes solicitados"}.get(decision, decision)
        if kind in ("issue.assign", "issue.participant.add"):
            return actor_label(p["person"])
        return p.get("instruction") or p.get("reference") or p.get("hypothesis") or p.get("description") or ""

    cursor = -1
    for beat_index, (beat, row) in enumerate(zip(scenario["beats"], data["scenes"])):
        end = index[beat["throughEvent"]] if beat.get("throughEvent") else -1
        acts = {a["eventId"]: a for a in row["actions"]}
        activity = row["activityId"]
        activity_label = activity + " · " + reader.activities[activity]["nome"] if activity else "Fora do processo"
        for event in events[cursor + 1:end + 1]:
            payload, etype = event["payload"], event["type"]
            key = payload.get("id")
            if key not in records:
                continue
            record = records[key]
            if etype in ("issue.create", "artifact.create", "solution.propose"):
                record["title"] = payload.get("title") or payload.get("hypothesis") or record["kind"]
                record["viewer"] = {"issue.create": "issue", "artifact.create": "artifact",
                                    "solution.propose": "solution"}[etype]
                if record["type"] is None:
                    record["kind"] = payload.get("kind", record["kind"])
                    record["icon"] = artifact_icon({"tipo_visual": "documento" if etype == "artifact.create" else "ticket"})
            action = acts.get(event["id"])
            if not action and etype not in EXTRA:
                continue
            label, tone = ACTION_BADGES[action["operation"]] if action else (EXTRA[etype], "unspecified")
            lifecycle = bool(action) or etype in ("issue.create", "artifact.create", "solution.propose",
                                                  "issue.update", "artifact.update", "artifact.review", "artifact.revise", "solution.decide")
            delegated = by_event.get(payload.get("request"))
            related = [p for p in [payload.get("issue"), payload.get("initiative"), payload.get("parent"),
                                   *payload.get("artifacts", [])] if isinstance(p, str) and p in records and p != key]
            record["events"].append({
                "id": event["id"], "index": beat_index, "beat": beat["id"], "activity": activity,
                "activityLabel": activity_label, "label": label, "tone": tone, "formal": bool(action),
                "lifecycle": lifecycle, "actor": actor_label(event["actor"]),
                "requestedBy": actor_label(delegated["actor"]) if delegated else None,
                "detail": detail(event), "review": issues.get(event["id"]),
                "related": list(dict.fromkeys(related)), "day": event["day"],
            })
            if activity and activity not in record["activities"]:
                record["activities"].append(activity)
        cursor = end

    # Each expected type is sourced from the exact release and scoped activity.
    expected = {}
    for scope in data["scope"]:
        if scope["status"] == "omitted":
            continue
        activity = scope["activityId"]
        for flow in reader.activities[activity].get("fluxo_artefatos", []):
            key = flow["artefato_id"]
            artifact = reader.artifacts[key]
            item = expected.setdefault(key, {"id": key, "name": artifact["nome"],
                "icon": artifact_icon(artifact), "source": href(route, reader.artifact_pages[key]), "activities": []})
            item["activities"].append({"id": activity, "label": activity + " · " + reader.activities[activity]["nome"],
                "status": scope["status"], "reason": scope["reason"],
                "operations": artifact_actions(artifact, activity, reader.operations),
                "operationDetails": artifact_action_details(artifact, activity, reader.operations)})
    return {"records": list(records.values()), "expected": list(expected.values())}


def trace_markup(trace):
    raw = escape(json.dumps(trace, ensure_ascii=False), quote=True)
    return (f'<section id="artifactTraceView" class="panel studio-secondary artifact-trace-view" hidden data-trace="{raw}">'
            '<header class="trace-view-header"><div><h2>Artefatos da jornada</h2>'
            '<p class="sub">Evolução até o momento da reprodução.</p></div>'
            '<button type="button" class="pill" id="traceOpenLegacy">Documentos e decisões</button></header>'
            '<div class="trace-filter"><label for="traceSearch">Buscar artefato</label>'
            '<input id="traceSearch" type="search" placeholder="Chave, nome ou tipo"></div>'
            '<div id="traceList" class="trace-list"></div><div id="traceExpected" class="trace-expected"></div></section>')


def trace_dialog():
    return ('<dialog id="artifactTraceDialog" class="journey-process-dialog journey-context-dialog" aria-labelledby="traceTitle">'
            '<header class="journey-process-header"><div><h2 id="traceTitle">Histórico do artefato</h2>'
            '<p id="traceSubtitle"></p></div><form method="dialog"><button type="submit" '
            'class="journey-dialog-close" aria-label="Fechar histórico">×</button></form></header>'
            '<div class="journey-process-body" id="traceDetail"></div></dialog>')
