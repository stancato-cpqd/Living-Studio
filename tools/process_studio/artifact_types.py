"""Visual nature of an artifact, independent from workflow operations."""
from html import escape

# Stable keys; each shape conveys meaning independently of its color.
KINDS = {
    "ticket": ("Ticket", '<path d="M3 6h18v4a2 2 0 0 0 0 4v4H3v-4a2 2 0 0 0 0-4ZM14 6v2m0 3v2m0 3v2"/>'),
    "documento": ("Documento / especificação", '<path d="M6 3h8l4 4v14H6ZM14 3v5h4M9 12h6m-6 4h6"/>'),
    "diagrama": ("Diagrama / design", '<rect x="9" y="3" width="6" height="5" rx="1"/><rect x="2" y="16" width="6" height="5" rx="1"/><rect x="16" y="16" width="6" height="5" rx="1"/><path d="M12 8v4H5v4m7-4h7v4"/>'),
    "codigo": ("Código / integração", '<path d="m8 6-6 6 6 6m8-12 6 6-6 6M14 4l-4 16"/>'),
    "configuracao": ("Configuração", '<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="8" cy="6" r="2" fill="var(--sg-surface)"/><circle cx="15" cy="12" r="2" fill="var(--sg-surface)"/><circle cx="10" cy="18" r="2" fill="var(--sg-surface)"/>'),
    "evidencia": ("Evidência / aceite", '<rect x="5" y="5" width="14" height="16" rx="2"/><rect x="9" y="3" width="6" height="4" rx="1" fill="var(--sg-surface)"/><path d="m8 14 3 3 5-6"/>'),
    "pacote": ("Pacote / entregável", '<path d="m12 3 9 5v9l-9 5-9-5V8ZM3 8l9 5 9-5M12 13v9M7.5 5.5l9 5"/>'),
    "dados": ("Dados / inventário", '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/>'),
    "registro": ("Registro", '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M8 8h1m3 0h4M8 12h1m3 0h4M8 16h1m3 0h4"/>'),
    "outro": ("Artefato sem classificação visual", '<path d="M12 3l9 9-9 9-9-9Z"/><path d="M12 8v5m0 3h.01"/>'),
}


def artifact_icon(artifact, *, decorative=False):
    kind = artifact.get("tipo_visual", "outro")
    if not isinstance(kind, str) or kind not in KINDS:
        kind = "outro"
    label, shape = KINDS[kind]
    accessibility = 'aria-hidden="true"' if decorative else f'role="img" aria-label="{escape(label)}"'
    title = "" if decorative else f"<title>{escape(label)}</title>"
    return (f'<svg class="artifact-kind-icon kind-{kind}" viewBox="0 0 24 24" '
            f'{accessibility} focusable="false" fill="none" '
            f'stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">'
            f'{title}{shape}</svg>')
