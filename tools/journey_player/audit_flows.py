"""Audit existing journeys against an explicitly selected process flow revision.

A migration preview does not update links, modify a scenario or authorize
publication against a different version. Report the first incompatible event
per journey; rerun after reviewing each finding.
"""
import argparse
import json
from pathlib import Path

from tools.journey_player.flow_validation import validate_jira_flow
from tools.journey_player.process_links import read_scene_links, sidecar_path
from tools.process_studio.catalog import ProcessCatalog


def audit(source, registry, version):
    reader = registry.readers.get(version)
    if reader is None or not reader.flow_management or not reader.flow_management.replay_policy:
        raise ValueError(f"Revisão sem perfil de replay: {version}")
    results = {}
    for path in sorted([*source.glob("*.journey.json"), *source.glob("*/journey.json")]):
        scenario = json.loads(path.read_text(encoding="utf-8"))["scenario"]
        links = read_scene_links(sidecar_path(path), scenario)
        try:
            report = validate_jira_flow(scenario, reader, (links or {}).get("jiraTransitions"))
        except ValueError as exc:
            report = {"status": "incompatible", "finding": str(exc)}
        results[scenario["id"]] = {"linkedProcessId": (links or {}).get("processId"), "linkedVersion": (links or {}).get("processVersion"), **report}
    return {"auditProcessId": reader.process["id"], "auditVersion": version, "catalogId": reader.flow_management.data["catalogId"], "journeys": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("journeys"))
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--process", help="ID exato; obrigatório em catálogo multiprocesso")
    args = parser.parse_args()
    try:
        catalog = ProcessCatalog(args.registry)
        identity = args.process
        if identity is None and len(catalog.registries) == 1:
            identity = next(iter(catalog.registries))
        if identity not in catalog.registries:
            raise ValueError("Informe --process com o ID exato do processo de destino")
        report = audit(args.source, catalog.registries[identity], args.version)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Auditoria indisponível: {exc}\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if any(row["status"] != "validated" for row in report["journeys"].values()):
        parser.exit(1)


if __name__ == "__main__":
    main()
