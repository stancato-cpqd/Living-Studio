"""Trusted compiler selection and materialization for published journeys."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
COMPILER_REVISIONS = {
    ("soft-glass.journey/1", 1, "1.0"): "5c8c8b14563a28debb5a5d414252a1e588889fe4",
}
BASELINE_REVISION = COMPILER_REVISIONS[("soft-glass.journey/1", 1, "1.0")]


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


def prepare_compiler(revision, workspace):
    if revision not in COMPILER_REVISIONS.values():
        raise ValueError("Revisão de compilador não autorizada")
    destination = workspace / revision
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
    return destination / "kit/authoring/author_package.py"
