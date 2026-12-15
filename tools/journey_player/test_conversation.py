"""Exercise the floating conversation in both published journeys."""
import argparse
import os
from pathlib import Path

from playwright.sync_api import sync_playwright


JOURNEYS = ("antifraude-ownership-demo", "planejamento-pessoas-importado")
VIEWPORTS = ((1440, 900), (820, 900), (390, 844), (320, 720))


def verify_page(page, journey_url):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(journey_url)
    assert page.locator("#speed").is_hidden()
    assert page.locator("#day").is_hidden()
    time = page.evaluate("SGSceneQA.time")
    assert page.locator("#journey").is_visible() and page.locator("#stage").is_visible()
    assert page.locator(".board-panel").is_hidden() and page.locator(".metrics-panel").is_hidden()
    page.locator("#openFlow").click()
    assert page.locator(".board-panel").is_visible() and page.locator("#stage").is_hidden()
    assert page.locator("#viewKanban").get_attribute("aria-pressed") == "true"
    page.locator("#viewKanban").click()
    assert page.locator("#boardScroll").is_visible()
    page.locator("#viewPlan").click()
    assert page.locator("#planPanel").is_visible()
    assert page.evaluate("localStorage.getItem('sg.initialView')") == "plan"
    page.locator("#openMetrics").click()
    assert page.locator(".metrics-panel").is_visible() and page.locator(".board-panel").is_hidden()
    assert page.locator("#simulationMetricsDetails .detail-tile").first.is_visible()
    page.locator("#metrics button").first.click()
    assert page.locator("#drawer").is_visible()
    page.locator("#closeDialog").click()
    page.locator("#home").click()
    assert page.locator("#journey").is_visible() and page.locator("#stage").is_visible()
    assert page.evaluate("SGSceneQA.time") == time
    playback = page.locator("#playbackControls summary")
    playback.click()
    speed = page.locator("#settingsSpeed")
    assert speed.is_visible()
    speed.select_option("2")
    assert speed.input_value() == "2"
    speed.press("Escape")
    playback.click()
    assert page.locator("#settingsSpeed").input_value() == "2"
    page.locator("#settingsSpeed").select_option("1")
    speed.press("Escape")
    toggle = page.locator("#chatToggle")
    panel = page.locator("#squadConversation")
    assert toggle.get_attribute("aria-expanded") == "false"
    assert panel.is_hidden()

    page.locator("#help").click()
    while page.locator("#tourTitle").inner_text() != "Explore a conversa":
        page.locator("#tourNext").click(timeout=2000)
    panel.wait_for(state="visible")
    assert page.locator(".tour-spot").is_visible()
    page.locator("#tourNext").click()
    panel.wait_for(state="hidden")
    page.locator("#tourPrev").click()
    panel.wait_for(state="visible")
    page.locator("#tourClose").click()
    panel.wait_for(state="hidden")

    stage = page.locator("#stage")
    initial_width = stage.bounding_box()["width"]
    assert initial_width >= page.locator(".middle").bounding_box()["width"] - 26
    assert toggle.evaluate("(button) => button.getBoundingClientRect().right <= innerWidth")
    assert stage.evaluate("(el) => el.getBoundingClientRect().right <= innerWidth")
    toggle.click()
    assert toggle.get_attribute("aria-expanded") == "true"
    assert stage.bounding_box()["width"] == initial_width
    assert panel.is_visible()
    page.locator("#help").click()
    page.locator("#tourClose").click()
    assert panel.is_visible()

    result = page.evaluate("""async () => {
        const q = SGSceneQA;
        const bubble = document.getElementById('bubble');
        const tail = document.getElementById('tailPath');
        const panel = document.getElementById('squadConversation');
        const stage = document.getElementById('stage');
        const overlaps = (a, b) => a.width > 0 && a.height > 0
            && a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
        const nextPaint = () => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
        const failures = [];
        let samples = 0;
        let narrowest = Infinity;
        let shortest = Infinity;
        for (const frame of q.frames.filter(frame => frame.kind === 'dialogue')) {
            for (const fraction of [.2, .6, .85]) {
                q.seek(frame.start + frame.ms * fraction);
                const image = document.getElementById('sceneNow');
                await image.decode();
                await nextPaint();
                const box = panel.getBoundingClientRect();
                const bounds = stage.getBoundingClientRect();
                narrowest = Math.min(narrowest, box.width);
                shortest = Math.min(shortest, box.height);
                if (overlaps(bubble.getBoundingClientRect(), box)
                    || overlaps(tail.getBoundingClientRect(), box)
                    || box.left < bounds.left || box.right > bounds.right
                    || box.top < bounds.top || box.bottom > bounds.bottom
                    || box.width < 200 || box.height < 95) failures.push([q.frame, fraction]);
                samples++;
            }
        }
        return {samples, failures, narrowest, shortest};
    }""")
    assert result["samples"] > 0 and not result["failures"], result
    assert page.locator("#messages").evaluate("(el) => el.childElementCount") > 0
    page.locator("#messages").press("Escape")
    assert panel.is_hidden()
    assert toggle.evaluate("(button) => button === document.activeElement")
    assert stage.bounding_box()["width"] == initial_width
    page.locator("#help").click()
    while page.locator("#tourTitle").inner_text() != "Trocar jornada":
        page.locator("#tourNext").click(timeout=2000)
    assert page.locator(".tour-spot").is_visible()
    page.locator("#tourClose").click()
    switch = page.locator("#journeySwitch")
    assert switch.is_visible()
    switch.focus()
    switch.press("Enter")
    assert page.locator("#journeySelector").is_visible()
    assert page.locator("#journeySelector [aria-current='page']").count() == 1
    page.keyboard.press("Escape")
    assert page.locator("#journeySelector").is_hidden()
    page.wait_for_function("document.activeElement === document.getElementById('journeySwitch')")
    assert not errors, errors
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for width, height in VIEWPORTS:
            for journey in JOURNEYS:
                page = browser.new_page(viewport={"width": width, "height": height})
                url = (args.site / "journeys" / f"{journey}.html").resolve().as_uri()
                print(journey, width, verify_page(page, url + "?skipTour=1"), flush=True)
                page.close()


if __name__ == "__main__":
    main()

