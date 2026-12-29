"""Measure the candidate gate on ephemeral, content-preserving diff scenarios."""
import argparse
import json
import math
import os
import re
from pathlib import Path
import statistics
import subprocess
import sys
import time

CASES = {
    "docs-readme": ("critical", ["README.md"]),
    "docs-policy": ("critical", ["docs/CI.md"]),
    "docs-author": ("critical", ["skills/README.md"]),
    "ui-map": ("critical", ["tools/process_studio/process-map.css"]),
    "ui-reader": ("critical", ["tools/process_studio/reader.css"]),
    "ui-player": ("critical", ["tools/journey_player/journey_selector.js"]),
    "data-relevance": ("targeted", ["process-content/relevance/{version}.json"]),
    "data-artifact": ("targeted", ["process-content/operation-flows/{version}.json"]),
    "mixed": ("targeted", ["process-content/relevance/{version}.json",
                            "tools/process_studio/playbook.css"]),
    "high-risk": ("complete", ["engine/compiler.py"]),
}


def measure(case, output, job_started, prepared):
    profile, patterns = CASES[case]
    registry = json.loads(Path("process-content/releases.json").read_text())
    paths = [p.format(version=registry["currentVersion"]) for p in patterns]
    base = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    # A local detached commit exercises the real git-diff planner; this
    # never pushes or changes a published version's contents.
    for name in paths:
        path = Path(name)
        with path.open("ab") as file:
            file.write(b"\n")
    subprocess.run(["git", "add", "--", *paths], check=True)
    subprocess.run(["git", "-c", "user.name=CI Benchmark", "-c",
                    "user.email=ci@example.invalid", "commit", "-m",
                    f"Temporary benchmark: {case}"], check=True)
    from tools.ci_pipeline import plan
    fast = plan(base)
    shadow = plan(base, shadow=True)
    if fast["profile"] != profile or set(fast["paths"]) != set(paths):
        raise RuntimeError(f"Unexpected plan for {case}: {fast}")
    if profile == "critical" and fast["regression"]:
        raise RuntimeError("Critical-only scenario selected complementary checks")
    site = output.parent / "benchmark-site"
    begin = time.monotonic()
    env = dict(os.environ, LIVING_STUDIO_BUILD_TIMINGS="1")
    phases = {}
    measuring_build = False
    build_command = f"+ {sys.executable} tools/build_journey_site.py --output {site} --registry process-content/releases.json"
    with subprocess.Popen([sys.executable, "-u", "tools/ci_pipeline.py", "critical",
                           str(site), "--base", base], env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True) as process:
        for line in process.stdout:
            print(line, end="", flush=True)
            # Unit tests also emit build timings; only collect the explicit site build.
            if line.strip().startswith(build_command + " --create-dist "):
                measuring_build = True
                continue
            if line.startswith("CI duration:"):
                measuring_build = False
            if not measuring_build:
                continue
            if match := re.fullmatch(r"Build phase ([\w-]+): ([0-9.]+)s", line.strip()):
                name, seconds = match.groups()
                if name in phases:
                    raise RuntimeError(f"Repeated build phase: {name}")
                phases[name] = float(seconds)
        if process.wait():
            raise subprocess.CalledProcessError(process.returncode, process.args)
    expected_phases = {"load-process-catalog", "journey-build", "runtime-data", "process-render",
                       "write-process-files", "relationship-map", "finalize-site"}
    if phases.keys() != expected_phases:
        raise RuntimeError(f"Missing or unexpected build phases: {phases}")
    gate = time.monotonic() - begin
    after_gate = time.time()
    # Validate the new current-artifact subset once; full and other selected
    # groups are independently covered by the ordinary PR workflow.
    if case == "data-artifact":
        assert "artifact-current" in fast["candidate_groups"]
        subprocess.run([sys.executable, "tools/ci_pipeline.py", "run",
                        "artifact-current", str(site)], check=True)
    output.write_text(json.dumps({
        "case": case, "profile": profile, "candidate": fast["candidate_groups"],
        "shadow": [g["group"] for g in shadow["matrix"]["include"]],
        "gate_seconds": round(gate, 2), "setup_seconds": round(prepared - job_started, 2),
        "through_gate_seconds": round(after_gate - job_started, 2),
        "targeted_artifact_tested": case == "data-artifact",
        "build_phases": phases,
    }, indent=2))


def summarize(folder):
    rows = sorted((json.loads(p.read_text()) for p in folder.rglob("result.json")),
                  key=lambda row: row["case"])
    if {r["case"] for r in rows} != set(CASES) or len(rows) != len(CASES):
        raise RuntimeError("Missing or duplicate homologation samples")
    print("### Candidate gate — synthetic diff benchmark")
    print("| Caso | Perfil | Gate (s) | Preparação (s) | Até gate (s) | Grupos candidato/sombra |")
    print("|---|---|---:|---:|---:|---:|")
    for r in rows:
        print(f"| {r['case']} | {r['profile']} | {r['gate_seconds']} | {r['setup_seconds']} | {r['through_gate_seconds']} | {len(r['candidate'])}/{len(r['shadow'])} |")
    for key in ("gate_seconds", "through_gate_seconds"):
        vals = sorted(r[key] for r in rows)
        print(f"\n- {key}: median={statistics.median(vals):.2f}s; p95={vals[math.ceil(.95 * len(vals)) - 1]:.2f}s (nearest rank)")
    print("\n| Fase do build | Mediana (s) | P95 (s) |")
    print("|---|---:|---:|")
    for phase in sorted(rows[0]["build_phases"]):
        vals = sorted(row["build_phases"][phase] for row in rows)
        print(f"| {phase} | {statistics.median(vals):.2f} | {vals[math.ceil(.95 * len(vals)) - 1]:.2f} |")
    print(f"\n- Gate <=60s: {sum(r['gate_seconds'] <= 60 for r in rows)}/{len(rows)}")
    print(f"- Até gate <=60s: {sum(r['through_gate_seconds'] <= 60 for r in rows)}/{len(rows)}")
    print("\nMeasurements include only the critical path to the gate, not complementary groups, merge, deployment or queue. Synthetic whitespace diffs test selection, not semantic equivalence. Production protection and rollout remain independent.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    m = sub.add_parser("measure")
    m.add_argument("case", choices=CASES)
    m.add_argument("output", type=Path)
    m.add_argument("job_started", type=float)
    m.add_argument("prepared", type=float)
    s = sub.add_parser("summarize")
    s.add_argument("folder", type=Path)
    args = parser.parse_args()
    if args.mode == "measure":
        measure(args.case, args.output, args.job_started, args.prepared)
    else:
        summarize(args.folder)
