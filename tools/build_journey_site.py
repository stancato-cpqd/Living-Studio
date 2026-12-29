"""Build the Living Studio site, with an opt-in local Process Studio preview."""

import argparse
import json
import os
import shutil
import time
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from posixpath import relpath
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.journey_player.build import build_journeys
from tools.journey_player.institutional_entry import write_entry
from tools.process_studio.apply_release import apply_publication_state
from tools.process_studio.preview import href, write_process_files
from tools.process_studio.adapter import read_process
from tools.process_studio.reader import ProcessReader
from tools.studio_navigation import FAVICON, favicon_link


@contextmanager
def build_phase(name):
    start = time.perf_counter()
    try:
        yield
    finally:
        if os.getenv("LIVING_STUDIO_BUILD_TIMINGS") == "1":
            print(f"Build phase {name}: {time.perf_counter() - start:.2f}s", flush=True)


def write_journey_site(source, output, process_reader=None, *, create_enabled=False):
    process_entry = process_reader.index if process_reader is not None else None
    cards = build_journeys(source, output, process_entry=process_entry, process_reader=process_reader)
    write_entry(output, cards, process_reader=process_reader, create_enabled=create_enabled)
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
            continue  # Legacy pages without an explicit head.
        directory = page.parent.relative_to(output).as_posix()
        assets = (
            f'<link rel="stylesheet" href="{relpath("site-update.css", directory)}?v={version}">\n'
            f'<script defer src="{relpath("site-update.js", directory)}?v={version}" '
            f'data-site-version="{version}"></script>\n'
        ).encode()
        page.write_bytes(content.replace(b"</head>", assets + b"</head>", 1))
    (output / "site-version.json").write_text(json.dumps({"version": version}) + "\n", encoding="utf-8")


def build(source, output, *, process_source=None, map_profile=None, process_release=None, registry=None,
          preview_relationship_map=None, runtime_details=False, create_dist=None):
    if create_dist is not None:
        if registry is None:
            raise ValueError("--create-dist requer --registry")
        for name in ("index.html", "official/manifest.json", "official/package.json",
                     "validator/base.json", "pyodide/pyodide.asm.wasm", "candidate-explore/sw.js"):
            if not (create_dist / name).is_file():
                raise ValueError(f"Build Create incompleto: {name}")
    if runtime_details and registry is None:
        raise ValueError("--runtime-details requer --registry")
    if preview_relationship_map is None:
        preview_relationship_map = registry is not None
    if preview_relationship_map and registry is None:
        raise ValueError("--preview-relationship-map requer --registry")
    if registry:
        from tools.process_studio.catalog import ProcessCatalog
        if process_source or process_release or map_profile or output.exists():
            raise ValueError("Use o registro isoladamente com uma pasta nova")
        with build_phase('load-process-catalog'):
            readers = ProcessCatalog(registry)
            for family in readers.registries.values():
                for reader in family.readers.values():
                    reader.runtime_details = runtime_details
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as temp:
            staged = Path(temp) / "site"
            with build_phase("journey-build"):
                count = write_journey_site(source, staged, readers, create_enabled=create_dist is not None)
            with build_phase("runtime-data"):
                from tools.process_studio.runtime_data import write_runtime_data
                write_runtime_data(staged, readers, relationship_maps=runtime_details and preview_relationship_map,
                                   illustrated_maps=runtime_details, classic_pages=runtime_details)
                (staged / "runtime-process.mjs").write_bytes(
                    (ROOT / "tools/process_studio/runtime-process.mjs").read_bytes())
            with build_phase("process-render"):
                workers = int(os.getenv("LIVING_STUDIO_RENDER_WORKERS", "1"))
                if not 1 <= workers <= 4:
                    raise ValueError("LIVING_STUDIO_RENDER_WORKERS deve estar entre 1 e 4")
                files, assets = readers.render(relationship_map=preview_relationship_map, workers=workers)
            with build_phase("write-process-files"):
                if runtime_details:
                    from tools.process_studio.runtime_illustrated import STATIC_ASSETS, write_shell
                    assets = sorted(set(assets) | set(STATIC_ASSETS))
                    write_shell(staged)
                    from tools.process_studio.runtime_classic import STATIC_ASSETS as CLASSIC_ASSETS, write_shell as classic_shell
                    assets = sorted(set(assets) | set(CLASSIC_ASSETS))
                    classic_shell(staged)
                write_process_files(staged, files, extra_assets=assets)
            if preview_relationship_map:
                with build_phase("relationship-map"):
                    from tools.process_studio.relationship_map import write_preview
                    write_preview(staged, readers, runtime_explore=runtime_details)
            with build_phase("finalize-site"):
                write_site_update(staged)
                for family in readers.registries.values():
                    write_process_redirect(staged, family.index)
                # Keep the Vite bundle byte-for-byte, including its scoped worker.
                if create_dist is not None:
                    shutil.copytree(create_dist, staged / "create")
                staged.rename(output)
        print(f"{count} jornadas, {len(readers.registries)} processos, "
              f"{sum(len(f.readers) for f in readers.registries.values())} versões.")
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
        from tools.journey_player.flow_validation import attach_revision_catalog
        attach_revision_catalog(reader, process_source)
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
    parser.add_argument("--create-dist", type=Path, help="Build Vite do Create para a rota /create/")
    parser.add_argument("--runtime-details", action="store_true", help="Piloto: atividades e fichas sob demanda")
    relationship = parser.add_mutually_exclusive_group()
    relationship.add_argument("--preview-relationship-map", action="store_true",
                              help="Habilita o mapa 3D (padrão com --registry)")
    relationship.add_argument("--no-relationship-map", dest="preview_relationship_map", action="store_false",
                              help="Omite o mapa 3D e seu atalho")
    parser.set_defaults(preview_relationship_map=None)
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
              preview_relationship_map=args.preview_relationship_map, runtime_details=args.runtime_details,
              create_dist=args.create_dist)
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(1, f"Build indisponível: {exc}\n")
