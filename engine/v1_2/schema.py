"""Extend the 1.1 schema, leaving earlier versions immutable."""
import json


def install(path):
    schema = json.loads(path.read_text(encoding="utf-8"))
    props = schema["properties"]
    props["contractVersion"] = {"const": "1.2"}
    beat = props["beats"]["items"]
    beat["properties"]["kind"] = {"enum": ["dialogue", "narration"]}
    beat["required"].remove("speaker")
    beat["allOf"] = [
        {"if": {"required": ["kind"], "properties": {"kind": {"const": "narration"}}},
         "then": {"not": {"required": ["speaker"]}},
         "else": {"required": ["speaker"]}}
    ] + beat.get("allOf", [])
    path.write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
