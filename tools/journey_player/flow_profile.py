"""Project versioned FLSA boards into the pinned adaptive replay compiler.

The catalog remains authoritative for status transitions. The pinned player
uses columns, so its projected edges are a union; the per-ticket validator
is still mandatory and rejects a path valid only for a different workflow.
"""
import copy
import json

from tools.journey_player.flow_validation import LEGACY_COLUMNS


def replay_profile(flow, baseline):
    levels = {}
    for board_id in flow.by_kind["board"]:
        board = flow.entities[board_id]
        level = board["levelId"].upper()
        if level in levels or level not in baseline["levels"]:
            raise ValueError(f"FLSA: quadro sem projeção única no replay: {board_id}")
        original = baseline["levels"][level]
        aliases = {f"{board_id}-{suffix}": key for key, suffix in LEGACY_COLUMNS.get(level, {}).items()}
        old = {c["id"]: c for c in original["columns"]}
        columns, state_columns = [], {}
        for column_id in board["columnIds"]:
            entity = flow.entities[column_id]
            ident = aliases.get(column_id, column_id)
            previous = copy.deepcopy(old.get(ident, {}))
            column = {**previous, "id": ident, "label": entity["title"],
                      "aliases": list(dict.fromkeys([column_id, *previous.get("aliases", []),
                                                    *entity.get("aliases", [])])),
                      "requires": previous.get("requires", [])}
            for mapping in entity["statusMappings"]:
                wf = mapping["workflowId"]
                for state in mapping["stateIds"]:
                    state_columns[wf, state] = ident
            # The legacy replay has one terminal column. Cancelled is not an
            # ordinary move to it; cancellation remains a distinct event.
            columns.append(column)
        edges = set()
        for wf in {key[0] for key in state_columns}:
            for transition in flow.entities[wf]["transitions"]:
                target = transition["to"]
                if flow.states[wf][target]["title"].casefold() == "cancelado":
                    continue
                sources = flow.states[wf] if transition["from"] == "*" else [transition["from"]]
                for source in sources:
                    a, b = state_columns.get((wf, source)), state_columns.get((wf, target))
                    if a and b and a != b and a != columns[-1]["id"]:
                        edges.add((a, b))
        # Projection of the confirmed CPQD business semantics; do not carry
        # historical production/mandatory homologation criteria into FLSA.
        if level == "FL3":
            for c in columns:
                c.pop("commit", None)
                if c["id"] == "execution":
                    c["commit"] = True
        if level == "FL2":
            for c in columns:
                if c["id"] == "ready-production":
                    c["requires"] = [v for v in c["requires"] if v != "homologated"]
                if c["id"] == "done":
                    c["requires"] = ["releaseGenerated"]
                    c["childPolicy"] = "allDone"
        levels[level] = {**original, "columns": columns, "transitions": sorted(edges),
                         "kinds": list(board["itemIds"])}
    return {"version": 1, "id": "flsa-replay", "levels": levels, "metricsLevel": baseline["metricsLevel"]}


def install_replay_profile(compiler, flow):
    """Register a trusted derived profile only in the temporary compiler."""
    kit = compiler.parent.parent
    registry_path = kit / "configuration/registry.json"
    registry = json.loads(registry_path.read_text())
    baseline = json.loads((kit / registry["workflows"]["cpqd@1"]).read_text())
    profile = replay_profile(flow, baseline)
    ref = f"flsa-{flow.reader.process['versao_proposta']}@1"
    target = f"workflows/{ref}.json"
    (kit / target).write_text(json.dumps(profile, ensure_ascii=False), encoding="utf-8")
    registry["workflows"][ref] = target
    registry_path.write_text(json.dumps(registry, ensure_ascii=False), encoding="utf-8")
    return ref
