#!/usr/bin/env python3
"""Check editorial plan and candidate against the actual reducer if supplied."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from validate_shared import check, validate_handoff


def validate(plan_path, handoff_path, engine=None):
    root = Path(__file__).resolve().parents[1]
    manifest, handoff_schema = check()
    schema = json.loads((root / "references/WORKFLOW_PLAN_SCHEMA.json").read_text())
    Draft202012Validator.check_schema(schema)
    plan = json.loads(plan_path.read_text())
    Draft202012Validator(schema).validate(plan)
    handoff = json.loads(handoff_path.read_text())
    validate_handoff(handoff_path, manifest, handoff_schema)

    def require(ok, message):
        if not ok:
            raise ValueError(message)

    require(plan_path.parent.resolve() == handoff_path.parent.resolve(), "files must share a folder")
    require(handoff["journeyId"] == plan["journeyId"], "journeyId mismatch")
    require(handoff["producer"] == "soft-glass-workflow-designer" and handoff["artifact"]["kind"] == "workflow", "wrong producer or artifact")
    require(handoff["artifact"]["ref"] == plan_path.name, "wrong artifact ref")
    require(handoff["artifact"]["status"] == "editorial-draft", "profile not approved or registered by this check")
    require(not(plan["source"] == "agent-proposal" and plan["state"] == "confirmed"), "agent proposal cannot be confirmed")
    require(plan["source"] != "source-document" or bool(plan.get("sourceRef")), "document decision needs sourceRef")
    require(all(not (r["source"] == "agent-proposal" and r["state"] == "confirmed") for r in plan["responsibilities"]), "role proposal cannot be confirmed")
    require({g["need"] for g in handoff["gaps"] if g["status"] == "open"} == set(plan["gaps"]), "handoff lost gaps")
    require(any(d["value"] == plan["reason"] and d["source"] == plan["source"] and d["state"] == plan["state"] for d in handoff["decisions"]), "handoff lost workflow decision")
    if plan["mode"] == "none":
        require(plan["profileRef"] is None and not plan["registered"], "narrative mode cannot name a profile")
        return {"status": "structurally-valid", "mode": "none"}
    require(plan["profileRef"] is not None and Path(plan["profileRef"]).name == plan["profileRef"], "profileRef must be a local filename")
    require(not plan["registered"], "registration must be verified externally, not self-declared")
    if plan["mode"] == "reuse":
        return {"status": "structurally-valid", "mode": "reuse", "profile": "not verified in destination"}
    profile_path = plan_path.parent / plan["profileRef"]
    profile = json.loads(profile_path.read_text())
    workflow_schema = json.loads((root / "references/shared/kit-contracts/contracts/workflow.schema.json").read_text())
    Draft202012Validator(workflow_schema).validate(profile)
    require(engine is not None and engine.is_file(), "candidate profile needs actual engine.js for reducer validation")
    node = "const E=require(process.argv[1]),p=require(process.argv[2]);E.validateWorkflow(p);console.log('reducer-valid');"
    result = subprocess.run(["node", "-e", node, str(engine.resolve()), str(profile_path.resolve())], capture_output=True, text=True)
    require(result.returncode == 0, "reducer rejected profile: " + result.stderr.strip())
    return {"status": "reducer-valid", "mode": "candidate", "profileId": profile["id"], "scenario": "not-tested", "registration": "pending"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("plan", type=Path)
    parser.add_argument("handoff", type=Path)
    parser.add_argument("--engine", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(validate(args.plan, args.handoff, args.engine), ensure_ascii=False))
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
