"""Build the Living Studio site, with an opt-in local Process Studio preview."""

import argparse
import json
from pathlib import Path, PurePosixPath
from posixpath import relpath
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.journey_player.build import build_journeys, write_entry
from tools.process_studio.apply_release import apply_publication_state
from tools.process_studio.preview import href, write_process_files
from tools.process_studio.adapter import read_process
from tools.process_studio.reader import ProcessReader
from tools.studio_navigation import FAVICON, favicon_link


def write_journey_site(source, output, process_reader=None):
    process_entry = process_reader.index if process_reader is not None else None
    cards = build_journeys(source, output, process_entry=process_entry, process_reader=process_reader)
    write_entry(output, cards, process_entry=process_entry)
    (output / FAVICON).write_bytes((ROOT / "design-system" / FAVICON).read_bytes())
    (output / ".nojekyll").touch()
    return len(cards)


def write_process_redirect(output, entry):
    route = entry.parent.parent / "index.html"
    target = href(route, entry)
    (output / route).write_text(
        f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <title>Versão vigente do processo</title>
  {favicon_link(route)}
  <meta http-equiv="refresh" content="0; url={target}">
</head>
<body>
  <p><a href="{target}">Abrir a versão vigente do processo</a></p>
</body>
</html>
""",
        encoding="utf-8",
    )


def write_site_update(output):
    """Pair the published marker with the version embedded in each page."""
    version = uuid4().hex
    for name in ("site-update.js", "site-update.css"):
        (output / name).write_bytes((ROOT / "design-system" / name).read_bytes())
    for page in output.rglob("*.html"):
        content = page.read_bytes()
        if b"</head>" not in content:
            continue  # The root entry redirects to a journey and has an implicit head.
        directory = page.parent.relative_to(output).as_posix()
        assets = (
            f'<link rel="stylesheet" href="{relpath("site-update.css", directory)}?v={version}">\n'
            f'<script defer src="{relpath("site-update.js", directory)}?v={version}" '
            f'data-site-version="{version}"></script>\n'
        ).encode()
        page.write_bytes(content.replace(b"</head>", assets + b"</head>", 1))
    (output / "site-version.json").write_text(json.dumps({"version": version}) + "\n", encoding="utf-8")


def build(source, output, *, process_source=None, map_profile=None, process_release=None, registry=None,
          preview_relationship_map=False):
    if preview_relationship_map and registry is None:
        raise ValueError("--preview-relationship-map requer --registry")
    if registry:
        from tools.process_studio.releases import Registry
        if process_source or process_release or map_profile or output.exists():
            raise ValueError("Use o registro isoladamente com uma pasta nova")
        readers = Registry(registry)
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as temp:
            staged = Path(temp) / "site"
            count = write_journey_site(source, staged, readers)
            files, assets = readers.render()
            write_process_files(staged, files, extra_assets=assets)
            write_site_update(staged)
            write_process_redirect(staged, readers.index)
            if preview_relationship_map:
                from tools.process_studio.relationship_map import write_preview
                write_preview(staged, readers)
            staged.rename(output)
        print(f"{count} jornadas, {len(readers.readers)} versões.")
        return
    if process_source is None:
        if map_profile is not None:
            raise ValueError("--map-profile requer --process-source")
        if process_release is not None:
            raise ValueError("--process-release requer --process-source")
        count = write_journey_site(source, output)
        write_site_update(output)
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
            write_site_update(staged)
            if process_release is not None:
                write_process_redirect(staged, entry)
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
    parser.add_argument("--registry", type=Path)
    parser.add_argument("--preview-relationship-map", action="store_true",
                        help="Gera a prévia local do mapa 3D sem links nas páginas existentes")
    args = parser.parse_args()
    if not args.source.is_dir():
        parser.error(f"Pasta de jornadas inexistente: {args.source}")
    if args.output.exists():
        parser.error(f"Escolha uma pasta de saída nova: {args.output}")
    if args.map_profile is not None and args.process_source is None:
        parser.error("--map-profile requer --process-source")
    try:
        build(args.source, args.output, process_source=args.process_source, map_profile=args.map_profile,
              process_release=args.process_release, registry=args.registry,
              preview_relationship_map=args.preview_relationship_map)
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(1, f"Build indisponível: {exc}\n")
