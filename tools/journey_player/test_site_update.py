"""Exercise publication changes over HTTP under a Pages-style path prefix."""

from functools import partial
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import sys
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from test_release_notice import QuietHandler


sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.process_studio.historical_fixture import historical_root


def verify_page(page, site, base, path, theme, version):
    updated, newer = "1" * 32, "2" * 32
    published = version
    marker = base + "/site-version.json?check="

    def serve_marker(route):
        if published is None:
            route.fulfill(status=503)
        else:
            route.fulfill(json={"version": published})

    page.route(lambda target: target.startswith(marker), serve_marker)
    page.add_init_script("""(() => {
        const fetch = window.fetch.bind(window);
        window.siteUpdateChecks = 0;
        window.fetch = (resource, options) => {
            if (String(resource).includes("/site-version.json?check=")) window.siteUpdateChecks++;
            return fetch(resource, options);
        };
    })()""")
    page.clock.install()
    url = base + "/" + path.relative_to(site).as_posix() + "?skipTour=1#conteudo"
    notice = page.get_by_role("complementary", name="Nova versão do site disponível")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    with page.expect_response(lambda response: response.url.startswith(marker)):
        page.goto(url)
    page.locator("script[data-site-version]").wait_for(state="attached")
    expect(page.locator("html")).to_have_attribute("data-sg-theme", theme)
    expect(notice).to_be_hidden()
    focus = page.locator(".studio-settings").first
    focus.focus()

    def check(trigger):
        with page.expect_response(lambda response: response.url.startswith(marker)) as response:
            trigger()
        response.value.finished()

    def return_to_tab():
        previous_checks = page.evaluate("window.siteUpdateChecks")
        # Re-enter after any prior response has finished being handled by the page.
        page.wait_for_function("""previous => {
            if (window.siteUpdateChecks === previous) {
                document.dispatchEvent(new Event("visibilitychange"));
            }
            return window.siteUpdateChecks > previous;
        }""", arg=previous_checks)

    published = None
    check(lambda: page.clock.fast_forward(60_000))
    expect(notice).to_be_hidden()
    published = updated
    check(return_to_tab)
    expect(notice).to_be_visible()
    expect(focus).to_be_focused()
    expect(page.get_by_role("status").filter(has_text="Nova versão do site disponível")).to_have_count(1)
    assert notice.evaluate("""element => {
        const rect = element.getBoundingClientRect();
        return rect.left >= 0 && rect.right <= innerWidth && rect.bottom <= innerHeight
            && element.scrollWidth <= element.clientWidth;
    }"""), url
    assert page.url == url
    notice.get_by_role("button", name="Depois").press("Enter")
    expect(notice).to_be_hidden()
    expect(focus).to_be_focused()
    check(return_to_tab)
    expect(notice).to_be_hidden()

    published = newer
    check(return_to_tab)
    expect(notice).to_be_visible()
    page.route(lambda target: urlsplit(target).path == urlsplit(url).path, lambda route: route.fulfill(
        content_type="text/html; charset=utf-8", body=path.read_text(encoding="utf-8").replace(version, newer)))
    with page.expect_response(lambda response: response.url.startswith(marker)):
        notice.get_by_role("button", name="Atualizar agora").press("Enter")
    expect(page.locator("script[data-site-version]")).to_have_attribute("data-site-version", newer)
    expect(notice).to_be_hidden()
    assert page.url == url and not errors, (page.url, errors)


def verify(site, current_only=False):
    version = json.loads((site / "site-version.json").read_bytes())["version"]
    journeys = sorted((site / "journeys").glob("*.html"))
    registry_path = Path("process-content/releases.json") if current_only else historical_root() / "process-content/releases.json"
    registry = json.loads(registry_path.read_bytes())
    family = site / "processes" / registry["processId"].lower()
    revision = registry["currentVersion"] if current_only else next(
        row["version"] for row in registry["versions"]
        if row["publicationStatus"] == "published" and row["version"] != registry["currentVersion"])
    artifact = next(iter(sorted((family / revision / "artefatos").glob("ART-*.html"))))
    pages = [artifact, *journeys[:1]]
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(site.parent)))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/{site.name}"
    try:
        with sync_playwright() as pw:
            for engine in ("chromium", "webkit"):
                with getattr(pw, engine).launch() as browser:
                    for theme in ("light", "dark"):
                        for width in (320, 1440):
                            for path in pages:
                                page = browser.new_page(viewport={"width": width, "height": 900},
                                                        color_scheme=theme, reduced_motion="reduce")
                                verify_page(page, site, base, path, theme, version)
                                page.close()
                            print(engine, theme, width, flush=True)
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve(), "--current-only" in sys.argv)
