"""Audit existing journeys against an explicitly selected FLSA revision.

A migration preview does not update links, modify a scenario or authorize
publication against a different version. Report the first incompatible event
per journey; rerun after reviewing each finding.
"""
import argparse
import json
from pathlib import Path

from tools.journey_player.flow_validation import validate_jira_flow
from tools.journey_player.process_links import read_scene_links, sidecar_path
from tools.process_studio.releases import Registry


def audit(source, registry, version):
    reader = registry.readers.get(version)
    if reader is None or not reader.flow_management:
        raise ValueError(f"Revisão sem catálogo FLSA: {version}")
    results = {}
    for path in sorted([*source.glob("*.journey.json"), *source.glob("*/journey.json")]):
        scenario = json.loads(path.read_text(encoding="utf-8"))["scenario"]
        links = read_scene_links(sidecar_path(path), scenario)
        try:
            report = validate_jira_flow(scenario, reader, (links or {}).get("jiraTransitions"))
        except ValueError as exc:
            report = {"status": "incompatible", "finding": str(exc)}
        results[scenario["id"]] = {"linkedVersion": (links or {}).get("processVersion"), **report}
    return {"auditVersion": version, "catalogId": reader.flow_management.data["catalogId"], "journeys": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("journeys"))
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    try:
        report = audit(args.source, Registry(args.registry), args.version)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Auditoria indisponível: {exc}\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if any(row["status"] != "validated" for row in report["journeys"].values()):
        parser.exit(1)


if __name__ == "__main__":
    main()
