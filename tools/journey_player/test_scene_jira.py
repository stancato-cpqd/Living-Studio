"""Regression checks for the optional Jira scene projection."""
import os
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright


def main(site):
    url = (site / "journeys/jatai-autosservico-cap01-piloto.html").resolve().as_uri()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for width, height in ((1440, 900), (390, 844)):
            page = browser.new_page(viewport={"width": width, "height": height}, has_touch=width <= 700)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url + "?skipTour=1")
            page.evaluate("localStorage.setItem('living-studio.jira-scene', 'false')")
            page.reload()
            # Exercise pure projections for events not present in the Jatai sample.
            projection = Path(__file__).with_name("scene_jira.js").read_text(encoding="utf-8").split("function sceneJiraController()", 1)[0]
            modes = page.evaluate("""source => {
                const project = new Function(source + '\\nreturn projectSceneJira;')();
                const issue = {id:'X-1', title:'Teste', status:'Refino', level:'FL1',
                  ownership:{assignee:{id:'a'}}, description:'A', documentLinks:[]};
                const state = (i, artifacts={}) => ({issues:i ? {'X-1':i} : {}, artifacts});
                const event = (type, payload={id:'X-1'}) => ({id:type,type,payload});
                const blocked = {...issue,blocked:{reason:'Dependência'}};
                const unassigned = {...issue,ownership:{assignee:null}};
                const docs = {...issue,documentLinks:['D-1']};
                const cases = [
                  [event('block.set'),state(issue),state(blocked)],
                  [event('block.clear',{id:'X-1',resolution:'Resolvido'}),state(blocked),state(issue)],
                  [event('issue.unassign'),state(issue),state(unassigned)],
                  [event('issue.update'),state(issue),state(docs)],
                  [event('issue.update'),state(docs),state(issue)],
                  [event('issue.update'),state(issue),state(issue)],
                  [event('issue.request'),state(issue),state(issue)],
                  [event('issue.assign'),state(issue),state(issue)]
                ];
                return cases.map(args => project(...args)?.mode || null);
            }""", projection)
            assert modes == ["block", "unblock", "assign", "link", "link", None, None, None], modes
            dots = page.locator(".timeline-change-dot")
            summary = page.locator("#timelineChangeSummary")
            assert dots.count() > 0
            descriptions = dots.evaluate_all("buttons => buttons.map(b => b.getAttribute('aria-description') || b.getAttribute('aria-label'))")
            move = next(i for i, text in enumerate(descriptions) if "Jira INI-001 movido" in text)
            assert "Responsável atribuído" in descriptions[move]
            assert any("Documento DOC-01 criado" in text for text in descriptions)
            assert all("Solicitação de Jira" not in text for text in descriptions)
            assert all("Quadro " not in text for text in descriptions)

            def marker_time(event_id):
                return page.evaluate("""id => {
                    const j = DATA.scenario.events.findIndex(e => e.id === id);
                    const i = DATA.beats.findIndex(b => b[0] > j);
                    const f = SGSceneQA.frames.find(f => f.kind === 'dialogue' && f.i === i);
                    return f.start + f.plan.commit;
                }""", event_id)

            time = page.evaluate("SGSceneQA.time")
            dot = dots.nth(move)
            if width > 700:
                assert descriptions[move].startswith("Jira INI-001 movido")
                jira_color = dot.evaluate("el => getComputedStyle(el, '::after').backgroundColor")
                doc = page.locator('.timeline-change-dot[data-kind="document"]').first
                doc_color = doc.evaluate("el => getComputedStyle(el, '::after').backgroundColor")
                assert jira_color != doc_color
                dot.hover()
                assert summary.is_visible() and summary.inner_text().startswith("Jira INI-001 movido")
                assert page.evaluate("SGSceneQA.time") == time
                dot.click()
                assert page.evaluate("SGSceneQA.time") == marker_time("EV-005")
            else:
                page.locator(".timeline-changes").evaluate("rail => rail.style.width = '120px'")
                page.wait_for_function("""count =>
                    document.querySelectorAll('.timeline-change-dot').length < count
                """, arg=len(descriptions))
                dot = page.locator('.timeline-change-dot[aria-description*="Documento DOC-01 criado"]')
                dot.tap()
                assert summary.is_visible() and page.evaluate("SGSceneQA.time") != time
                summary.get_by_role("button", name="Documento DOC-01 criado", exact=False).tap()
                assert page.evaluate("SGSceneQA.time") == marker_time("EV-009")
            assert not page.evaluate("SGSceneQA.playing")
            page.keyboard.press("Escape")
            assert summary.is_hidden()
            page.locator(".timeline-changes").evaluate("rail => rail.style.removeProperty('width')")
            page.evaluate("SGSceneQA.seek(0)")
            overlay = page.locator("#sceneJiraOverlay")
            assert overlay.count() == 1 and overlay.is_hidden()
            assert page.locator(".board-panel").is_hidden()
            result = page.evaluate("""async () => {
                const q = SGSceneQA, s = DATA.scenario;
                const j = s.events.findIndex(e => e.type === 'issue.move');
                const event = s.events[j];
                const i = DATA.beats.findIndex(b => b[0] > j);
                const f = q.frames.find(f => f.kind === 'dialogue' && f.i === i);
                const old = SGEngine.replay(s, j).issues[event.payload.id];
                const next = SGEngine.replay(s, j + 1).issues[event.payload.id];
                const root = document.querySelector('#sceneJiraOverlay');
                q.seek(f.start);
                await document.querySelector('#sceneNow').decode();
                const before = root.hidden;
                // EV-003 and EV-005 share one animation at the origin and through the move.
                const span = Math.min(3000, f.plan.exitStart-f.plan.commit);
                const card = root.querySelector('.scene-jira-card');
                const avatar = card.querySelector('img');
                const caption = root.querySelector('.scene-jira-assignee');
                const samples = [.12,.26,.32,.50,.90].map(progress => {
                    q.seek(f.start+f.plan.commit+span*progress);
                    return {
                        visible: !root.hidden && getComputedStyle(root).visibility !== 'hidden',
                        opacity: Number(root.style.opacity),
                        left: parseFloat(card.style.left),
                        top: root.style.top,
                        event: root.dataset.event,
                        assigned: !avatar.hidden,
                        showsAssignee: !caption.hidden,
                        avatarScale: Number(avatar.style.scale || 1),
                    };
                });
                const responsible = caption.textContent;
                const fields = [root.querySelector('[data-from]').textContent,root.querySelector('[data-to]').textContent];
                const examples = [];
                for (const [id,mode,label,key,entity] of [
                    ['EV-002','create','Card criado','INI-001','jira'],
                    ['EV-009','link','Documento criado','DOC-01','document'],
                    ['EV-014','update','Card atualizado','INI-001','jira']
                ]) {
                    const eventIndex = s.events.findIndex(e => e.id === id);
                    const beatIndex = DATA.beats.findIndex(b => b[0] > eventIndex);
                    const frame = q.frames.find(f => f.kind === 'dialogue' && f.i === beatIndex);
                    const span = Math.min(3000,frame.plan.exitStart-frame.plan.commit);
                    q.seek(frame.start+frame.plan.commit+span*.65);
                    examples.push({id, mode:root.dataset.mode, event:root.dataset.event,
                        expectedMode:mode, label:root.querySelector('[data-from]').textContent,
                        expectedLabel:label, shown:!root.hidden,
                        correctEntity:root.querySelector('[data-id]').textContent===key &&
                          root.querySelector('[data-icon] svg').dataset.entityIcon===entity,
                        single:root.querySelectorAll('.scene-jira-card').length===1 &&
                          getComputedStyle(root.querySelector('.scene-jira-drop')).display==='none'});
                }
                q.seek(0);
                const reset = root.hidden;
                return {before,fields,expected:[old.status,next.status],samples,responsible,reset,examples};
            }""")
            assert result["before"] and result["reset"], result
            assert result["fields"] == result["expected"] and "Líder de Produto" in result["responsible"], result
            samples = result["samples"]
            assert all(s["visible"] and s["opacity"] > .98 and s["event"] == "EV-005" for s in samples), samples
            assert len({s["top"] for s in samples}) == 1, samples
            assert not samples[0]["assigned"] and all(s["assigned"] for s in samples[1:]), samples
            assert samples[1]["showsAssignee"] and not samples[3]["showsAssignee"], samples
            assert 1 < samples[1]["avatarScale"] <= 1.12, samples
            assert all(abs(samples[i]["avatarScale"] - 1) < .001 for i in [0, 2, 3, 4]), samples
            positions = [s["left"] for s in samples]
            assert positions[:3] == [0, 0, 0] and 0 < positions[3] < positions[4] == 57, positions
            for example in result["examples"]:
                assert example["event"] == example["id"] and example["mode"] == example["expectedMode"], example
                assert example["shown"] and example["single"] and example["label"] == example["expectedLabel"], example
                assert example["correctEntity"], example
            card = overlay.get_by_role("button", name="Abrir Jira INI-001", exact=False)
            page.evaluate("time => SGSceneQA.seek(time)", marker_time("EV-005") + 250)
            if width < 700:
                card.tap()
            else:
                card.press("Enter")
            assert page.locator("#drawer").is_visible()
            assert "INI-001" in page.locator("#dialogTitle").inner_text()
            page.keyboard.press("Escape")
            if width > 700:
                assert card.evaluate("el => document.activeElement === el")

            page.emulate_media(color_scheme="dark")
            page.evaluate("time => SGSceneQA.seek(time)", marker_time("EV-009") + 250)
            document = overlay.get_by_role("button", name="Abrir documento DOC-01", exact=False)
            if width < 700:
                document.tap()
            else:
                document.click()
            content = page.locator("#artifactContent")
            assert "DOC-01" in page.locator("#dialogTitle").inner_text()
            assert "Registro de oportunidade" in content.inner_text()
            assert content.evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(39, 34, 56)"
            page.locator("#artifactSource").click()
            assert content.locator("pre").evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(24, 21, 38)"
            assert content.locator("pre").evaluate("el => getComputedStyle(el).color") == "rgb(242, 237, 249)"
            page.emulate_media(color_scheme="light")
            page.wait_for_function("document.documentElement.dataset.sgTheme === 'light'")
            page.locator("#artifactRendered").click()
            assert content.evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(252, 251, 255)"
            page.keyboard.press("Escape")
            page.emulate_media(reduced_motion="reduce")
            page.wait_for_function("SGSceneQA.reduced")
            page.evaluate("""() => {
                const j = DATA.scenario.events.findIndex(e => e.id === 'EV-005');
                const i = DATA.beats.findIndex(b => b[0] > j);
                const f = SGSceneQA.frames.find(f => f.kind === 'dialogue' && f.i === i);
                SGSceneQA.seek(f.start + f.plan.commit);
            }""")
            assert overlay.locator(".scene-jira-card").evaluate("card => card.style.left") == "57%"
            assert overlay.locator(".scene-jira-card img").evaluate("avatar => avatar.style.scale") == ""
            assert overlay.locator(".scene-jira-assignee").is_visible()
            page.reload()
            assert page.locator(".board-panel").is_hidden()
            page.locator("#openFlow").click()
            assert page.locator(".board-panel").is_visible()
            assert not errors, errors
            page.close()
        browser.close()
    print("Scene Jira regression passed")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
