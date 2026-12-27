"""Validate formal links for a journey against the selected process source."""
import argparse
import json
from pathlib import Path

from tools.journey_player.process_links import read_scene_links, sidecar_path
from tools.journey_player.process_validation import FORMAT, validate_formal_links
from tools.journey_player.flow_validation import attach_revision_catalog, validate_jira_flow
from tools.process_studio.adapter import read_process
from tools.process_studio.reader import ProcessReader


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journey", type=Path)
    parser.add_argument("--process-source", type=Path, required=True)
    parser.add_argument("--pilot-review", action="store_true")
    args = parser.parse_args()
    try:
        scenario = json.loads(args.journey.read_text(encoding="utf-8"))["scenario"]
        data = read_scene_links(sidecar_path(args.journey), scenario)
        if not data or data.get("format") != FORMAT:
            raise ValueError("vínculo formal /2 obrigatório para esta validação")
        reader = ProcessReader(read_process(args.process_source)[0])
        attach_revision_catalog(reader, args.process_source)
        flow_report = validate_jira_flow(scenario, reader, data.get("jiraTransitions"))
        findings = validate_formal_links(data, scenario, reader, allow_review=args.pilot_review)
        print(json.dumps({"status": "requires-review" if findings else "mapped-actions-valid",
                          "journeyId": scenario["id"], "beats": len(data["scenes"]),
                          "findings": findings, "flsa": flow_report}, indent=2, ensure_ascii=False))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Vínculo inválido: {exc}\n")


if __name__ == "__main__":
    main()
