"""Frozen pre-retirement test data (#218). Do not import from application code."""
from functools import lru_cache
from pathlib import Path
import subprocess
import tempfile
import atexit
import tarfile

ROOT = Path(__file__).resolve().parents[2]
BASELINE = "220fff7530dcf0e4a42cb3b2ec21274b485a7b64"


@lru_cache(maxsize=1)
def historical_root():
    """Materialize the exact old source outside the repository for regressions."""
    temporary = tempfile.TemporaryDirectory(prefix="living-studio-regression-")
    atexit.register(temporary.cleanup)
    path = Path(temporary.name)
    archive = path / "fixture.tar"
    subprocess.run(["git", "archive", "--output", str(archive), BASELINE,
                    "process-content", "journeys"], cwd=ROOT, check=True)
    with tarfile.open(archive) as source:
        source.extractall(path, filter="data")
    archive.unlink()
    return path
