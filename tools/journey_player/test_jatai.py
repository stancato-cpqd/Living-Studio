"""Verify delegated Jira actions and floating speech through the built player."""
import json
import os
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright

JOURNEY_ID = "jatai-autosservico-cap01-piloto"
ROOT = Path(__file__).resolve().parents[2]


def main(site):
    url = (site / "journeys" / f"{JOURNEY_ID}.html").resolve().as_uri()
    plan = json.loads((ROOT / "examples/jatai.scene-generation.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "archive/journey-regression" / JOURNEY_ID / "visual-manifest.json").read_text(encoding="utf-8"))
    scene_ids = {beat: shot["id"] for shot in plan for beat in shot["beats"]}
    assert {beat: ref["imageId"] for beat, ref in manifest["beats"].items()} == scene_ids
    expected_scenes = {
        beat: f"site-visual-{ref['imageId']}-r{ref['revision']}"
        for beat, ref in manifest["beats"].items()
    }
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for width, height in ((1440, 900), (390, 844), (320, 740)):
            page = browser.new_page(
                viewport={"width": width, "height": height},
                is_mobile=width < 500, has_touch=width < 500, reduced_motion="reduce",
            )
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url + "?skipTour=1")
            results = page.evaluate("""async expectedScenes => {
              const q = SGSceneQA;
              const issueId = 'INI-001';
              const scenario = DATA.scenario;
              const end = SGEngine.replay(scenario);
              const issue = end.issues[issueId];
              const firstChapter = SGEngine.replay(scenario, DATA.beats[DATA.beatIds.indexOf('B-016')][0]);
              const executions = issue.jiraHistory.map(({operation, requestedBy, executedBy}) =>
                [operation, requestedBy, executedBy]);
              const rejected = [];
              for (const mutate of [
                e => { e[1].payload.request = 'missing'; },
                e => { e[1].payload.id = 'OTHER-ISSUE'; },
                e => { e[1].payload.request = e.at(-2).id; },
                e => { e[0].actor.kind = 'ai'; },
                e => { e.at(-1).payload.request = e[0].id; },
                e => { e.at(-1).payload.artifacts = ['missing']; },
                e => { e.push({...e.at(-1), id: 'DUPLICATE-EXECUTION'}); },
              ]) {
                const events = structuredClone(scenario.events);
                mutate(events);
                try { SGEngine.replay({...scenario, events}); rejected.push(false); }
                catch { rejected.push(true); }
              }
              const speechOK = [];
              const images = document.querySelector('#sceneNow');
              const bubble = document.querySelector('#bubble');
              const tail = document.querySelector('#speechTail');
              async function seek(id) {
                const i = DATA.beatIds.indexOf(id);
                const frame = q.frames.find(f => f.kind === 'dialogue' && f.i === i);
                q.seek(frame.start + frame.ms * .8);
                await images.decode();
                await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
                return i;
              }
              const chapterIntro = q.frames.find(f => f.kind === 'intro' && f.chapter === 'discovery-evidence');
              q.seek(chapterIntro.start + chapterIntro.ms * .6);
              const chapterTitle = document.querySelector('#chapterTitle').textContent;
              for (const id of [...DATA.beatIds, 'B-004', 'B-003', 'B-017', 'B-016', 'B-031', 'B-015']) {
                const i = await seek(id);
                const cast = DATA.cast.find(c => c.id === DATA.beats[i][2]);
                const avatar = document.querySelector('#speakerAvatar');
                const stageNode = document.querySelector('#stage');
                const stage = stageNode.getBoundingClientRect();
                const bounds = bubble.getBoundingClientRect();
                const photo = images.getBoundingClientRect();
                const photoStyle = getComputedStyle(images);
                speechOK.push(!bubble.hidden && tail.hasAttribute('hidden') &&
                  getComputedStyle(tail).display === 'none' &&
                  document.querySelector('#speakerName').textContent === cast.role &&
                  avatar.dataset.actor === cast.id && avatar.src === cast.avatar &&
                  DATA.siteVisualByBeat[id] === expectedScenes[id] &&
                  images.src === DATA.scenes[expectedScenes[id]] &&
                  (stage.width < 800 || bounds.top < photo.bottom) &&
                  bounds.width < stage.width && photoStyle.objectFit === 'contain' &&
                  photoStyle.maskImage.includes('linear-gradient') &&
                  photo.left >= stage.left - 1 && photo.right <= stage.right + 1 &&
                  photo.top >= stage.top - 1 && photo.bottom <= stage.bottom + 1 &&
                  (stage.width < 800 || photo.height >= innerHeight * .58) &&
                  bounds.left >= stage.left - 1 && bounds.right <= stage.right + 1 &&
                  bounds.bottom <= stage.bottom + 1);
              }
              await seek('B-004');
              const fullBubbleWidth = bubble.offsetWidth;
              document.querySelector('#speech').textContent = 'Vamos começar.';
              const shortBubbleWidth = bubble.offsetWidth;
              await seek('B-015');
              return {
                executions, rejected, speechOK, fullBubbleWidth, shortBubbleWidth,
                status: issue.status, level: issue.level,
                responsible: issue.ownership.assignee.id, documents: issue.documentLinks,
                firstChapterDocuments: firstChapter.issues[issueId].documentLinks,
                firstChapterSolutions: Object.keys(firstChapter.solutions).length,
                alternatives: Object.values(end.solutions).map(s => [s.id, s.status, s.experiments.length]),
                chapterTitle,
                aiActions: SGEngine.metrics(end).aiActions,
                movedBeforeDocuments: scenario.events.findIndex(e => e.payload.to === 'discovery')
                  < scenario.events.findIndex(e => e.type === 'artifact.create'),
              };
            }""", expected_scenes)
            assert results["executions"] == [
                ["create", "produto", "assistant"], ["update", "produto", "assistant"],
                ["update", "produto", "assistant"],
            ], results
            assert all(results["rejected"]) and all(results["speechOK"]), results
            assert results["shortBubbleWidth"] < results["fullBubbleWidth"], results
            assert results["status"] == "Em análise/discovery" and results["level"] == "FL3", results
            assert results["responsible"] == "produto" and results["aiActions"] == 3, results
            assert results["firstChapterDocuments"] == ["DOC-01", "DOC-02"] and results["movedBeforeDocuments"], results
            assert results["documents"] == ["DOC-01", "DOC-02", "DOC-03", "DOC-04"], results
            assert results["chapterTitle"] == "O que as equipes precisam" and results["firstChapterSolutions"] == 0, results
            assert results["alternatives"] == [
                ["SOL-001", "draft", 0], ["SOL-002", "draft", 0],
            ], results
            assert page.locator('#speechActions').is_hidden()
            page.locator('#chatToggle').click()
            jira_chip = page.locator('#messages [data-action-event="EV-014"]')
            assert jira_chip.locator('[data-entity-icon="jira"]').is_visible()
            assert jira_chip.locator('strong').inner_text().startswith('INI-001 · ')
            jira_chip.click()
            history = page.locator("#dialogBody").inner_text()
            for label in ("Descrição no Jira", "Criação solicitada por", "Atualização solicitada por",
                          "executada por", "roteiro de entrevistas"):
                assert label in history, history
            page.keyboard.press("Escape")
            page.evaluate("""() => {
              const event = DATA.scenario.events.findIndex(e => e.id === 'EV-009');
              const beat = DATA.beats.findIndex(b => b[0] > event);
              const frame = SGSceneQA.frames.find(f => f.kind === 'dialogue' && f.i === beat);
              SGSceneQA.seek(frame.start + frame.plan.exitStart);
            }""")
            doc_chip = page.locator('#messages [data-action-event="EV-009"]')
            assert doc_chip.locator('[data-entity-icon="document"]').is_visible()
            assert doc_chip.locator('strong').inner_text().startswith('DOC-01 · ')
            doc_chip.click()
            assert 'Registro de oportunidade' in page.locator('#dialogBody').inner_text()
            page.keyboard.press("Escape")
            page.evaluate("""() => {
              const q = SGSceneQA;
              const frame = q.frames.find(f => f.kind === 'dialogue' && DATA.beatIds[f.i] === 'B-031');
              q.seek(frame.start + frame.ms * .8);
            }""")
            page.locator('#messages [data-action-event="EV-023"]').click()
            page.locator('#dialogBody [data-artifact="DOC-04"]').first.click()
            assert "Sessões propostas" in page.locator("#dialogBody").inner_text()
            page.keyboard.press("Escape")
            page.locator('#chatToggle').click()
            page.emulate_media(reduced_motion="no-preference")
            page.wait_for_function("!SGSceneQA.reduced")
            playback = page.locator("#playbackControls summary")
            playback.click()
            page.locator("#soundEnabled").uncheck()
            page.keyboard.press("Escape")
            autoplay = page.locator("#autoAdvance")
            assert not autoplay.is_checked()
            end = page.evaluate("""() => {
              const frame = SGSceneQA.frames.find(f => f.kind === 'dialogue' && DATA.beatIds[f.i] === 'B-004');
              const end = frame.start + frame.plan.exitStart;
              SGSceneQA.seek(end - 400);
              return end;
            }""")
            page.locator("#play").click()
            page.wait_for_function("end => !SGSceneQA.playing && SGSceneQA.time === end", arg=end)
            assert page.evaluate("DATA.beatIds[SGSceneQA.beat] === 'B-004'")
            page.locator("#play").click()
            assert page.evaluate("SGSceneQA.playing && DATA.beatIds[SGSceneQA.beat] === 'B-004' && SGSceneQA.manualTransition")
            page.locator("#play").click()
            playback.click()
            autoplay.check()
            page.evaluate("end => SGSceneQA.seek(end)", end)
            page.locator("#play").click()
            page.wait_for_function("SGSceneQA.playing && DATA.beatIds[SGSceneQA.beat] === 'B-005'")
            playback.click()
            autoplay.uncheck()
            assert page.evaluate("SGSceneQA.manualTransition")
            page.evaluate("""() => {
              const frame = SGSceneQA.frames.find(f => f.kind === 'dialogue' && DATA.beatIds[f.i] === 'B-004');
              SGSceneQA.seek(frame.start + frame.plan.enter);
            }""")
            page.locator("#play").click()
            reveal = page.locator("#revealSpeech")
            tap = reveal.tap if width < 500 else reveal.click
            assert page.evaluate("SGSceneQA.playing") and reveal.get_attribute("aria-label") == "Revelar fala"
            tap()
            assert page.evaluate("!SGSceneQA.playing && DATA.beatIds[SGSceneQA.beat] === 'B-004' && !document.querySelector('#speech .spoken-pending').textContent")
            assert reveal.get_attribute("aria-label") == "Próxima fala"
            tap()
            assert page.evaluate("SGSceneQA.playing && DATA.beatIds[SGSceneQA.beat] === 'B-005'")
            page.locator("#next").click()
            assert page.evaluate("!SGSceneQA.playing && DATA.beatIds[SGSceneQA.beat] === 'B-005' && !document.querySelector('#speech .spoken-pending').textContent")
            page.locator("#next").click()
            assert page.evaluate("DATA.beatIds[SGSceneQA.beat] === 'B-006'")
            page.locator("#soundSettings").click()
            theme = page.locator(".sg-theme-dialog")
            for choice, background in (("Escuro", "rgb(0, 0, 0)"), ("Claro", "rgb(255, 255, 255)")):
                theme.get_by_text(choice, exact=True).click()
                assert page.locator("#stage").evaluate("node => getComputedStyle(node).backgroundColor") == background
            page.keyboard.press("Escape")
            playback.click()
            autoplay.check()
            page.reload()
            assert not autoplay.is_checked()
            assert not page.locator("#soundEnabled").is_checked()
            assert not errors, errors
            page.close()
        browser.close()
    print("Jataí contract and player passed on desktop and mobile")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
