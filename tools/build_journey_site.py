"""Build the Living Studio site, with an opt-in local Process Studio preview."""

import argparse
from pathlib import Path, PurePosixPath
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.journey_player.build import build_journeys, write_entry
from tools.process_studio.apply_release import apply_publication_state
from tools.process_studio.preview import write_process_files
from tools.process_studio.adapter import read_process
from tools.process_studio.reader import ProcessReader


def write_journey_site(source, output, process_reader=None):
    process_entry = process_reader.index if process_reader is not None else None
    cards = build_journeys(source, output, process_entry=process_entry, process_reader=process_reader)
    write_entry(output, cards, process_entry=process_entry)
    (output / ".nojekyll").touch()
    return len(cards)


def build(source, output, *, process_source=None, map_profile=None, process_release=None):
    if process_source is None:
        if map_profile is not None:
            raise ValueError("--map-profile requer --process-source")
        if process_release is not None:
            raise ValueError("--process-release requer --process-source")
        count = write_journey_site(source, output)
    else:
        if output.exists():
            raise FileExistsError(f"Escolha uma pasta de saída nova: {output}")
        model, _ = read_process(process_source)
        if process_release is not None:
            apply_publication_state(model["processo"], process_release)
        reader = ProcessReader(model, map_profile, journeys_entry=PurePosixPath("index.html"))
        output.parent.mkdir(parents=True, exist_ok=True)
        # Expose the combined directory only after both modules have been written.
        with TemporaryDirectory(prefix=".living-studio-", dir=output.parent) as temporary:
            staged = Path(temporary) / "site"
            count = write_journey_site(source, staged, process_reader=reader)
            entry, files, assets = reader.render_bundle()
            write_process_files(staged, files, extra_assets=assets)
            if output.exists():
                raise FileExistsError(f"Escolha uma pasta de saída nova: {output}")
            staged.rename(output)
        print(f"Process Studio disponível em {entry.as_posix()}.")
    print(f"{count} jornada(s) compilada(s).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "journeys")
    parser.add_argument("--output", type=Path, required=True, help="Diretório novo para o site")
    parser.add_argument("--process-source", type=Path, help="JSON local para habilitar o Process Studio")
    parser.add_argument("--map-profile", type=Path, help="perfil local opcional do mapa")
    parser.add_argument("--process-release", type=Path, help="registro opcional de publicação do processo")
    args = parser.parse_args()
    if not args.source.is_dir():
        parser.error(f"Pasta de jornadas inexistente: {args.source}")
    if args.output.exists():
        parser.error(f"Escolha uma pasta de saída nova: {args.output}")
    if args.map_profile is not None and args.process_source is None:
        parser.error("--map-profile requer --process-source")
    try:
        build(args.source, args.output, process_source=args.process_source, map_profile=args.map_profile,
              process_release=args.process_release)
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(1, f"Build indisponível: {exc}\n")
