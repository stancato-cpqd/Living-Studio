"""Local Chromium diagnostics for the LS-00 Process Studio map baseline.

Build the isolated registry site first, then pass its root and map URL.
No repository sources are changed by this diagnostic.
"""
import argparse
import json
import os
import tempfile
from collections import Counter
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, sync_playwright


PROFILES = {
    "desktop": ({"width": 1440, "height": 900}, False),
    "mobile": ({"width": 390, "height": 844}, False),
    "mobile_throttled": ({"width": 390, "height": 844}, True),
}


def write_checkpoint(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         prefix=path.name + ".", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("--path", default="/processes/cpqd-desenvolver-software/26.12.19/")
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument("--profiles", nargs="+", choices=PROFILES,
                        default=list(PROFILES), help="Profiles to collect; omit to collect all three")
    parser.add_argument("--output", type=Path, help="Atomically checkpoint JSON after each completed run")
    parser.add_argument("--resume", action="store_true", help="Resume completed profile/run pairs from --output")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be at least 1")
    if len(args.profiles) != len(set(args.profiles)):
        parser.error("--profiles must not contain duplicates")
    if args.resume and not args.output:
        parser.error("--resume requires --output")
    if args.output and args.output.exists() and not args.resume:
        parser.error("--output already exists; pass --resume to continue it or choose a new path")
    root = args.site.resolve()
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(root), **kw)
        def log_message(self, *a):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    page_file = root / args.path.lstrip("/") / "index.html"
    raw = page_file.read_bytes()
    import re
    serialized = {"bytes": len(raw), "tags": dict(Counter(x.decode("ascii").lower() for x in re.findall(rb"<([a-zA-Z][\w:-]*)\b", raw)))}
    profile_descriptions = {"desktop": "1440x900; CDP cache disabled; loopback; no throttling",
                            "mobile": "390x844; CDP cache disabled; loopback; no throttling",
                            "mobile_throttled": "390x844; CDP 4x CPU, 1.6 Mbps down, 750 Kbps up, 150 ms latency"}
    configuration = {"path": args.path, "runs_per_profile": args.runs}
    output = {"html_serialized": serialized, "runs": [], "configuration": configuration,
              "interaction_method": "?skipTour=1; select first generated activity with role and artifact links; open its role dialog twice in the same context",
              "profiles": profile_descriptions}
    if args.resume:
        output = json.loads(args.output.read_text(encoding="utf-8"))
        if output.get("configuration") != configuration:
            parser.error("--resume output configuration differs in --path or --runs")
    completed = {(item["device"], item["run"]) for item in output["runs"]}
    if args.output:
        write_checkpoint(args.output, output)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for device in args.profiles:
            viewport, throttled = PROFILES[device]
            for run in range(1, args.runs + 1):
                if (device, run) in completed:
                    continue
                context = browser.new_context(viewport=viewport, device_scale_factor=1)
                page = context.new_page()
                cdp = context.new_cdp_session(page)
                cdp.send("Network.enable")
                cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
                if throttled:
                    cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 150,
                        "downloadThroughput": 200 * 1024, "uploadThroughput": 96 * 1024,
                        "connectionType": "cellular3g"})
                    cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
                transfer = {"encoded_bytes": 0, "resources": 0}
                failures, js_errors = [], []
                cdp.on("Network.loadingFinished", lambda event, t=transfer: (t.__setitem__("encoded_bytes", t["encoded_bytes"] + event.get("encodedDataLength", 0)), t.__setitem__("resources", t["resources"] + 1)))
                cdp.on("Network.loadingFailed", lambda event, f=failures: f.append(event.get("errorText", "unknown")))
                page.on("pageerror", lambda error, e=js_errors: e.append(str(error)))
                url = f"http://127.0.0.1:{server.server_port}{args.path}?skipTour=1"
                response = page.goto(url, wait_until="load")
                page.wait_for_timeout(1500)
                selection = page.locator("[data-station-detail]").evaluate_all("""panels => {
                  for (const panel of panels) for (const activity of panel.querySelectorAll('[data-search-activity]'))
                    if (activity.querySelector('[data-map-role]') && activity.querySelector('a[href*="artefatos/"]'))
                      return [panel.dataset.stationDetail, activity.dataset.searchActivity];
                  return null;
                }""")
                if not selection:
                    raise RuntimeError("No generated activity with role and artifact links found")
                station, activity_id = selection
                interactions = []
                before_bytes, before_requests = transfer["encoded_bytes"], transfer["resources"]
                started = page.evaluate("performance.now()")
                page.locator(f'.playbook-phases [data-map-select="{station}"]').click()
                page.locator(f'[data-station-detail="{station}"]').wait_for(state="visible")
                interactions.append({"kind": "first_map_interaction", "station": station,
                    "click_to_detail_ms": page.evaluate("started => performance.now() - started", started),
                    "requests": transfer["resources"] - before_requests,
                    "encoded_bytes_cdp": transfer["encoded_bytes"] - before_bytes})
                activity = page.locator(f'[data-station-detail="{station}"] [data-search-activity="{activity_id}"]')
                activity.locator("details > summary").first.click()
                role = activity.locator('[data-map-role]:visible').first
                for label in ("cold", "warm"):
                    before_bytes, before_requests = transfer["encoded_bytes"], transfer["resources"]
                    started = page.evaluate("performance.now()")
                    role.click()
                    dialog = page.locator("[data-entity-dialog]")
                    dialog.locator("[data-entity-title]").wait_for(state="visible")
                    dialog_ms = page.evaluate("started => performance.now() - started", started)
                    network_started = page.evaluate("performance.now()")
                    try:
                        page.wait_for_load_state("networkidle", timeout=15000)
                        network_idle = True
                    except PlaywrightTimeoutError:
                        network_idle = False
                    interactions.append({"kind": f"entity_ficha_{label}", "route": f"activity {activity_id} role link",
                        "click_to_dialog_ms": dialog_ms,
                        "network_idle_after_ms": page.evaluate("started => performance.now() - started", network_started),
                        "network_idle_reached": network_idle,
                        "requests": transfer["resources"] - before_requests,
                        "encoded_bytes_cdp": transfer["encoded_bytes"] - before_bytes})
                    dialog.locator("[data-entity-close]").click()
                    activity.wait_for(state="visible")
                dom = page.evaluate("""() => {
                  const all = [...document.querySelectorAll('*')];
                  const templates = [...document.querySelectorAll('template')];
                  const inside = templates.reduce((n,t) => n + t.content.querySelectorAll('*').length, 0);
                  const counts = {}; all.forEach(e => counts[e.tagName.toLowerCase()] = (counts[e.tagName.toLowerCase()]||0)+1);
                  return {connected_elements: all.length, connected_tags: counts, template_elements: templates.length,
                    template_descendants: inside, navigation_ms: performance.getEntriesByType('navigation')[0]?.duration,
                    ready_state: document.readyState, resource_entries: performance.getEntriesByType('resource').map(x=>({name:x.name, transferSize:x.transferSize, encodedBodySize:x.encodedBodySize, decodedBodySize:x.decodedBodySize}))};
                }""")
                output["runs"].append({"device": device, "run": run, "status": response.status if response else None,
                    "viewport": viewport, "transfer_encoded_bytes_cdp": transfer["encoded_bytes"],
                    "resource_count_cdp": transfer["resources"], "interactions": interactions,
                    "network_errors": failures, "js_errors": js_errors,
                    "browser": browser.version, "dom": dom})
                context.close()
                completed.add((device, run))
                if args.output:
                    write_checkpoint(args.output, output)
        browser.close()
    server.shutdown()
    if args.output:
        selected_completed = sum((device, run) in completed
                                 for device in args.profiles for run in range(1, args.runs + 1))
        print(json.dumps({"output": str(args.output), "completed_runs": selected_completed,
                          "requested_runs": args.runs * len(args.profiles),
                          "profiles": args.profiles}, ensure_ascii=False))
    else:
        print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
