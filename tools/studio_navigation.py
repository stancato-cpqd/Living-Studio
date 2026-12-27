"""Shared global navigation for the integrated static site."""
from html import escape
from pathlib import PurePosixPath
from posixpath import relpath

FAVICON = PurePosixPath("favicon.png")


def favicon_link(page):
    url = relpath(FAVICON, page.parent)
    return f'<link rel="icon" type="image/png" sizes="32x32" href="{url}">'

GEAR = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="m10 2-1 3-2 1-3-1-2 3 2 2v4l-2 2 2 3 3-1 2 1 1 3h4l1-3 2-1 3 1 2-3-2-2v-4l2-2-2-3-3 1-2-1-1-3z"/></svg>'


def theme_button(identifier="theme"):
    return (f'<button type="button" id="{identifier}" class="studio-settings" '
            f'aria-haspopup="dialog" aria-label="Configurações" title="Configurações">{GEAR}</button>')


HELP = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path stroke-linecap="round" d="M9.1 9a3 3 0 1 1 5 2.2c-1.5 1.2-2.1 1.6-2.1 3M12 17h.01"/></svg>'


def tour_button(*, process=False):
    target = 'data-process-tour hidden' if process else 'id="help"'
    return (f'<button type="button" {target} class="studio-help" '
            f'aria-label="Ajuda" title="Rever tutorial">{HELP}</button>')


def studio_header(page, *, process_entry=None, journeys_entry=None, active, settings, actions="", help_button="", home_entry=None):
    def item(label, target):
        current = ' aria-current="page"' if label == active else ""
        if target is None:
            return f'<span class="studio-tab"{current}>{label}</span>' if current else ""
        url = escape(relpath(target, page.parent), quote=True)
        cls = "studio-tab studio-process-link" if label == "Processos" else "studio-tab"
        return f'<a class="{cls}" href="{url}"{current}>{label}</a>'

    brand = '<span class="studio-global-brand">CPQD</span>'
    if home_entry is not None:
        url = escape(relpath(home_entry, page.parent), quote=True)
        brand = (f'<a class="studio-global-brand studio-home-link" href="{url}" aria-label="Início do Living Studio" title="Início do Living Studio">'
                 '<svg aria-hidden="true" viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="m3 10 9-7 9 7v10h-6v-6H9v6H3z"/></svg><span>CPQD</span></a>')
    return (f'<header class="studio-global-bar" data-studio="{active}">'
            + brand + '<nav aria-label="Navegação global" class="studio-global-nav">'
            + item("Processos", process_entry) + item("Jornadas", journeys_entry)
            + f'</nav><div class="studio-global-actions">{actions}{help_button}{settings}</div></header>')
