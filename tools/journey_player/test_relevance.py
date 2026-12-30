"""Exercise every disclosure, with bounded browser actions and progress by station."""
from pathlib import Path
import faulthandler
import re
import sys
import unicodedata

from playwright.sync_api import sync_playwright


def verify(site, desktop_only=False):
    versions = sorted(site.glob("processes/*/*/index.html"))
    assert versions
    with sync_playwright() as pw:
        # Match the known-good headless shell used by test_versions; the full
        # Chrome binary needed by the compiler is not needed for this test.
        browser = pw.chromium.launch(timeout=15000)
        try:
            for theme in (("light",) if desktop_only else ("light", "dark")):
                for width in ((1440,) if desktop_only else (390, 1440)):
                    page = browser.new_page(viewport={"width": width, "height": 900},
                                            color_scheme=theme, reduced_motion="reduce")
                    page.set_default_timeout(5000)
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    try:
                        for version in versions:
                            print(f"Relevância: {version.parent.name} {theme} {width}px", flush=True)
                            page.goto(version.resolve().as_uri() + "?skipTour=1",
                                      wait_until="load", timeout=15000)
                            print("  Página carregada", flush=True)
                            assert page.locator("html").get_attribute("data-sg-theme") == theme
                            station_ids = page.locator(".map-station").evaluate_all(
                                "(nodes) => nodes.map(n => n.dataset.station)")
                            assert station_ids
                            # An empty normalized search must never spin the main thread.
                            page.locator(".playbook-home").evaluate("""home =>
                                home.dispatchEvent(new CustomEvent('playbook:focused',
                                {detail:{scope:home, terms:['']}}))""")
                            for station in station_ids:
                                print(f"  Abrindo estação {station}", flush=True)
                                page.locator(f'.playbook-phases [data-map-select="{station}"]').click()
                                panel = page.locator(f'[data-station-detail="{station}"]')
                                assert panel.is_visible()
                                # Keep only one activity expanded at a time. Resolving handles once
                                # avoids re-querying a large document for every nested operation.
                                assert panel.evaluate("""p => [...p.querySelectorAll('.phase-activity > details')].every(a => {
                                    const flow = a.querySelector(':scope > .phase-focused-results');
                                    if (!flow) return true;
                                    return !a.querySelector('.phase-complementary') &&
                                        [...a.querySelectorAll('details[data-activity-more]')].every(d =>
                                            !d.open && (d.dataset.activityMore === 'inputs'
                                                ? d.parentElement.matches('.phase-focused-inputs')
                                                : d.parentElement === flow)) &&
                                        [...a.querySelectorAll('details.phase-subsection')].every(d =>
                                            !d.open && (d.parentElement === a || d.parentElement === flow ||
                                                        (d.parentElement.matches('.guide-links') && d.parentElement.parentElement === a)));
                                })"""), station
                                groups = panel.locator("details.phase-relevance, .phase-activity details.phase-subsection").element_handles()
                                assert groups
                                print(f"  {station}: {len(groups)} grupos encontrados", flush=True)
                                for index, group in enumerate(groups):
                                    print(f"    {station} grupo {index+1}/{len(groups)}", flush=True)
                                    summary = group.query_selector(":scope > summary")
                                    content = group.query_selector(":scope > :not(summary)")
                                    assert summary and content
                                    # Keep the real native keyboard interaction, but do not
                                    # scroll/re-layout the entire illustrated map for each focus.
                                    group.evaluate("""g => {
                                        const activity = g.closest('.phase-activity');
                                        const panel = g.closest('[data-station-detail]');
                                        for (const a of panel.querySelectorAll('.phase-activity > details'))
                                            a.open = activity?.firstElementChild === a;
                                        for (let parent = g.parentElement; parent && parent !== panel; parent = parent.parentElement)
                                            if (parent.tagName === 'DETAILS') parent.open = true;
                                        g.querySelector(':scope > summary').focus({preventScroll: true});
                                    }""")
                                    context = (version.parent.name, theme, width, station, index)
                                    assert not content.is_visible(), context
                                    more = group.evaluate("g => g.hasAttribute('data-activity-more')")
                                    relevance = group.evaluate("g => g.classList.contains('phase-relevance')")
                                    label = summary.inner_text()
                                    if more:
                                        assert label.startswith("Mais "), context
                                    elif relevance:
                                        assert label.startswith("Outros "), context
                                    assert summary.evaluate("e => document.activeElement === e"), context
                                    page.keyboard.press("Enter")
                                    assert group.evaluate("g => g.open && g.scrollWidth <= g.clientWidth + 1"), context
                                    assert content.is_visible(), context
                                    if more:
                                        assert summary.inner_text().startswith("Menos "), context
                                    elif relevance:
                                        assert summary.inner_text() == "Recolher", context
                                    else:
                                        assert summary.inner_text() == label, context
                                    page.keyboard.press("Space")
                                    assert not group.evaluate("g => g.open"), context
                                    assert not content.is_visible(), context
                                # Deep contextual activation must reveal a secondary match.
                                print(f"  {station}: busca contextual", flush=True)
                                group = panel.locator('.phase-activity details.phase-relevance[data-relevance=roles], '
                                                      '.phase-activity details[data-activity-more=results]').first
                                if group.count():
                                    role = group.locator("[data-map-role] > span, .artifact-result-link > span").first.text_content().strip()
                                    assert role, (station, "nome de papel vazio")
                                    aid = group.evaluate("(e) => e.closest('[data-search-activity]').dataset.searchActivity")
                                    term = unicodedata.normalize("NFD", role.lower())
                                    term = "".join(c for c in term if not unicodedata.combining(c))
                                    terms = re.findall(r"[^\W_]+", term)
                                    assert terms, (station, role)
                                    page.locator(".playbook-home").evaluate(
                                        """(home, d) => home.dispatchEvent(new CustomEvent('playbook:activate',
                                        {detail:{estacao:d.station, atividade:d.aid, termos:d.terms}}))""",
                                        {"station": station, "aid": aid, "terms": terms})
                                    assert group.evaluate("(e) => e.open"), (station, aid, role, errors)
                                    panel.evaluate("""p => {
                                        for (const g of p.querySelectorAll("details.phase-relevance, .phase-activity details.phase-subsection")) g.open = false;
                                        for (const a of p.querySelectorAll(".phase-activity > details")) a.open = false;
                                    }""")
                                # Search must open an inline group without requiring the user
                                # to click Mais first.
                                secondary = panel.locator('[data-inline-secondary]').first
                                if secondary.count():
                                    phrase = secondary.text_content().strip()
                                    term = unicodedata.normalize("NFD", phrase.lower())
                                    term = "".join(c for c in term if not unicodedata.combining(c))
                                    aid = secondary.evaluate("e => e.closest('[data-search-activity]').dataset.searchActivity")
                                    page.locator(".playbook-home").evaluate(
                                        """(home, d) => home.dispatchEvent(new CustomEvent('playbook:activate',
                                        {detail:{estacao:d.station, atividade:d.aid, termos:[d.term]}}))""",
                                        {"station": station, "aid": aid, "term": term})
                                    secondary.wait_for(state="visible")
                                    assert secondary.is_visible(), (station, aid, phrase, errors)
                                # Reset by the actual UI control, without attempting to scroll
                                # a very long expanded panel back to its top.
                                page.get_by_role("button", name="Voltar ao índice").click()
                                print(f"  {station}: {len(groups)} grupos verificados", flush=True)
                            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
                        assert not errors, errors
                    finally:
                        page.close()
        finally:
            browser.close()


if __name__ == "__main__":
    # If the browser stalls, show the precise Python call instead of a silent hang.
    faulthandler.dump_traceback_later(60, repeat=True)
    try:
        verify(Path(sys.argv[1]), "--desktop-only" in sys.argv)
    finally:
        faulthandler.cancel_dump_traceback_later()


