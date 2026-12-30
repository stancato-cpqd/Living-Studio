"""Portable Living Studio CI entry point (GitHub Actions or Jenkins)."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import shutil
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
BASELINE = "5c8c8b14563a28debb5a5d414252a1e588889fe4"
BROWSER_MODULES = ("test_artifact_conditions", "test_artifact_layout", "test_guides", "test_navigation_highlight",
                   "test_relationship_map_browser", "test_runtime_fragments_browser")
GROUPS = {
    "contracts": "",
    "smoke-chromium": "chromium",
    "smoke-webkit": "webkit",
    "process-ui": "chromium webkit",
    "process-author": "chromium webkit",
    "artifact": "chromium webkit",
    "relevance": "chromium",
    "release": "chromium webkit",
    "journey-a": "chromium webkit",
    "journey-b": "chromium",
    "compiler": "chromium",
    **{f"versions-{engine}-{theme}": engine for engine in ("chromium", "webkit") for theme in ("light", "dark")},
}
FULL_GROUPS = tuple(GROUPS)
GROUPS.update({"process-current": "chromium", "artifact-current": "chromium webkit", "create": "chromium"})
ROUTINE_GROUPS = ("routine-versions", "routine-artifact", "routine-relevance", "routine-create")
GROUPS.update(dict.fromkeys(ROUTINE_GROUPS, "chromium"))
HISTORICAL_GROUPS = frozenset(("artifact", "release", "journey-a", "journey-b", "compiler"))
PROCESS_RENDER = frozenset("tools/process_studio/" + name for name in (
    "classic.py", "reader.py", "activity_focus.py",
))
MAP_RENDER = frozenset("tools/process_studio/" + name for name in (
    "playbook.py", "test_relationship_map_browser.py", "test_relationship_map.py",
))
CREATE_PREFIX = "prototypes/create/"
BASE_GROUPS = ("contracts", "smoke-chromium", "smoke-webkit")
# Explicit regression cases, independent of the number of files in test_*.py.
# Real published inputs are checked by build(); these protect the validators.
CRITICAL_TESTS = (
    "tools.test_ci_pipeline",
    "tools.process_studio.test_adapter",
    "tools.process_studio.test_flow_management",
    "tools.journey_player.test_flow_validation",
    "tools.process_studio.test_bpmn",
    "tools.process_studio.test_releases.Releases.test_numeric_order_and_invalid_registry",
    "tools.process_studio.test_releases.Releases.test_history_parses_only_current_destination_anchors",
    "tools.process_studio.test_catalog",
    "tools.process_studio.test_active_catalog",
    "tools.process_studio.test_runtime_data",
    "tools.process_studio.test_runtime_fragments",
    "tools.process_studio.test_authoring",
    "tools.process_studio.test_execution_graph.ExecutionGraphTests.test_reject_support_sequence_and_unrelated_aggregation",
    "tools.process_studio.test_raci_continuity.RaciContinuityTests.test_registry_rejects_successor_without_explicit_raci",
    "tools.process_studio.test_process_journey_links.FormalLinksTests.test_wrong_version_activity_role_artifact_and_cursor_are_rejected",
    "tools.process_studio.test_process_journey_links.FormalLinksTests.test_human_decision_and_delegation",
)
# Only presentation-local files with an equivalent critical smoke are allowed
# to use the fast gate alone. Unrecognised paths fail closed.
PRESENTATION_FILES = {
    "tools/process_studio/" + p for p in (
        "playbook.py", "playbook.css", "process-map.js", "process-map.css",
        "playbook-library.js", "playbook-library.css", "playbook-search.js",
        "playbook-search.css", "classic.css", "reader.css", "preview.css",
        "map-mascots.js", "process-onboarding.js", "playbook-terms.js",
    )
} | {
    "tools/journey_player/" + p for p in (
        "conversation.css", "scene_jira.css", "journey_selector.js",
        "journey_entry.js", "journey-onboarding.js",
    )
}
FAST_PATHS = {"README.md", "AGENTS.md", "skills/README.md", "journeys/README.md"}
ARTIFACT_PATHS = {
    "tools/process_studio/artifact-conditions.css", "tools/process_studio/artifact-conditions.js",
    "tools/process_studio/operation_flows.py", "tools/process_studio/test_artifact_conditions.py",
    "tools/journey_player/test_artifact_flow_site.py",
}


def legacy_classify(paths, force_full=False):
    """Only explicit low-risk paths may use selective validation; unknown is full."""
    groups = set(BASE_GROUPS)
    if force_full or not paths:
        return "complete", list(FULL_GROUPS)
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
            return "complete", list(FULL_GROUPS)
    return ("quick" if groups == set(BASE_GROUPS) else "targeted",
            [group for group in GROUPS if group in groups])


def classify(paths, force_full=False):
    """Complementary groups only; the critical gate always runs."""
    groups = set()
    if force_full or not paths:
        return "complete", list(FULL_GROUPS)
    for path in paths:
        if path.startswith(CREATE_PREFIX):
            groups.add("create")
        elif path in PROCESS_RENDER:
            groups.update(("process-current", "process-ui", "contracts"))
        elif path in MAP_RENDER:
            groups.update(("process-current", "process-ui"))
        elif (path in FAST_PATHS or path in PRESENTATION_FILES
                or (path.startswith("docs/") and path.endswith(".md"))
                or re.fullmatch(r"skills/[^/]+/SKILL\.md", path)):
            continue
        elif path in ARTIFACT_PATHS:
            groups.update(("artifact", "process-ui"))
        elif re.fullmatch(r"process-content/operation-flows/[^/]+\.json", path):
            groups.update(("artifact-current", "process-ui"))
        elif re.fullmatch(r"process-content/relevance/[^/]+\.json", path):
            groups.update(("relevance", "process-ui"))
        elif re.fullmatch(r"process-content/editorial/[^/]+\.json", path):
            groups.update(("process-ui", "relevance"))
        else:
            return "complete", list(FULL_GROUPS)
    return ("targeted" if groups else "critical",
            [group for group in GROUPS if group in groups])


def plan(base, force_full=False, shadow=False, routine=False):
    paths = []
    if base and not force_full:
        ancestor = subprocess.run(["git", "merge-base", "--is-ancestor", base, "HEAD"], cwd=ROOT)
        if ancestor.returncode == 0:
            result = subprocess.run(["git", "diff", "--name-only", "--no-renames", "-z", base, "HEAD"],
                                    cwd=ROOT, capture_output=True, text=True)
            if result.returncode == 0:
                paths = [path for path in result.stdout.split("\0") if path]
    profile, groups = classify(paths, force_full)
    previous_profile, previous_groups = legacy_classify(paths, force_full)
    if routine:
        if force_full or shadow:
            raise ValueError("Routine and full/shadow profiles are mutually exclusive")
        selected = set()
        if profile == "complete":
            selected.update(ROUTINE_GROUPS)
        else:
            if set(groups) & {"process-current", "process-ui", "contracts"}:
                selected.add("routine-versions")
            if set(groups) & {"artifact", "artifact-current"}:
                selected.add("routine-artifact")
            if "relevance" in groups:
                selected.add("routine-relevance")
            if "create" in groups:
                selected.add("routine-create")
        ordered = [g for g in ROUTINE_GROUPS if g in selected]
        return {"profile": "routine-targeted" if ordered else "routine-critical",
                "paths": paths, "base": base, "shadow": False,
                "legacy_profile": previous_profile, "candidate_groups": ordered,
                "regression": bool(ordered), "historical": False,
                "matrix": {"include": [{"group": g, "browsers": "chromium"} for g in ordered]}}

    create_changed = any(path.startswith(CREATE_PREFIX) for path in paths)
    create_present = (ROOT / CREATE_PREFIX / "package.json").is_file()
    if create_changed or (profile == "complete" and create_present):
        groups = list(dict.fromkeys([*groups, "create"]))
    candidate_groups = list(groups)
    if shadow:
        groups = [group for group in GROUPS if group in set(groups) | set(previous_groups)]
    # The complete regression subsumes its current-only counterparts.
    if "artifact" in groups and "artifact-current" in groups:
        groups.remove("artifact-current")
    if all(f"versions-{engine}-{theme}" in groups for engine in ("chromium", "webkit") for theme in ("light", "dark")) and "process-current" in groups:
        groups.remove("process-current")
    # Exercise the new selector itself on CI changes, even when the full
    # suite is required. This is not part of the routine full schedule.
    if "tools/journey_player/test_versions.py" in paths and "process-current" not in groups:
        groups.append("process-current")
    return {"profile": profile, "paths": paths, "base": base,
            "shadow": shadow, "legacy_profile": previous_profile,
            "candidate_groups": candidate_groups,
            "regression": bool(groups),
            "historical": bool(HISTORICAL_GROUPS.intersection(groups)),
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
    command("npm", "--prefix", CREATE_PREFIX, "ci", "--no-audit", "--no-fund")
    command("npm", "--prefix", CREATE_PREFIX, "run", "build")
    py("tools/build_journey_site.py", "--output", site, "--registry", "process-content/releases.json",
       "--create-dist", ROOT / CREATE_PREFIX / "dist")
    py("-m", "tools.process_studio.check_publication", site, base)
    registry = json.loads((ROOT / "process-content/releases.json").read_text())
    manifest = json.loads((site / "create/official/manifest.json").read_text())
    assert (manifest["processId"], manifest["processVersion"]) == (registry["processId"], registry["currentVersion"])
    assert 'href="create/"' not in (site / "index.html").read_text()
    assert (site / "create/index.html").stat().st_size
    root = site / "processes" / registry["processId"].lower()
    expected = f'content="0; url={registry["currentVersion"]}/index.html"'
    assert expected in (root / "index.html").read_text(), "Redirecionamento vigente inválido"
    assert (root / registry["currentVersion"] / "visao-geral.html").stat().st_size
    current = root / registry["currentVersion"] / "index.html"
    assert 'class="playbook-home"' in current.read_text()
    assert 'data-map-3d-link href="mapa-3d.html"' in current.read_text()
    assert current.with_name("mapa-3d.html").stat().st_size
    journeys = sorted((site / "journeys").glob("*.html"))
    reports = json.loads((site / "journeys/flsa-validation.json").read_text())
    assert {p.stem for p in journeys} == set(reports)
    # An empty catalog is legitimate. If a linked journey is present, it
    # still has to satisfy the canonical resolver and its emitted report.
    for path in journeys:
        if reports[path.stem]["status"] == "validated":
            assert 'studio-process-link' in path.read_text()


def build_historical(site):
    """Compile archived fixtures in a separate non-deployable output tree."""
    from tools.process_studio.historical_fixture import historical_root
    fixture = historical_root()
    source = fixture / "journeys"
    shutil.copytree(ROOT / "archive/journey-regression", source, dirs_exist_ok=True)
    py("tools/build_journey_site.py", "--source", source,
       "--output", site, "--registry", fixture / "process-content/releases.json")


def critical(site, base="", full=False):
    start = time.monotonic()
    py("-m", "unittest", *CRITICAL_TESTS)
    py("tools/test_visual_composition.py")
    build(site, base)
    py("tools/ci_smoke.py", site, "chromium", "--functional", *([] if full else ["--desktop-only"]))
    print(f"Critical duration: {time.monotonic()-start:.1f}s", flush=True)


def run(group, site):
    historical = site.with_name(site.name + "-historical")
    if group in ("artifact", "release", "journey-a", "journey-b") and not historical.is_dir():
        raise ValueError(f"Compile as fixtures históricas: build-historical {historical}")
    if group == "contracts":
        modules = sorted(p.stem for p in (ROOT / "tools/process_studio").glob("test_*.py")
                         if p.stem not in BROWSER_MODULES and p.stem != "test_create_preview_browser")
        py("-m", "unittest", "tools.test_ci_pipeline", *("tools.process_studio." + m for m in modules))
        py("tools/test_visual_composition.py")
    elif group == "process-author":
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "preview"
            py("-m", "tools.process_studio.authoring", "--family", ROOT / "tools/process_studio/fixtures/process-author/oficina-bicicletas", "--output", output)
            py("-m", "tools.process_studio.authoring_qa", output)
    elif group == "process-ui":
        py("-m", "unittest", *("tools.process_studio." + m for m in BROWSER_MODULES))
    elif group.startswith("smoke-"):
        py("tools/ci_smoke.py", site, group.split("-")[1])
    elif group.startswith("versions-"):
        _, engine, theme = group.split("-")
        journey("versions", site, "--engine", engine, "--theme", theme)
    elif group == "process-current":
        journey("versions", site, "--engine", "chromium", "--theme", "light", "--current-only")
    elif group in ("artifact", "artifact-current"):
        journey("artifact_flow_site", site, "--current-only")
        if group == "artifact":
            journey("artifact_flow_site", historical)
            journey("artifact_trace", historical)
    elif group == "routine-versions":
        journey("versions", site, "--engine", "chromium", "--theme", "light", "--current-only", "--desktop-only")
    elif group == "routine-artifact":
        journey("artifact_flow_site", site, "--current-only", "--desktop-only")
    elif group == "routine-relevance":
        journey("relevance", site, "--desktop-only")
    elif group in ("create", "routine-create"):
        # Routine runs in the same workspace, after the canonical build.
        if group == "create":
            command("npm", "--prefix", CREATE_PREFIX, "ci", "--no-audit", "--no-fund")
        # Reuse the exact assets in the publication, not a second generated bundle.
        for name in ("official", "validator", "pyodide"):
            shutil.copytree(site / "create" / name, ROOT / CREATE_PREFIX / "public" / name, dirs_exist_ok=True)
        command("npm", "--prefix", CREATE_PREFIX, "--ignore-scripts", "test")
        if group == "routine-create":
            previous = os.environ.get("LIVING_STUDIO_DESKTOP_ONLY")
            try:
                os.environ["LIVING_STUDIO_DESKTOP_ONLY"] = "1"
                py("-m", "tools.process_studio.test_create_preview_browser", str(site))
            finally:
                if previous is None:
                    os.environ.pop("LIVING_STUDIO_DESKTOP_ONLY", None)
                else:
                    os.environ["LIVING_STUDIO_DESKTOP_ONLY"] = previous
        else:
            py("-m", "tools.process_studio.test_create_preview_browser", str(site))
    elif group == "relevance":
        journey("relevance", site)
    elif group == "release":
        journey("release_notice", historical)
        journey("site_update", historical)
        journey("site_update", site, "--current-only")
        journey("versions", historical, "--historical-bmad-only")
    elif group == "journey-a":
        journey("theme", site)
        for name in ("conversation", "onboarding", "journey_selector"):
            journey(name, historical)
    elif group == "journey-b":
        journey("flsa_replay", historical)
        for name in ("prerendered", "jatai", "formal_process", "scene_jira", "narrator"):
            journey(name, historical)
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


def execute_plan(selection, site):
    """Execute selected groups on one prepared runner, failing the gate on error."""
    for item in selection["matrix"]["include"]:
        print("CI group:", item["group"], flush=True)
        run(item["group"], site)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    p = subs.add_parser("plan")
    p.add_argument("--base", default="")
    p.add_argument("--full", action="store_true")
    p.add_argument("--shadow", action="store_true")
    p.add_argument("--routine", action="store_true")
    b = subs.add_parser("build")
    b.add_argument("site", type=Path)
    b.add_argument("--base", default="")
    c = subs.add_parser("critical")
    c.add_argument("site", type=Path)
    c.add_argument("--base", default="")
    c.add_argument("--full", action="store_true")
    h = subs.add_parser("build-historical")
    h.add_argument("site", type=Path)
    planned = subs.add_parser("run-plan")
    planned.add_argument("plan", type=Path)
    planned.add_argument("site", type=Path)
    r = subs.add_parser("run")
    r.add_argument("group", choices=GROUPS)
    r.add_argument("site", type=Path)
    args = parser.parse_args()
    if args.action == "plan":
        print(json.dumps(plan(args.base, args.full, args.shadow, args.routine), ensure_ascii=False))
    elif args.action == "build":
        build(args.site.resolve(), args.base)
    elif args.action == "build-historical":
        build_historical(args.site.resolve())
    elif args.action == "critical":
        critical(args.site.resolve(), args.base, args.full)
    elif args.action == "run-plan":
        execute_plan(json.loads(args.plan.read_text()), args.site.resolve())
    else:
        run(args.group, args.site.resolve())


if __name__ == "__main__":
    main()

