"""Explicit, revision-bound projection of catalog boards into the pinned replay.

Only catalog transitions generate edges. The local policy supplies the
presentation IDs, replay constraints and event vocabulary; never inherit
another process's baseline.
"""
import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]


def load_replay_policy(flow, binding_path):
    path = binding_path.parent / "replay" / (flow.data["catalogId"] + ".json")
    if not path.is_file():
        return None
    from tools.process_studio.flow_management import read_json
    policy = read_json(path)
    Draft202012Validator(read_json(ROOT / "contracts/process-flow-replay.schema.json")).validate(policy)
    if (policy["processId"], policy["catalogId"]) != (flow.reader.process["id"], flow.data["catalogId"]):
        raise ValueError("Perfil de replay: identidade de processo ou catálogo divergente")
    if flow.reader.process["versao_proposta"] not in policy["revisions"]:
        return None
    validate_policy(flow, policy)
    return policy


def validate_policy(flow, policy):
    def fail(message):
        raise ValueError("Perfil de replay: " + message)
    if set(policy.get("legacyWorkflowRefs", {})) - set(policy["revisions"]):
        fail("alias de workflow sem revisão declarada")
    if (set(policy.get("createEvents", {})) & set(policy.get("transitionEvents", {}))):
        fail("evento com duas operações")
    from tools.journey_player.flow_validation import CREATE_EVENTS, TRANSITION_EVENTS
    if set(policy.get("createEvents", {})) - CREATE_EVENTS or set(policy.get("transitionEvents", {})) - TRANSITION_EVENTS:
        fail("operação de evento especial incompatível com o compilador")
    boards = policy["boards"]
    if set(boards) != set(flow.by_kind["board"]):
        fail("quadros devem corresponder ao catálogo")
    for board_id, spec in boards.items():
        if set(spec["columns"]) != set(flow.entities[board_id]["columnIds"]):
            fail(f"colunas divergentes: {board_id}")
    for wf, states in policy.get("excludedStates", {}).items():
        if wf not in flow.states or not set(states) <= flow.states[wf].keys():
            fail(f"estados excluídos inválidos: {wf}")
    for item, choices in policy.get("workflowByParent", {}).items():
        flow.require(item, "item")
        for parent, wf in choices.items():
            if parent != "default":
                flow.require(parent, "item")
            if item not in flow.require(wf, "workflow")["itemIds"]:
                fail(f"workflow contextual incompatível: {item}/{wf}")
    for spec in policy.get("createEvents", {}).values():
        flow.require(spec["item"], "item")
        if "parentItem" in spec:
            flow.require(spec["parentItem"], "item")
    for spec in policy.get("transitionEvents", {}).values():
        flow.require(spec["item"], "item")
        for targets in (spec["targets"], spec.get("rejectedTargets", {})):
            for wf, state in targets.items():
                if spec["item"] not in flow.require(wf, "workflow")["itemIds"] or state not in flow.states[wf]:
                    fail(f"destino de evento incompatível: {wf}/{state}")
    replay_profile(flow, policy=policy)


def replay_profile(flow, *, policy=None):
    """Project only the explicit policy of the selected revision."""
    policy = policy if policy is not None else flow.replay_policy
    if policy is None:
        raise ValueError("Catálogo sem perfil de replay explícito")
    levels, used_kinds = {}, set()
    for board_id, spec in policy["boards"].items():
        board = flow.entities[board_id]
        level = spec["level"]
        if level in levels or used_kinds.intersection(board["itemIds"]):
            raise ValueError(f"Perfil de replay: quadro sem projeção única: {board_id}")
        used_kinds.update(board["itemIds"])
        columns, state_columns = [], {}
        for column_id in board["columnIds"]:
            entity = flow.entities[column_id]
            meta = spec["columns"][column_id]
            ident = meta["id"]
            columns.append({**meta, "label": entity["title"],
                            "aliases": list(dict.fromkeys([column_id, *meta.get("aliases", []), *entity.get("aliases", [])])),
                            "requires": meta.get("requires", [])})
            for mapping in entity["statusMappings"]:
                wf = mapping["workflowId"]
                for state in mapping["stateIds"]:
                    if (wf, state) in state_columns:
                        raise ValueError(f"Perfil de replay: estado em múltiplas colunas: {wf}/{state}")
                    state_columns[wf, state] = ident
        ids = [c["id"] for c in columns]
        if len(set(ids)) != len(ids):
            raise ValueError(f"Perfil de replay: IDs de coluna duplicados em {board_id}")
        names = set()
        for col in columns:
            local = {v.casefold() for v in (col["id"], col["label"], *col["aliases"])}
            if names & local:
                raise ValueError(f"Perfil de replay: aliases de coluna ambíguos: {board_id}")
            names.update(local)
        edges = set()
        for wf in {key[0] for key in state_columns}:
            for transition in flow.entities[wf]["transitions"]:
                target = transition["to"]
                if target in policy.get("excludedStates", {}).get(wf, []):
                    continue
                sources = flow.states[wf] if transition["from"] == "*" else [transition["from"]]
                for source in sources:
                    a, b = state_columns.get((wf, source)), state_columns.get((wf, target))
                    if a and b and a != b and a != ids[-1]:
                        edges.add((a, b))
        levels[level] = {"label": spec["label"], "parentLevel": spec.get("parentLevel"),
                         "columns": columns, "transitions": sorted(edges), "kinds": list(board["itemIds"])}
    for level, row in levels.items():
        seen, parent = {level}, row["parentLevel"]
        while parent is not None:
            if parent in seen or parent not in levels:
                raise ValueError(f"Perfil de replay: nível pai inválido: {level}")
            seen.add(parent)
            parent = levels[parent]["parentLevel"]
    if policy["metricsLevel"] not in levels:
        raise ValueError("Perfil de replay: nível de métricas desconhecido")
    profile = {"version": 1, "id": policy["id"], "levels": levels, "metricsLevel": policy["metricsLevel"]}
    schema = json.loads((ROOT / "contracts/v1/workflow.schema.json").read_text())
    Draft202012Validator(schema).validate(json.loads(json.dumps(profile)))
    return profile


def install_replay_profile(compiler, flow):
    """Register the derived profile in the temporary compiler, namespaced by identity."""
    kit = compiler.parent.parent
    registry_path = kit / "configuration/registry.json"
    registry = json.loads(registry_path.read_text())
    profile = replay_profile(flow)
    identity = [flow.reader.process["id"], flow.reader.process["versao_proposta"], flow.data["catalogId"]]
    digest = hashlib.sha256(json.dumps(identity).encode()).hexdigest()[:24]
    ref = f"process-replay-{digest}@1"
    target = f"workflows/{ref}.json"
    (kit / target).write_text(json.dumps(profile, ensure_ascii=False), encoding="utf-8")
    registry["workflows"][ref] = target
    registry_path.write_text(json.dumps(registry, ensure_ascii=False), encoding="utf-8")
    return ref
