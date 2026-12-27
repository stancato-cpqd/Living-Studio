"""Compile and render the published Journey Studio catalog."""
import base64
from html import escape
import json
from pathlib import Path, PurePosixPath
from posixpath import relpath
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from engine.compiler import COMPILER_REVISIONS, prepare_compiler, selected_shared_characters
from engine.prerendered import apply_visual_package
from tools.studio_navigation import favicon_link, studio_header, theme_button, tour_button
from tools.journey_player.process_links import decorate_scene_links, resolve_scene_links, sidecar_path, read_scene_links
from tools.journey_player.flow_validation import validate_jira_flow

ROOT = Path(__file__).resolve().parents[2]
PLAYER_PRESENTATION = Path(__file__).resolve().parent
DESIGN_SYSTEM = ROOT / "design-system"
CHARACTER_LIBRARY = ROOT / "assets/v2"
MAX_PACKAGE_BYTES = 2 * 1024 * 1024

# Catalog copy and art direction are independent of the journey event contract.
FEATURED_CARDS = {
    "planejamento-pessoas-importado": (
        "Planejamento de Pessoas",
        "Investigue conflitos de alocação antes de comprometer a equipe com novos projetos.",
        "discovery",
        "violet",
    ),
    "antifraude-ownership-demo": (
        "Desenvolver Software · Antifraude",
        "Acompanhe uma ideia para reduzir falsos positivos, do discovery à entrega.",
        "implementation",
        "teal",
    ),
}


EXPERIMENTAL_JOURNEYS = {"piloto-visual-arquitetura", "jatai-autosservico-cap01-piloto", "piloto-narrador"}


def compiler_revision(path):
    with path.open("rb") as package:
        raw = package.read(MAX_PACKAGE_BYTES + 1)
    if len(raw) > MAX_PACKAGE_BYTES:
        raise ValueError("Pacote excede 2 MiB")
    data = json.loads(raw)
    if not isinstance(data, dict) or not isinstance(data.get("scenario"), dict):
        raise ValueError("Pacote sem objeto scenario")
    scenario = data["scenario"]
    package_format = data.get("format")
    schema = scenario.get("schemaVersion")
    contract = scenario.get("contractVersion")
    if not isinstance(package_format, str) or type(schema) is not int or not isinstance(contract, str):
        raise ValueError("Informe format, schemaVersion inteiro e contractVersion")
    key = (package_format, schema, contract)
    if key not in COMPILER_REVISIONS:
        raise ValueError(f"Contrato não suportado: {package_format}, schema {schema}, contrato {contract}")
    return data, COMPILER_REVISIONS[key]


def compile_journey(path, workspace, flow=None):
    data, selection = compiler_revision(path)
    compiler = prepare_compiler(selection, workspace, selected_shared_characters(data["scenario"]))
    with TemporaryDirectory(dir=workspace) as temp:
        work = Path(temp)
        report = work / "validation.json"
        preview = work / "preview.html"
        # The pinned author CLI detects packages by the .journey.json suffix.
        # Adapt the folder format at this boundary, not inside the compiler.
        compiler_input = path.resolve()
        if flow is not None:
            from tools.journey_player.flow_profile import install_replay_profile
            ref = install_replay_profile(compiler, flow)
            options = data.get("options", {})
            if options.get("workflow") not in (None, ref):
                raise ValueError("Jornada FLSA não pode substituir o workflow da revisão vinculada")
            compiler_input = work / "input.journey.json"
            compiler_input.write_text(json.dumps({**data, "options": {**options, "workflow": ref}},
                                                ensure_ascii=False), encoding="utf-8")
        elif path.name == "journey.json":
            compiler_input = work / "input.journey.json"
            compiler_input.write_bytes(path.read_bytes())
        result = subprocess.run(
            [sys.executable, str(compiler), str(compiler_input), "--package",
             str(work / "validated.journey.json"), "--report", str(report),
             "--preview", str(preview)],
            capture_output=True, text=True,
        )
        if result.returncode:
            raise ValueError(result.stderr.strip() or result.stdout.strip() or "Falha no compilador")
        return data["scenario"], json.loads(report.read_text(encoding="utf-8")), preview.read_bytes()


