"""Check every published journey and release in both themes."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import faulthandler
from io import BytesIO
from PIL import Image
import re
import json
import os
import sys
from threading import Thread
from playwright.sync_api import expect, sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def assert_execution_labels(page):
    # Test actual browser text geometry, not just presence of the DOM elements.
    page.evaluate("document.fonts.ready")
    layout = page.locator(".map-world--execution .station-label strong").evaluate_all("""names => names.map(name => {
      const range = document.createRange(); range.selectNodeContents(name);
      const rect = range.getBoundingClientRect(), style = getComputedStyle(name);
      return {name: name.textContent, width: name.clientWidth, textWidth: rect.width,
              height: rect.height, lineHeight: parseFloat(style.lineHeight),
              font: parseFloat(style.fontSize), overflow: style.textOverflow};
    })""")
    assert layout
    for entry in layout:
        assert entry["overflow"] != "ellipsis", entry
        assert entry["font"] >= 10, entry
        assert entry["textWidth"] <= entry["width"] + 1, entry
        assert entry["height"] <= entry["lineHeight"] * 1.18, entry


def assert_diffuse_labels(page, theme):
    # Exercise the actual CSS cascade in both engines, including the legacy map.
    labels = page.locator(".map-station .station-label").evaluate_all("""labels => labels.map(node => {
      const style = getComputedStyle(node), fog = getComputedStyle(node, "::before");
      const nums = value => value.match(/(?:[0-9]*[.])?[0-9]+/g).map(Number);
      const [r, g, b, a] = nums(style.getPropertyValue("--station-fog"));
      const foreground = nums(style.color).slice(0, 3);
      const worst = foreground[0] > 128 ? 36 : 225; // contrast on the themed canvas
      const background = [r,g,b].map(c => c*a + worst*(1-a));
      const luminance = rgb => rgb.map(c => c/255).map(c => c <= .04045 ? c/12.92 : ((c+.055)/1.055)**2.4)
        .reduce((sum,c,i) => sum+c*[.2126,.7152,.0722][i], 0);
      const l = [luminance(foreground), luminance(background)].sort((a,b)=>b-a);
      return {border:style.borderTopColor, background:style.backgroundColor, shadow:style.boxShadow,
        opacity:style.opacity, radial:fog.backgroundImage.includes("radial-gradient") && fog.backgroundImage.includes("closest-side"),
        strokeWidth:parseFloat(style.webkitTextStrokeWidth), strokeColor:style.webkitTextStrokeColor, paintOrder:style.paintOrder,
        mask:fog.maskImage, blur:fog.backdropFilter, alpha:a, fog:r, contrast:(l[0]+.05)/(l[1]+.05),
        enhanced:CSS.supports("backdrop-filter: blur(1px)") && CSS.supports("mask-image: radial-gradient(black, transparent)")};
    })""")
    assert labels
    for label in labels:
        assert label["border"] == label["background"] == "rgba(0, 0, 0, 0)", label
        assert label["shadow"] == "none" and label["opacity"] == "1", label
        assert label["radial"] and label["contrast"] >= 4.5, label
        assert (label["fog"] > 128) == (theme == "light"), label
        assert 0 < label["alpha"] < .5, label
        if theme == "light":
            assert .40 <= label["alpha"] <= .44, label
            assert label["strokeWidth"] > 0 and label["strokeColor"] == "rgb(255, 255, 255)", label
            assert label["paintOrder"].startswith("stroke"), label
        else:
            assert label["strokeWidth"] == 0, label
        assert label["mask"] in ("none", None) and label["blur"] in ("none", None), label


def assert_feather_pixels(page, theme):
    # An isolated high-contrast striped backdrop gives a pixel-level optical
    # regression independent of art, text, map scroll and animation.
    bounds = page.evaluate("""() => {
      const probe = document.createElement("div");
      probe.id = "fog-pixel-probe";
      probe.style.cssText = "position:fixed;left:4px;top:100px;width:240px;height:96px;z-index:2147483647;background:repeating-linear-gradient(90deg,#203040 0 8px,#c6d2de 8px 16px);pointer-events:none";
      probe.innerHTML = '<span class="station-label" style="display:block;box-sizing:border-box;width:180px;height:40px;max-width:none;top:28px;bottom:auto;padding:0"></span>';
      document.body.append(probe);
      const box = probe.getBoundingClientRect(), label = probe.firstElementChild,
        rect = label.getBoundingClientRect(), fog = getComputedStyle(label, "::before");
      const left = rect.left-box.left+label.clientLeft+parseFloat(fog.left);
      const top = rect.top-box.top+label.clientTop+parseFloat(fog.top);
      return [left,top,left+parseFloat(fog.width),top+parseFloat(fog.height)];
    }""")
    probe = page.locator("#fog-pixel-probe")
    try:
        with_fog = Image.open(BytesIO(probe.screenshot(animations="disabled"))).convert("RGB")
        hiding = page.add_style_tag(content="#fog-pixel-probe .station-label::before { visibility:hidden !important; }")
        try:
            baseline = Image.open(BytesIO(probe.screenshot(animations="disabled"))).convert("RGB")
        finally:
            hiding.evaluate("(node) => node.remove()")
        # White/dark stripes must remain visibly distinct through the center.
        x1, x2, y = 116, 124, 48
        before = abs(baseline.getpixel((x1,y))[0]-baseline.getpixel((x2,y))[0])
        after = abs(with_fog.getpixel((x1,y))[0]-with_fog.getpixel((x2,y))[0])
        low, high = (.50, .66) if theme == "light" else (.45, .9)
        assert low <= after/before <= high, (theme, before, after)
        # The actual rendered pixels at all four paint-box edges must be
        # indistinguishable from the unobstructed backdrop.
        l,t,r,b = bounds
        for point in [(round(l)+1,48),(round(r)-2,48),(120,round(t)+1),(120,round(b)-2)]:
            assert max(abs(a-b) for a,b in zip(with_fog.getpixel(point),baseline.getpixel(point))) <= 3, point
    finally:
        probe.evaluate("(node) => node.remove()")


def assert_search_and_activity_icons(page):
    # All headings, including hidden macroactivities, must use the same icon treatment.
    headings = page.locator(".phase-tasks > h3")
    assert headings.count() > 0
    assert headings.locator("svg").count() == headings.count()
    assert headings.locator("svg").evaluate_all("""icons => icons.every(icon => {
      const s = getComputedStyle(icon); return s.width === "18px" && s.fill === "none" && s.stroke !== "none";
    })""")
    page.locator("[data-map-search]").click()
    dialog = page.locator("[data-map-finder]")
    assert dialog.is_visible()
    assert_dialog_geometry(dialog, 850)
    geometry = dialog.evaluate("""node => {
      const form = node.querySelector(".map-search-form");
      const svg = form.querySelector("svg"), input = form.querySelector("input");
      const b = node.getBoundingClientRect(), i = svg.getBoundingClientRect();
      const s = getComputedStyle(svg), f = getComputedStyle(form);
      return {width:b.width, viewport:innerWidth, iconWidth:i.width, iconHeight:i.height,
        fill:s.fill, stroke:s.stroke, display:f.display, inputWidth:input.getBoundingClientRect().width,
        radius:parseFloat(getComputedStyle(node).borderRadius),
        filters:getComputedStyle(node.querySelector(".map-search-filters")).display};
    }""")
    assert 0 < geometry["width"] <= geometry["viewport"], geometry
    assert geometry["iconWidth"] == geometry["iconHeight"] == 20, geometry
    assert geometry["fill"] == "none" and geometry["stroke"] != "none", geometry
    assert geometry["display"] == geometry["filters"] == "flex", geometry
    assert geometry["inputWidth"] > 80 and geometry["radius"] >= 20, geometry
    artifact_filter = dialog.get_by_role("button", name="Artefato", exact=True)
    artifact_filter.click()
    assert artifact_filter.get_attribute("aria-pressed") == "true"
    dialog.locator("[data-search-close]").click()
    assert not dialog.is_visible()


def assert_macro_hierarchy(page, version):
    # Check every station, including legacy revisions. The real controls
    # expand activities; the grouped guidance and source order must stay intact.
    stations = page.locator(".map-station").evaluate_all("(nodes) => nodes.map(n => n.dataset.station)")
    assert stations
    sidebar = page.locator(".map-sidebar")
    header = page.locator(".playbook-panel-header")
    viewport = page.locator(".map-viewport")
    initial = sidebar.bounding_box()
    initial_map = viewport.bounding_box()
    width = page.viewport_size["width"]
    for station in stations:
        page.locator(f'.playbook-phases [data-map-select="{station}"]').click()
        panel = page.locator(f'[data-station-detail="{station}"]')
        assert panel.is_visible()
        assert header.is_visible()
        focused = sidebar.bounding_box()
        if width >= 840:
            assert focused["width"] > initial["width"] + width * .20, (initial, focused)
            assert focused["width"] >= width * .70
        else:
            assert viewport.bounding_box()["height"] < initial_map["height"]
            assert focused["width"] >= width * .95
        assert not panel.locator("[data-phase-shortcut]").count()
        toggle = panel.locator("[data-phase-toggle]")
        options = panel.locator(".phase-options")
        assert options.is_hidden() and toggle.get_attribute("aria-expanded") == "false"
        assert not panel.get_by_text("Abrir seção completa", exact=True).count()
        toggle.click()
        assert options.is_visible() and options.locator("li").count() == len(stations)
        assert options.locator('[aria-current="step"]').count() == 1
        assert options.evaluate("node => node.scrollWidth <= node.clientWidth + 1")
        page.keyboard.press("Escape")
        assert options.is_hidden() and toggle.evaluate("node => node === document.activeElement")
        if station == stations[0]:
            toggle.click()
            option = options.locator(".phase-option").last
            destination = option.get_attribute("data-map-select")
            option.click()
            target = page.locator(f'[data-station-detail="{destination}"]')
            assert target.is_visible() and target.locator(".phase-options").is_hidden()
            page.go_back()
            panel.wait_for(state="visible")
            assert options.is_hidden()
        # A.5 and the separate collaboration block were intentionally removed
        # in 26.12.22; preserve the historical layout and Projetar coverage.
        revised_analisar = station == "A" and version in {"26.12.22", "26.12.23"}
        if revised_analisar:
            assert panel.locator(".phase-collaboration").count() == 0
            assert panel.locator(".phase-activity").count() == 4
        expect_collaboration = station in ("A", "P") and not revised_analisar
        assert panel.evaluate("""(node, expectCollaboration) => {
          const within = selector => node.querySelector(selector);
          const before = (a,b) => !a || !b || !!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);
          const objective = within('.phase-objective'), completion = within('.phase-completion');
          const tasks = within('.phase-tasks'), resources = within('.phase-resources');
          const nestedNotes = [...node.querySelectorAll('.phase-record-notes')];
          const nestedValid = nestedNotes.every(note => {
            const owner = note.parentElement?.parentElement;
            if (!owner?.matches('.phase-records > details.phase-section') || note.open) return false;
            const title = note.querySelector(':scope > summary').textContent;
            const parentTitle = owner.querySelector(':scope > summary').textContent;
            if (!(title.includes('responsabilidade') ? parentTitle.includes('Papéis e responsabilidades') :
                 parentTitle.includes('Artefatos'))) return false;
            const wasOpen = owner.open;
            owner.open = true;
            note.open = true;
            const valid = note.scrollWidth <= note.clientWidth + 1 &&
              parseFloat(getComputedStyle(note.querySelector(':scope > summary')).fontSize) <
              parseFloat(getComputedStyle(owner.querySelector(':scope > summary')).fontSize);
            note.open = false;
            owner.open = wasOpen;
            return valid;
          });
          const collaborations = [...node.querySelectorAll('.phase-collaboration')];
          const sections = [...node.querySelectorAll('details.phase-section')];
          const sectionByTitle = title => sections.find(
            detail => detail.querySelector(':scope > summary > span')?.textContent.trim() === title);
          const applicability = sectionByTitle('Aplicabilidade');
          const tabularSections = [
            [applicability, 'contexto', 'contextos'],
            [sectionByTitle('Riscos e controles'), 'registro', 'registros'],
            [sectionByTitle('Diretrizes transversais de engenharia'), 'diretriz', 'diretrizes'],
          ];
          const countsValid = tabularSections.every(([section, singular, plural]) => {
            if (!section) return false;
            const rows = section.querySelectorAll('tbody > tr').length;
            const summary = section.querySelector(':scope > summary');
            const count = summary.querySelector('.phase-count');
            return !section.open && summary.scrollWidth <= summary.clientWidth + 1 &&
              (rows ? count?.textContent === `${rows} ${rows === 1 ? singular : plural}` : !count);
          });
          const collaborationsValid = collaborations.every(context =>
            objective.contains(context) && !context.closest('details') &&
            context.getBoundingClientRect().height > 0 &&
            context.scrollWidth <= context.clientWidth + 1 &&
            !!context.querySelector('a[data-map-jump]') && before(context, applicability));
          const focusedResourcesValid = !within('.phase-focused-results') || (
            [...node.querySelectorAll('.enabler-group, .guide-links')].every(group => group.closest('.phase-activity')) &&
            !!applicability && !!completion && !!within('.phase-document-link') &&
            resources && getComputedStyle(resources).borderTopWidth === '0px' &&
            Math.abs(resources.getBoundingClientRect().top - completion.getBoundingClientRect().bottom) < 1
          );
          return nestedValid && collaborationsValid && countsValid && focusedResourcesValid &&
                 (!expectCollaboration || collaborations.length > 0) &&
                 (!resources || (resources.tagName === 'DIV' && !resources.querySelector(':scope > h3'))) &&
                 !within('.phase-overview') && before(objective,completion) &&
                 (within('.phase-focused-results') ? before(tasks,completion) : before(completion,tasks)) &&
                 before(tasks,resources) &&
                 (!completion || (completion.tagName === 'DETAILS' && !completion.open));
        }""", expect_collaboration), station
        completion = panel.locator(".phase-completion")
        if completion.count():
            completion.locator("summary").press("Enter")
            assert completion.evaluate("e => e.open && e.scrollWidth <= e.clientWidth + 1")
            completion.locator("summary").press("Space")
            assert not completion.evaluate("e => e.open")
        # Exercise a genuine expansion, then inspect all remaining groups in a
        # single browser round-trip to keep the release matrix fast.
        first = panel.locator(".phase-activity > details > summary").first
        if first.count():
            first.click()
        assert panel.evaluate("""node => {
          const activities = [...node.querySelectorAll('.phase-activity > details')];
          for (const details of activities) details.open = true;
          const valid = activities.every(details => {
            const entries = [...details.querySelectorAll('.enabler-guidance')];
            const groups = details.querySelectorAll('.enabler-group');
            const group = groups[0], roles = details.querySelector('.phase-activity-roles');
            const artifacts = details.querySelector('.activity-artifacts');
            for (const menu of details.querySelectorAll('.phase-subsection[open], .phase-subsection'))
              if (menu.tagName === 'DETAILS') menu.open = true;
            const focused = details.querySelector('.phase-focused-results');
            const enablersValid = focused
              ? groups.length <= 1 && entries.length === 0 && !details.querySelector('.enabler-context-details') &&
                (!group || !!group.querySelector('.enabler-badge-list')) &&
                [...details.querySelectorAll('.enabler-badge')].every(badge =>
                  !!badge.dataset.badgeContext &&
                  details.querySelectorAll('.enabler-badge[data-enabler-link="' + badge.dataset.enablerLink + '"]').length === 1)
              : groups.length <= 1 && entries.every(e => group && group.contains(e));
            return enablersValid &&
                   (!group || !roles || !!(roles.compareDocumentPosition(group) & Node.DOCUMENT_POSITION_FOLLOWING)) &&
                   (!artifacts || getComputedStyle(artifacts).borderTopWidth === '0px') &&
                   [...details.querySelectorAll('.phase-focused-inputs > h4 > svg')].every(e => {
                     const r=e.getBoundingClientRect();
                     return r.width===18 && r.height===18 && getComputedStyle(e).fill==='none';
                   }) &&
                   details.scrollWidth <= details.clientWidth + 1;
          });
          for (const details of activities) details.open = false;
          return valid;
        }"""), station
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        page.get_by_role("button", name="Voltar ao índice").click()
        assert abs(sidebar.bounding_box()["width"] - initial["width"]) <= 1
        assert abs(viewport.bounding_box()["height"] - initial_map["height"]) <= 1


def assert_dialog_geometry(dialog, maximum, *, wait=False, drawer=False):
    """Validate centered modals or the explicit map-preserving enabler drawer."""
    width = dialog.page.viewport_size["width"]
    height = dialog.page.viewport_size["height"]
    mobile = width < 840
    rem = dialog.page.evaluate("parseFloat(getComputedStyle(document.documentElement).fontSize)")
    expected = (width if mobile else min(width * .52, 35 * rem)) if drawer else min(maximum, width - 28)
    if wait:
        dialog.page.wait_for_function("""({selector,expected}) => {
          const modal = document.querySelector(selector);
          return modal.open && Math.abs(modal.getBoundingClientRect().width - expected) <= 1;
        }""", arg={"selector": f'[data-map-library="{dialog.get_attribute("data-map-library")}"]' if dialog.get_attribute("data-map-library") else '[data-map-reader]', "expected": expected})
    geometry = dialog.evaluate("""node => {
      const r = node.getBoundingClientRect(), body = node.querySelector('.map-library-body, .map-search-body, [data-entity-body]');
      return {width:r.width, height:r.height, left:r.left, right:innerWidth-r.right,
              top:r.top, bottom:innerHeight-r.bottom,
              overflow:body ? body.scrollWidth > body.clientWidth + 1 : false,
              pageOverflow:document.documentElement.scrollWidth > innerWidth + 1};
    }""")
    assert abs(geometry["width"] - expected) <= 2, geometry
    if drawer:
        assert abs(geometry["right"]) <= 2 and abs(geometry["bottom"]) <= 2, geometry
        if mobile:
            assert abs(geometry["left"]) <= 2, geometry
            assert abs(geometry["height"] - height / 2) <= 2, geometry
        else:
            assert abs(geometry["top"]) <= 2, geometry
            assert abs(geometry["height"] - height) <= 2, geometry
    else:
        assert min(geometry["left"], geometry["right"]) >= 12, geometry
        assert abs(geometry["left"] - geometry["right"]) <= 2, geometry
    assert not geometry["overflow"] and not geometry["pageOverflow"], geometry


def assert_entity_geometry(entity_dialog):
    assert_dialog_geometry(entity_dialog, 1050)
    expect(entity_dialog.get_by_role("button", name="Fechar ficha")).to_be_visible()
    assert entity_dialog.evaluate("""dialog => {
      const body = dialog.querySelector('[data-entity-body]');
      const header = dialog.querySelector('.entity-header');
      const controls = [...header.querySelectorAll('[data-entity-title], button:not([hidden])')];
      const top = header.getBoundingClientRect().top;
      const scroll = body.scrollTop;
      body.scrollTop = scroll ? 0 : body.scrollHeight;
      const fixed = header.getBoundingClientRect().top === top && controls.every(control => {
        const bounds = control.getBoundingClientRect();
        return bounds.height > 0 && bounds.top >= top && bounds.bottom <= body.getBoundingClientRect().top;
      });
      body.scrollTop = scroll;
      return fixed;
    }""")


def assert_other_dialog_sizes(page):
    entity_dialog = page.locator('[data-entity-dialog]')
    enablers = page.locator('[data-map-library="playbook-enablers"]')
    if enablers.count():
        has_mascots = page.locator("[data-map-mascot]").count() > 0
        page.locator('[data-map-library-open="playbook-enablers"]').click()
        assert_dialog_geometry(enablers, 850, drawer=has_mascots)
        origin = enablers.locator('[data-enabler-gallery] [data-enabler-link]').first
        origin.click()
        assert_entity_geometry(entity_dialog)
        entity_dialog.locator('[data-entity-close]').click()
        expect(origin).to_be_focused()
        assert_dialog_geometry(enablers, 850, drawer=has_mascots)
        method_link = enablers.locator('[data-enabler-gallery] a[href$="#method-bmad"]')
        if method_link.count():
            method_link.click()
            method = entity_dialog.locator('#method-bmad')
            expect(method).to_be_focused()
            assert_entity_geometry(entity_dialog)
            assert method.locator('[data-map-activity="D.4"]').count() == 1
            entity_dialog.locator('[data-entity-close]').click()
            expect(method_link).to_be_focused()
        enablers.locator('[data-library-close]').click()
    glossary = page.locator('[data-map-library="playbook-book"]')
    page.locator('[data-map-library-open="playbook-book"]').click()
    assert_dialog_geometry(glossary, 820)
    glossary.locator('[data-library-close]').click()
    gallery = page.locator('[data-map-library="playbook-artifacts"]')
    page.locator('.playbook-artifacts').click()
    assert_dialog_geometry(gallery, 850)
    artifact = gallery.locator('a[href*="artefatos/"]').first
    artifact.click()
    assert_entity_geometry(entity_dialog)
    expect(entity_dialog.locator('[data-entity-title]')).to_be_focused()
    entity_dialog.locator('[data-entity-close]').click()
    expect(artifact).to_be_focused()
    gallery.locator('[data-library-close]').click()


def assert_bmad_navigation(page, index, theme):
    page.goto(index + "?skipTour=1")
    assert page.locator("html").get_attribute("data-sg-theme") == theme
    entity_dialog = page.locator('[data-entity-dialog]')
    method = entity_dialog.locator('#method-bmad')
    activity = page.locator('[data-search-activity="D.4"]')
    summary = activity.locator('details > summary').first
    page.locator('.playbook-phases [data-map-select="D"]').click()
    summary.click()
    if activity.locator('.phase-focused-results').count():
        origin = activity.locator('.enabler-badge[data-enabler-link="ai-assisted"]')
        expect(origin).to_have_attribute('href', re.compile(r'#method-bmad--D\.4$'))
        assert not activity.locator('.enabler-context-details').count()
    else:
        activity.locator('.enabler-group summary').click()
        origin = activity.get_by_role('link', name='BMAD Method', exact=True)
    origin.press("Enter")
    context = method.locator('[id="method-bmad--D.4"]')
    expect(context).to_be_focused()
    assert_entity_geometry(entity_dialog)
    assert context.get_by_role('link', name='PRD', exact=True).is_visible()
    page.keyboard.press('Escape')
    expect(origin).to_be_focused()
    origin.click()
    reverse = context.locator('[data-map-activity="D.4"]')
    activity_name = reverse.inner_text()
    direct_url = origin.evaluate("link => link.href")
    activity_url = reverse.evaluate("link => link.href")
    reverse.click()
    expect(entity_dialog).not_to_be_visible()
    expect(summary).to_be_focused()
    expect(origin).to_be_visible()
    assert page.url.split('?')[0] == index

    page.goto(activity_url)
    static_origin = page.locator('.document a[href$="#method-bmad--D.4"]')
    static_origin.click()
    assert page.url == direct_url
    target = page.locator('[id="method-bmad--D.4"]')
    expect(target).to_be_in_viewport()
    expect(page.get_by_role('heading', name='Como começar')).to_be_visible()
    target.get_by_role('link', name=activity_name, exact=True).click()
    assert page.url == activity_url
    page.go_back()
    assert page.url == direct_url

    page.goto(index + "?skipTour=1")
    page.locator('[data-map-search]').click()
    finder = page.locator('[data-map-finder]')
    finder.get_by_role('button', name='Habilitador', exact=True).click()
    result = finder.locator('[data-result$="ai-assisted.html#method-bmad"]')
    for query in ("BMAD", "BMAD Method", "agentes de IA", "workflows", "desenvolvimento assistido por IA", "PRD"):
        finder.locator('input[name=q]').fill(query)
        expect(result).to_be_visible()
    result.click()
    page.get_by_role('link', name='Abrir conteúdo', exact=True).click()
    expect(method).to_be_focused()
    assert_entity_geometry(entity_dialog)


def assert_jatai_activity_tooltip(page, index, theme):
    """Real mouse/touch tooltip and the single existing orientation list."""
    page.goto(index + "?skipTour=1")
    assert page.locator("html").get_attribute("data-sg-theme") == theme
    page.locator('.playbook-phases [data-map-select="P"]').click()
    activity = page.locator('[data-search-activity="P.1"]')
    activity.locator('details > summary').first.click()
    badge = activity.locator('.enabler-badge[data-enabler-link="jatai"]')
    expect(badge).to_have_count(1)
    gain = "Acelera a definição da arquitetura por meio de arquiteturas de referência, componentes integrados e decisões arquiteturais reutilizáveis."
    if page.evaluate("navigator.maxTouchPoints > 0"):
        badge.tap()
    else:
        badge.hover()
    tooltip = page.locator('#responsibility-tooltip')
    expect(tooltip).to_be_visible()
    expect(tooltip).to_contain_text(gain)
    expect(tooltip).not_to_contain_text("Consultar capacidades reutilizáveis")
    expect(tooltip).not_to_contain_text("Identificar gaps")
    page.keyboard.press('Escape')
    orientation = activity.locator(':scope > details > details.phase-subsection').filter(
        has=page.locator('summary > span', has_text=re.compile(r'^Orientações$')))
    # Only the existing orientation disclosure contains the authored bullet.
    expect(orientation).to_have_count(1)
    orientation.locator('summary').click()
    entry = orientation.locator('ul.activity-description > li').filter(has_text="Identificar gaps")
    expect(entry).to_have_count(1)
    expect(entry).to_be_visible()
    expect(activity.locator('.enabler-context-details, .enabler-guidance')).to_have_count(0)
    assert gain not in activity.inner_text()


def verify_bmad(browser, site, themes):
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(site)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        for version in ("26.12.15", "26.12.16", "26.12.18"):
            if not (site / "processes/cpqd-desenvolver-software" / version / "index.html").is_file():
                continue
            index = f"http://127.0.0.1:{server.server_port}/processes/cpqd-desenvolver-software/{version}/index.html"
            for theme in themes:
                for width in (390, 1440):
                    page = browser.new_page(viewport={"width": width, "height": 880}, color_scheme=theme,
                                            reduced_motion="reduce", has_touch=width == 390)
                    page.add_init_script("localStorage.setItem('living-studio.onboarding.process.v1', 'seen')")
                    errors = []
                    page.on("pageerror", lambda exc: errors.append(str(exc)))
                    try:
                        if version == "26.12.18":
                            assert_jatai_activity_tooltip(page, index, theme)
                        else:
                            assert_bmad_navigation(page, index, theme)
                        assert not errors, errors
                        print("BMAD", version, browser.browser_type.name, theme, width, flush=True)
                    finally:
                        page.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def assert_role_hierarchy(page):
    """Validate the common profile model for all roles, and real contextual navigation."""
    dialog = page.locator('[data-map-library="playbook-team"]')
    entity_dialog = page.locator('[data-entity-dialog]')
    assert page.evaluate("""() => {
      const profiles = [...document.querySelectorAll('template[data-entity-route]')]
        .map(template => template.content.querySelector('[data-map-role-detail]')).filter(Boolean);
      return profiles.length > 0 && [...document.querySelectorAll('[data-role-macro][data-map-role]')].every(link => {
        const profile = profiles.find(p => p.dataset.mapRoleDetail === link.dataset.mapRole);
        const macro = [...(profile?.querySelectorAll('[data-role-macro-detail]') || [])]
          .find(p => p.dataset.roleMacroDetail === link.dataset.roleMacro);
        return macro?.tagName === 'DETAILS' && (!link.dataset.roleActivity ||
          [...macro.querySelectorAll('[data-role-activity-detail]')].some(activity =>
            activity.tagName === 'DETAILS' && activity.dataset.roleActivityDetail === link.dataset.roleActivity));
      });
    }""")
    page.locator('[data-map-library-open="playbook-team"]').click()
    assert_dialog_geometry(dialog, 850)
    dialog.locator('[data-role-gallery] [data-map-role]').first.click()
    assert_entity_geometry(entity_dialog)
    assert entity_dialog.locator('[data-role-macro-detail][open]').count() == 0
    entity_dialog.locator('[data-entity-close]').click()
    expect(dialog.locator('[data-role-gallery] [data-map-role]').first).to_be_focused()
    assert dialog.locator('[data-role-gallery]').is_visible()
    assert_dialog_geometry(dialog, 850)
    dialog.locator('[data-library-close]').click()
    # Historical versions retain macro inventory links; the focused version
    # must navigate from activity responsibilities only.
    station = page.locator('[data-station-detail]').evaluate_all("""nodes => [...nodes].reverse()
      .find(n => n.querySelector('[data-role-activity]')).dataset.stationDetail""")
    page.locator(f'.playbook-phases [data-map-select="{station}"]').click()
    panel = page.locator(f'[data-station-detail="{station}"]')
    selectors = ['[data-role-activity]']
    if panel.locator('[data-role-macro]:not([data-role-activity])').count():
        selectors.insert(0, '[data-role-macro]:not([data-role-activity])')
    else:
        assert panel.locator('.phase-records').count() == 0
    for selector in selectors:
        link = panel.locator(selector).last
        link.evaluate("""node => {
          for (let parent = node.parentElement; parent; parent = parent.parentElement)
            if (parent.tagName === 'DETAILS') parent.open = true;
          if (node.matches('[data-inline-secondary]')) window.LivingInlineSecondary?.reveal(node);
        }""")
        link.scroll_into_view_if_needed()
        role = link.get_attribute("data-map-role")
        activity = link.get_attribute("data-role-activity")
        profile = entity_dialog.locator(f'[data-map-role-detail="{role}"]')
        link.click()
        assert profile.is_visible()
        assert_entity_geometry(entity_dialog)
        active = profile.locator(f'[data-role-macro-detail="{station}"]')
        assert active.evaluate("node => node.open")
        assert profile.locator('[data-role-macro-detail][open]').count() == 1
        assert profile.locator('[data-role-activity-detail][open]').count() == (1 if activity else 0)
        target = active.locator(f'[data-role-activity-detail="{activity}"]') if activity else active
        assert target.get_attribute("data-role-current") == ""
        expect(entity_dialog.locator('[data-entity-title]')).to_be_focused()
        profile.get_by_role('button', name='Ir ao contexto atual').click()
        heading = target.locator(':scope > summary')
        assert heading.locator('.map-role-current').is_visible()
        assert heading.evaluate("""node => {
          const body = node.closest('.entity-body');
          const a = node.getBoundingClientRect(), b = body.getBoundingClientRect();
          return a.top >= b.top - 1 && a.bottom <= b.bottom + 1 && body.scrollWidth <= body.clientWidth + 1;
        }""")
        assert heading.evaluate("node => document.activeElement === node")
        assert page.locator("#map-definition-tooltip").count() == 0, "Glossário abriu durante navegação automática"
        entity_dialog.locator('[data-entity-close]').click()
        page.wait_for_function("""() => document.activeElement?.matches('[data-role-macro][data-map-role]')""")
        assert link.evaluate("node => document.activeElement === node")
        assert panel.is_visible()
    page.get_by_role("button", name="Voltar ao índice").click()


def assert_release_picker(page, version_count):
    picker = page.locator(".playbook-panel-header .release-picker")
    trigger = picker.locator("summary")
    options = picker.locator(".release-options")
    heading = page.locator(".playbook-panel-header h1")
    assert not options.is_visible()
    assert trigger.bounding_box()["height"] >= 44
    trigger.focus()
    heading_before = heading.bounding_box()
    trigger_before = trigger.bounding_box()
    trigger.press("Enter")
    assert options.is_visible()
    assert heading.bounding_box() == heading_before
    assert trigger.bounding_box() == trigger_before
    assert options.bounding_box()["y"] >= trigger_before["y"] + trigger_before["height"]
    version_links = options.locator("li:not(.release-history) a")
    assert version_links.count() == version_count
    assert options.locator("li:last-child").get_by_role("link", name="Histórico de versões").count() == 1
    assert options.locator("[data-map-definition]").count() == 0
    selected = options.locator('[aria-current="true"]')
    assert selected.count() == 1
    assert selected.locator(".release-label").inner_text() == trigger.inner_text()
    assert version_links.evaluate_all("""links => links.every(link => {
      const label = link.querySelector('.release-label');
      const description = link.querySelector('.release-description');
      const bounds = link.getBoundingClientRect();
      return description.textContent.trim() && description.getBoundingClientRect().top >= label.getBoundingClientRect().bottom
        && bounds.left >= 0 && bounds.right <= innerWidth + 1 && bounds.height >= 44
        && link.scrollWidth <= link.clientWidth + 1;
    })""")
    page.keyboard.press("Tab")
    assert options.get_by_role("link").first.evaluate("node => node === document.activeElement")
    page.keyboard.press("Escape")
    assert not options.is_visible()
    assert trigger.evaluate("node => node === document.activeElement")


def assert_focused_motion(page, file, width):
    page.set_viewport_size({"width": width, "height": 680})
    page.goto(file.with_name("index.html").resolve().as_uri()+"?skipTour=1")
    notice = page.locator(".release-notice-close")
    if notice.is_visible():
        notice.click()
    sidebar = page.locator(".map-sidebar")
    viewport = page.locator(".map-viewport")
    initial = sidebar.bounding_box()["width"] if width >= 840 else viewport.bounding_box()["height"]
    first_phase = page.locator(".playbook-phases [data-map-select]").first
    first_phase.click()
    page.wait_for_function("""({initial,width}) => {
      const focused = document.querySelector(width >= 840 ? '.map-sidebar' : '.map-viewport').getBoundingClientRect();
      return width >= 840 ? focused.width > initial + width * .20 : focused.height < initial * .68;
    }""", arg={"initial":initial,"width":width})
    assert page.locator(".playbook-panel-header .release-picker").is_visible()
    back = page.get_by_role("button", name="Voltar ao índice")
    assert back.inner_text() == "←"
    assert back.evaluate("button => button === document.activeElement")
    assert_sticky_title(page.locator("[data-station-detail]:visible .phase-heading"), width)
    back.press("Enter")
    page.wait_for_function("""({initial,width}) => {
      const layout = document.querySelector('.map-layout');
      const viewport = document.querySelector('.map-viewport');
      const restored = (width >= 840 ? document.querySelector('.map-sidebar') : viewport).getBoundingClientRect();
      // Geometry can be within 1px while the CSS transition is still running,
      // especially in Chromium. Wait for its actual completion before sampling
      // the stationary panels; do not wait for the animated map characters.
      const layoutSettled = [layout, viewport].every(node =>
        node.getAnimations().every(animation => animation.playState === 'finished' ||
                                              animation.playState === 'idle'));
      return layoutSettled && Math.abs((width >= 840 ? restored.width : restored.height) - initial) <= 1;
    }""", arg={"initial":initial,"width":width})
    assert first_phase.evaluate("link => link === document.activeElement")
    assert_sticky_directory(page, width, len(list(file.parent.parent.glob("*/historico.html"))))


def assert_sticky_directory(page, width, version_count):
    header = page.locator(".playbook-panel-header")
    title = header.locator("h1")
    picker = header.locator(".release-picker > summary")
    process_name = header.locator(".playbook-meta")
    assert title.bounding_box()["y"] - process_name.bounding_box()["y"] - process_name.bounding_box()["height"] <= 4
    if width < 840:
        assert_sticky_title(header, width)
    else:
        sidebar = page.locator(".map-sidebar")
        map_panel = page.locator(".map-panel")
        map_before = map_panel.bounding_box()
        header_before = header.bounding_box()
        page_y = page.evaluate("scrollY")
        box = sidebar.bounding_box()
        assert abs(header_before["y"] - box["y"] - 1) <= 1, {"header": header_before, "sidebar": box}
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.mouse.wheel(0, 10000)
        page.wait_for_function("""() => {
          const sidebar = document.querySelector('.map-sidebar');
          return sidebar.scrollTop > 0 && sidebar.scrollHeight - sidebar.clientHeight - sidebar.scrollTop <= 1;
        }""")
        page.mouse.wheel(0, 10000)
        page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
        assert page.evaluate("scrollY") == page_y
        map_after = map_panel.bounding_box()
        header_after = header.bounding_box()
        assert map_after == map_before, {"before": map_before, "after": map_after}
        assert header_after == header_before, {"before": header_before, "after": header_after}
    picker.press("Enter")
    expect(header.locator(".release-options")).to_be_visible()
    assert header.locator(".release-options a").first.evaluate("""link => {
      const box = link.getBoundingClientRect();
      return link.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
    }""")
    page.keyboard.press("Escape")
    picker.click()
    options = header.locator(".release-options a[data-release-switch]")
    expect(options).to_have_count(version_count)
    expect(header.locator(".release-options a[data-release-switch][aria-current=true]")).to_have_count(1)
    if version_count == 1:
        version_link = header.locator(".release-options .release-history a")
    else:
        version_link = header.locator(".release-options a[data-release-switch]:not([aria-current])").first
    destination = version_link.evaluate("link => link.href")
    version_link.click()
    page.wait_for_url(destination)


def assert_release_picker_touch(browser, versions, theme):
    # Touch-enabled mobile context, including WebKit: a real tap must navigate
    # even when focus moves to the page before the click is dispatched.
    page = browser.new_page(viewport={"width": 390, "height": 844},
                            is_mobile=True, has_touch=True,
                            color_scheme=theme, reduced_motion="reduce")
    try:
        for i, source in enumerate(versions):
            page.goto(source.with_name("index.html").resolve().as_uri() + "?skipTour=1")
            notice = page.locator(".release-notice-close")
            if notice.is_visible():
                notice.tap()
            picker = page.locator(".playbook-panel-header .release-picker")
            trigger = picker.locator("summary")
            trigger.tap()
            options = picker.locator("a[data-release-switch]")
            destination = versions[(i + 1) % len(versions)].with_name("index.html").resolve().as_uri()
            target = next(option for option in options.all()
                          if option.evaluate("a => a.href") == destination)
            if i == 0:
                # Reproduce the intermediate focus event even on engines that
                # do not emit it naturally when tapping a version link.
                target.evaluate("""a => a.addEventListener('pointerdown', () => {
                  document.body.dispatchEvent(new FocusEvent('focusin', {bubbles: true}));
                }, {once: true})""")
            target.tap()
            page.wait_for_url(destination)
            assert page.locator(".release-options a[aria-current=true]").evaluate("a => a.href") == destination
    finally:
        page.close()


def assert_sticky_title(title, width):
    mobile = width < 840
    scroller = title.page.locator(".studio-global-bar" if mobile else ".map-sidebar")
    bounds = scroller.bounding_box()
    sticky_top = bounds["y"] + (bounds["height"] if mobile else 1)
    title.evaluate("""(node, mobile) => {
      const sidebar = node.closest('.map-sidebar');
      const position = node.getBoundingClientRect().top + 80;
      if (mobile) window.scrollBy(0, position);
      else sidebar.scrollTop += position - sidebar.getBoundingClientRect().top;
    }""", mobile)
    assert abs(title.bounding_box()["y"] - sticky_top) <= 1


def assert_gallery_card_navigation(page, file):
    page.goto(file.with_name("index.html").resolve().as_uri()+"?skipTour=1")
    notice = page.locator(".release-notice-close")
    if notice.is_visible():
        notice.click()
    entity_dialog = page.locator('[data-entity-dialog]')
    for key, select in (
        ("playbook-team", "[data-role-gallery] [data-map-role]"),
        ("playbook-enablers", "[data-enabler-gallery] [data-enabler-link]"),
    ):
        dialog = page.locator(f'[data-map-library="{key}"]')
        if not dialog.count():
            continue
        page.locator(f'[data-map-library-open="{key}"]').click()
        is_enabler_drawer = key == "playbook-enablers" and page.locator("[data-map-mascot]").count() > 0
        assert_dialog_geometry(dialog, 850, drawer=is_enabler_drawer)
        origin = dialog.locator(select).first
        origin.click()
        assert_entity_geometry(entity_dialog)
        entity_dialog.locator('[data-entity-close]').click()
        expect(dialog.locator(select).first).to_be_focused()
        dialog.locator('[data-library-close]').click()


def assert_flow_live(page, file):
    page.goto(file.with_name("index.html").resolve().as_uri() + "?skipTour=1")
    link = page.locator(".playbook-flow-management")
    if not link.count():
        return
    dialog = page.locator('[data-map-library="playbook-flow"]')
    before = page.url
    link.click()
    expect(dialog).to_be_visible()
    assert page.url == before
    expect(dialog.get_by_role("link", name="Abrir documentação clássica")).to_be_attached()
    start = dialog.locator("[data-flow-demo-start]")
    if not start.count():
        dialog.locator("[data-library-close]").click()
        return
    expect(page.locator("[data-flow-layer]")).to_be_hidden()
    start.click()
    expect(dialog).to_be_hidden()
    layer = page.locator("[data-flow-layer]")
    dock = page.locator("[data-flow-dock]")
    expect(dock).to_be_visible()
    data = layer.evaluate("(e) => JSON.parse(e.dataset.flowData)")
    # Segmented level filtering preserves the individual, ordered columns.
    first_level = data['boards'][0]['level']
    level_button = dock.locator(f'[data-flow-level-value="{first_level}"]')
    level_button.click()
    expect(level_button).to_have_attribute('aria-pressed', 'true')
    expect(dock.locator('[data-board-columns]')).to_have_count(sum(b['level'] == first_level for b in data['boards']))
    dock.locator('[data-flow-level-value=""]').click()
    # The toolbar reflows instead of clipping any of its visible controls.
    page.wait_for_function("""() => {
        const e = document.querySelector('[data-map-controls]');
        const box = e.getBoundingClientRect();
        const viewport = e.parentElement.querySelector('.map-viewport').getBoundingClientRect();
        return box.bottom <= viewport.bottom + 1 && box.right <= viewport.right + 1 &&
        [...e.children].filter(c => getComputedStyle(c).display !== 'none').every(c => {
            const r = c.getBoundingClientRect();
            return r.top >= box.top - 1 && r.bottom <= box.bottom + 1 &&
                   r.left >= box.left - 1 && r.right <= box.right + 1;
        });
    }""")
    # Verify every frame against its canonical board mapping and on-map status.
    for i, frame in enumerate(data["frames"]):
        expect(layer.locator("[data-ticket]")).to_have_count(len(frame["tickets"]))
        assert dock.locator('[data-flow-progress]').evaluate('(e) => e.value') == i + 1
        assert dock.locator('[data-flow-board]').evaluate('(e) => e.scrollWidth <= e.clientWidth + 1')
        for board in data['boards']:
            lane = dock.locator(f'[data-board-columns="{board["id"]}"]')
            columns = lane.evaluate("e => [...e.children].map(c => [c.dataset.column, c.classList.contains('is-empty'), c.getBoundingClientRect().width])")
            assert [c[0] for c in columns] == [c['id'] for c in board['columns']]
            for ident, empty, width in columns:
                count = sum(t['board'] == board['id'] and t['column'] == ident for t in frame['tickets'])
                assert empty == (count == 0)
                assert width <= (170.5 if count else 106.5)
        for ticket in frame["tickets"]:
            ident = ticket["id"]
            badge = layer.locator(f'[data-ticket="{ident}"] .flow-live-status-badge')
            expect(badge).to_have_text(ticket["status"])
            expect(badge).to_have_attribute("data-tone", re.compile(r"^(open|ready|active|review|closed|cancelled|neutral)$"))
            if ticket["status"].lower() in ("fechado", "fechada"):
                expect(badge).to_have_attribute("data-tone", "closed")
            elif ticket["status"].lower() in ("aberto", "aberta"):
                expect(badge).to_have_attribute("data-tone", "open")
            if ticket["column"]:
                expect(dock.locator(f'[data-column="{ticket["column"]}"] [data-ticket="{ident}"]')).to_contain_text(ticket["status"])
            else:
                expect(dock.locator(f'[data-flow-board] [data-ticket="{ident}"]')).to_have_count(0)
        expect(dock.locator("[data-flow-board] [data-ticket]")).to_have_count(sum(bool(t["column"]) for t in frame["tickets"]))
        if i + 1 < len(data["frames"]):
            dock.locator("[data-flow-next]").click()
    dock.locator("[data-flow-reset]").click()
    expect(layer.locator("[data-ticket]")).to_have_count(len(data["frames"][0]["tickets"]))
    dock.locator("[data-flow-hide]").click()
    expect(layer).to_be_hidden()
    expect(page.locator("[data-flow-toggle]")).to_have_attribute("aria-pressed", "false")


def assert_process_onboarding(page, file, theme, width, engine):
    """Exercise the current reader with real animations, forward/back and dismissal."""
    page.goto(file.with_name("index.html").resolve().as_uri() + "?skipTour=1")
    role = page.locator('.map-sidebar [data-map-library-open="playbook-team"]')
    nav = page.locator('.map-sidebar [data-map-library-open="playbook-flow"]')
    dock = page.locator('[data-flow-dock]')
    help_button = page.locator('[data-process-tour]')
    tour = page.locator('#guidedTour')
    captures = os.getenv("PROCESS_BADGE_SCREENSHOTS")

    def assert_spot(target, selector, name):
        # Verify the spotlight after the layout has settled, not merely that
        # the target is present or that the overlay has a nonzero size.
        expect(target).to_be_visible()
        page.wait_for_function("""selector => {
            const target = document.querySelector(selector).getBoundingClientRect();
            const spot = document.querySelector('.tour-spot');
            const r = spot.getBoundingClientRect();
            const x = (Math.max(4, target.left) + Math.min(innerWidth-4, target.right))/2;
            const y = (Math.max(4, target.top) + Math.min(innerHeight-4, target.bottom))/2;
            return !spot.hidden && r.width > 1 && r.height > 1 &&
                x >= r.left && x <= r.right && y >= r.top && y <= r.bottom &&
                Math.abs(r.left - Math.max(4, target.left-5)) <= 7 &&
                Math.abs(r.right - Math.min(innerWidth-4, target.right+5)) <= 7 &&
                Math.abs(r.top - Math.max(4, target.top-5)) <= 7 &&
                Math.abs(r.bottom - Math.min(innerHeight-4, target.bottom+5)) <= 7;
        }""", arg=selector)
        if captures:
            folder = Path(captures)
            folder.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(folder / f"onboarding-{name}-{engine}-{theme}-{width}.png"),
                            animations="disabled")

    if dock.count():
        # Enter the tour with a nondefault flow state to catch a reset on exit.
        page.locator('[data-flow-toggle]').click()
        dock.locator('[data-flow-next]').click()
        dock.locator('[data-flow-board-toggle]').click()
        filter_button = dock.locator('[data-flow-level-value]:not([data-flow-level-value=""])').first
        filter_button.click()
        saved_cursor = dock.locator('[data-flow-progress]').evaluate("e => e.value")
        saved_filter = filter_button.get_attribute('data-flow-level-value')
        page.locator('[data-flow-hide]').click()
    before, history = page.url, page.evaluate("history.length")
    help_button.click()
    expect(tour).to_be_visible()
    titles = []
    while tour.is_visible():
        title = page.locator('#tourTitle').inner_text()
        titles.append(title)
        if title == 'Conheça os papéis':
            assert_spot(role, '.map-sidebar [data-map-library-open="playbook-team"]', 'papeis')
            page.set_viewport_size({"width": width-20, "height": 840})
            assert_spot(role, '.map-sidebar [data-map-library-open="playbook-team"]', 'papeis-resize')
            page.set_viewport_size({"width": width, "height": 880})
        elif title == 'Conheça a Gestão de Fluxo':
            expect(dock.locator('[data-flow-board]')).to_be_visible()
            expect(dock.locator('[data-flow-board] [data-ticket]').first).to_be_visible()
            assert_spot(dock, '[data-flow-dock]', 'fluxo')
        elif title == 'Acesse a Gestão de Fluxo':
            expect(dock).to_be_hidden()
            assert_spot(nav, '.map-sidebar [data-map-library-open="playbook-flow"]', 'navegacao-fluxo')
            if dock.count():
                page.locator('#tourPrev').click()
                expect(dock).to_be_visible()
                page.locator('#tourNext').click()
                expect(dock).to_be_hidden()
        page.locator('#tourNext').click()
    assert 'Conheça os papéis' in titles
    if nav.count():
        assert 'Acesse a Gestão de Fluxo' in titles
    if dock.count():
        assert titles.index('Acesse a Gestão de Fluxo') == titles.index('Conheça a Gestão de Fluxo') + 1
        expect(dock).to_be_hidden()
        page.locator('[data-flow-toggle]').click()
        expect(dock.locator('[data-flow-board]')).to_be_visible()
        assert dock.locator('[data-flow-progress]').evaluate("e => e.value") == saved_cursor
        expect(dock.locator(f'[data-flow-level-value="{saved_filter}"]')).to_have_attribute('aria-pressed','true')
        # Cancellation from the preview must restore an already open simulation.
        help_button.click()
        page.keyboard.press('Escape')
        expect(dock).to_be_visible()
        assert dock.locator('[data-flow-progress]').evaluate("e => e.value") == saved_cursor
        dock.locator('[data-flow-hide]').click()
    else:
        assert 'Conheça a Gestão de Fluxo' not in titles
    assert page.url == before and page.evaluate("history.length") == history
    expect(tour).to_be_hidden()


def assert_semantic_changelog(page):
    """Verify semantic changelog expansion, filters, before/after and arbitrary comparison."""
    page.locator("[data-cl-history]").wait_for(state="visible")
    assert not page.locator(".cl-technical[open]").count()
    first_detail = page.locator(".cl-release-details").first
    if first_detail.count():
        first_detail.locator('[data-cl-scope][data-cl-bound="1"]').wait_for(state="attached")
        first_detail.locator("> summary").click()
        assert first_detail.locator("[data-cl-controls]").is_visible()
        total = first_detail.locator("[data-cl-item]").count()
        assert total > 0
        first_detail.locator('[data-cl-status="added"]').click()
        assert first_detail.locator('[data-cl-status="added"]').get_attribute("aria-pressed") == "true"
        first_detail.locator('[data-cl-status="all"]').click()
        assert first_detail.locator("[data-cl-item]:visible").count() == total
        changed_diff = first_detail.locator('.cl-item--changed .cl-item-diff > summary').first
        if changed_diff.count():
            changed_diff.click()
            assert first_detail.locator(".cl-pane--before").first.is_visible()
            assert first_detail.locator(".cl-pane--after").first.is_visible()
        sw, iw = page.evaluate("[document.documentElement.scrollWidth, innerWidth]")
        assert sw <= iw + 1, f"changelog detail overflow {sw} > {iw} at {page.url}"
        first_detail.locator("> summary").click()
    compare_form = page.locator("[data-cl-compare-form]")
    if compare_form.count():
        opts = compare_form.locator('select[name="de"] option').evaluate_all("(nodes) => nodes.map(n => n.value)")
        if len(opts) >= 2:
            compare_form.locator('select[name="de"]').select_option(opts[-1])
            compare_form.locator('select[name="para"]').select_option(opts[0])
            compare_form.locator('button[type="submit"]').click()
            custom = page.locator("[data-cl-custom-result]")
            custom.locator("[data-cl-scope]").wait_for(state="visible", timeout=5000)
            assert custom.locator("[data-cl-item]").count() > 0
            sw, iw = page.evaluate("[document.documentElement.scrollWidth, innerWidth]")
            assert sw <= iw + 1, f"changelog custom overflow {sw} > {iw} at {page.url}"
            custom.locator("[data-cl-close-custom]").click()
            assert custom.is_hidden()


def verify(site, engine='both', selected_theme=None, current_only=False, desktop_only=False):
    if desktop_only and (engine != 'chromium' or selected_theme != 'light' or not current_only):
        raise ValueError('Desktop-only requires Chromium, light theme and current revision')
    themes = (selected_theme,) if selected_theme else ('light', 'dark')
    with sync_playwright() as pw:
        journeys = sorted((site/"journeys").glob("*.html"))
        versions = sorted((site/"processes").glob("*/*/historico.html"))
        assert versions
        selected_versions = versions
        if current_only:
            registry = json.loads(Path("process-content/releases.json").read_text(encoding="utf-8"))
            current = site / "processes" / registry["processId"].lower() / registry["currentVersion"] / "historico.html"
            assert current in versions, "Revisão vigente ausente na publicação"
            selected_versions = [current]
        if engine in ('both', 'chromium'):
            browser = pw.chromium.launch()
            if not current_only and len(versions) > 1:
                verify_bmad(browser, site, themes)
            for theme in themes:
                if not current_only and len(versions) > 1:
                    assert_release_picker_touch(browser, versions, theme)
                for width in ((1440,) if desktop_only else (320,768,1440)):
                    context = browser.new_context(viewport={"width":width,"height":880},
                                                  color_scheme=theme,reduced_motion="reduce")
                    page = context.new_page()
                    errors = []
                    page.on("pageerror",lambda exc: errors.append(str(exc)))
                    for file in journeys:
                        page.goto(file.resolve().as_uri()+"?skipTour=1")
                        page.wait_for_selector("#journey")
                        assert page.locator("html").get_attribute("data-sg-theme")==theme
                        assert page.locator(".journey-card").count()==len(journeys)
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (file,width)
                    for file in selected_versions:
                        page.goto(file.with_name("index.html").resolve().as_uri()+"?skipTour=1")
                        notice = page.locator(".release-notice-close")
                        if notice.is_visible():
                            notice.click()
                        nav = page.locator(".playbook-panel-header .release-nav")
                        assert nav.is_visible()
                        assert page.locator("html").get_attribute("data-sg-theme")==theme
                        if len(versions)>1:
                            assert_release_picker(page, len(versions))
                        assert_search_and_activity_icons(page)
                        assert_macro_hierarchy(page, file.parent.name)
                        assert_role_hierarchy(page)
                        assert_other_dialog_sizes(page)
                        assert_diffuse_labels(page, theme)
                        if page.locator(".execution-group").count():
                            assert_execution_labels(page)
                            assert_feather_pixels(page, theme)
                            # Typed graph: the overview keeps only aggregated enablement;
                            # station focus exposes the individual semantic relationships.
                            assert page.locator('.map-edge[data-from="S"][data-to="execucao"]').count() == 1
                            assert page.locator('.map-edge[data-from="execucao"][data-to="versao"]').count() == 1
                            station_ids = page.locator(".map-station").evaluate_all(
                                "(nodes) => nodes.map(n => n.dataset.station)")
                            for station in station_ids:
                                page.locator(f'.playbook-phases [data-map-select="{station}"]').click()
                                panel = page.locator(f'[data-station-detail="{station}"]')
                                assert panel.is_visible(), (station, width, theme)
                                assert panel.locator(".phase-options [data-relation-other]").count() > 0
                                assert not panel.locator(".execution-relations").count()
                                assert page.locator(f'.map-station[data-station="{station}"]').get_attribute("aria-current") == "true"
                                selected_label = page.locator(f'.map-station[data-station="{station}"] .station-label')
                                active_halo = selected_label.evaluate(
                                    "(node) => getComputedStyle(node).getPropertyValue('--station-halo')")
                                assert ("80 255 214" if theme == "dark" else "65 145 133") in active_halo, active_halo
                                page.get_by_role("button", name="Voltar ao índice").click()
                            assert not page.locator(".map-station[aria-current]").count()
                            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (file,width)
                        nav.locator("summary").click()
                        nav.get_by_text("Histórico de versões").click()
                        page.wait_for_url("**/historico.html#*")
                        assert page.locator(".release-card").count()==len(versions)
                        assert_semantic_changelog(page)
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                    assert not errors, errors
                    context.close()
                    print(theme,width,len(journeys),len(versions),flush=True)
            for theme in themes:
                for width in ((1440,) if desktop_only else (390, 1440)):
                    page = browser.new_page(viewport={"width":width,"height":880}, color_scheme=theme, reduced_motion="no-preference")
                    assert_focused_motion(page, selected_versions[-1], width)
                    page.set_viewport_size({"width": width, "height": 880})
                    assert_gallery_card_navigation(page, selected_versions[-1])
                    assert_flow_live(page, selected_versions[-1])
                    assert_process_onboarding(page, selected_versions[-1], theme, width, browser.browser_type.name)
                    page.close()
            browser.close()
            # Safari uses WebKit: verify the reported regression specifically there.

        if engine in ('both', 'webkit'):
            browser = pw.webkit.launch()
            if not current_only and len(versions) > 1:
                verify_bmad(browser, site, themes)
            for theme in themes:
                if not current_only and len(versions) > 1:
                    assert_release_picker_touch(browser, versions, theme)
                for width in (320, 390, 1440):
                    page = browser.new_page(viewport={"width":width, "height":880},
                                            color_scheme=theme, reduced_motion="reduce")
                    for file in selected_versions:
                        page.goto(file.with_name("index.html").resolve().as_uri()+"?skipTour=1")
                        notice = page.locator(".release-notice-close")
                        if notice.is_visible():
                            notice.click()
                        assert_search_and_activity_icons(page)
                        assert_macro_hierarchy(page, file.parent.name)
                        assert_role_hierarchy(page)
                        assert_other_dialog_sizes(page)
                        assert_diffuse_labels(page, theme)
                        if page.locator(".map-world--execution").count():
                            assert_execution_labels(page)
                            assert_feather_pixels(page, theme)
                            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                    page.close()
                    print("webkit", theme, width, len(versions), flush=True)
                for width in ((1440,) if desktop_only else (390, 1440)):
                    page = browser.new_page(viewport={"width":width,"height":880}, color_scheme=theme, reduced_motion="no-preference")
                    assert_focused_motion(page, selected_versions[-1], width)
                    page.set_viewport_size({"width": width, "height": 880})
                    assert_gallery_card_navigation(page, selected_versions[-1])
                    assert_flow_live(page, selected_versions[-1])
                    assert_process_onboarding(page, selected_versions[-1], theme, width, browser.browser_type.name)
                    page.close()
            browser.close()


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('site', type=Path)
    parser.add_argument('--engine', choices=('both', 'chromium', 'webkit'), default='both')
    parser.add_argument('--theme', choices=('light', 'dark'))
    parser.add_argument('--current-only', action='store_true')
    parser.add_argument('--desktop-only', action='store_true')
    parser.add_argument('--historical-bmad-only', action='store_true')
    args = parser.parse_args()
    faulthandler.dump_traceback_later(60, repeat=True)
    try:
        if args.historical_bmad_only:
            with sync_playwright() as pw:
                for engine in ("chromium", "webkit"):
                    with getattr(pw, engine).launch() as browser:
                        verify_bmad(browser, args.site.resolve(), ("light", "dark"))
        else:
            verify(args.site.resolve(), args.engine, args.theme, args.current_only, args.desktop_only)
    finally:
        faulthandler.cancel_dump_traceback_later()


