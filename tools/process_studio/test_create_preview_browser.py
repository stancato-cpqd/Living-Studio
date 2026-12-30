"""Exercise the built Create service worker at a non-root deployment path."""
import base64
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
import sys
from pathlib import Path
from threading import Thread
import unittest

from playwright.sync_api import sync_playwright, expect
from tools.process_studio.runtime_create import browser_preview

ROOT = Path(__file__).resolve().parents[2]
PUBLISHED_SITE = None


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


class CreatePreviewBrowserTests(unittest.TestCase):
    def test_private_preview_namespace_and_navigation(self):
        dist = PUBLISHED_SITE / "create" if PUBLISHED_SITE is not None else ROOT / "prototypes/create/dist"
        served = PUBLISHED_SITE.parent if PUBLISHED_SITE is not None else dist.parent
        route = dist.relative_to(served).as_posix()
        fixture = ROOT / "tools/process_studio/fixtures/runtime-create/candidate.zip"
        preview = browser_preview(base64.b64encode(fixture.read_bytes()).decode())
        server = ThreadingHTTPServer(("127.0.0.1", 0),
            partial(Quiet, directory=str(served)))
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            root = f"http://127.0.0.1:{server.server_port}/{route}/"
            with sync_playwright() as pw:
                executable = os.getenv("SMOKE_CHROMIUM_PATH")
                browser = pw.chromium.launch(**({"executable_path": executable} if executable else {}))
                try:
                    for width in ((1440,) if os.getenv("LIVING_STUDIO_DESKTOP_ONLY") == "1" else (390, 1440)):
                        page = browser.new_page(viewport={"width": width, "height": 900}, color_scheme="light")
                        if PUBLISHED_SITE is not None:
                            page.goto(f"http://127.0.0.1:{server.server_port}/{PUBLISHED_SITE.name}/")
                            page.locator("[data-entry-create]").click()
                            expect(page).to_have_url(root)
                        else:
                            page.goto(root)
                        page.add_init_script("localStorage.setItem('living-studio.onboarding.process.v1', 'seen')")
                        # The review is a modal over Create, with real before/after values,
                        # filtering and navigation back to the selected inspector.
                        process_menu = page.locator(".editor-header .command-menu").first.locator("summary")
                        process_menu.click()
                        expect(page.get_by_role("button", name="Carregar processo oficial")).to_be_enabled(timeout=20000)
                        page.get_by_role("button", name="Carregar processo oficial").click()
                        picker = page.get_by_role("dialog", name="Carregar processo oficial")
                        expect(picker.get_by_role("button", name="Desenvolver Software", exact=False)).to_be_visible()
                        picker.get_by_label("Buscar processo").fill("zz-sem-processo")
                        expect(picker.get_by_text("Nenhum processo encontrado.")).to_be_visible()
                        picker.get_by_label("Buscar processo").fill("")
                        picker.get_by_role("button", name="Desenvolver Software", exact=False).click()
                        expect(picker).not_to_be_visible()
                        expect(page.get_by_label("Nível do fluxo")).to_have_value("macro")
                        expect(page.locator(".react-flow__node")).to_have_count(23)
                        expect(page.locator(".react-flow__edge")).to_have_count(24)
                        if screenshots := os.getenv("CREATE_SCREENSHOTS"):
                            Path(screenshots).mkdir(parents=True, exist_ok=True)
                            page.screenshot(path=str(Path(screenshots) / f"create-{width}.png"), full_page=True)
                        if width == 390:
                            page.get_by_role("navigation", name="Área de edição").get_by_role("button", name="Estrutura").click()
                        group = page.locator(".tree-list .tree-group").first
                        disclosure = group.locator(".disclosure-button")
                        expect(disclosure).to_have_attribute("aria-expanded", "false")
                        if width == 1440:
                            self.assertTrue(page.evaluate("document.documentElement.scrollHeight <= innerHeight + 1"))
                            self.assertTrue(page.evaluate("""() => {
                              const panels = [...document.querySelectorAll('.workspace > .panel')];
                              return panels.length === 3 && panels.every(p => p.getBoundingClientRect().height > 400)
                                && Math.max(...panels.map(p => p.getBoundingClientRect().height)) -
                                   Math.min(...panels.map(p => p.getBoundingClientRect().height)) < 2;
                            }"""))
                            expect(page.locator(".editor-header").get_by_role("button", name="Ver alterações (0)")).to_be_visible()
                            expect(page.locator(".view-switch")).to_have_count(0)
                            disclosure.click()
                            expect(group.locator(".tree.child").first).to_be_visible()
                            disclosure.click()
                        disclosure.click()
                        page.locator(".tree-list .tree.child").first.click()
                        inspector = page.locator(".inspector")
                        title = inspector.get_by_label("Nome", exact=True).first
                        original = title.input_value()
                        title.fill("Atividade revisada para homologação")
                        inspector.get_by_role("button", name="Aplicar alteração").click()
                        page.get_by_role("button", name="Ver alterações (1)").click()
                        review = page.get_by_role("dialog", name="Revisão das alterações")
                        expect(review).to_be_visible()
                        if screenshots := os.getenv("CREATE_SCREENSHOTS"):
                            page.screenshot(path=str(Path(screenshots) / f"create-review-{width}.png"), full_page=True)
                        expect(review.locator(".review-before")).to_contain_text(original)
                        expect(review.locator(".review-after")).to_contain_text("Atividade revisada para homologação")
                        review.get_by_role("button", name="Remoções").click()
                        expect(review.get_by_text("Nenhuma alteração encontrada")).to_be_visible()
                        review.get_by_role("button", name="Limpar filtros").click()
                        review.get_by_role("button", name="Abrir no editor").click()
                        expect(review).not_to_be_visible()
                        expect(inspector.get_by_label("Nome", exact=True).first).to_have_value("Atividade revisada para homologação")
                        page.get_by_role("button", name="Desfazer").click()
                        expect(page.get_by_role("button", name="Ver alterações (0)")).to_be_visible()

                        if width == 390:
                            page.get_by_role("navigation", name="Área de edição").get_by_role("button", name="Canvas").click()
                            page.get_by_label("Nível do fluxo").select_option("detail")
                            page.get_by_label("Macroatividade do fluxo").select_option("R")
                            expect(page.locator(".react-flow__node")).to_have_count(5)
                            page.get_by_role("button", name="Voltar ao fluxo macro").click()
                            expect(page.locator(".react-flow__node")).to_have_count(23)

                        if width == 1440:
                            page.locator(".tree-list .tree.child").first.click()
                            inspector.get_by_role("button", name="Excluir atividade", exact=True).click()
                            removal = page.get_by_role("dialog", name="Análise de exclusão")
                            expect(removal.get_by_text("Dependências que precisam ser resolvidas", exact=False)).to_be_visible()
                            expect(removal.get_by_role("button", name="Validar e excluir da minuta")).to_have_count(0)
                            removal.get_by_role("button", name="Cancelar").click()
                            expect(page.get_by_role("button", name="Ver alterações (0)")).to_be_visible()

                        # 7B: create a complete catalog record in one transaction,
                        # associate from its own ficha and prevent dangling deletion.
                        if width == 1440:
                            page.get_by_role("button", name="Catálogos", exact=True).click()
                            guides = page.locator(".catalog-nav details").filter(has=page.get_by_text("Guias e técnicas", exact=False)).first
                            guides.locator("summary").click()
                            guides.get_by_role("button", name="Cadastrar guia").click()
                            inspector.get_by_label("Nome", exact=True).fill("Guia de homologação 7B")
                            inspector.get_by_label("Descrição", exact=True).fill("Resumo da minuta")
                            inspector.get_by_role("textbox", name="Conteúdo", exact=True).fill("## Guia de homologação")
                            inspector.get_by_role("button", name="Salvar cadastro").click()
                            expect(inspector.get_by_role("heading", name="Guia de homologação 7B")).to_be_visible()
                            expect(inspector.get_by_role("textbox", name="Conteúdo", exact=True)).to_have_value("## Guia de homologação")
                            inspector.get_by_label("Associar a atividade ou macroatividade").select_option("D.1")
                            inspector.get_by_role("button", name="Associar", exact=True).click()
                            expect(inspector.get_by_role("heading", name="Onde está associado (1)")).to_be_visible()
                            inspector.get_by_role("button", name="Excluir cadastro").click()
                            expect(page.get_by_role("alert")).to_contain_text("Desassocie")
                            inspector.locator(".association summary").click()
                            inspector.get_by_role("button", name="Desassociar").click()
                            expect(inspector.get_by_role("heading", name="Onde está associado (0)")).to_be_visible()
                            page.once("dialog", lambda dialog: dialog.accept())
                            inspector.get_by_role("button", name="Excluir cadastro").click()
                            expect(inspector.get_by_role("heading", name="Guia de homologação 7B")).not_to_be_visible()

                        if width == 1440:
                            page.get_by_role("button", name="Gestão de fluxo", exact=True).click()
                            area = page.get_by_label("Configuração visual da gestão de fluxo")
                            area.get_by_role("button").filter(has_text="products-fl1").click()
                            expect(page.get_by_label("Colunas do board")).to_be_visible()
                            expect(page.locator(".jira-column-config")).to_have_count(6)
                            page.get_by_role("button", name="Mover Backlog para direita").click()
                            expect(page.locator(".jira-column-config").first).to_contain_text("A Fazer")
                            page.get_by_role("button", name="Desfazer").click()
                            expect(page.locator(".jira-column-config").first).to_contain_text("Backlog")
                            page.locator(".jira-mapping").first.get_by_role("button").click()
                            expect(page.get_by_label("Diagrama de estados e transições")).to_be_visible()
                            page.get_by_role("button", name="Voltar ao processo").click()
                            page.get_by_label("Nível do fluxo").select_option("macro")
                            page.get_by_role("button", name="Nova transição", exact=True).last.click()
                            expect(inspector.get_by_role("heading", name="Nova transição")).to_be_visible()
                            expect(inspector.get_by_label("Origem")).to_be_visible()
                            inspector.get_by_role("button", name="Fechar", exact=True).click()
                            page.locator(".react-flow__node[data-id='discover']").click()
                            inspector.get_by_role("button", name="Ver subatividades", exact=True).click()
                            expect(page.get_by_label("Nível do fluxo")).to_have_value("detail")
                            expect(page.get_by_label("Macroatividade do fluxo")).to_have_value("D")
                            expect(page.locator(".react-flow__node")).to_have_count(4)
                            expect(page.locator(".react-flow__edge")).to_have_count(0)
                            page.get_by_label("Macroatividade do fluxo").select_option("S")
                            expect(page.locator(".react-flow__node")).to_have_count(5)
                            page.get_by_role("button", name="Voltar ao fluxo macro").click()
                            expect(page.get_by_label("Nível do fluxo")).to_have_value("macro")
                            expect(page.locator(".react-flow__node")).to_have_count(23)
                            expect(page.locator(".react-flow__edge")).to_have_count(24)
                            page.locator(".flow-toolbar .command-menu summary").filter(has_text="Mais").click()
                            page.get_by_role("button", name="Notas do fluxo", exact=True).click()
                            expect(inspector.get_by_role("heading", name="BPMN macro — minuta")).to_be_visible()
                            notes = inspector.get_by_role("textbox", name="Notas do BPMN")
                            notes.fill("Nota de homologação 7D")
                            inspector.get_by_role("button", name="Salvar cadastro").click()
                            expect(inspector.get_by_role("textbox", name="Notas do BPMN")).to_have_value("Nota de homologação 7D")

                        # The validation command must provide explicit dialog feedback,
                        # not only a message at the bottom of a scrolling page.
                        page.get_by_role("button", name="Validar minuta", exact=True).click()
                        validation = page.get_by_role("dialog", name="Validar minuta")
                        expect(validation).to_be_visible()
                        expect(validation.get_by_text("Verificações concluídas")).to_be_visible()
                        validation.locator(".validation-checks > summary").click()
                        expect(validation.get_by_text("Proveniência, propriedades e exclusões oficiais")).to_be_visible()
                        validation.get_by_role("button", name="Gerar pacote validado").click()
                        material = page.get_by_role("dialog", name="Gerar JSONs oficiais")
                        expect(material).to_be_visible()
                        expect(material.get_by_role("link", name="Baixar ZIP validado")).to_have_count(0)
                        if width == 1440:
                            # A real local worker loads the selected official snapshot and
                            # generates a candidate; the download only appears after success.
                            material.get_by_label("Versão proposta").fill("99.12.999998")
                            material.get_by_role("button", name="Gerar e validar pacote", exact=True).click()
                            expect(material.get_by_role("progressbar")).to_be_visible(timeout=10000)
                            expect(material.get_by_role("heading", name="Pacote candidato validado")).to_be_visible(timeout=180000)
                            with page.expect_download(timeout=30000) as dl:
                                material.get_by_role("link", name="Baixar ZIP validado").click()
                            self.assertTrue(dl.value.suggested_filename.endswith(".zip"))
                        material.get_by_role("button", name="Fechar", exact=True).click()

                        # Install the same browser-local data produced by the materialization worker.
                        url = page.evaluate("""async ({root, preview}) => {
                          const scope = new URL('candidate-explore/', root);
                          const p = new URL('preview/'+crypto.randomUUID()+'/', scope);
                          const cache=await caches.open('living-studio-explore-candidates-v2');
                          for(const [path,data] of Object.entries(preview.files)){
                            await cache.put(new URL(path,p),new Response(Uint8Array.from(atob(data),c=>c.charCodeAt(0))));
                          }
                          const reg=await navigator.serviceWorker.register(new URL('sw.js',scope), {scope:scope.href});
                          const worker=reg.installing||reg.waiting;
                          if(!reg.active && worker)await new Promise(resolve=>{worker.addEventListener('statechange',()=>{if(worker.state==='activated')resolve()});if(worker.state==='activated')resolve()});
                          const entry=new URL(preview.entry,p);
                          entry.search=new URLSearchParams({process:preview.processId,version:preview.version});
                          return entry.href;
                        }""", {"root": root, "preview": preview})
                        page.goto(url)
                        expect(page.locator("html")).to_have_attribute("data-runtime-map-ready", "true", timeout=20000)
                        banner=page.locator("#candidate-preview-banner")
                        expect(banner).to_contain_text("Minuta · não publicada")
                        banner.get_by_role("link",name="3D",exact=True).click()
                        expect(page.locator("html")).to_have_attribute("data-runtime-relationship-ready", "true")
                        banner.get_by_role("link",name="Clássico",exact=True).click()
                        expect(page.locator("html")).to_have_attribute("data-runtime-classic-ready", "true")
                        # A different namespace must not read this candidate.
                        result=page.evaluate("""async () => {
                          const other=new URL('../'+crypto.randomUUID()+'/process-data/catalog.json',location.href);
                          return (await fetch(other)).status;
                        }""")
                        self.assertEqual(result,404)
                        banner.get_by_role("link",name="Voltar ao editor").click()
                        expect(page).to_have_url(root)
                        if width == 1440:
                            # Both commands use the same gate. A blank draft is editable
                            # but cannot produce a supposedly validated package.
                            page.on("dialog", lambda dialog: dialog.accept())
                            page.locator(".editor-header .command-menu").first.locator("summary").click()
                            page.get_by_role("button", name="Novo processo", exact=True).click()
                            page.get_by_role("button", name="Validar minuta", exact=True).click()
                            validation = page.get_by_role("dialog", name="Validar minuta")
                            expect(validation.get_by_text("Crie ao menos uma macroatividade.")).to_be_visible()
                            expect(validation.get_by_role("button", name="Validar novamente")).to_be_disabled()
                            if screenshots := os.getenv("CREATE_SCREENSHOTS"):
                                page.screenshot(path=str(Path(screenshots) / "create-validation-errors.png"))
                            validation.get_by_role("button", name="Fechar").click()
                            page.get_by_role("button", name="Gerar JSONs", exact=True).click()
                            generation = page.get_by_role("dialog", name="Gerar JSONs oficiais")
                            expect(generation.get_by_role("button", name="Gerar e validar pacote")).to_be_disabled()
                            generation.get_by_role("button", name="Fechar").click()
                            page.locator(".editor-header .command-menu").first.locator("summary").click()
                            page.get_by_role("button", name="Processo de teste", exact=True).click()
                            page.get_by_role("button", name="Validar minuta", exact=True).click()
                            validation = page.get_by_role("dialog", name="Validar minuta")
                            expect(validation.get_by_role("heading", name="Pacote candidato validado")).to_be_visible(timeout=120000)
                            expect(validation.get_by_role("button", name="Baixar ZIP validado")).to_be_enabled()
                            if screenshots := os.getenv("CREATE_SCREENSHOTS"):
                                page.screenshot(path=str(Path(screenshots) / "create-validation-success.png"))
                            validation.get_by_label("Versão proposta").fill("99.12.999999")
                            expect(validation.get_by_role("button", name="Baixar ZIP validado")).to_have_count(0)
                            validation.press("Escape")
                            expect(validation).not_to_be_visible()
                        page.close()
                finally:
                    browser.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == "__main__":
    if len(sys.argv) == 2:
        PUBLISHED_SITE = Path(sys.argv.pop()).resolve()
    unittest.main()


