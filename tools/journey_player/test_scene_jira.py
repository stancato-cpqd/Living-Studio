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
            page = browser.new_page(viewport={"width": width, "height": height})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url + "?skipTour=1")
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
            overlay = page.locator("#sceneJiraOverlay")
            assert overlay.count() == 1 and overlay.is_hidden()
            page.locator("#soundSettings").click()
            page.locator("[data-jira-overlay]").check()
            assert page.locator("[data-jira-board]").is_checked()
            page.locator("[data-jira-board]").uncheck()
            assert page.locator(".board-panel").is_hidden()
            page.locator("[data-jira-board]").check()
            assert not page.locator(".board-panel").evaluate("(el) => el.classList.contains('sg-jira-board-hidden')")
            page.keyboard.press("Escape")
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
                // EV-003 (assignment) and EV-005 (move) share this beat.
                const elapsed = Math.min(6000, f.plan.exitStart-f.plan.commit);
                const slot = elapsed / 2;
                q.seek(f.start+f.plan.commit+slot*.65);
                const assignment = root.dataset.event === 'EV-003' &&
                    root.dataset.mode === 'assign' && root.querySelector('[data-to]').textContent.includes('→');
                q.seek(f.start+f.plan.commit+slot+slot*.35);
                const middle = !root.hidden && root.dataset.event === event.id;
                const visible = getComputedStyle(root).visibility !== 'hidden';
                const fields = [root.querySelector('[data-from]').textContent,root.querySelector('[data-to]').textContent];
                const pos = parseFloat(root.querySelector('.scene-jira-card').style.left);
                q.seek(f.start+f.plan.commit+slot+slot*.85);
                const end = parseFloat(root.querySelector('.scene-jira-card').style.left);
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
                return {before,middle,visible,fields,expected:[old.status,next.status],pos,end,reset,assignment,examples};
            }""")
            assert result["before"] and result["middle"] and result["reset"], result
            assert result["fields"] == result["expected"] and result["assignment"], result
            for example in result["examples"]:
                assert example["event"] == example["id"] and example["mode"] == example["expectedMode"], example
                assert example["shown"] and example["single"] and example["label"] == example["expectedLabel"], example
                assert example["correctEntity"], example
            assert 0 < result["pos"] < result["end"] and result["end"] == 57, result
            # Geometric safety can suppress the crop if no safe area exists.
            print(f"{width}px: overlay visible in sampled scene = {result['visible']}")
            page.reload()
            page.locator("#soundSettings").click()
            assert page.locator("[data-jira-overlay]").is_checked()
            assert page.locator("[data-jira-board]").is_checked()
            page.locator("[data-jira-overlay]").uncheck()
            assert overlay.is_hidden()
            assert not errors, errors
            page.close()
        browser.close()
    print("Scene Jira regression passed")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
