"""Shared global navigation for the integrated static site."""
from html import escape
from posixpath import relpath

GEAR = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="m10 2-1 3-2 1-3-1-2 3 2 2v4l-2 2 2 3 3-1 2 1 1 3h4l1-3 2-1 3 1 2-3-2-2v-4l2-2-2-3-3 1-2-1-1-3z"/></svg>'


def theme_button(identifier="theme"):
    return (f'<button type="button" id="{identifier}" class="studio-settings" '
            f'aria-haspopup="dialog" aria-label="Configurações" title="Configurações">{GEAR}</button>')


def studio_header(page, *, process_entry=None, journeys_entry=None, active, settings, actions=""):
    def item(label, target):
        current = ' aria-current="page"' if label == active else ""
        if target is None:
            return f'<span class="studio-tab"{current}>{label}</span>' if current else ""
        url = escape(relpath(target, page.parent), quote=True)
        cls = "studio-tab studio-process-link" if label == "Processos" else "studio-tab"
        return f'<a class="{cls}" href="{url}"{current}>{label}</a>'

    return (f'<header class="studio-global-bar" data-studio="{active}">'
            '<span class="studio-global-brand">CPQD</span>'
            '<nav aria-label="Navegação global" class="studio-global-nav">'
            + item("Processos", process_entry) + item("Jornadas", journeys_entry)
            + f'</nav><div class="studio-global-actions">{actions}{settings}</div></header>')
