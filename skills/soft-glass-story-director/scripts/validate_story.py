#!/usr/bin/env python3
"""Validate editorial outline and timeline; not a Journey Package validator."""
import argparse
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from validate_shared import check, validate_handoff


def validate(path, handoff_path):
    root = Path(__file__).resolve().parents[1]
    manifest, handoff_schema = check()
    schema = json.loads((root / "references/STORY_OUTLINE_SCHEMA.json").read_text())
    Draft202012Validator.check_schema(schema)
    story = json.loads(path.read_text())
    Draft202012Validator(schema).validate(story)
    handoff = json.loads(handoff_path.read_text())
    validate_handoff(handoff_path, manifest, handoff_schema)

    def require(ok, message):
        if not ok:
            raise ValueError(message)

    require(path.parent.resolve() == handoff_path.parent.resolve(), "files must share a folder")
    require(story["journeyId"] == handoff["journeyId"], "journeyId mismatch")
    require(handoff["producer"] == "soft-glass-story-director" and handoff["artifact"]["kind"] == "story" and handoff["artifact"]["ref"] == path.name, "wrong handoff")
    require(handoff["artifact"]["status"] == "editorial-draft", "outline is not a validated journey")
    require({g["need"] for g in handoff["gaps"] if g["status"] == "open"} == set(story["gaps"]), "handoff lost gaps")
    for d in story["decisions"]:
        require(not(d["source"] == "agent-proposal" and d["state"] == "confirmed"), "agent decision cannot be confirmed")
        require(any(h["value"] == d["value"] and h["source"] == d["source"] and h["state"] == d["state"] for h in handoff["decisions"]), "handoff lost decision")

    ids = lambda items: [item["id"] for item in items]
    for name in ("chapters", "events", "beats"):
        require(len(ids(story[name])) == len(set(ids(story[name]))), "duplicate " + name + " ID")
    chapter_ids = set(ids(story["chapters"]))
    event_ids = ids(story["events"])
    allowed = json.loads((root / "references/shared/kit-contracts/contracts/scenario.schema.json").read_text())
    event_schema = allowed["properties"]["events"]["items"]
    event_types = {choice["properties"]["type"]["const"] for choice in event_schema["oneOf"]}
    for event in story["events"]:
        require(event["type"] is None or event["type"] in event_types, "unsupported event type")
        require((event["type"] is None) == (event["status"] == "unsupported"), "unsupported event must remain editorial")
    formal_fields = {"processActivityId", "formalRoleId", "artifactIds"}
    formal = any(formal_fields & set(b) for b in story["beats"])
    if formal:
        require(all(formal_fields <= set(b) for b in story["beats"]), "incomplete formal beat references")
        for beat in story["beats"]:
            require(beat["processActivityId"] is not None or not beat["artifactIds"], "external beat cannot link formal artifacts")
            if beat.get("kind") == "narration" or beat.get("speakerId") == "ai-agent":
                require(beat["formalRoleId"] is None, "narrator/AI is not a formal role")
    cursor = -1
    for beat in story["beats"]:
        require(not beat.get("enablerIds") or bool(beat.get("processActivityId")), "external beat cannot link strategic enablers")
        require(beat["chapterId"] in chapter_ids, "beat refers to unknown chapter")
        next_cursor = -1 if beat["throughEvent"] is None else event_ids.index(beat["throughEvent"]) if beat["throughEvent"] in event_ids else -2
        require(next_cursor >= cursor, "unknown or regressing throughEvent")
        cursor = next_cursor
    require(cursor == len(event_ids) - 1, "last beat does not cover all events")
    if any(e["status"] == "unsupported" for e in story["events"]):
        require(any("evento" in gap.lower() for gap in story["gaps"]), "unsupported event needs explicit gap")
    return {"status": "editorial-outline-valid", "journeyId": story["journeyId"], "events": len(event_ids), "beats": len(story["beats"]), "scenario": "not-compiled"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("outline", type=Path)
    parser.add_argument("handoff", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(validate(args.outline, args.handoff), ensure_ascii=False))
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
