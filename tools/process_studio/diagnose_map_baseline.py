"""Local Chromium diagnostics for the LS-00 Process Studio map baseline.

Build the isolated registry site first, then pass its root and map URL.
No repository sources are changed by this diagnostic.
"""
import argparse
import json
from collections import Counter
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("--path", default="/processes/cpqd-desenvolver-software/26.12.19/")
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()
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
    output = {"html_serialized": serialized, "runs": []}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for device, viewport in (("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})):
            for run in range(1, args.runs + 1):
                context = browser.new_context(viewport=viewport, device_scale_factor=1)
                page = context.new_page()
                cdp = context.new_cdp_session(page)
                cdp.send("Network.enable")
                cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
                transfer = {"encoded_bytes": 0, "resources": 0}
                cdp.on("Network.loadingFinished", lambda event, t=transfer: (t.__setitem__("encoded_bytes", t["encoded_bytes"] + event.get("encodedDataLength", 0)), t.__setitem__("resources", t["resources"] + 1)))
                url = f"http://127.0.0.1:{server.server_port}{args.path}"
                response = page.goto(url, wait_until="load")
                page.wait_for_timeout(1500)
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
                    "resource_count_cdp": transfer["resources"], "browser": browser.version, "dom": dom})
                context.close()
        browser.close()
    server.shutdown()
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