def apply_journey_header(page, scenario):
    """Render editorial metadata instead of the legacy fixed process heading."""
    legacy = ('<div class="eyebrow">LIVING STUDIO <span class="version">V2.0</span></div>'
              '<h1 id="processTitle">Desenvolver Software</h1>'
              '<div class="sub"><span id="scenarioTitle"></span> <span>·</span> Jornada demonstrativa AI-Assisted</div>').encode("utf-8")
    title = escape(scenario["title"])
    description = (scenario.get("description") or "").strip()
    heading = (
        f'<h1 id="processTitle"><button type="button" id="journeySwitch" '
        'aria-haspopup="dialog" aria-controls="journeySelector" aria-expanded="false" '
        'title="Trocar jornada"><span id="scenarioTitle">' + title + '</span>'
        '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>'
        '</button></h1>'
    )
    if description:
        heading += f'<p class="sub journey-description" id="journeyDescription">{escape(description)}</p>'
    # Keep both legacy DOM IDs, but do not let terminology overwrite the title.
    replacements = (
        (legacy, heading.encode("utf-8")),
        (b"$('processTitle').textContent=T.processTitle||'Desenvolver Software';", b""),
        (b"<title>Soft Glass \xc2\xb7 Experience Kit v2.0</title>",
         f"<title>Living Studio · {title}</title>".encode("utf-8")),
        (b"document.title='Soft Glass \xc2\xb7 '+sc.title;", "document.title='Living Studio · '+sc.title;".encode("utf-8")),
    )
    for old, new in replacements:
        if page.count(old) != 1:
            raise ValueError("O player não possui o ponto de integração do cabeçalho esperado")
        page = page.replace(old, new, 1)
    return page


def apply_studio_views(page):
    playback_controls = '''<details id="playbackControls" class="playback-controls">
<summary aria-label="Opções de reprodução" title="Opções de reprodução"><svg aria-hidden="true" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M4 7h16M4 17h16M9 4v6m6 4v6"/></svg></summary>
<div class="playback-options"><label><input type="checkbox" id="autoAdvance" autocomplete="off"> Avançar automaticamente</label>
<label>Velocidade <select id="settingsSpeed"><option value="0.5">0,5×</option><option value="1">1×</option><option value="2">2×</option><option value="4">4×</option></select></label>
<label><input type="checkbox" id="soundEnabled"> Tocar sons</label></div></details>'''
    flow_button = '<button type="button" class="rail-btn" id="openFlow" title="Fluxo de trabalho" aria-label="Fluxo de trabalho"><svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9 4v16m6-16v16"/></svg></button>'
    metrics_icon = '<svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M4 4v16h16M8 16v-3m5 3V9m5 7V5"/></svg>'
    for old, new in (
        (b'<button class="rail-btn" id="openMetrics"', flow_button.encode() + b'<button class="rail-btn" id="openMetrics"'),
        ('aria-label="Indicadores">▥</button>'.encode(), b'aria-label="Indicadores">' + metrics_icon.encode() + b'</button>'),
        (b'<section class="board-panel panel">', b'<section class="board-panel panel studio-secondary" hidden>'),
        ('<section class="metrics-panel panel" aria-label="Indicadores da jornada">'.encode(),
         '<section class="metrics-panel panel studio-secondary" aria-label="Indicadores da simulação" hidden>'.encode()),
        ('<h2>Indicadores da jornada</h2><span class="sub">Evolução a partir dos eventos</span>'.encode(),
         '<h2>Indicadores da simulação</h2><span class="sub">Resultados acumulados até a cena atual. Selecione um indicador para ver sua evolução.</span>'.encode()),
        ('<button class="pill" id="metricsExpand">Explorar indicadores ↗</button>'.encode(), b''),
        (b'id="metricImpact" aria-live="polite"></p></section>', b'id="metricImpact" aria-live="polite"></p><div id="simulationMetricsDetails"></div></section>'),
        (b'</button></div><span class="step" id="beatCount"', b'</button>' + playback_controls.encode() + b'</div><span class="step" id="beatCount"'),
        (b"$('metricsExpand').onclick=showMetrics;", b''),
        (b"$('drawer').close();seekBeat(DATA.beatDimensions", b"showStudioView('scene');seekBeat(DATA.beatDimensions"),
        ("openDialog('Indicadores da simulação',".encode(), b'showSimulationMetrics('),
        ("openDialog(summary?'Resultados da jornada':'Indicadores da simulação',".encode(),
         "(summary?html=>openDialog('Resultados da jornada',html):showSimulationMetrics)(".encode()),
        (b'if(e.code===\'Space\')', b"if(document.querySelector('.middle').hidden)return;if(e.code==='Space')"),
        (b'clock.setRate(v);', b"clock.setRate(v);$('settingsSpeed').value=String(v);"),
        (b"const fallback=P.layout?.initialView||'plan';", b"const fallback='kanban';"),
        (b"$('viewPlan').onclick=()=>setWorkView('plan');$('viewKanban').onclick=()=>setWorkView('kanban');",
         b"$('viewPlan').onclick=()=>chooseWorkView('plan');$('viewKanban').onclick=()=>chooseWorkView('kanban');"),
        (b";const saved=localStorage.getItem('sg.reduced');if(saved!==null)reduced=saved==='true';", b';'),
        (b"try{const v=localStorage.getItem('sg.audio.volume');if(v!==null)sound.setVolume(+v);}catch{};", b''),
        (b"const sound=new SGSound.SoundSystem({onError:()=>{ $('soundSettings').title='Configura\xc3\xa7\xc3\xb5es \xc2\xb7 \xc3\xa1udio indispon\xc3\xadvel'; }});",
         b'const sound=new SGSound.SoundSystem();'),
        (b"$('soundSettings').onclick=showSound;", b"$('soundSettings').onclick=()=>{if(clock.playing)clock.pause();SGTheme.open();};"),
        (b'paintSound();clock.draw();', b'clock.draw();'),
    ):
        if page.count(old) != 1:
            raise ValueError(f"Ponto de integração das telas do player ausente: {old[:60]!r}")
        page = page.replace(old, new, 1)
    for name in (b'paintSound', b'showSound'):
        page, count = re.subn(rb'function ' + name + rb'\(\)\{[^\r\n]*\}\r?\n', b'', page)
        if count != 1:
            raise ValueError("Ponto de integração do menu de reprodução ausente")
    return page


