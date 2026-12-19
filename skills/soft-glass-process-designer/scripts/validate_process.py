#!/usr/bin/env python3
"""Validate a process proposal and its editorial handoff; not business acceptance."""
import argparse
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from validate_shared import SHARED, check, validate_handoff


def validate(process_path: Path, handoff_path: Path):
    manifest, handoff_schema = check()
    schema = json.loads((Path(__file__).resolve().parents[1] / "references" / "PROCESS_MAP_SCHEMA.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    process = json.loads(process_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(process)
    handoff = json.loads(handoff_path.read_text(encoding="utf-8"))
    validate_handoff(handoff_path, manifest, handoff_schema)

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    require(handoff["journeyId"] == process["journeyId"], "journeyId mismatch")
    require(handoff["producer"] == "soft-glass-process-designer" and handoff["artifact"]["kind"] == "process", "wrong handoff producer or artifact")
    require(handoff["artifact"]["ref"] == process_path.name, "artifact ref must name the process file in the same folder")
    require(process_path.parent.resolve() == handoff_path.parent.resolve(), "process and handoff must share a folder")
    require(handoff["artifact"]["status"] != "validated", "structural checks cannot validate the business process")
    require(handoff["validation"]["status"] in ("not-tested", "passed"), "handoff validation status contradicts structural check")
    if handoff["validation"]["status"] == "passed":
        require(bool(handoff["validation"]["evidence"]), "passed handoff needs structural evidence")

    steps = process["process"]["steps"]
    require(len({step["id"] for step in steps}) == len(steps), "duplicate step IDs")
    require(bool(steps) == (process["process"]["mode"] != "none"), "process mode and steps disagree")

    formal = process["process"].get("formalReference")
    if formal is not None:
        require(process["process"]["mode"] == "formal", "formalReference requires formal mode")
        scope = {r["activityId"]: r["status"] for r in formal["scope"]}
        require(len(scope) == len(formal["scope"]), "duplicate formal scope activity")
        require(all(s.get("formalActivityId") in scope for s in steps), "step without formal activity in scope")
        require({s["formalActivityId"] for s in steps} >= {k for k, status in scope.items() if status == "represented"},
                "represented activity missing from steps")
    claims = list(process["case"].values()) + [process["process"]["rationale"]] + process["decisions"]
    for claim in claims:
        require(not (claim["source"] == "agent-proposal" and claim["state"] == "confirmed"), "agent proposal cannot be confirmed")
        if claim["source"] == "source-document":
            require(bool(claim.get("reference")), "source-document claim needs reference")
    for step in steps:
        require(not (step["source"] == "agent-proposal" and step["state"] == "confirmed"), "agent step cannot be confirmed")
    if process["process"]["mode"] == "formal":
        require(all(s["state"] == "confirmed" and s["source"] != "agent-proposal" for s in steps), "formal process needs confirmed sourced steps")
        require(process["process"]["rationale"]["state"] == "confirmed", "formal process needs confirmed rationale")
    if process["process"]["mode"] != "formal":
        require(handoff["artifact"]["status"] == "editorial-draft", "unconfirmed process must be editorial-draft")

    open_gaps = {g["need"] for g in handoff["gaps"] if g["status"] == "open"}
    require(open_gaps == {g["need"] for g in process["gaps"]}, "handoff gaps must preserve all process gaps")
    for claim in process["decisions"]:
        require(any(d["value"] == claim["value"] and d["source"] == claim["source"] and d["state"] == claim["state"] for d in handoff["decisions"]), "handoff lost a decision or its provenance")
    return {"status": "structurally-valid", "journeyId": process["journeyId"], "mode": process["process"]["mode"], "steps": len(steps)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("process", type=Path)
    parser.add_argument("handoff", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(validate(args.process, args.handoff), ensure_ascii=False))
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
