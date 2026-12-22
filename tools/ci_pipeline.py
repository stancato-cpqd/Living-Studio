"""Portable Living Studio CI entry point (GitHub Actions or Jenkins)."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "5c8c8b14563a28debb5a5d414252a1e588889fe4"
BROWSER_MODULES = ("test_artifact_conditions", "test_artifact_layout", "test_guides", "test_navigation_highlight")
GROUPS = {
    "contracts": "",
    "smoke-chromium": "chromium",
    "smoke-webkit": "webkit",
    "process-ui": "chromium webkit",
    "artifact": "chromium webkit",
    "relevance": "chromium",
    "release": "chromium webkit",
    "journey-a": "chromium webkit",
    "journey-b": "chromium",
    "compiler": "chromium",
    **{f"versions-{engine}-{theme}": engine for engine in ("chromium", "webkit") for theme in ("light", "dark")},
}
BASE_GROUPS = ("contracts", "smoke-chromium", "smoke-webkit")
FAST_PATHS = {"README.md", "AGENTS.md", "skills/README.md", "journeys/README.md"}
ARTIFACT_PATHS = {
    "tools/process_studio/artifact-conditions.css", "tools/process_studio/artifact-conditions.js",
    "tools/process_studio/operation_flows.py", "tools/process_studio/test_artifact_conditions.py",
    "tools/journey_player/test_artifact_flow_site.py",
}


def classify(paths, force_full=False):
    """Only explicit low-risk paths may use selective validation; unknown is full."""
    groups = set(BASE_GROUPS)
    if force_full or not paths:
        return "complete", list(GROUPS)
    for path in paths:
        if (path in FAST_PATHS or (path.startswith("docs/") and path.endswith(".md"))
                or re.fullmatch(r"skills/[^/]+/SKILL\.md", path)):
            continue
        if path in ARTIFACT_PATHS or re.fullmatch(r"process-content/operation-flows/[^/]+\.json", path):
            groups.update(("artifact", "process-ui"))
        elif re.fullmatch(r"process-content/relevance/[^/]+\.json", path):
            groups.update(("relevance", "process-ui"))
        elif re.fullmatch(r"process-content/editorial/[^/]+\.json", path):
            groups.update(("process-ui", "relevance"))
        else:
            return "complete", list(GROUPS)
    return ("quick" if groups == set(BASE_GROUPS) else "targeted",
            [group for group in GROUPS if group in groups])


def plan(base, force_full=False):
    paths = []
    if base and not force_full:
        ancestor = subprocess.run(["git", "merge-base", "--is-ancestor", base, "HEAD"], cwd=ROOT)
        if ancestor.returncode == 0:
            result = subprocess.run(["git", "diff", "--name-only", "--no-renames", "-z", base, "HEAD"],
                                    cwd=ROOT, capture_output=True, text=True)
            if result.returncode == 0:
                paths = [path for path in result.stdout.split("\0") if path]
    profile, groups = classify(paths, force_full)
    return {"profile": profile, "paths": paths, "base": base,
            "matrix": {"include": [{"group": group, "browsers": GROUPS[group]} for group in groups]}}


def command(*args):
    start = time.monotonic()
    print("+", *args, flush=True)
    try:
        subprocess.run([str(arg) for arg in args], cwd=ROOT, check=True)
    finally:
        print(f"CI duration: {time.monotonic()-start:.1f}s", flush=True)


def py(*args):
    command(sys.executable, *args)


def journey(name, site, *args):
    py(f"tools/journey_player/test_{name}.py", site, *args)


def build(site, base=""):
    py("tools/build_journey_site.py", "--output", site, "--registry", "process-content/releases.json")
    py("-m", "tools.process_studio.check_publication", site, base)
    registry = json.loads((ROOT / "process-content/releases.json").read_text())
    root = site / "processes" / registry["processId"].lower()
    expected = f'content="0; url={registry["currentVersion"]}/index.html"'
    assert expected in (root / "index.html").read_text(), "Redirecionamento vigente inválido"
    assert (root / registry["currentVersion"] / "visao-geral.html").stat().st_size
    current = root / registry["currentVersion"] / "index.html"
    assert 'class="playbook-home"' in current.read_text()
    assert 'studio-process-link' in (site / "journeys/antifraude-ownership-demo.html").read_text()


def run(group, site):
    if group == "contracts":
        modules = sorted(p.stem for p in (ROOT / "tools/process_studio").glob("test_*.py")
                         if p.stem not in BROWSER_MODULES)
        py("-m", "unittest", "tools.test_ci_pipeline", *("tools.process_studio." + m for m in modules))
        py("tools/test_visual_composition.py")
    elif group == "process-ui":
        py("-m", "unittest", *("tools.process_studio." + m for m in BROWSER_MODULES))
    elif group.startswith("smoke-"):
        py("tools/ci_smoke.py", site, group.split("-")[1])
    elif group.startswith("versions-"):
        _, engine, theme = group.split("-")
        journey("versions", site, "--engine", engine, "--theme", theme)
    elif group == "artifact":
        journey("artifact_flow_site", site)
        journey("artifact_trace", site)
    elif group == "relevance":
        journey("relevance", site)
    elif group == "release":
        journey("release_notice", site)
        journey("site_update", site)
    elif group == "journey-a":
        for name in ("conversation", "theme", "onboarding", "journey_selector"):
            journey(name, site)
    elif group == "journey-b":
        for name in ("prerendered", "jatai", "formal_process", "scene_jira", "narrator"):
            journey(name, site)
    elif group == "compiler":
        py("tools/journey_player/test_shared_cast.py")
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source"
            source.mkdir()
            sample = subprocess.check_output(["git", "show", BASELINE + ":kit/library/samples/commercial.journey.json"], cwd=ROOT)
            (source / "commercial.journey.json").write_bytes(sample)
            output = Path(temp) / "site"
            py("tools/build_journey_site.py", "--source", source, "--output", output)
            assert (output / "journeys/commercial-demo.html").stat().st_size
        for script, args in (("validate_shared.py", ["--check"]), ("check_composition.py", ["--references"]), ("test_composition.py", [])):
            py("skills/soft-glass-character-studio/scripts/" + script, *args)
        assert (ROOT / "contracts/visual-composition/composition.schema.json").read_bytes() == (
            ROOT / "skills/soft-glass-character-studio/references/composition.schema.json").read_bytes()
    else:
        raise ValueError(group)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    p = subs.add_parser("plan")
    p.add_argument("--base", default="")
    p.add_argument("--full", action="store_true")
    b = subs.add_parser("build")
    b.add_argument("site", type=Path)
    b.add_argument("--base", default="")
    r = subs.add_parser("run")
    r.add_argument("group", choices=GROUPS)
    r.add_argument("site", type=Path)
    args = parser.parse_args()
    if args.action == "plan":
        print(json.dumps(plan(args.base, args.full), ensure_ascii=False))
    elif args.action == "build":
        build(args.site.resolve(), args.base)
    else:
        run(args.group, args.site.resolve())


if __name__ == "__main__":
    main()
