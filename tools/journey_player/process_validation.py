"""Validate formal journey context separately from the immutable replay contract."""
import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
FORMAT = "soft-glass.process-links/2"
# Only events whose semantics are unambiguous; workflow / metadata changes
# are not automatically formal artifact actions.
EVENT_OPERATIONS = {
    "issue.create": "C", "issue.update": "A", "solution.propose": "C",
    "artifact.create": "C", "artifact.update": "A", "artifact.review": "V",
}
HUMAN_DECISIONS = {"artifact.review", "gate.decide", "solution.decide"}
AUTHORITY = {"executa", "revisa_avalia", "decide_se_autorizado_ou_obtem_decisao_competente",
             "decide", "aprova", "autoriza", "publica"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate_formal_links(data, scenario, reader, *, allow_review=False):
    """Return explicit review findings; reject inconsistent links independently of replay."""
    schema = json.loads((ROOT / "contracts/process-journey-links.schema.json").read_text())
    errors = sorted(Draft202012Validator(schema).iter_errors(data), key=lambda e: list(map(str, e.path)))
    require(not errors, "; ".join(e.message for e in errors))
    require(data["journeyId"] == scenario["id"], "journeyId divergente")
    require((data["processId"], data["processVersion"]) ==
            (reader.process["id"], reader.process["versao_proposta"]), "processo e versão divergentes")
    beats = scenario["beats"]
    events = scenario.get("events", [])
    event_index = {e["id"]: i for i, e in enumerate(events)}
    scope = {r["activityId"]: r["status"] for r in data["scope"]}
    require(len(scope) == len(data["scope"]), "atividade duplicada no escopo")
    require(set(scope) <= set(reader.activity_index), "atividade do escopo inexistente")
    require([r["beatId"] for r in data["scenes"]] == [b["id"] for b in beats],
            "o vínculo formal deve cobrir todos os beats em ordem")
    require(set(data["actorRoles"].values()) <= set(reader.roles), "papel de ator inexistente")
    require(set(data["instances"].values()) <= set(reader.artifacts), "artefato de instância inexistente")
    actor_cast = scenario.get("actorAvatars", {})
    role_map = json.loads((ROOT / "assets/v2/process-role-map.json").read_text())
    cast_map = role_map["roles"] if (role_map["processId"], role_map["processVersion"]) == (
        data["processId"], data["processVersion"]) else {}
    for actor, role in data["actorRoles"].items():
        if cast_map and actor in actor_cast:
            require(actor_cast[actor] in cast_map.get(role, []), f"{actor}: personagem incompatível com papel {role}")
    require(not (set(data["instances"]) & set(data["contextualInstances"])), "instância formal e contextual duplicada")
    findings = []
    covered = set()
    action_events = set()
    cursor = -1
    for beat, row in zip(beats, data["scenes"]):
        key = beat["id"]
        activity = row["activityId"]
        role = row["roleId"]
        next_cursor = event_index[beat["throughEvent"]] if beat.get("throughEvent") else -1
        require(next_cursor >= cursor, f"{key}: cursor regressivo")
        if role is not None:
            require(role in reader.roles, f"{key}: papel inexistente")
            if cast_map:
                require(beat.get("speaker") in cast_map.get(role, []), f"{key}: personagem incompatível com papel {role}")
        elif beat.get("speaker") and beat["speaker"] != "ai-agent":
            require(bool(row.get("reason")), f"{key}: papel não resolvido sem justificativa")
        if activity is None:
            require(row.get("reason") and not row["artifactIds"] and not row["actions"] and not row.get("enablerIds"),
                    f"{key}: contexto externo exige justificativa e não pode indicar ações formais")
        else:
            require(activity in scope and scope[activity] == "represented", f"{key}: atividade fora do escopo representado")
            covered.add(activity)
            allowed = {i["artefato_id"] for i in reader.activities[activity].get("fluxo_artefatos", [])}
            require(set(row["artifactIds"]) <= allowed, f"{key}: artefato fora do fluxo")
            require(set(row.get("enablerIds", [])) <= set(getattr(reader, "enabler_guidance", {}).get(activity, {})),
                    f"{key}: habilitador fora das orientações da atividade")
        for action in row["actions"]:
            eid, instance, op = action["eventId"], action["instanceId"], action["operation"]
            require(eid in event_index and cursor < event_index[eid] <= next_cursor and eid not in action_events,
                    f"{key}: evento {eid} fora do intervalo ou duplicado")
            action_events.add(eid)
            e = events[event_index[eid]]
            require(e["payload"].get("id") == instance and instance in data["instances"],
                    f"{eid}: instância não corresponde ao evento")
            require(EVENT_OPERATIONS.get(e["type"]) == op, f"{eid}: operação não corresponde ao evento")
            artifact_id = data["instances"][instance]
            require(artifact_id in row["artifactIds"], f"{eid}: artefato não declarado no beat")
            actor = e["actor"]
            if actor["kind"] == "ai":
                require(e["type"] not in HUMAN_DECISIONS, f"{eid}: decisão humana executada por IA")
                request_id = e["payload"].get("request")
                require(request_id in event_index and event_index[request_id] < event_index[eid],
                        f"{eid}: execução IA sem solicitação humana anterior")
                request = events[event_index[request_id]]
                require(request["type"] == "issue.request" and request["actor"]["kind"] == "human" and
                        request["payload"].get("id") == instance and
                        request["payload"].get("operation") == {"C": "create", "A": "update"}.get(op),
                        f"{eid}: solicitação humana incompatível")
                actor = request["actor"]
            formal_role = data["actorRoles"].get(actor["id"])
            require(formal_role is not None, f"{eid}: ator humano sem papel formal")
            operations = [o for interaction in reader.artifacts[artifact_id]["interacoes"]
                          if interaction["atividade_id"] == activity
                          for occurrence in interaction["ocorrencias"]
                          for o in occurrence["por_operacao"] if o["operacao"] == op]
            compatible = [r for o in operations for r in o["responsabilidades"] if r["papel_id"] == formal_role]
            problem = None
            if not operations:
                problem = f"{op} não previsto para {artifact_id} em {activity}"
            elif not compatible or (e["type"] in HUMAN_DECISIONS and not any(r["tipo"] in AUTHORITY for r in compatible)):
                problem = f"papel {formal_role} sem responsabilidade/autoridade compatível para {op}"
            if problem:
                require(allow_review and scenario["id"] == "jatai-autosservico-cap01-piloto" and
                        (eid, activity, artifact_id, op) in {("EV-014", "D.1", "ART-002", "A"),
                                                             ("EV-023", "D.2", "ART-002", "A")}
                        and action.get("reviewReason"), f"{eid}: {problem}")
                findings.append({"eventId": eid, "beatId": key, "message": problem, "reason": action["reviewReason"]})
            else:
                require(not action.get("reviewReason"), f"{eid}: justificativa de revisão sem divergência")
        cursor = next_cursor
    require(covered == {k for k, v in scope.items() if v == "represented"}, "atividade representada sem beat")
    for e in events:
        # Ground CPQD's canonical record kinds, rather than allowing a known
        # initiative/solution to be relabelled as contextual or another artifact.
        if data["processId"] == "CPQD-DESENVOLVER-SOFTWARE":
            kind = e["payload"].get("kind")
            expected = {"initiative": "ART-002", "epic": "ART-007", "story": "ART-008"}.get(kind) if e["type"] == "issue.create" else (
                "ART-003" if e["type"] == "solution.propose" else None)
            if expected:
                require(data["instances"].get(e["payload"]["id"]) == expected,
                        f"{e['id']}: tipo de registro canônico exige {expected}")
        require(e["type"] not in HUMAN_DECISIONS or e["actor"]["kind"] == "human",
                f"{e['id']}: decisão humana executada por IA")
        if e["type"] in EVENT_OPERATIONS:
            instance = e["payload"].get("id")
            require(instance in data["instances"] or instance in data["contextualInstances"],
                    f"{e['id']}: instância sem classificação formal ou contextual")
            if instance in data["instances"]:
                require(e["id"] in action_events, f"{e['id']}: operação de instância formal não anotada")
    return findings