def apply_player_presentation(page, scenario):
    page = apply_journey_header(page, scenario)
    # This site-level enhancement leaves the pinned contract compiler and its
    # standalone output intact. Check the integration point before decorating.
    mount = b"const tour=SGOnboarding.mount("
    head = b"</head>"
    if page.count(mount) != 1 or page.count(head) != 1:
        raise ValueError("O player do contrato não possui os pontos de integração esperados")
    # Replace only the legacy tour in the published HTML; snapshots stay immutable.
    legacy_tour = rb"/\* Guided onboarding: presentation-only; never seeks or applies business events\. \*/.*?root\.SGOnboarding=\{mount,steps\};\}\)\(globalThis\);"
    shared_tour = (DESIGN_SYSTEM / "onboarding.js").read_bytes() + b"\n" + (PLAYER_PRESENTATION / "journey-onboarding.js").read_bytes()
    page, count = re.subn(legacy_tour, lambda _: shared_tour, page, flags=re.S)
    if count != 1:
        raise ValueError("Ponto de integração do onboarding versionado ausente")
    styles = (PLAYER_PRESENTATION / "conversation.css").read_bytes() + b"\n" + (DESIGN_SYSTEM / "themes.css").read_bytes() + b"\n" + (DESIGN_SYSTEM / "player.css").read_bytes()
    styles += b"\n" + (PLAYER_PRESENTATION / "scene_jira.css").read_bytes()
    styles += b"\n" + (DESIGN_SYSTEM / "journey_selector.css").read_bytes()
    styles += b"\n" + (DESIGN_SYSTEM / "onboarding.css").read_bytes()
    script = (PLAYER_PRESENTATION / "conversation.js").read_bytes()
    script += b"\n" + (PLAYER_PRESENTATION / "scene_jira.js").read_bytes()
    script += b"\n" + (PLAYER_PRESENTATION / "timeline_changes.js").read_bytes()
    script += b"\n" + (PLAYER_PRESENTATION / "studio_views.js").read_bytes()
    script += b"\n" + (PLAYER_PRESENTATION / "journey_selector.js").read_bytes()
    # Both supported compilers expose the same render/commit boundary.
    jira_render = b"const ac=Object.keys(currentState.artifacts).length;"
    if page.count(jira_render) != 1:
        raise ValueError("O player não possui o ponto de integração dos eventos Jira")
    page = page.replace(jira_render, b"renderSceneJira(i,f,t,inIntro,reduced);" + jira_render, 1)
    for old, new in (
        (b'${esc(a.icon)}</span>', b'${actionEntityIcon(a)}</span>'),
        (b'<span class="action-symbol" aria-hidden="true">+</span>',
         b'<span class="action-symbol" aria-hidden="true">${entityIcon("jira")}</span>'),
    ):
        if page.count(old) != 1:
            raise ValueError("O player não possui o ponto de integração dos ícones dos badges")
        page = page.replace(old, new, 1)
    setup = script + (
        b"\nmountFloatingConversation($('stage'), document.querySelector('.chat'), SGOnboarding.steps);\n" +
        b"mountJourneySelector(() => { if (clock.playing) clock.pause(); });\n" +
        "SGOnboarding.steps.push(['#journeySwitch', 'Trocar jornada', 'Clique no título da jornada para pesquisar e escolher outra jornada.']);\n".encode("utf-8") +
        b"mountTimelineChanges(seekWrap);\n" +
        b"mountStudioViews(SGOnboarding.steps);\n" +
        b"if (!inIntro) layoutSpeech(currentBeat);\n"
    )
    # Keep the published speech controls responsive during manual and automatic playback.
    advance = b"""function advanceSpeech(){
 const frame=frames[currentFrame];
 if(!frame.plan)return;
 unlockSound();
 if(N.visible(frame.plan,clock.time-frame.start,reduced)<frame.plan.chars.length){
  clock.pause();
  clock.seek(frame.start+frame.plan.exitStart);
 }else if(currentFrame<frames.length-1){
  playManualFrame(currentFrame+1);
 }
}
"""
    playback = b"""const autoAdvance = $('autoAdvance');
autoAdvance.checked = false;
function currentSceneEnd(){
 const frame = frames[currentFrame];
 return frame.start + (frame.plan ? frame.plan.exitStart : frame.ms - 1);
}
$('play').onclick = () => {
 if(clock.playing){clock.pause();return;}
 unlockSound();
 if(!autoAdvance.checked && !frames[currentFrame].notice?.requireAcknowledgement){
  const end = currentSceneEnd();
  if(clock.time >= end) clock.seek(frames[currentFrame].start);
  manualTarget = end;
 }
 clock.play();
};
autoAdvance.addEventListener('change', () => {
 if(!clock.playing) return;
 if(autoAdvance.checked){manualTarget = null;return;}
 const end = currentSceneEnd();
 if(clock.time >= end) clock.pause();
 else manualTarget = end;
});
"""
    for old, new in (
        (rb"function advanceSpeech\(\)\{[^\r\n]*\}\r?\n", advance),
        (rb"\$\('revealSpeech'\)\.hidden=clock\.playing&&\(reduced\|\|n===plan\.chars\.length\);",
         b"$('revealSpeech').hidden=false;"),
        (rb"if\(clock\.playing&&manualTarget!==null\)return;if\(!clock\.playing&&frames\[currentFrame\]\.kind==='dialogue'\)",
         b"if(frames[currentFrame].kind==='dialogue')"),
        (rb"\$\('play'\)\.onclick=\(\)=>\{if\(clock\.playing\)clock\.pause\(\);else\{unlockSound\(\);clock\.play\(\);\}\};", playback),
        (rb"const auto=resumeAfterNotice\|\|\(clock\.playing&&manualTarget===null\);",
         b"const auto=$('autoAdvance').checked&&(resumeAfterNotice||(clock.playing&&manualTarget===null));"),
        (rb"f\.start>this\.time&&f\.start<=target\);",
         b"f.start>this.time&&f.start<=Math.min(target,manualTarget??target));"),
    ):
        page, count = re.subn(old, new, page)
        if count != 1:
            raise ValueError("O player não possui o ponto de integração do controle de fala")
    page = apply_studio_views(page)
    # Update the tour copy for the published player controls.
    for old, new in (
        ("Reproduza, pause, navegue pela timeline, ajuste a velocidade ou acesse diretamente um capítulo.",
         "Use o Play para reproduzir a cena atual. Em Opções de reprodução, ajuste a velocidade ou marque Avançar automaticamente."),
        ("Nas configurações, ajuste os sons, o volume e o movimento reduzido.",
         "O tema fica nas configurações gerais. Ajuste os sons nas opções ao lado dos controles da cena."),
    ):
        page = page.replace(old.encode("utf-8"), new.encode("utf-8"), 1)
    theme = (DESIGN_SYSTEM / "theme.js").read_bytes()
    return page.replace(head, b"<style>" + styles + b"</style><script>" + theme + b"</script>" + head, 1).replace(mount, setup + mount, 1)


