"""Frozen pre-retirement test data (#218). Do not import from application code."""
from functools import lru_cache
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import atexit
import tarfile

ROOT = Path(__file__).resolve().parents[2]
BASELINE = "220fff7530dcf0e4a42cb3b2ec21274b485a7b64"


@lru_cache(maxsize=1)
def historical_root():
    """Materialize the exact old source outside the repository for regressions."""
    # A TemporaryDirectory has a weakref finalizer inherited by forked
    # render workers. On Python 3.13 their exit can remove the parent's
    # fixture while subsequent tests still need it. Only the creator owns it.
    path = Path(tempfile.mkdtemp(prefix="living-studio-regression-"))
    owner = os.getpid()

    def cleanup():
        if os.getpid() == owner:
            shutil.rmtree(path, ignore_errors=True)

    atexit.register(cleanup)
    archive = path / "fixture.tar"
    subprocess.run(["git", "archive", "--output", str(archive), BASELINE,
                    "process-content", "journeys"], cwd=ROOT, check=True)
    with tarfile.open(archive) as source:
        source.extractall(path, filter="data")
    archive.unlink()
    return path
