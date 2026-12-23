"""Focused publication smoke: real process and every published journey in both themes/sizes."""
from pathlib import Path
import json
import os
import sys
from playwright.sync_api import sync_playwright, expect


def verify(site):
    registry = json.loads(Path("process-content/releases.json").read_text())
    process = site / "processes" / registry["processId"].lower()
    current = process / registry["currentVersion"]
    historical = process / "26.12.15"
    journey_pages = sorted((site / "journeys").glob("*.html"))
    assert journey_pages
    with sync_playwright() as pw:
        for engine in ("chromium", "webkit"):
            executable = os.getenv("CHROMIUM_PATH") if engine == "chromium" else None
            browser = getattr(pw, engine).launch(**({"executable_path": executable} if executable else {}))
            for theme in ("light", "dark"):
                for width in (390, 1440):
                    page = browser.new_page(viewport={"width": width, "height": 880},
                                            color_scheme=theme, reduced_motion="reduce", has_touch=width<500)
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.goto((current / "index.html").resolve().as_uri() + "?skipTour=1")
                    assert page.locator("html").get_attribute("data-sg-theme") == theme
                    page.locator('.playbook-phases [data-map-select="D"]').click()
                    section = page.locator('[data-station-detail="D"] .phase-activity').first
                    section.locator(":scope > details > summary").click()
                    def capture(name, locator=None):
                        directory = os.getenv("PROCESS_BADGE_SCREENSHOTS")
                        if not directory:
                            return
                        output = Path(directory)
                        output.mkdir(parents=True, exist_ok=True)
                        target = output / f"{engine}-{theme}-{width}-{name}.png"
                        if locator is None:
                            page.screenshot(path=str(target), animations="disabled")
                        else:
                            locator.screenshot(path=str(target), animations="disabled")

                    # The regression is geometric, not just semantic: compare the
                    # input header icon to the result header at each real viewport.
                    input_header = section.locator(".phase-focused-inputs > h4")
                    result_header = section.locator(".phase-focused-results > h4")
                    for header in (input_header, result_header):
                        icon = header.locator("svg")
                        assert icon.evaluate("""e => {
                          const r=e.getBoundingClientRect(), s=getComputedStyle(e);
                          return r.width===18 && r.height===18 && s.fill==='none' && s.stroke!=='none';
                        }""")
                    assert abs(input_header.bounding_box()["x"] - result_header.bounding_box()["x"]) < 1
                    assert section.locator(".phase-focused-results .artifact-flow").first.evaluate(
                        "e=>getComputedStyle(e).flexWrap==='wrap'")
                    assert section.locator(".phase-focused-results .compact-badge.is-created").count() >= 1
                    assert section.locator(".phase-focused-inputs .compact-badge.is-created").count() == 0
                    assert section.locator(".phase-focused-results .compact-badge").evaluate_all(
                        """rows=>rows.every(e=>e.scrollWidth<=e.clientWidth+1 && getComputedStyle(e).marginTop==='0px')""")
                    assert section.locator(".enabler-badge").first.is_visible()
                    capture("atividade-D1", section)
                    if os.getenv("PROCESS_BADGE_SCREENSHOTS"):
                        example = page.locator('[data-search-activity="D.4"]')
                        example.locator(":scope > details > summary").click()
                        capture("atividade-D4", example)
                        example.locator(":scope > details > summary").click()
                    summary = section.locator(".phase-complementary > summary")
                    assert abs(summary.bounding_box()["x"] - result_header.bounding_box()["x"]) < 1
                    assert abs(summary.locator("svg").bounding_box()["x"] - result_header.locator("svg").bounding_box()["x"]) < 1
                    assert section.locator(".artifact-result-link").evaluate_all(
                        "links=>links.every(e=>e.dataset.badgeContext && !e.closest('li').querySelector('.artifact-actions'))")
                    normal = section.locator('.artifact-result-link[href$="ART-004.html"]')
                    def open_context(link):
                        if width < 500:
                            link.tap()
                        else:
                            link.scroll_into_view_if_needed()
                            page.mouse.move(0, 0)
                            link.hover()
                        tooltip = page.get_by_role("tooltip")
                        expect(tooltip).to_be_visible()
                        return tooltip

                    tooltip = open_context(normal)
                    expect(tooltip).to_contain_text("Criar")
                    expect(tooltip).to_contain_text("Quando for necessário iniciar o PRD preliminar")
                    capture("tooltip-resultado")
                    page.keyboard.press("Escape")
                    expect(tooltip).not_to_be_visible()
                    if os.getenv("PROCESS_BADGE_SCREENSHOTS"):
                        example = page.locator('[data-search-activity="D.3"]')
                        example.locator(":scope > details > summary").click()
                        capture("atividade-D3", example)
                        experiment = example.locator('.artifact-result-link[href$="ART-006.html"]')
                        expect(experiment.locator("span")).to_have_text("Experimento")
                        tooltip = open_context(experiment)
                        for action in ("Criar", "Atualizar", "Validar"):
                            expect(tooltip).to_contain_text(action)
                        capture("tooltip-experimento")
                        page.keyboard.press("Escape")
                        example.locator(":scope > details > summary").click()

                    def check_badge(badge, branch):
                        assert badge.is_visible()
                        assert badge.locator("svg").count() == int(branch)
                        assert badge.evaluate("e=>getComputedStyle(e).borderStyle") == (
                            "none" if not branch else "dashed")
                        if width < 500: badge.tap()
                        else: badge.focus(); page.keyboard.press("Enter")
                        dialog = page.locator("dialog.artifact-condition-dialog")
                        assert dialog.is_visible()
                        assert ("Fluxo alternativo" in dialog.inner_text()) == branch
                        assert dialog.evaluate("e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight}")
                        dialog.get_by_role("button", name="Fechar").click()
                        dialog.wait_for(state="hidden")
                        assert badge.evaluate("e=>e===document.activeElement")
                    assert not section.locator(".artifact-action-alternative").count()
                    complementary = section.locator(".phase-complementary > summary")
                    if complementary.count():
                        complementary.click()
                    section.get_by_text("Regras de exceção", exact=True).click()
                    assert section.locator(".exception-rules").get_by_role("link", name="Defeito").first.is_visible()
                    assert page.locator('[data-station-detail="D"] .phase-records').count() == 0
                    assert section.locator('[data-map-role="AN"]').count() == 0
                    assert section.locator(".artifact-result-link").count() >= 1
                    input_link = section.locator('.phase-focused-inputs .artifact-input-link[href$="ART-001.html"]')
                    assert input_link.is_visible()
                    assert section.locator(".phase-focused-inputs .artifact-action").count() == 0
                    assert input_link.get_attribute("data-badge-context")
                    if width < 500:
                        input_link.tap()
                    else:
                        input_link.scroll_into_view_if_needed()
                        page.mouse.move(0, 0)
                        input_link.hover()
                    tooltip = page.get_by_role("tooltip")
                    expect(tooltip).to_be_visible()
                    expect(tooltip).to_contain_text("Quando aplicável")
                    capture("tooltip-entrada")
                    page.keyboard.press("Escape")
                    assert not tooltip.is_visible()
                    enabler = section.locator(".enabler-badge").first
                    if width < 500:
                        enabler.tap()
                    else:
                        enabler.scroll_into_view_if_needed()
                        page.mouse.move(0, 0)
                        enabler.hover()
                    expect(tooltip).to_be_visible()
                    expect(tooltip).to_contain_text(enabler.inner_text().strip())
                    capture("tooltip-habilitador")
                    page.keyboard.press("Escape")
                    assert not tooltip.is_visible()
                    # Main role view shows only result assignments and formal decisions.
                    role_dialog = page.locator('[data-entity-dialog]')
                    section.locator('[data-map-role="RS"]').click()
                    assert role_dialog.is_visible()
                    profile = role_dialog.locator('[data-map-role-detail="RS"]')
                    assert profile.is_visible()
                    assert profile.locator('[data-role-activity-detail="D.1"]').evaluate("e=>e.open")
                    result = profile.locator('[data-role-activity-detail="D.1"]')
                    assert result.locator(".focus-profile-badge").count()
                    assert result.locator(".role-responsibility-badge").count() == 0
                    expect(result.get_by_role("heading", name="Como atua nesta atividade")).to_be_visible()
                    assert result.locator(".map-role-acting li").count()
                    expect(profile.get_by_role("heading", name="Contribuições em artefatos")).to_be_visible()
                    expect(profile.get_by_text("Responsabilidades completas por atividade", exact=True)).to_be_visible()
                    capture("ficha-papel", result)
                    operation = result.locator('.focus-profile-badge[href$="ART-004.html"]')
                    tooltip = open_context(operation)
                    expect(tooltip).to_contain_text("Executa · Criar")
                    assert operation.locator("xpath=..").locator(".focus-profile-operations").count() == 0
                    page.keyboard.press("Escape")
                    assert not page.get_by_role("tooltip").is_visible()
                    origin = section.locator('[data-map-role="RS"]')
                    operation.press("Enter")
                    expect(role_dialog.locator('[data-entity-title]')).to_have_text("PRD")
                    expect(role_dialog.locator('[aria-current="page"]')).to_have_text("PRD")
                    assert page.locator("dialog[open]").count() == 1
                    role_dialog.locator('[data-entity-expand]').click()
                    expect(role_dialog.locator('[data-entity-expand]')).to_have_attribute("aria-pressed", "true")
                    capture("fichas-percurso-expandido")
                    role_dialog.locator('[data-entity-back]').click()
                    expect(operation).to_be_focused()
                    operation.press("Enter")
                    expect(role_dialog.locator('[data-entity-title]')).to_have_text("PRD")
                    role_dialog.locator("[data-entity-close]").click()
                    expect(origin).to_be_focused()
                    assert section.locator(":scope > details").evaluate("node => node.open")

                    # The artifact fiche exposes only the real responsible roles per producing
                    # activity; consultation is available in the collapsed complete record.
                    page.goto((current / "artefatos/ART-004.html").resolve().as_uri())
                    main = page.locator(".focus-profile")
                    assert main.locator("[data-result-activity]").count() == 4
                    d4 = main.locator('[data-result-activity="D.4"]')
                    assert d4.locator('[data-map-role="RS"]').count() == 1
                    assert d4.locator('[data-map-role="AN"]').count() == 0
                    assert main.locator('[data-result-activity="A.1"]').count() == 0
                    assert main.locator('[data-input-activity="A.1"]').is_visible()
                    capture("ficha-artefato", d4)
                    d4.locator('[data-map-role="RS"]').click()
                    page.wait_for_url("**/papeis/RS.html")
                    profile = page.locator(".focus-profile")
                    profile.locator(".focus-profile-disclosure > summary").filter(has_text="Descobrir Solução").click()
                    back_to_artifact = profile.locator('[data-result-activity="D.4"] .focus-profile-badge[href$="ART-004.html"]')
                    assert back_to_artifact.is_visible()
                    back_to_artifact.click()
                    page.wait_for_url("**/artefatos/ART-004.html")
                    main = page.locator(".focus-profile")
                    more = main.locator(":scope > details")
                    assert not more.evaluate("e=>e.open")
                    more.locator(":scope > summary").click()
                    complete = more.get_by_text("Vínculos e participações completos", exact=True)
                    complete.click()
                    assert more.locator(".action-consulted").first.is_visible()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")

                    # Collaboration is retained in the complete role record, not the focus.
                    page.goto((current / "papeis/AN.html").resolve().as_uri())
                    main = page.locator(".focus-profile")
                    assert main.locator('[data-result-activity="D.1"]').count() == 0
                    main.locator(":scope > details > summary").click()
                    main.get_by_text("Responsabilidades completas", exact=True).click()
                    responsibility = main.locator('li:has(> a[href$="#SEC-02-B0010"])').get_by_role(
                        "button", name="Colabora · Iniciativa", exact=True)
                    if width < 500:
                        responsibility.tap()
                    else:
                        responsibility.focus()
                        page.keyboard.press("Enter")
                    assert "Ajuda a descrever o problema" in page.get_by_role("tooltip").inner_text()
                    page.keyboard.press("Escape")
                    assert not page.get_by_role("tooltip").is_visible()
                    page.goto((historical / "index.html").resolve().as_uri() + "?skipTour=1")
                    page.locator('.playbook-phases [data-map-select="D"]').click()
                    section = page.locator('[data-station-detail="D"] .phase-activity').first
                    section.locator(":scope > details > summary").click()
                    alternate = section.locator('button[data-operation-title="Item de Desenvolvimento · Consultado"]')
                    alternate.evaluate("e=>{for(let p=e.parentElement;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true}")
                    check_badge(alternate, True)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
                    assert not errors, errors
                    # Every journey remains playable and its artifact surface opens, in all combinations.
                    for path in journey_pages:
                        errors.clear()
                        page.goto(path.resolve().as_uri() + "?skipTour=1")
                        assert page.locator("html").get_attribute("data-sg-theme") == theme, path
                        assert page.locator(".studio-global-bar").is_visible(), path
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"), path
                        page.locator("#openArtifacts").click()
                        trace = page.locator("#artifactTraceView")
                        if trace.count():
                            assert trace.is_visible()
                            assert trace.locator("[data-trace-instance] .artifact-action-alternative").count()==0
                            # Expected operations may be normal or alternative, never inferred from conditions.
                            assert trace.locator("button.artifact-action-disclosure").evaluate_all("""nodes=>nodes.every(e=>{
                              const alt=JSON.parse(e.dataset.operationConditions).every(c=>c.flow==='alternativo');
                              return e.classList.contains('artifact-action-alternative')===alt &&
                                Boolean(e.querySelector('svg'))===alt;
                            })""")
                        else:
                            assert page.locator("#drawer").is_visible(), path
                        assert not errors, (path, errors)
                    page.close()
                    print(engine, theme, width, len(journey_pages), "jornadas", flush=True)
            browser.close()


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