def load_character_images(library):
    catalog = json.loads((library / "asset-manifest.json").read_text(encoding="utf-8"))
    return {
        character["id"]: {
            field: "data:image/webp;base64," + base64.b64encode(
                (library / character[field]).read_bytes()
            ).decode("ascii")
            for field in ("avatar", "body")
        }
        for character in catalog["characters"]
    }


def apply_character_images(page, images):
    """Apply the site's character library to the bundled cast."""
    prefix, marker, data = page.partition(b"<script>const DATA=")
    if not marker:
        raise ValueError("O player não possui o catálogo de personagens")
    raw = data.decode("utf-8")
    player, end = json.JSONDecoder().raw_decode(raw)
    for character in player["cast"]:
        character.update(images.get(character["id"], {}))
    encoded = json.dumps(player, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return prefix + marker + encoded.replace("<", "\\u003c").encode("utf-8") + raw[end:].encode("utf-8")


def extract_cover(page, scene=None):
    # Contract 1.0 embeds the resolved scene assets in its standalone player.
    _, marker, data = page.partition(b"<script>const DATA=")
    if not marker:
        return None
    player, _ = json.JSONDecoder().raw_decode(data.decode("utf-8"))
    scene = scene or next((beat["scene"] for beat in player["beatDimensions"]), None)
    image = player["scenes"].get(scene, "")
    mime, _, encoded = image.partition(",")
    extension = {"data:image/webp;base64": "webp", "data:image/png;base64": "png"}.get(mime)
    if extension:
        return extension, base64.b64decode(encoded, validate=True)
    return None



def journey_cards(cards, current_id=None):
    """One card template for the selector and the no-JS entry fallback."""
    items = []
    prefix = "../" if current_id is not None else ""
    for title, description, journey_id, cover_url, theme, source_title, source_description, *edition in sorted(
        cards, key=lambda card: card[0].casefold()
    ):
        image = f'<img class="journey-cover" src="{prefix}{cover_url}" alt="" decoding="async" loading="lazy">' if cover_url else ""
        subtitle = f"<p>{escape(description)}</p>" if description else ""
        badge = '<span class="journey-experimental">Experimental</span>' if journey_id in EXPERIMENTAL_JOURNEYS else ""
        if edition and edition[0]:
            badge += f'<span class="process-edition">Processo v{escape(edition[0])}</span>'
        current = journey_id == current_id
        status = '<span class="journey-current">✓ Jornada atual</span>' if current else '<span class="journey-card-action">Abrir jornada <span aria-hidden="true">→</span></span>'
        current_attr = ' aria-current="page"' if current else ""
        search = escape(" ".join((title, description, source_title, source_description)), quote=True)
        href = f"{journey_id}.html" if current_id is not None else f"journeys/{journey_id}.html"
        items.append(
            f'<li data-journey-search="{search}"><a class="journey-card {theme}" '
            f'data-journey-id="{journey_id}" href="{href}"{current_attr}>{image}'
            f'<div class="journey-card-content">{badge}<h3>{escape(title)}</h3>{subtitle}{status}</div></a></li>'
        )
    return '<ul class="journey-cards">' + "\n".join(items) + "</ul>"


def apply_journey_selector(page, cards, current_id):
    selector = f"""<dialog id="journeySelector" class="journey-selector" aria-labelledby="journeySelectorTitle">
<header class="journey-selector-head"><h2 id="journeySelectorTitle">Escolher jornada</h2>
<form method="dialog"><button class="journey-selector-close" aria-label="Fechar seletor" title="Fechar" autofocus>×</button></form></header>
<div class="journey-search-wrap"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m16 16 4 4"/></svg>
<input id="journeySearch" type="search" placeholder="Pesquisar jornadas..." aria-label="Pesquisar jornadas" autocomplete="off"></div>
<div class="journey-results">{journey_cards(cards, current_id)}<p id="journeySearchEmpty" role="status" hidden>Nenhuma jornada encontrada.</p></div>
</dialog>"""
    marker = b'<dialog id="drawer">'
    if page.count(marker) != 1:
        raise ValueError("O player não possui o ponto de integração do seletor de jornadas")
    return page.replace(marker, selector.encode("utf-8") + marker, 1)


def write_entry(output, cards, *, process_entry=None):
    """The root is a redirect to a player, not a separate catalog screen."""
    theme_css = (DESIGN_SYSTEM / "themes.css").read_text(encoding="utf-8")
    theme_js = (DESIGN_SYSTEM / "theme.js").read_text(encoding="utf-8")
    card_css = (DESIGN_SYSTEM / "journey_selector.css").read_text(encoding="utf-8")
    entry_script = (PLAYER_PRESENTATION / "journey_entry.js").read_text(encoding="utf-8")
    if cards:
        targets = "".join(
            f'<a data-journey-id="{card[2]}" href="journeys/{card[2]}.html" hidden></a>'
            for card in sorted(cards, key=lambda card: card[0].casefold())
        )
        # No intermediate catalog flash or eager cover downloads during redirect.
        body = targets + "<noscript><h1>Living Studio</h1>" + journey_cards(cards) + "</noscript>"
    else:
        body = "<h1>Living Studio</h1><p>Nenhuma jornada publicada.</p>"
    if process_entry is not None:
        link = f'<p><a href="{escape(process_entry.as_posix(), quote=True)}">Processos</a></p>'
        if cards:
            body = body.replace("</noscript>", link + "</noscript>")
        else:
            body += link
    (output / "index.html").write_text(f"""<!doctype html>
<html lang="pt-BR">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Living Studio</title>
{favicon_link(PurePosixPath("index.html"))}
<style>{theme_css}\n{card_css}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--sg-canvas); color:var(--sg-text); font:1rem/1.5 system-ui,sans-serif; }}
main {{ width:min(760px,100% - 32px); margin:2rem auto; }}
</style>
<script>{theme_js}</script>
<main id="journeyEntry">{body}</main>
<script>{entry_script}</script>
</html>
""", encoding="utf-8")


def apply_process_link(page, process_entry):
    head = b"</head>"
    marker = b'<div class="shell">'
    for identifier in (b"soundSettings", b"help"):
        pattern = rb'<button\b[^>]*\bid="' + identifier + rb'"[^>]*>.*?</button>'
        page, count = re.subn(pattern, b"", page, flags=re.S)
        if count != 1:
            raise ValueError("O player não possui um único botão: " + identifier.decode())
    if page.count(marker) != 1 or page.count(head) != 1:
        raise ValueError("O player não possui os pontos de integração da navegação global")
    bar = studio_header(PurePosixPath("journeys/player.html"), process_entry=process_entry,
                        journeys_entry=PurePosixPath("index.html"), active="Jornadas",
                        settings=theme_button("soundSettings"), help_button=tour_button()).encode()
    styles = (DESIGN_SYSTEM / "studio_navigation.css").read_bytes()
    return page.replace(marker, bar + marker, 1).replace(head, b"<style>" + styles + b"</style>" + head, 1)


def build_journeys(source, output, *, process_entry=None, process_reader=None):
    cards = []
    pages = {}
    covers = {}
    scene_links = {}
    flow_reports = {}
    standalone_registry = None
    character_images = load_character_images(CHARACTER_LIBRARY)
    with TemporaryDirectory(prefix="journey-compilers-") as temp:
        workspace = Path(temp)
        journeys = sorted([*source.glob("*.journey.json"), *source.glob("*/journey.json")])
        sidecars = {sidecar_path(journey) for journey in journeys}
        for path in sorted([*source.glob("*.process-links.json"), *source.glob("*/journey.process-links.json")]):
            if path not in sidecars:
                raise ValueError(f"{path}: arquivo de vínculos sem uma jornada correspondente")
        for path in journeys:
            try:
                data, _ = compiler_revision(path)
                scenario = data["scenario"]
                if not isinstance(scenario.get("id"), str) or not re.fullmatch(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", scenario["id"]):
                    raise ValueError("ID inválido para URL")
                links = read_scene_links(sidecar_path(path), scenario)
                reader = None
                if links:
                    if process_reader is None:
                        if standalone_registry is None:
                            from tools.process_studio.releases import Registry
                            standalone_registry = Registry(ROOT / "process-content/releases.json")
                        registry = standalone_registry
                    else:
                        registry = process_reader
                    if hasattr(registry, "readers"):
                        if links["processId"] == registry.identity:
                            reader = registry.readers.get(links["processVersion"])
                            if reader is None:
                                raise ValueError("Revisão vinculada indisponível")
                    else:
                        reader = registry
                # Validate before compilation and use the exact validated
                # catalog to derive the temporary replay profile.
                if process_reader is None:
                    flow_reports[scenario["id"]] = validate_jira_flow(scenario, reader, (links or {}).get("jiraTransitions"))
                else:
                    route = PurePosixPath("journeys", scenario["id"] + ".html")
                    scene_links[scenario["id"]] = resolve_scene_links(sidecar_path(path), scenario, process_reader, route,
                                                                       flow_reports=flow_reports)
                scenario, report, page = compile_journey(path, workspace, getattr(reader, "flow_management", None))
                journey_id = report["id"]
                if not re.fullmatch(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", journey_id):
                    raise ValueError(f"ID inválido para URL: {journey_id}")
                if journey_id in pages:
                    raise ValueError(f"ID duplicado: {journey_id}")
                if process_reader is None:
                    scene_links[journey_id] = []
                if path.name == "journey.json":
                    page = apply_visual_package(page, path.parent, journey_id)
                page = apply_character_images(page, character_images)
                pages[journey_id] = apply_player_presentation(page, scenario)
                title, description, scene, theme = FEATURED_CARDS.get(
                    journey_id, (scenario["title"], scenario.get("description") or "", None, "violet")
                )
                cover = extract_cover(page, scene)
                cover_url = ""
                if cover:
                    extension, image = cover
                    cover_url = f"covers/{journey_id}.{extension}"
                    covers[cover_url] = image
                version = getattr(process_reader, "linked", {}).get(journey_id)
                cards.append((title, description, journey_id, cover_url, theme, scenario["title"], scenario.get("description") or "", version))
            except (OSError, ValueError, subprocess.CalledProcessError) as exc:
                raise SystemExit(f"{path}: {exc}") from exc

    output.mkdir(parents=True)
    (output / "journeys").mkdir()
    # Machine-readable evidence for every journey, including historical and
    # unlinked journeys that must not be presented as FLSA-validated.
    if flow_reports:
        (output / "journeys" / "flsa-validation.json").write_text(
            json.dumps(flow_reports, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for journey_id, page in pages.items():
        page = apply_journey_selector(page, cards, journey_id)
        page = apply_process_link(page, process_entry)
        if scene_links[journey_id]:
            page = decorate_scene_links(page, journey_id, scene_links[journey_id])
            if hasattr(process_reader, "decorate"):
                page = process_reader.decorate(page, journey_id)
        route = PurePosixPath("journeys", f"{journey_id}.html")
        (output / route).write_bytes(page.replace(b"</head>", favicon_link(route).encode() + b"</head>", 1))
    if covers:
        (output / "covers").mkdir()
        for cover_url, image in covers.items():
            (output / cover_url).write_bytes(image)

    return cards
