"""Build the Living Studio catalog with the canonical journey compiler."""
import argparse
import base64
from html import escape
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.compiler import COMPILER_REVISIONS, prepare_compiler
from engine.prerendered import apply_visual_package
PLAYER_PRESENTATION = ROOT / "tools" / "journey_player"
DESIGN_SYSTEM = ROOT / "design-system"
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


EXPERIMENTAL_JOURNEYS = {"piloto-visual-arquitetura", "jatai-autosservico-cap01-piloto"}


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


def compile_journey(path, workspace):
    data, selection = compiler_revision(path)
    compiler = prepare_compiler(selection, workspace)
    with TemporaryDirectory(dir=workspace) as temp:
        work = Path(temp)
        report = work / "validation.json"
        preview = work / "preview.html"
        # The pinned author CLI detects packages by the .journey.json suffix.
        # Adapt the folder format at this boundary, not inside the compiler.
        compiler_input = path.resolve()
        if path.name == "journey.json":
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
    heading = f'<h1 id="processTitle"><span id="scenarioTitle">{title}</span></h1>'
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
    brand = b'<div class="brand" aria-label="Soft Glass">S</div>'
    if page.count(brand) != 1:
        raise ValueError("O player não possui o logotipo esperado")
    page = page.replace(brand, b'<a class="brand catalog-home" id="catalogHome" href="../index.html" aria-label="Voltar &agrave;s jornadas" title="Voltar &agrave;s jornadas">S</a>', 1)
    styles = (PLAYER_PRESENTATION / "conversation.css").read_bytes() + b"\n" + (DESIGN_SYSTEM / "themes.css").read_bytes() + b"\n" + (DESIGN_SYSTEM / "player.css").read_bytes()
    styles += b"\n" + (PLAYER_PRESENTATION / "scene_jira.css").read_bytes()
    script = (PLAYER_PRESENTATION / "conversation.js").read_bytes()
    script += b"\n" + (PLAYER_PRESENTATION / "scene_jira.js").read_bytes()
    script += b"\n" + (PLAYER_PRESENTATION / "timeline_changes.js").read_bytes()
    script += b"\n" + (PLAYER_PRESENTATION / "studio_views.js").read_bytes()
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
        "SGOnboarding.steps.push(['#catalogHome', 'Voltar ao catálogo', 'Clique no S do Studio para voltar à seleção de jornadas.']);\n".encode("utf-8") +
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


