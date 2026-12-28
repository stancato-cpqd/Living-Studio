"""Trusted compiler selection and materialization for published journeys."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile

from tools.character_library import LIBRARY, asset_path, read_catalog
from engine.v1_1.schema import install as install_v1_1_schema
from engine.v1_2.schema import install as install_v1_2_schema

ROOT = Path(__file__).resolve().parents[1]
BASELINE_REVISION = "5c8c8b14563a28debb5a5d414252a1e588889fe4"
COMPILER_REVISIONS = {
    ("soft-glass.journey/1", 1, "1.0"): (BASELINE_REVISION, None),
    ("soft-glass.journey/1", 1, "1.1"): (BASELINE_REVISION, "v1_1"),
    ("soft-glass.journey/1", 1, "1.2"): (BASELINE_REVISION, "v1_2"),
}


def fingerprint(directory):
    return {
        p.relative_to(directory).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in directory.rglob("*") if p.is_file()
    }


def install_verified(source, target):
    if source.is_dir():
        if not target.is_dir() or not source.is_dir() or fingerprint(source) != fingerprint(target):
            raise ValueError(f"Baseline visual/contratual divergente: {source}")
        shutil.copytree(source, target, dirs_exist_ok=True)
    else:
        if source.read_bytes() != target.read_bytes():
            raise ValueError(f"Baseline divergente: {source}")
        shutil.copy2(source, target)


def selected_shared_characters(scenario):
    """Only explicit character references opt into additions to the trusted v1 cast."""
    base = json.loads((ROOT / "assets/v1/asset-manifest.json").read_text(encoding="utf-8"))
    old = {row["id"] for row in base["characters"]}
    _, current = read_catalog()
    requested = {beat.get("speaker") for beat in scenario.get("beats", [])}
    requested.update(scenario.get("actorAvatars", {}).values())
    for event in scenario.get("events", []):
        requested.add(event.get("actor", {}).get("id"))
        person = event.get("payload", {}).get("person")
        if isinstance(person, dict):
            requested.add(person.get("id"))
    return tuple(sorted((requested & current.keys()) - old))


def install_shared_characters(runtime, ids):
    _, current = read_catalog()
    manifest = runtime / "asset-manifest.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    for ident in ids:
        row = current[ident]
        for field in ("avatar", "body"):
            relative = row[field]
            source = asset_path(LIBRARY, relative)
            target = runtime / source.relative_to(LIBRARY.resolve())
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        data["characters"].append(row)
    manifest.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def prepare_compiler(selection, workspace, shared_characters=()):
    if selection not in COMPILER_REVISIONS.values():
        raise ValueError("Revisão de compilador não autorizada")
    revision, overlay = selection
    destination = workspace / (f"{revision}-{overlay}" if overlay else revision)
    if shared_characters:
        # Independent temporary compiler so adding a cast cannot affect existing journeys.
        destination = destination.with_name(destination.name + "-cast-" + "-".join(shared_characters))
    if not destination.exists():
        archive = workspace / f"{revision}.tar"
        subprocess.run(
            ["git", "archive", "--output", str(archive), revision, "kit"],
            cwd=ROOT, check=True,
        )
        destination.mkdir()
        with tarfile.open(archive) as snapshot:
            snapshot.extractall(destination, filter="data")
        archive.unlink()
        if revision == BASELINE_REVISION:
            runtime = destination / "kit" / "runtime"
            install_verified(ROOT / "assets/v1/assets", runtime / "assets")
            install_verified(ROOT / "assets/v1/asset-manifest.json", runtime / "asset-manifest.json")
            install_verified(ROOT / "contracts/v1", destination / "kit/contracts")
            if shared_characters:
                install_shared_characters(runtime, shared_characters)
        if overlay in {"v1_1", "v1_2"}:
            subprocess.run(
                ["git", "apply", str(ROOT / "engine/v1_1/runtime.patch")],
                cwd=destination, check=True,
            )
            install_v1_1_schema(destination / "kit/contracts/scenario.schema.json")
        if overlay == "v1_2":
            subprocess.run(["git", "apply", str(ROOT / "engine/v1_2/runtime.patch")],
                           cwd=destination, check=True)
            install_v1_2_schema(destination / "kit/contracts/scenario.schema.json")
            with (runtime / "src/app.css").open("ab") as css:
                css.write(b"\n" + (ROOT / "design-system/narrator.css").read_bytes())
        subprocess.run(["git", "apply", str(ROOT / "engine/artifact-document-paths.patch")],
                       cwd=destination, check=True)
    return destination / "kit/authoring/author_package.py"
