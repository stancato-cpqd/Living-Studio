"""Extend the pinned scenario schema for contract 1.1."""
from copy import deepcopy
import json


def install(path):
    schema = json.loads(path.read_text(encoding="utf-8"))
    props = schema["properties"]
    props["contractVersion"] = {"const": "1.1"}
    props["speechBubble"] = {"const": "detached"}

    events = props["events"]["items"]["oneOf"]
    create = next(event for event in events if event["properties"]["type"]["const"] == "issue.create")
    issue_id = create["properties"]["payload"]["properties"]["id"]
    description = {"type": "string", "minLength": 1, "maxLength": 4000, "pattern": r"\S"}

    def event(kind, actor, fields):
        variant = deepcopy(create)
        variant["properties"]["type"] = {"const": kind}
        variant["properties"]["actor"]["properties"]["kind"] = {"const": actor}
        payload = variant["properties"]["payload"]
        payload["properties"] = fields
        payload["required"] = list(fields)
        return variant

    events.extend([
        event("issue.request", "human", {
            "id": issue_id,
            "operation": {"enum": ["create", "update"]},
            "instruction": description,
        }),
        event("issue.create", "ai", {
            "id": issue_id,
            "kind": {"const": "initiative"},
            "title": create["properties"]["payload"]["properties"]["title"],
            "request": issue_id,
            "description": description,
        }),
        event("issue.update", "ai", {
            "id": issue_id,
            "request": issue_id,
            "description": description,
            "artifacts": {"type": "array", "items": issue_id, "uniqueItems": True, "maxItems": 20},
        }),
    ])
    path.write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