def build(source, output):
    cards = []
    pages = {}
    covers = {}
    with TemporaryDirectory(prefix="journey-compilers-") as temp:
        workspace = Path(temp)
        for path in sorted([*source.glob("*.journey.json"), *source.glob("*/journey.json")]):
            try:
                scenario, report, page = compile_journey(path, workspace)
                journey_id = report["id"]
                if not re.fullmatch(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", journey_id):
                    raise ValueError(f"ID inválido para URL: {journey_id}")
                if journey_id in pages:
                    raise ValueError(f"ID duplicado: {journey_id}")
                if path.name == "journey.json":
                    page = apply_visual_package(page, path.parent, journey_id)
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
                cards.append((title, description, journey_id, cover_url, theme))
            except (OSError, ValueError, subprocess.CalledProcessError) as exc:
                raise SystemExit(f"{path}: {exc}") from exc

    output.mkdir(parents=True)
    (output / "journeys").mkdir()
    for journey_id, page in pages.items():
        (output / "journeys" / f"{journey_id}.html").write_bytes(page)
    if covers:
        (output / "covers").mkdir()
        for cover_url, image in covers.items():
            (output / cover_url).write_bytes(image)

    items = []
    for title, description, journey_id, cover_url, theme in sorted(cards, key=lambda card: card[0].casefold()):
        image = f'<img class="cover" src="{cover_url}" alt="" decoding="async">' if cover_url else ""
        subtitle = f"<p>{escape(description)}</p>" if description else ""
        badge = '<span class="experimental">Experimental</span>' if journey_id in EXPERIMENTAL_JOURNEYS else ""
        items.append(
            f'<li><a class="card {theme}" href="journeys/{journey_id}.html">{image}'
            f'<div class="content">{badge}<h2>{escape(title)}</h2>{subtitle}'
            '<span class="action">Abrir jornada <span aria-hidden="true">→</span></span></div></a></li>'
        )
    body = "<ul>" + "\n".join(items) + "</ul>" if items else "<p>Nenhuma jornada publicada.</p>"
    theme_css = (DESIGN_SYSTEM / "themes.css").read_text(encoding="utf-8")
    theme_js = (DESIGN_SYSTEM / "theme.js").read_text(encoding="utf-8")
    (output / "index.html").write_text(f"""<!doctype html>
<html lang="pt-BR">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Living Studio · Jornadas</title>
<style>{theme_css}</style><script>{theme_js}</script>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; color: #211831; background: #f8f5fb; font: 1rem/1.5 system-ui, sans-serif; }}
  main {{ width: min(75rem, 100% - 2rem); margin: clamp(2rem, 7vw, 5rem) auto; }}
  header p {{ margin: 0; color: #5e467c; font-weight: 700; }}
  html[data-sg-theme="dark"] body {{ background:var(--sg-canvas); color:var(--sg-text); }}
  html[data-sg-theme="dark"] header p {{ color:var(--sg-primary); }}
  .catalog-settings {{ float:right; border:1px solid var(--sg-border); border-radius:12px; background:var(--sg-surface); color:var(--sg-text); padding:.6rem; font:inherit; }}
  h1, h2 {{ font-family: Georgia, serif; }}
  h1 {{ margin: .25em 0 .6em; font-size: clamp(2.75rem, 7vw, 4.75rem); line-height: 1; }}
  ul {{ list-style: none; padding: 0; display: grid; gap: 1.25rem;
        grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  .card {{ --ink: #211335; --tint: #4e3271; --accent: #ead8ff;
           position: relative; isolation: isolate; display: grid; align-items: end;
           min-height: 21rem; height: 100%; overflow: hidden; border-radius: 1.5rem;
           background: linear-gradient(145deg, var(--tint), var(--ink)); color: #fff;
           text-decoration: none; box-shadow: 0 .7rem 2rem #25153220; }}
  .teal {{ --ink: #08272c; --tint: #15616a; --accent: #b8f4ec; }}
  .cover, .card::after {{ position: absolute; inset: 0; width: 100%; height: 100%; }}
  .cover {{ object-fit: cover; object-position: 60% center; }}
  .card::after {{ content: ""; background: linear-gradient(90deg, var(--ink), transparent 90%),
                  linear-gradient(0deg, var(--ink), transparent 82%); }}
  .content {{ position: relative; z-index: 1; max-width: 28rem; padding: clamp(1.4rem, 4vw, 2.25rem); }}
  h2 {{ margin: 0; font-size: clamp(1.95rem, 3.5vw, 3.1rem); line-height: 1.03; text-wrap: balance; }}
  .experimental {{ display: inline-block; margin-bottom: .55rem; padding: .2rem .55rem;
                   border-radius: 999px; background: #f5e9ff; color: #35204e; font-size: .85rem; font-weight: 700; }}
  .content p {{ margin: .8rem 0 0; max-width: 31ch; }}
  .action {{ display: inline-block; margin-top: 1.2rem; font-weight: 700; color: var(--accent); }}
  .card:hover .action, .card:focus-visible .action {{ text-decoration: underline; }}
  .card:focus-visible {{ outline: 3px solid #6845aa; outline-offset: 4px; }}
  @media (max-width: 47rem) {{
    ul {{ grid-template-columns: 1fr; }}
    .card {{ min-height: 21rem; }}
    .card::after {{ background: linear-gradient(0deg, var(--ink) 15%, transparent 95%); }}
    .cover {{ object-position: center top; }}
  }}
</style>
<main><header><button class="catalog-settings" id="catalogSettings" aria-label="Configurações">⚙ Configurações</button><p>Living Studio</p><h1>Jornadas</h1></header>{body}</main>
<script>document.getElementById("catalogSettings").onclick=SGTheme.open;</script>
</html>
""", encoding="utf-8")
    (output / ".nojekyll").touch()
    print(f"{len(cards)} jornada(s) compilada(s).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "journeys")
    parser.add_argument("--output", type=Path, required=True, help="Diretório novo para o site")
    args = parser.parse_args()
    if not args.source.is_dir():
        parser.error(f"Pasta de jornadas inexistente: {args.source}")
    if args.output.exists():
        parser.error(f"Escolha uma pasta de saída nova: {args.output}")
    build(args.source, args.output)
