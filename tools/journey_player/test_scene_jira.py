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
                const elapsed = Math.min(3000, f.plan.exitStart-f.plan.commit);
                q.seek(f.start+f.plan.commit+elapsed*.35);
                const middle = !root.hidden && root.dataset.event === event.id;
                const visible = getComputedStyle(root).visibility !== 'hidden';
                const fields = [root.querySelector('[data-from]').textContent,root.querySelector('[data-to]').textContent];
                const pos = parseFloat(root.querySelector('.scene-jira-card').style.left);
                q.seek(f.start+f.plan.commit+elapsed*.85);
                const end = parseFloat(root.querySelector('.scene-jira-card').style.left);
                q.seek(0);
                const reset = root.hidden;
                return {before,middle,visible,fields,expected:[old.status,next.status],pos,end,reset};
            }""")
            assert result["before"] and result["middle"] and result["reset"], result
            assert result["fields"] == result["expected"], result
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
