"""Focused publication smoke: real process and every published journey in both themes/sizes."""
from pathlib import Path
import json
import os
import re
import sys
from playwright.sync_api import sync_playwright, expect


sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.process_studio.historical_fixture import historical_root


def assert_inline_artifact_geometry(button, activity):
    geometry = button.evaluate("""button => {
        const item = button.parentElement;
        const b = button.getBoundingClientRect();
        const i = item.getBoundingClientRect();
        const siblings = [...item.parentElement.children].filter(
            node => node !== item && !node.hidden);
        const overlap = siblings.some(node => {
            const r = node.getBoundingClientRect();
            return b.left < r.right - 1 && b.right > r.left + 1
                && b.top < r.bottom - 1 && b.bottom > r.top + 1;
        });
        return {contained: b.left >= i.left - 1 && b.right <= i.right + 1,
                overlap, height: b.height};
    }""")
    assert geometry["contained"] and not geometry["overlap"] and geometry["height"] >= 44, (activity, geometry)


def verify(site, current_only=False, desktop_only=False):
    registry = json.loads((Path("process-content/releases.json") if current_only else historical_root() / "process-content/releases.json").read_text())
    process = site / "processes" / registry["processId"].lower()
    newest = process / registry["currentVersion"]
    journey_pages = sorted((site / "journeys").glob("*.html"))
    if not current_only:
        # Keep the original badge/overflow contract under its historical revision.
        current = process / "26.12.19"
        # Verify the exact approved wording of the selected formal version, not a
        # historical literal: editorial revisions may change the text, not the rule.
        formal = json.loads(((historical_root() / "process-content") / current.name / "process.json").read_text(encoding="utf8"))
        prd = next(row for row in formal["catalogo"]["artefatos"] if row["id"] == "ART-004")
        d1 = next(row for row in prd["interacoes"] if row["atividade_id"] == "D.1")
        prd_create = next(row for row in d1["ocorrencias"]
                          if any(op["operacao"] == "C" for op in row["por_operacao"]))
        prd_condition = next(op["condicao"] for op in prd_create["por_operacao"] if op["operacao"] == "C")
        prd_context = prd_create["contexto"]
        defect = next(row for row in formal["catalogo"]["artefatos"] if row["id"] == "ART-040")
        defect_d1 = next((row for row in defect["interacoes"] if row["atividade_id"] == "D.1"), None)
        historical_exceptions = process / "26.12.18"
        historical = process / "26.12.15"
        journey_pages = sorted((site / "journeys").glob("*.html"))
        assert journey_pages
    with sync_playwright() as pw:
        for engine in (("chromium",) if desktop_only else ("chromium", "webkit")):
            executable = os.getenv("CHROMIUM_PATH") if engine == "chromium" else None
            browser = getattr(pw, engine).launch(**({"executable_path": executable} if executable else {}))
            for theme in (("light",) if desktop_only else ("light", "dark")):
                for width in ((1440,) if desktop_only else (390, 1440)):
                    page = browser.new_page(viewport={"width": width, "height": 880},
                                            color_scheme=theme, reduced_motion="reduce", has_touch=width<500)
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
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

                    if not current_only:
                        page.goto((current / "index.html").resolve().as_uri() + "?skipTour=1")
                        assert page.locator("html").get_attribute("data-sg-theme") == theme
                        page.locator('.playbook-phases [data-map-select="D"]').click()
                        section = page.locator('[data-station-detail="D"] .phase-activity').first
                        section.locator(":scope > details > summary").click()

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
                        # D.4 has both complementary lists. Exercise the actual
                        # pointer/touch controls independently at every viewport.
                        example = page.locator('[data-search-activity="D.4"]')
                        example.locator(":scope > details > summary").click()
                        capture("atividade-D4", example)
                        for kind in ("inputs", "results"):
                            group = example.locator(f'details[data-activity-more="{kind}"]')
                            summary = group.locator(":scope > summary")
                            content = group.locator(":scope > .artifact-flow")
                            other = example.locator(f'details[data-activity-more]:not([data-activity-more="{kind}"])')
                            expect(content).not_to_be_visible()
                            summary.tap() if width < 500 else summary.click()
                            expect(content).to_be_visible()
                            assert not other.evaluate("e => e.open")
                            assert group.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                            summary.tap() if width < 500 else summary.click()
                            expect(content).not_to_be_visible()
                        example.locator(":scope > details > summary").click()
                        summary = section.locator(":scope > details > details.phase-subsection > summary").filter(has_text="Aplicabilidade")
                        assert abs(summary.bounding_box()["x"] - result_header.bounding_box()["x"]) < 1
                        assert abs(summary.locator("svg").bounding_box()["x"] - result_header.locator("svg").bounding_box()["x"]) < 1
                        assert section.locator(".artifact-result-link").evaluate_all(
                            "links=>links.every(e=>e.dataset.badgeContext && !e.closest('li').querySelector('.artifact-actions'))")
                        normal = section.locator('.artifact-result-link[href$="ART-004.html"]')

                        # Ticket badges use the same accessible context and fiche navigation.
                        ticket_section = section.locator("details.flow-disclosure")
                        if ticket_section.count():
                            ticket_section.locator("summary").click()
                            ticket = ticket_section.locator("a.flow-ticket-badge").first
                            expect(ticket).to_be_visible()
                            expect(ticket_section.locator(".flow-ticket-list")).to_have_css("flex-wrap", "wrap")
                            name = ticket.locator("span").inner_text()
                            capture("tickets-atividade-D1", ticket_section)
                            tooltip = open_context(ticket)
                            expect(tooltip).to_contain_text("D.1")
                            capture("tooltip-ticket")
                            if width < 500:
                                ticket.tap()
                            else:
                                ticket.press("Enter")
                            ticket_dialog = page.locator("[data-entity-dialog]")
                            expect(ticket_dialog.locator("[data-entity-title]")).to_have_text(name)
                            capture("ficha-ticket", ticket_dialog)
                            ticket_dialog.locator("[data-entity-close]").click()
                            expect(ticket).to_be_focused()
                            ticket_section.locator("summary").click()

                        tooltip = open_context(normal)
                        expect(tooltip).to_contain_text("Criar")
                        expect(tooltip).to_contain_text(prd_condition)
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
                        if defect_d1 is not None:
                            # Normal applicability is not an alternative process route.
                            # The formal D.1 update condition must be exposed on the
                            # result tooltip, including when in the complementary list.
                            expect(section.locator(".exception-rules").get_by_role("link", name="Defeito")).to_have_count(0)
                            defect_result = section.locator('.artifact-result-link[href$="ART-040.html"]')
                            if not defect_result.is_visible():
                                defect_result.locator('xpath=ancestor::details[@data-activity-more="results"]/summary').click()
                            tooltip = open_context(defect_result)
                            expect(tooltip).to_contain_text("Atualizar")
                            expect(tooltip).to_contain_text("Quando aplicável")
                            for occurrence in defect_d1["ocorrencias"]:
                                for operation in occurrence["por_operacao"]:
                                    if operation["operacao"] == "A":
                                        expect(tooltip).to_contain_text(operation["condicao"])
                            expect(tooltip).not_to_contain_text("Fluxo alternativo")
                            page.keyboard.press("Escape")
                            expect(tooltip).not_to_be_visible()
                        else:
                            section.get_by_text("Regras de exceção", exact=True).click()
                            expect(section.locator(".exception-rules").get_by_role("link", name="Defeito").first).to_be_visible()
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
                        # Role actions are readable directly in the contextual activity.
                        role_dialog = page.locator('[data-entity-dialog]')
                        section.locator('[data-map-role="RS"]').click()
                        assert role_dialog.is_visible()
                        profile = role_dialog.locator('[data-map-role-detail="RS"]')
                        assert profile.is_visible()
                        assert profile.locator('[data-role-activity-detail="D.1"]').evaluate("e=>e.open")
                        result = profile.locator('[data-role-activity-detail="D.1"]')
                        expect(profile.get_by_role("heading", name="Responsabilidades por atividade")).to_be_visible()
                        expect(result.locator(".role-activity-contexts")).to_contain_text(prd_context)
                        expect(result.locator(".role-activity-contexts")).to_contain_text(prd_condition)
                        expect(result.locator(".role-activity-contexts")).to_contain_text("Executa · Criar")
                        expect(result.locator(".role-activity-contexts")).to_contain_text("Condição")
                        assert result.locator("[data-responsibility], [data-badge-context]").count() == 0
                        expect(profile.get_by_text("Contribuições em artefatos", exact=True)).to_be_visible()
                        capture("ficha-papel", result)
                        operation = result.locator('a[href$="ART-004.html"]').first
                        origin = section.locator('[data-map-role="RS"]')
                        operation.press("Enter")
                        expect(role_dialog.locator('[data-entity-title]')).to_have_text("PRD")
                        expect(role_dialog.locator('[aria-current="page"]')).to_have_text("PRD")
                        assert page.locator("dialog[open]").count() == 1
                        expect(role_dialog.get_by_role("button", name="Fechar ficha")).to_be_visible()
                        capture("fichas-percurso")
                        # Local artefact tabs keep the shared entity navigation intact.
                        general_tab = role_dialog.get_by_role("tab", name="Visão geral")
                        process_tab = role_dialog.get_by_role("tab", name="No processo")
                        expect(general_tab).to_have_attribute("aria-selected", "true")
                        expect(role_dialog.get_by_role("heading", name="Conteúdo mínimo")).to_be_visible()
                        expect(role_dialog.locator('[data-result-activity="D.4"]')).not_to_be_visible()
                        capture("ficha-artefato-visao-geral", role_dialog)
                        general_tab.focus()
                        page.keyboard.press("ArrowRight")
                        expect(process_tab).to_be_focused()
                        expect(process_tab).to_have_attribute("aria-selected", "true")
                        d4_link = role_dialog.locator('[data-result-activity="D.4"] [data-map-role="RS"]')
                        expect(d4_link).to_be_visible()
                        expect(role_dialog.locator('[data-artifact-panel="process"] .artifact-fiche-phase').first).to_be_visible()
                        capture("ficha-artefato-no-processo", role_dialog)
                        d4_link.press("Enter")
                        expect(role_dialog.locator('[data-map-role-detail="RS"]')).to_be_visible()
                        role_dialog.locator('[data-entity-back]').click()
                        expect(process_tab).to_have_attribute("aria-selected", "true")
                        expect(d4_link).to_be_focused()
                        complete = role_dialog.get_by_text("Vínculos e participações completos", exact=True)
                        complete.click()
                        expect(role_dialog.locator('[data-artifact-panel="process"] .action-consulted').first).to_be_visible()
                        references = role_dialog.get_by_role("tab", name="Referências")
                        if references.count():
                            references.tap() if width < 500 else references.click()
                            expect(references).to_have_attribute("aria-selected", "true")
                            capture("ficha-artefato-referencias", role_dialog)
                        assert role_dialog.locator('[data-entity-body]').evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                        role_dialog.locator('[data-entity-back]').click()
                        expect(operation).to_be_focused()
                        operation.press("Enter")
                        expect(role_dialog.locator('[data-entity-title]')).to_have_text("PRD")
                        role_dialog.locator("[data-entity-close]").click()
                        expect(origin).to_be_focused()
                        assert section.locator(":scope > details").evaluate("node => node.open")

                        # A formal artifact is never the Jira ticket representing it.
                        opportunity = section.locator('a.artifact-result-link[href$="ART-002.html"]').first
                        expect(opportunity).to_contain_text("Oportunidade")
                        expect(opportunity.locator("svg")).to_have_class("artifact-kind-icon kind-registro")
                        for artifact_id, ticket_id, text in (
                            ("ART-002", "initiative", "Oportunidade"),
                            ("ART-005", "solution", "sem ticket próprio"),
                            ("ART-006", "subtask", "subtarefa de"),
                            ("ART-040", "defect", "subtarefa de"),
                        ):
                            page.goto((current / f"artefatos/{artifact_id}.html").resolve().as_uri())
                            mapping = page.locator(".focus-profile .flow-context").filter(has_text="Representação no Jira")
                            expect(mapping.locator(f'a.flow-ticket-badge[href$="{ticket_id}.html"]')).to_be_visible()
                            expect(page.locator("main")).to_contain_text(text)
                            capture("representacao-" + artifact_id, mapping)
                            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")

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
                        profile = page.locator(".map-role-content")
                        phase = profile.locator('[data-role-macro-detail="D"]')
                        phase.locator(":scope > summary").click()
                        activity = phase.locator('[data-role-activity-detail="D.4"]')
                        activity.locator(":scope > summary").click()
                        back_to_artifact = activity.locator('a[href$="ART-004.html"]').first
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

                        # The same profile includes collaboration and its exact wording.
                        page.goto((current / "papeis/AN.html").resolve().as_uri())
                        phase = page.locator('[data-role-macro-detail="D"]')
                        phase.locator(":scope > summary").click()
                        collaboration = phase.locator('[data-role-activity-detail="D.1"]')
                        collaboration.locator(":scope > summary").click()
                        expect(collaboration).to_contain_text("Colabora · Criar")
                        expect(collaboration).to_contain_text("Ajuda a descrever o problema")
                        # The previously published revision still shows its original
                        # exception rules; the revision 19 migration must not erase them.
                        page.goto((historical_exceptions / "index.html").resolve().as_uri() + "?skipTour=1")
                        page.locator('.playbook-phases [data-map-select="D"]').click()
                        section = page.locator('[data-station-detail="D"] .phase-activity').first
                        section.locator(":scope > details > summary").click()
                        section.get_by_text("Regras de exceção", exact=True).click()
                        expect(section.locator(".exception-rules").get_by_role("link", name="Defeito").first).to_be_visible()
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
                    if newest.name in {"26.12.20", "26.12.21", "26.12.22", "26.12.23"}:
                        page.goto((newest / "index.html").resolve().as_uri() + "?skipTour=1")
                        if os.getenv("PROCESS_BADGE_SCREENSHOTS"):
                            # Review the exact example raised by the user in the current revision.
                            page.locator('[data-map-library-open="playbook-artifacts"]').click()
                            gallery = page.locator('[data-map-library="playbook-artifacts"]')
                            example_artifact = gallery.locator('a[href$="ART-039.html"]')
                            if example_artifact.count():
                                example_artifact.click()
                                fiche = page.locator('[data-entity-dialog]')
                                for tab in fiche.get_by_role("tab").all():
                                    tab.click()
                                    capture("ART-039-" + tab.get_attribute("aria-controls"), fiche)
                                fiche.locator('[data-entity-close]').click()
                            gallery.locator('[data-library-close]').click()
                        source_root = Path("process-content") if current_only else historical_root() / "process-content"
                        experience = json.loads((source_root / "experience.json").read_text())
                        profile = experience["profiles"][experience["revisions"][newest.name]]
                        selection = profile["essentialInputs"]
                        inline = profile.get("inlineSecondary", False)
                        expected_outputs = {
                            "D.1": {"ART-011", "ART-050"},
                            "D.2": {"ART-003", "ART-006", "ART-012"},
                            "D.3": {"ART-012"},
                            "D.4": {"ART-004", "ART-049", "ART-051", "ART-007"},
                        }
                        if newest.name == "26.12.23":
                            assert len(selection) == 29
                            assert not {"A.5", "V.4", "R.4"} & set(selection)
                            assert selection["R.5"] == ["ART-042", "ART-047"]
                            expected_outputs["R.5"] = {"ART-048"}
                        if newest.name == "26.12.22":
                            assert [a for a in selection if a.startswith("A.")] == ["A.1", "A.2", "A.3", "A.4"]
                            assert selection["A.1"] == ["ART-007", "ART-004", "ART-051"]
                            assert all(not selection[a] for a in ("A.2", "A.3", "A.4"))
                            assert page.locator('[data-search-activity="A.5"]').count() == 0
                        # The current source is bound to the published flow catalog.
                        binding = json.loads((source_root / "flow-management" / f"{newest.name}.json").read_text())
                        catalog = json.loads((source_root / "flow-management/catalogs" / f'{binding["catalogId"]}.json').read_text())
                        entities = {row["id"]: row for row in catalog["entities"]}
                        contexts = {}
                        for row in catalog["contexts"]:
                            if entities[row["entityId"]].get("itemType") == "ticket":
                                contexts.setdefault(row["activityId"], set()).add(row["entityId"])
                        def verify_flow(disclosure, ids, name, *, screenshot=False):
                            if not disclosure.count():
                                assert not ids, name
                                return
                            disclosure.locator(":scope > summary").click()
                            expect(disclosure).not_to_contain_text("Configuração atual do Jira")
                            expect(disclosure).not_to_contain_text("Tickets relacionados")
                            tickets = disclosure.locator("a.flow-ticket-badge")
                            actual = tickets.evaluate_all("links=>links.map(a=>[a.href.split('/').pop().replace('.html',''),a.innerText.trim()])")
                            assert dict(actual) == {key: entities[key]["title"] for key in ids}, (name, actual)
                            assert len(actual) == len(ids)
                            for key in ids:
                                ticket = disclosure.locator(f'a.flow-ticket-badge[href$="/{key}.html"]')
                                expect(ticket).to_have_attribute("data-badge-context", re.compile(".+"))
                                level_links = ticket.locator("xpath=parent::span").locator("a.flow-ticket-level")
                                possible = {board["levelId"] for board in entities.values()
                                            if board["kind"] == "board"
                                            and key in board["itemIds"] + board.get("relatedItemIds", [])}
                                actual_levels = set(level_links.evaluate_all("links=>links.map(a=>a.href.split('/').pop().replace('.html',''))"))
                                assert actual_levels <= possible and bool(actual_levels) == bool(possible), (name, key, actual_levels)
                                if name == "D.3" and key == "subtask":
                                    assert actual_levels == {"fl3"}
                                if name == "D.4":
                                    assert actual_levels == ({"fl2"} if key == "epic" else {"fl3"})
                            if screenshot:
                                capture("gestao-fluxo-" + name, disclosure)
                            if name == "D.1":
                                ticket = tickets.first
                                expect(ticket).to_have_text("Iniciativa")
                                expect(ticket).to_have_accessible_name("Iniciativa")
                                level = disclosure.locator("a.flow-ticket-level").first
                                expect(level).to_have_text("FL3")
                                tooltip = open_context(ticket)
                                expect(tooltip).to_contain_text("D.1")
                                page.keyboard.press("Escape")
                                # Use the existing accessible fiche navigation for both links.
                                tooltip = open_context(level)
                                expect(tooltip).to_contain_text("Estratégico / Discovery")
                                if width < 500:
                                    level.tap()
                                else:
                                    level.press("Enter")
                                dialog = page.locator("[data-entity-dialog]")
                                expect(dialog.locator("[data-entity-title]")).to_have_text(entities["fl3"]["title"])
                                capture("ficha-flight-level", dialog)
                                dialog.locator("[data-entity-close]").click()
                                expect(level).to_be_focused()
                            disclosure.locator(":scope > summary").click()

                        previous_macro = None
                        for aid, inputs in selection.items():
                            macro = aid.split(".")[0]
                            if macro != previous_macro:
                                if previous_macro is not None:
                                    page.locator(f'[data-station-detail="{previous_macro}"] .playbook-back').click()
                                target = page.locator(f'.playbook-phases [data-map-select="{macro}"]')
                                expect(target).to_be_visible()
                                target.click()
                                previous_macro = macro
                                station = page.locator(f'[data-station-detail="{macro}"]')
                                capture("macroatividade-" + macro, station)
                                macro_tickets = set(contexts.get(macro, ()))
                                for child in selection:
                                    if child.startswith(macro + "."):
                                        macro_tickets.update(contexts.get(child, ()))
                                verify_flow(station.locator("details.phase-section.flow-disclosure"),
                                            macro_tickets, macro, screenshot=True)
                            section = page.locator(f'[data-search-activity="{aid}"]')
                            section.locator(":scope > details > summary").click()
                            ids = "links=>links.map(a=>a.href.split('/').pop().replace('.html',''))"
                            assert section.locator(".artifact-input-link:visible").evaluate_all(ids) == inputs, aid
                            result_selector = (".artifact-result-link:visible" if newest.name == "26.12.23"
                                               else ".artifact-result-link")
                            if aid in expected_outputs:
                                assert set(section.locator(result_selector).evaluate_all(ids)) == expected_outputs[aid]
                            if newest.name in {"26.12.22", "26.12.23"} and macro == "A":
                                expected_analisar = {
                                    "A.1": set(), "A.2": {"ART-007", "ART-008"},
                                    "A.3": {"ART-009", "ART-013"},
                                    "A.4": {"ART-014", "ART-015"},
                                }
                                assert set(section.locator(result_selector).evaluate_all(ids)) == expected_analisar[aid], aid
                                assert page.locator('[data-station-detail="A"] .phase-collaboration').count() == 0
                            cards = section.locator(".phase-focused-results .artifact-flow > li.compact-badge")
                            assert cards.evaluate_all("""nodes=>nodes.every(n=>{
                                const fill=getComputedStyle(n).backgroundColor;
                                const sample=n.cloneNode(false);
                                sample.classList.remove('is-filled');
                                sample.style.display='none';
                                n.parentElement.append(sample);
                                const outline=getComputedStyle(sample).backgroundColor;
                                sample.remove();
                                return n.classList.contains('is-filled') && !n.classList.contains('is-created')
                                    && fill!==outline && !n.querySelector('.artifact-actions')
                                    && !!n.querySelector('a[data-badge-context]');
                            })"""), aid
                            assert section.locator("details[data-activity-more]").count() == 0
                            assert section.locator(".artifact-action.action-updated").count() == 0
                            if aid in expected_outputs and aid.startswith("D."):
                                assert section.locator('[data-map-role="AN"]:visible').count() == 0
                                capture("discovery-2020-" + aid, section)
                            elif newest.name in {"26.12.21", "26.12.22"} or aid in {"A.1", "S.2", "S.4", "S.5", "I.4", "V.2", "V.3", "V.5", "R.4", "R.5"}:
                                capture("leitura-essencial-" + aid, section)
                            if aid in {"A.1", "V.5"} or (aid == "R.5" and newest.name != "26.12.23"):
                                expect(section.locator(".phase-focused-results")).to_contain_text("Nenhum novo artefato previsto.")
                            if newest.name in {"26.12.21", "26.12.22"}:
                                if aid == "A.2":
                                    results = section.locator(".artifact-result-link").evaluate_all(ids)
                                    assert results.count("ART-007") == results.count("ART-008") == 1
                                    assert not set(results) & set(inputs)
                                    link = section.locator('.artifact-result-link[href$="ART-007.html"]')
                                    tooltip = open_context(link)
                                    expect(tooltip).to_contain_text("Criar")
                                    expect(tooltip).to_contain_text("Quando aplicável")
                                    capture("tooltip-epico-A2")
                                    page.keyboard.press("Escape")
                                    expect(tooltip).not_to_be_visible()
                                if aid in {"V.1", "V.5", "R.3"}:
                                    assert section.locator('[data-map-role="DEV"]').count() == 1
                                if aid == "R.5":
                                    assert section.locator('[data-map-role="IMP"]:visible').count() == 0
                                if aid == "V.5":
                                    assert {"ART-029", "ART-032"} <= set(inputs)
                            if newest.name in {"26.12.21", "26.12.22"} and aid == "P.4":
                                link = section.locator('.artifact-result-link[href$="ART-033.html"]')
                                if width < 500:
                                    link.tap()
                                else:
                                    link.scroll_into_view_if_needed()
                                    page.mouse.move(0, 0)
                                    link.hover()
                                tooltip = page.get_by_role("tooltip")
                                expect(tooltip).to_be_visible()
                                expect(tooltip).to_contain_text("Consultar")
                                capture("tooltip-reuso-P4")
                                page.keyboard.press("Escape")
                                expect(tooltip).not_to_be_visible()
                            if aid in {"D.1", "D.4"}:
                                link = (section.locator('.artifact-input-link[href$="ART-002.html"]')
                                        if aid == "D.1" else
                                        section.locator('.artifact-result-link[href$="ART-004.html"]'))
                                if width < 500:
                                    link.tap()
                                else:
                                    link.scroll_into_view_if_needed()
                                    page.mouse.move(0, 0)
                                    link.hover()
                                tooltip = page.get_by_role("tooltip")
                                expect(tooltip).to_be_visible()
                                if aid == "D.4":
                                    expect(tooltip).to_contain_text("Quando a decisão for prosseguir" if newest.name == "26.12.23" else "Quando aplicável")
                                capture("tooltip-essencial-" + aid)
                                page.keyboard.press("Escape")
                                expect(tooltip).not_to_be_visible()
                            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), aid
                            assert section.locator(".activity-artifact-guidance").count() == 0
                            verify_flow(section.locator("details.flow-disclosure"), contexts.get(aid, set()), aid,
                                        screenshot=aid in {"D.1", "D.3", "D.4", "A.2", "P.4", "S.1", "I.1", "V.3", "R.5"})
                            if aid == "D.4" and not inline:
                                other = section.locator("details.phase-subsection").filter(
                                    has=page.get_by_text("Demais artefatos", exact=True))
                                other.locator(":scope > summary").click()
                                opportunity = other.locator('.artifact-context-link[href$="ART-002.html"]')
                                expect(opportunity).to_be_visible()
                                tooltip = open_context(opportunity)
                                expect(tooltip).to_contain_text("Atualizado")
                                capture("tooltip-artefato-complementar")
                                page.keyboard.press("Escape")
                                other.locator(":scope > summary").click()
                            if inline:
                                expect(section.locator(".phase-focused-results")).not_to_contain_text("Demais artefatos")
                                assert section.locator('.artifact-context-link').count() == 0
                                expect(section.locator(".phase-focused-results > h4")).to_have_text("Saídas")
                                # The button itself must reserve its full width within the
                                # flex item; checking only list scrollWidth misses overlaps.
                                for button in section.locator(".artifact-flow .inline-more").all():
                                    assert_inline_artifact_geometry(button, aid)
                                # Real interaction in a case with all three independent groups,
                                # plus the release-package example that motivated the change.
                                if aid in {"P.2", "R.5"}:
                                    for button in section.locator("[data-inline-more]").all():
                                        items = button.locator("xpath=..").locator("xpath=..") if button.locator("xpath=..").evaluate(
                                            "e => e.matches('li.inline-more-item')") else button.locator("xpath=..")
                                        secondary = items.locator(":scope > [data-inline-secondary]")
                                        assert secondary.count() > 0
                                        assert all(not item.is_visible() for item in secondary.all())
                                        expect(button).to_have_attribute("aria-expanded", "false")
                                        other_buttons = section.locator("[data-inline-more]").all()
                                        button.click()
                                        expect(button).to_have_text("− Menos")
                                        expect(button).to_have_attribute("aria-expanded", "true")
                                        assert all(item.is_visible() for item in secondary.all())
                                        assert sum(b.get_attribute("aria-expanded") == "true" for b in other_buttons) == 1
                                        assert items.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
                                        if button.get_attribute("data-inline-more") != "roles":
                                            assert_inline_artifact_geometry(button, aid)
                                        if aid == "R.5" and button.get_attribute("data-inline-more") == "inputs":
                                            expected_inputs = ({"ART-032", "ART-043", "ART-046"} if newest.name == "26.12.23"
                                                               else {"ART-030", "ART-031", "ART-045"})
                                            assert expected_inputs <= set(
                                                secondary.locator(".artifact-input-link").evaluate_all(ids))
                                        if aid == "R.5" and newest.name == "26.12.23" and button.get_attribute("data-inline-more") == "results":
                                            assert {"ART-007", "ART-008"} == set(
                                                secondary.locator(".artifact-result-link").evaluate_all(ids))
                                        capture("inline-" + aid + "-" + button.get_attribute("data-inline-more"), items)
                                        button.click()
                                        expect(button).to_have_attribute("aria-expanded", "false")
                                        assert all(not item.is_visible() for item in secondary.all())
                            section.locator(":scope > details > summary").click()
                        if inline:
                            # The same list styling serves the Clássico. Check all
                            # macroactivity pages, including the original D.2 report.
                            classic_activities = set()
                            for classic in sorted((newest / "secoes").glob("*.html")):
                                if "data-classic-activity=" not in classic.read_text(encoding="utf-8"):
                                    continue
                                page.goto(classic.resolve().as_uri())
                                for activity in page.locator("[data-classic-activity]").all():
                                    aid = activity.get_attribute("data-classic-activity")
                                    classic_activities.add(aid)
                                    for button in activity.locator(".artifact-flow .inline-more").all():
                                        assert_inline_artifact_geometry(button, aid)
                            assert set(selection) <= classic_activities
                        assert not errors, errors
                    page.close()
                    print(engine, theme, width, len(journey_pages), "jornadas", flush=True)
            browser.close()


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve(), "--current-only" in sys.argv, "--desktop-only" in sys.argv)


