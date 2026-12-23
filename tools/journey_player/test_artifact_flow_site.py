"""Focused publication smoke: real process and every published journey in both themes/sizes."""
from pathlib import Path
import json
import os
import sys
from playwright.sync_api import sync_playwright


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
                    normal = section.locator('button[data-operation-title="PRD · Criado"]')
                    def check_badge(badge, branch):
                        assert badge.is_visible()
                        assert badge.locator("svg").count() == int(branch)
                        assert badge.evaluate("e=>getComputedStyle(e).borderStyle") == ("dashed" if branch else "solid")
                        if width < 500: badge.tap()
                        else: badge.focus(); page.keyboard.press("Enter")
                        dialog = page.locator("dialog.artifact-condition-dialog")
                        assert dialog.is_visible()
                        assert ("Fluxo alternativo" in dialog.inner_text()) == branch
                        assert dialog.evaluate("e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight}")
                        dialog.get_by_role("button", name="Fechar").click()
                        dialog.wait_for(state="hidden")
                        assert badge.evaluate("e=>e===document.activeElement")
                    check_badge(normal, False)
                    assert not section.locator(".artifact-action-alternative").count()
                    complementary = section.locator(".phase-complementary > summary")
                    if complementary.count():
                        complementary.click()
                    section.get_by_text("Regras de exceção", exact=True).click()
                    assert section.locator(".exception-rules").get_by_role("link", name="Defeito").first.is_visible()
                    roles_section = page.locator('[data-station-detail="D"] .phase-records details.phase-section').filter(
                        has=page.locator("summary", has_text="Papéis e responsabilidades")
                    )
                    roles_section.locator(":scope > summary").click()
                    assert roles_section.locator("summary", has_text="Orientações de responsabilidade").count() == 1
                    macro_role = roles_section.locator('[data-role-macro="D"][data-map-role="RS"]:not([data-role-activity])')
                    expected_contribution = (
                        "Conduzir a definição da solução, alinhar problema, valor, escopo de alto nível e critérios de sucesso."
                    )
                    role_dialog = page.locator('[data-map-library="playbook-team"]')
                    if width >= 500:
                        macro_role.hover()
                        tip = page.get_by_role("tooltip")
                        assert tip.is_visible()
                        assert tip.inner_text().strip() == expected_contribution
                        macro_role.click()
                        assert page.locator('[data-map-role-detail="RS"]').is_visible()
                        assert not page.get_by_role("tooltip").is_visible()
                        role_dialog.locator("[data-library-close]").click()
                        page.wait_for_function(
                            """() => document.activeElement?.matches('[data-role-macro="D"][data-map-role="RS"]:not([data-role-activity])')"""
                        )
                        assert not page.get_by_role("tooltip").is_visible()
                    else:
                        macro_role.tap()
                        assert page.locator('[data-map-role-detail="RS"]').is_visible()
                        assert not page.get_by_role("tooltip").is_visible()
                        role_dialog.locator("[data-library-close]").click()
                    section.locator('[data-map-role="AN"]').click()
                    responsibility = page.get_by_role("button", name="Colabora · Iniciativa", exact=True)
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
