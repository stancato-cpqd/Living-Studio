"""Build the Living Studio site with the canonical journey compiler."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.journey_player.build import build_journeys, write_entry


def build(source, output):
    cards = build_journeys(source, output)
    write_entry(output, cards)
    (output / ".nojekyll").touch()
    print(f"{len(cards)} jornada(s) compilada(s).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "journeys")
    parser.add_argument("--output", type=Path, required=True, help="Diretório novo para o site")
    args = parser.parse_args()
    if not args.source.is_dir():
        parser.error(f"Pasta de jornadas inexistente: {args.source}")
    if args.output.exists():
        parser.error(f"Escolha uma pasta de saída nova: {args.output}")
    build(args.source, args.output)

