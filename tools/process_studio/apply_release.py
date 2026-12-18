"""Resolve the reviewed public release state for a process revision."""

import argparse
import json
from pathlib import Path

from tools.process_studio.adapter import reject_constant, unique_keys


def apply_publication_state(process, release_path: Path) -> None:
    release = json.loads(release_path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    if not isinstance(process, dict) or not isinstance(release, dict):
        raise ValueError("O processo e o registro de publicação devem ser objetos JSON.")

    if not release.get("process_id") or process.get("id") != release["process_id"]:
        raise ValueError("O ID do processo não corresponde ao registro de publicação.")
    if not release.get("process_version") or process.get("versao_proposta") != release["process_version"]:
        raise ValueError("A versão do processo não corresponde ao registro de publicação.")
    if not isinstance(release.get("state"), str) or not release["state"].strip():
        raise ValueError("O estado de publicação deve ser um texto não vazio.")

    process["estado"] = release["state"]


def apply_release(source: Path, release_path: Path) -> None:
    process_data = json.loads(source.read_text(encoding="utf-8-sig"),
                              object_pairs_hook=unique_keys, parse_constant=reject_constant)
    process = process_data.get("processo") if isinstance(process_data, dict) else None
    apply_publication_state(process, release_path)
    source.write_text(json.dumps(process_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="JSON extraído para o diretório temporário")
    parser.add_argument("release", type=Path, help="metadados de publicação versionados")
    args = parser.parse_args()
    try:
        apply_release(args.source, args.release)
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(1, f"Publicação de processo inválida: {exc}\n")


if __name__ == "__main__":
    main()
