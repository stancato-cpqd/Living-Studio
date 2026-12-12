#!/usr/bin/env python3
"""Structural validation of a candidate layered environment."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from jsonschema import Draft202012Validator
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "references/composition.schema.json").read_text())
FILE = re.compile(r"images/[A-Za-z0-9][A-Za-z0-9_-]*\.(png|webp)")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def references():
    manifest = json.loads((ROOT / "assets/published/manifest.json").read_text())
    refs = {}
    for ref in manifest["references"]:
        ident = ref["sceneId"]
        if ident in refs or digest(ROOT / ref["file"]) != ref["sha256"]:
            raise ValueError("published reference mismatch: " + ident)
        refs[ident] = ref["sha256"]
    if len(refs) != 6:
        raise ValueError("incomplete scene references")
    return manifest, refs


def rect_ok(rect):
    return rect["x"] + rect["w"] <= 1.000000001 and rect["y"] + rect["h"] <= 1.000000001


def check(root):
    root = Path(root).resolve()
    manifest, refs = references()
    data = json.loads((root / "scene-composition.json").read_text())
    schema = {"$schema": SCHEMA["$schema"], "$defs": SCHEMA["$defs"],
              "type": "object", "additionalProperties": False,
              "required": ["format", "compositionVersion", "revision", "scene", "assets", "files"],
              "properties": {"format": {"const": "soft-glass.scene-composition-draft/1"},
                             "compositionVersion": {"const": "0.1-draft"},
                             "revision": {"type": "integer", "minimum": 1},
                             "scene": {"$ref": "#/$defs/scene"},
                             "assets": {"type": "array", "minItems": 1, "items": {"$ref": "#/$defs/asset"}},
                             "files": {"type": "object", "additionalProperties": {"type": "string"}}}}
    Draft202012Validator(schema).validate(data)
    scene = data["scene"]
    for ref in scene["references"]:
        if ref["journeyId"] not in manifest["journeys"] or refs.get(ref["sceneId"]) != ref["sha256"]:
            raise ValueError("unverified published scene reference")
    assets = {a["id"]: a for a in data["assets"]}
    if len(assets) != len(data["assets"]) or set(assets) != set(data["files"]) or len(set(data["files"].values())) != len(assets):
        raise ValueError("duplicate asset or inconsistent files")
    views = scene["views"]
    if len({v["framing"] for v in views}) != len(views):
        raise ValueError("duplicate framing")
    backgrounds, foregrounds = set(), set()
    for view in views:
        slots = view["slots"]
        layers = slots + view["foreground"]
        if not 0 <= view["minParticipants"] <= view["maxParticipants"] <= len(slots):
            raise ValueError("inconsistent participant limits")
        if len({s["id"] for s in slots}) != len(slots):
            raise ValueError("duplicate slot")
        if len({s["depth"] for s in layers}) != len(layers) or any(not rect_ok(s["rect"]) for s in layers):
            raise ValueError("ambiguous depth or out-of-bounds rect")
        backgrounds.add(view["backgroundAssetId"])
        foregrounds.update(f["assetId"] for f in view["foreground"])
    if backgrounds & foregrounds or backgrounds | foregrounds != set(assets):
        raise ValueError("invalid layer asset roles or references")
    for name in ("identity.md", "qa.md"):
        if not (root / name).is_file():
            raise ValueError("missing " + name)
    for ident, asset in assets.items():
        rel = data["files"][ident]
        if not FILE.fullmatch(rel):
            raise ValueError("unsafe image path")
        path = root / rel
        if path.is_symlink() or path.resolve().parent != root / "images" or not path.is_file():
            raise ValueError("missing or unsafe image")
        if path.stat().st_size > 5 * 1024**2 or digest(path) != asset["sha256"]:
            raise ValueError("size or hash mismatch")
        with Image.open(path) as im:
            expected = "PNG" if path.suffix == ".png" else "WEBP"
            if im.width * im.height > 16_000_000 or getattr(im, "is_animated", False):
                raise ValueError("unsupported image size or animation")
            if im.format != expected or asset["mimeType"] != "image/" + expected.lower() or im.size != (asset["width"], asset["height"]):
                raise ValueError("format or dimensions mismatch")
            im.load()
            lo, hi = im.convert("RGBA").getchannel("A").getextrema()
            if ident in backgrounds and lo != 255:
                raise ValueError("background must be opaque")
            if ident in foregrounds and (lo != 0 or hi == 0):
                raise ValueError("foreground requires visible subject and transparency")
    return {"valid": True, "scene": scene["id"], "views": len(views), "scope": "structural only; visual acceptance and registration not verified"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", nargs="?", type=Path)
    p.add_argument("--references", action="store_true")
    args = p.parse_args()
    if args.references and not args.folder:
        print(json.dumps({"valid": True, "references": len(references()[1])}))
    elif args.folder and not args.references:
        print(json.dumps(check(args.folder)))
    else:
        p.error("provide folder or --references")
