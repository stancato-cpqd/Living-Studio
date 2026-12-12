#!/usr/bin/env python3
"""Validate independent character composition candidates, not visual acceptance."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "references/composition.schema.json").read_text())
DRAFT = "0.1-draft"
FILE = re.compile(r"images/[A-Za-z0-9][A-Za-z0-9_-]*\.(png|webp)")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def references():
    manifest = json.loads((ROOT / "assets/published/manifest.json").read_text())
    result = {}
    for ref in manifest["references"]:
        path = ROOT / ref["file"]
        if digest(path) != ref["sha256"] or ref["key"] in result:
            raise ValueError("published reference mismatch: " + ref["key"])
        result[ref["key"]] = ref["sha256"]
    if len(result) != 28:
        raise ValueError("incomplete published baseline")
    return manifest, result


def check(root):
    root = Path(root).resolve()
    manifest, refs = references()
    data = json.loads((root / "character-composition.json").read_text())
    schema = {"$schema": SCHEMA["$schema"], "$defs": SCHEMA["$defs"],
              "type": "object", "additionalProperties": False,
              "required": ["format", "compositionVersion", "revision", "role", "character", "assets", "files"],
              "properties": {
                  "format": {"const": "soft-glass.character-composition-draft/1"},
                  "compositionVersion": {"const": DRAFT},
                  "revision": {"type": "integer", "minimum": 1},
                  "role": {"type": "string", "minLength": 1},
                  "character": {"$ref": "#/$defs/character"},
                  "assets": {"type": "array", "minItems": 1, "items": {"$ref": "#/$defs/asset"}},
                  "files": {"type": "object", "additionalProperties": {"type": "string"}}}}
    Draft202012Validator(schema).validate(data)
    char = data["character"]
    for ref in char["references"]:
        if ref["journeyId"] not in manifest["journeys"] or refs.get("scenes/" + ref["sceneId"]) != ref["sha256"]:
            raise ValueError("unverified published scene reference")
    assets = {a["id"]: a for a in data["assets"]}
    variants = char["variants"]
    if len(assets) != len(data["assets"]) or set(assets) != set(data["files"]):
        raise ValueError("duplicate asset ID or inconsistent files")
    if len({v["id"] for v in variants}) != len(variants):
        raise ValueError("duplicate variant ID")
    combos = {(v["posture"], v["pose"], v["expression"], v["orientation"], tuple(sorted(v["framings"]))) for v in variants}
    if len(combos) != len(variants):
        raise ValueError("duplicate variant combination")
    if {v["assetId"] for v in variants} != set(assets) or len(variants) != len(assets):
        raise ValueError("each variant must use its own declared asset")
    if char["id"] == "ai-agent" and any(v["posture"] != "floating" for v in variants):
        raise ValueError("canonical AI agent must float")
    if len(set(data["files"].values())) != len(assets):
        raise ValueError("duplicate image path")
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
        with Image.open(path) as image:
            if image.width * image.height > 16_000_000 or getattr(image, "is_animated", False):
                raise ValueError("unsupported dimensions or animation")
            expected = "PNG" if path.suffix == ".png" else "WEBP"
            if image.format != expected or asset["mimeType"] != "image/" + expected.lower() or image.size != (asset["width"], asset["height"]):
                raise ValueError("format or dimensions mismatch")
            image.load()
            lo, hi = image.convert("RGBA").getchannel("A").getextrema()
            if lo != 0 or hi == 0:
                raise ValueError("requires visible subject and transparency")
    return {"valid": True, "character": char["id"], "variants": len(variants), "scope": "structural only; no visual approval or registration"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path)
    parser.add_argument("--references", action="store_true")
    args = parser.parse_args()
    if args.references and not args.folder:
        _, refs = references()
        print(json.dumps({"valid": True, "references": len(refs)}))
    elif args.folder and not args.references:
        print(json.dumps(check(args.folder)))
    else:
        parser.error("provide folder or --references")


if __name__ == "__main__":
    main()
