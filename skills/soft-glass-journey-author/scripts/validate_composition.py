#!/usr/bin/env python3
"""Semantic validation of editorial sidecar; not runtime or visual approval."""
import argparse
import json
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "references/composition.schema.json").read_text())

def unique(items, key, label):
    result = {item[key]: item for item in items}
    if len(result) != len(items):
        raise ValueError("duplicate " + label)
    return result

def rect_ok(r):
    return r["x"] + r["w"] <= 1.000000001 and r["y"] + r["h"] <= 1.000000001

def validate(package, plan):
    Draft202012Validator(SCHEMA).validate(plan)
    if package.get("format") != "soft-glass.journey/1":
        raise ValueError("expected legacy Journey Package")
    scenario = package["scenario"]
    journey = unique(scenario["beats"], "id", "journey beat")
    aliases = scenario.get("actorAvatars", {})
    catalog = plan["catalog"]
    assets = unique(catalog["assets"], "id", "asset")
    characters = unique(catalog["characters"], "id", "character")
    scenes = unique(catalog["scenes"], "id", "scene")
    variants = {}
    for char_id, char in characters.items():
        variants[char_id] = unique(char["variants"], "id", "variant")
        for v in char["variants"]:
            if v["assetId"] not in assets:
                raise ValueError("unknown variant asset")
            if char_id == "ai-agent" and v["posture"] != "floating":
                raise ValueError("AI agent must float")
    views = {}
    for scene_id, scene in scenes.items():
        views[scene_id] = unique(scene["views"], "framing", "framing")
        for view in scene["views"]:
            slots = unique(view["slots"], "id", "slot")
            layers = view["slots"] + view["foreground"]
            if not 0 <= view["minParticipants"] <= view["maxParticipants"] <= len(slots):
                raise ValueError("participant limits")
            if len({l["depth"] for l in layers}) != len(layers) or not all(rect_ok(l["rect"]) for l in layers):
                raise ValueError("ambiguous depth or invalid rectangle")
            if any(x not in assets for x in [view["backgroundAssetId"]] + [l["assetId"] for l in view["foreground"]]):
                raise ValueError("unknown environment asset")
    for beat_id, beat in unique(plan["beats"], "beatId", "composition beat").items():
        if beat_id not in journey or beat["sceneId"] not in views or beat["framing"] not in views[beat["sceneId"]]:
            raise ValueError("unknown beat, scene or framing")
        view = views[beat["sceneId"]][beat["framing"]]
        slots = unique(view["slots"], "id", "slot")
        cast = unique(beat["cast"], "characterId", "participant")
        unique(beat["cast"], "slotId", "occupied slot")
        if not view["minParticipants"] <= len(cast) <= view["maxParticipants"]:
            raise ValueError("cast exceeds view limits")
        speaker = journey[beat_id].get("speaker")
        if speaker and aliases.get(speaker, speaker) not in cast:
            raise ValueError("speaker not in cast")
        for char_id, participant in cast.items():
            if char_id not in variants or participant["variantId"] not in variants[char_id] or participant["slotId"] not in slots:
                raise ValueError("unknown character, variant or slot")
            v = variants[char_id][participant["variantId"]]
            slot = slots[participant["slotId"]]
            if v["posture"] not in slot["postures"] or v["orientation"] not in slot["orientations"] or beat["framing"] not in v["framings"]:
                raise ValueError("incompatible variant and slot")
    return {"valid": True, "beats": len(plan["beats"]), "scope": "editorial only; no image or runtime approval"}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("journey", type=Path)
    p.add_argument("composition", type=Path)
    a = p.parse_args()
    print(json.dumps(validate(json.loads(a.journey.read_text()), json.loads(a.composition.read_text()))))
