#!/usr/bin/env python3
"""Cross-check scene directions against a Story Director outline, not runtime assets."""
import argparse
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from validate_shared import check, validate_handoff


def validate(plan_path, handoff_path, story_path):
    root = Path(__file__).resolve().parents[1]
    manifest, handoff_schema = check()
    schema = json.loads((root / "references/SCENE_PLAN_SCHEMA.json").read_text())
    Draft202012Validator.check_schema(schema)
    plan = json.loads(plan_path.read_text())
    Draft202012Validator(schema).validate(plan)
    handoff = json.loads(handoff_path.read_text())
    validate_handoff(handoff_path, manifest, handoff_schema)
    story = json.loads(story_path.read_text())

    def require(ok, message):
        if not ok:
            raise ValueError(message)

    require(plan_path.parent.resolve() == handoff_path.parent.resolve(), "plan and handoff must share folder")
    require(plan["journeyId"] == story["journeyId"] == handoff["journeyId"], "journeyId mismatch")
    require(handoff["producer"] == "soft-glass-scene-studio" and handoff["artifact"]["kind"] == "scene" and handoff["artifact"]["ref"] == plan_path.name, "wrong handoff")
    require(handoff["artifact"]["status"] == "editorial-draft", "scene direction is not a registered asset")
    require({g["need"] for g in handoff["gaps"] if g["status"] == "open"} == set(plan["gaps"]), "handoff lost gaps")
    beats = {b["id"]: b for b in story["beats"]}
    seen = set()
    scene_ids = set()
    for scene in plan["scenes"]:
        require(scene["id"] not in scene_ids, "duplicate scene ID")
        scene_ids.add(scene["id"])
        people = [p["characterId"] for p in scene["participants"]]
        require(len(people) == len(set(people)), "duplicate participant")
        for beat_id in scene["beatIds"]:
            require(beat_id in beats and beat_id not in seen, "unknown or repeated beat")
            require(beats[beat_id]["sceneId"] in (None, scene["id"]), "scene ID differs from story")
            if beats[beat_id].get("kind") == "narration":
                require("speakerId" not in beats[beat_id], "narration cannot have a speaker")
            else:
                require(beats[beat_id].get("speakerId") in people, "speaker missing from scene")
            seen.add(beat_id)
        for asset in scene["assets"]:
            require(asset["status"] != "registered-verified" or asset["verification"], "registered asset requires real verification evidence")
            require(asset["status"] == "registered-verified" or asset["verification"] is None, "candidate must not claim registry verification")
        if scene["mobileCheck"] == "passed" or scene["reducedMotionCheck"] == "passed":
            require(any(a["status"] == "registered-verified" for a in scene["assets"]), "passing device check needs verified asset")
    require(seen == set(beats), "every beat needs one scene")
    return {"status": "editorial-scene-valid", "scenes": len(scene_ids), "beats": len(seen), "visualQa": "not-tested"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("plan", type=Path)
    parser.add_argument("handoff", type=Path)
    parser.add_argument("story", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(validate(args.plan, args.handoff, args.story), ensure_ascii=False))
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
