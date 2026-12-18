"""Apply the reviewed public release state to a temporary process source."""

import argparse
import json
from pathlib import Path


def apply_release(source: Path, release_path: Path) -> None:
    process_data = json.loads(source.read_text(encoding="utf-8-sig"))
    release = json.loads(release_path.read_text(encoding="utf-8"))
    process = process_data.get("processo", {})

    if process.get("id") != release.get("process_id"):
        raise ValueError("O ID do processo não corresponde ao registro de publicação.")
    if process.get("versao_proposta") != release.get("process_version"):
        raise ValueError("A versão do processo não corresponde ao registro de publicação.")
    if not isinstance(release.get("state"), str) or not release["state"].strip():
        raise ValueError("O estado de publicação deve ser um texto não vazio.")

    process["estado"] = release["state"]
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
