"""Opt-in delivery of the existing map projections as revision-scoped fragments."""
from hashlib import sha256
from html import escape

from tools.process_studio.runtime_data import encode


def fragment_attributes(reader, kind, identity, markup):
    payload = encode({"schemaVersion": 1, "processId": reader.process["id"],
                      "processVersion": reader.process["versao_proposta"],
                      "kind": kind, "id": identity, "html": markup})
    digest = sha256(payload).hexdigest()
    relative = f"fragments/{digest}.json"
    route = reader.index.parent / relative
    reader.files[route] = payload
    fields = {"url": relative, "process": reader.process["id"],
              "version": reader.process["versao_proposta"], "kind": kind, "id": identity}
    return " data-runtime-fragment" + "".join(
        f' data-fragment-{key}="{escape(value, quote=True)}"' for key, value in fields.items())


def station_fragment(reader, identity, markup):
    """Keep the canonical section as a navigable fallback, even without JS."""
    from tools.process_studio.preview import href
    target = href(reader.index, reader.section_pages[reader.macro_index[identity]["secao_id"]])
    attrs = fragment_attributes(reader, "station", identity, markup)
    return (f'<div{attrs}><header class="phase-heading">'
            '<button class="theme-button playbook-back" data-map-clear type="button" '
            'aria-label="Voltar ao índice"><span aria-hidden="true">←</span></button>'
            f'<h2>{escape(reader.macros[identity]["nome"])}</h2></header>'
            '<p role="status" data-fragment-status>Conteúdo sob demanda.</p>'
            f'<a data-station-open data-document-navigation href="{target}">Abrir macroatividade na documentação</a>'
            '<button type="button" data-fragment-retry hidden>Tentar novamente</button></div>')
