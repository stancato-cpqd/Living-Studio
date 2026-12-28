"""Create a compact, read-only authoring projection from the version registry.

Run from repository root; this is not the source or a publishable process.
No assets, historical blocks, or personal/operational data are included.
"""
import argparse, hashlib, json, pathlib, sys
def digest(data): return hashlib.sha256(data).hexdigest()
def encode(data): return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
def generate(root, out):
    root, out = pathlib.Path(root).resolve(), pathlib.Path(out)
    sys.path.insert(0, str(root))
    from tools.process_studio.adapter import adapt, apply_artifact_types, unique_keys, reject_constant
    from tools.process_studio.editorial import apply_editorial
    from tools.process_studio.activity_focus import activity_focus
    provenance = {}
    def read(relative, optional=False):
        path = root / relative
        if optional and not path.is_file(): return None
        raw = path.read_bytes()
        provenance[relative] = digest(raw)
        return json.loads(raw, object_pairs_hook=unique_keys, parse_constant=reject_constant)
    registry = read("process-content/releases.json")
    version, identity = registry["currentVersion"], registry["processId"]
    release = next(r for r in registry["versions"] if r["version"] == version and r["publicationStatus"] == "published")
    base = f"process-content/{version}/"
    p = read(base+"process.json")
    if p["schema_version"] != "1.0.0" or (p["processo"]["id"],p["processo"]["versao_proposta"]) != (identity,version):
        raise ValueError("Fonte incompatível com o registro de versão")
    # The same canonical Python adapter checks the full source, including assets
    # and cross-references, before a compact projection is produced.
    types = read(base+"artifact-types.json", optional=True)
    if types is not None: apply_artifact_types(p, types)
    model, report = adapt(p)
    editorial = read(f"process-content/editorial/{version}.json", optional=True)
    if editorial: apply_editorial(model, editorial)
    cat, semantic, blocks = model["catalogo"], model["indices_semanticos"], model["estrutura"]["blocos"]
    # Carry block contents and stable IDs, not embedded assets or originating document metadata.
    active = {}
    def add_block(key):
        if key in active: return
        b = blocks[key]
        active[key] = {k:b[k] for k in ("id","tipo","texto","estilo","lista","modo","referencia_catalogo","linhas","descricao") if k in b}
        for row in b.get("linhas",[]):
            for cell in row["celulas"]:
                for child in cell["bloco_ids"]: add_block(child)
    for m in semantic["macroatividades"]:
        for key in m.get("objetivo_bloco_ids",[]) + m.get("responsabilidades_contextuais_bloco_ids",[]): add_block(key)
        for a in m["subatividades"]:
            for key in [a["heading_bloco_id"],*a["conteudo_bloco_ids"]]: add_block(key)
    for rule in cat.get("regras_mapa_macroatividades",[]): add_block(rule["bloco_id"])
    extensions = {}
    for f in ["enablers","guides","artifact-types","role-map","presentation"]:
        extensions[f] = read(base+f+".json", optional=f+".json" not in release.get("required",[]))
    for f in ["raci","flow-management","relevance","operation-flows","enabler-methods","role-profiles"]:
        extensions[f] = read(f"process-content/{f}/{version}.json", optional=True)
    for key, obj in extensions.items():
        if obj is None or key == "presentation": continue
        if (obj.get("processId", obj.get("processo_id")),obj.get("processVersion",obj.get("versao"))) != (identity,version):
            raise ValueError("Extensão incompatível: "+key)
    # Guide text is separate from the guide metadata and never interpreted as HTML.
    guide_text = {}
    for row in (extensions.get("guides") or {}).get("guides", []):
        relative = pathlib.PurePosixPath(row["content"])
        if relative.is_absolute() or ".." in relative.parts or relative.suffix != ".md": raise ValueError("Guia incompatível")
        path = base+str(relative)
        raw = (root/path).read_bytes()
        provenance[path] = digest(raw)
        guide_text[row["id"]] = raw.decode("utf8")
    by_art = {r["id"]:r for r in cat["artefatos"]}
    by_role = {r["id"]:r for r in cat["papeis"]}
    raci_focus = {a["id"]:activity_focus(a,by_art,by_role) for m in cat["macroatividades"] for a in m["subatividades"]}
    flow = extensions["flow-management"]
    if flow:
        catalog_id = flow["catalogId"]
        if not catalog_id or not all(c.isalnum() or c in "-_" for c in catalog_id): raise ValueError("ID de catálogo inválido")
        flsa = read(f"process-content/flow-management/catalogs/{catalog_id}.json")
        if flsa["catalogId"] != catalog_id: raise ValueError("Catálogo FLSA incompatível")
    else: flsa = None
    keys = ["macroatividades","contextos_adicionais","papeis","artefatos","operacoes","interacoes_transversais","responsabilidades_contextuais_macro","transicoes_macroatividades","grupos_paralelos_macroatividades","regras_mapa_macroatividades","fluxo_principal_mapa","grafo_execucao"]
    payload = {"schemaVersion":1,"processId":identity,"processVersion":version,"name":p["processo"]["nome"],
               "processFields":{k:p["processo"][k] for k in ("modelo_execucao","regra_transicao") if k in p["processo"]},
               "catalog":{k:cat[k] for k in keys if k in cat},"semanticMacros":semantic["macroatividades"],"blocks":active,
               "extensions":extensions,"flow":flsa,"sourceFiles":provenance,"guideText":guide_text,"raciFocus":raci_focus}
    content = encode(payload); hash_ = digest(content)
    out.mkdir(parents=True, exist_ok=True)
    (out/"package.json").write_bytes(content)
    (out/"manifest.json").write_bytes(encode({"schemaVersion":1,"processId":identity,"processVersion":version,"sha256":hash_,"package":"package.json"}))
    print(f"{identity} {version}: {len(cat['macroatividades'])} macros, {sum(len(m['subatividades']) for m in cat['macroatividades'])} activities, {len(content)} bytes, sha256 {hash_}")
if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=pathlib.Path,default=pathlib.Path(__file__).resolve().parents[3])
    parser.add_argument("--out",type=pathlib.Path,default=pathlib.Path(__file__).resolve().parents[1]/"public"/"official")
    args=parser.parse_args()
    generate(args.root,args.out)
