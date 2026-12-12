#!/usr/bin/env python3
"""Check the embedded editorial contract lock and one optional handoff."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / "references" / "shared"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check():
    manifest = json.loads((SHARED / "CONTRACTS_MANIFEST.json").read_text(encoding="utf-8"))
    if manifest.get("format") != "soft-glass.skills-contract-manifest/1" or manifest.get("contractVersion") != "0.2":
        raise ValueError("unsupported shared contract version")
    shared = manifest["sharedEditorial"]
    for name, expected in ((shared["file"], shared["sha256"]), (shared["handoffSchema"], shared["handoffSchemaSha256"])):
        if sha(SHARED / name) != expected:
            raise ValueError("shared contract hash mismatch: " + name)
    for name, key in (("SCENE_DIRECTION_CONTRACT.md", "sceneDirectionSha256"), ("EXPRESSIONS_CONTRACT.md", "expressionsSha256")):
        if sha(SHARED / name) != shared[key]:
            raise ValueError("shared editorial addendum hash mismatch: " + name)
        path = ROOT / "references" / name
        if path.is_file() and sha(path) != shared[key]:
            raise ValueError("local editorial addendum hash mismatch: " + name)
    for name, expected in manifest["baseline"]["contractsSha256"].items():
        if sha(SHARED / "kit-contracts" / name) != expected:
            raise ValueError("shared kit contract hash mismatch: " + name)
    kit = ROOT / "assets" / "kit"
    if kit.is_dir():
        for name, expected in manifest["baseline"]["contractsSha256"].items():
            if sha(kit / name) != expected:
                raise ValueError("baseline contract hash mismatch: " + name)
    schema = json.loads((SHARED / shared["handoffSchema"]).read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return manifest, schema


def validate_handoff(path, manifest, schema):
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(payload)
    if payload["contractVersion"] != manifest["contractVersion"] or payload["baselineSha256"] != manifest["baseline"]["sha256"]:
        raise ValueError("handoff references a different contract or baseline")
    return payload["artifact"]["id"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--handoff", type=Path)
    args = parser.parse_args()
    if not (args.check or args.handoff):
        parser.error("provide --check or --handoff FILE")
    try:
        manifest, schema = check()
        result = {"status": "shared-contract-valid", "contractVersion": manifest["contractVersion"]}
        if args.handoff:
            result["artifactId"] = validate_handoff(args.handoff, manifest, schema)
        print(json.dumps(result, ensure_ascii=False))
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
