"""Create a compact, read-only authoring projection from the version registry.

Run from repository root; this is not the source or a publishable process.
No assets, historical blocks, or personal/operational data are included.
"""
import argparse, hashlib, json, pathlib, sys
def digest(data): return hashlib.sha256(data).hexdigest()
def encode(data): return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
def generate(root, out, registry_path=None):
    root, out = pathlib.Path(root).resolve(), pathlib.Path(out)
    sys.path.insert(0, str(root))
    from tools.process_studio.adapter import adapt, apply_artifact_types, unique_keys, reject_constant
    from tools.process_studio.editorial import apply_editorial
    from tools.process_studio.activity_focus import activity_focus
    registry_path = pathlib.Path(registry_path or root / "process-content/releases.json")
    content_root = registry_path.parent
    provenance = {}
    def read(relative, optional=False):
        path = registry_path if relative == "process-content/releases.json" else content_root / relative.removeprefix("process-content/")
        if optional and not path.is_file(): return None
        raw = path.read_bytes()
        provenance[relative] = digest(raw)
        return json.loads(raw, object_pairs_hook=unique_keys, parse_constant=reject_constant)
    registry = read("process-content/releases.json")
    version, identity = registry["currentVersion"], registry["processId"]
    release = next(r for r in registry["versions"] if r["version"] == version and r["publicationStatus"] == "published")
    base = f"process-content/{version}/"
    p = read(base+"process.json")
    experience = read("process-content/experience.json", optional=True)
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
        active[key] = {k:b[k] for k in ("id","tipo","texto","estilo","lista","modo","referencia_catalogo","linhas","descricao","trechos") if k in b}
        for row in b.get("linhas",[]):
            for cell in row["celulas"]:
                for child in cell["bloco_ids"]: add_block(child)
    for m in semantic["macroatividades"]:
        for key in m.get("objetivo_bloco_ids",[]) + m.get("responsabilidades_contextuais_bloco_ids",[]): add_block(key)
        for a in m["subatividades"]:
            for key in [a["heading_bloco_id"],*a["conteudo_bloco_ids"]]: add_block(key)
    for rule in cat.get("regras_mapa_macroatividades",[]): add_block(rule["bloco_id"])
    # Project source semantic records and their exact text/column values, preserving
    # stable row and block provenance instead of synthesizing normative content.
    def block_text(key):
        b = blocks[key]
        if b.get("tipo") == "tabela":
            return "\n".join(" | ".join(" ".join(block_text(child) for child in cell["bloco_ids"]) for cell in row["celulas"]) for row in b["linhas"])
        return b.get("texto", b.get("descricao", ""))
    def table_fields(row):
        table = blocks[row["tabela_id"]]
        header = table["linhas"][0]["celulas"]
        cells = next(x["celulas"] for x in table["linhas"] if x["numero"] == row["linha"])
        return [{"label": " ".join(block_text(k) for k in h["bloco_ids"]), "text": "\n".join(block_text(k) for k in c["bloco_ids"])} for h,c in zip(header,cells)]
    records = {}
    def add(section,id,name,fields,source):
        records.setdefault(section,[]).append({"section":section,"id":id,"name":name,"fields":fields,"source":source})
    for section,key in [("risks","riscos"),("opportunities","oportunidades"),("indicators","dimensoes_indicadores"),("criteria","criterios_prontidao_conclusao")]:
        for row in semantic.get(key,[]):
            fields = {k:v for k,v in row.items() if k not in ("id","secao_id","tabela_id","linha","titulo","dimensao")}
            fields["columns"] = [c for c in table_fields(row) if c["label"] not in ("ID","Risco","Oportunidade","Dimensão","Nível / item","Fonte")]
            add(section,row["id"],row.get("titulo",row.get("dimensao",row.get("tipo",row["id"]))),fields,{"table":row["tabela_id"],"row":row["linha"]})
    for group in semantic.get("diretrizes",[]):
        for row in group["regras"] + group.get("controles",[]):
            control = row in group.get("controles",[])
            cols = table_fields(row) if "tabela_id" in row else [{"label":"Diretriz","text":block_text(row["bloco_id"])}]
            add("guidelines",row["id"],next((c["text"][:150] for c in cols if c["label"]==("Controle" if control else "Diretriz")),row["id"]),{"group":group["titulo"],**({"kind":"control"} if control else {"natureza":row["natureza"]}),"columns":[c for c in cols if c["label"]!="Natureza"]},{**({"table":row["tabela_id"],"row":row["linha"]} if "tabela_id" in row else {"block":row["bloco_id"]}),"groupId":group["id"]})
    for row in semantic.get("glossario",[]):
        txt=block_text(row["bloco_id"])
        term=row["termo"]
        description=txt[len(term):].lstrip(" —–:-") if txt.startswith(term) else txt
        add("glossary",row["id"],term,{"description":description},{"block":row["bloco_id"]})
    for row in semantic.get("playbooks_referencia",[]):
        add("playbooks",row["id"],row["titulo"],{"activityIds":row.get("contexto_ids",[]),"content":"\n".join(block_text(k) for k in row["conteudo_bloco_ids"])},{"blocks":row["conteudo_bloco_ids"]})
    for index,txt in enumerate(cat.get("principios",[]),1):
        add("principles","principle-"+str(index),"Princípio "+str(index),{"description":txt},{"index":index-1})
    for section,container in [("templates","templates"),("references","referencias_externas_reutilizaveis")]:
        for row in cat.get(container,{}).get("lista",[]):
            add(section,row["id"],row["nome"],{k:v for k,v in row.items() if k not in ("id","nome")},{"catalog":container})
    for row in cat.get("contextos_adicionais",[]):
        add("contexts",row["id"],row["nome"],{k:v for k,v in row.items() if k not in ("id","nome")},{"catalog":"contextos_adicionais"})
    for row in cat.get("categorias",[]):
        add("artifactCategories",row["id"],row["nome"],{k:v for k,v in row.items() if k not in ("id","nome")},{"catalog":"categorias"})
    for k in ("modelo_aplicabilidade","metadados_comuns","regras_evidencias_seguranca","resultados_verificacao","controle_transformacao_release","contrato_consumo_playbooks","organizacao_referencias","governanca_catalogo"):
        if k in cat: add("policies",k,k.replace("_"," ").capitalize(),cat[k],{"catalog":k})
    # Complementary authoring records already accepted by the reader must survive
    # reopening a published candidate, not only importing its original ZIP.
    for row in cat.get("registros_autoria", []):
        section, rid = row["section"], row["id"]
        if section not in {"glossary", "playbooks", "guidelines", "risks", "opportunities", "indicators", "criteria", "policies"}:
            continue
        existing = next((r for r in records.get(section, []) if r["id"] == rid), None)
        if existing:
            if row.get("canonical"):
                existing["fields"] = {**row["fields"], **existing["fields"]}
            else:
                existing.update(name=row["name"], fields={**existing["fields"], **row["fields"]})
        else:
            add(section, rid, row["name"], row["fields"], {"catalog": "registros_autoria"})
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
        raw = (content_root/path.removeprefix("process-content/")).read_bytes()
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
    previous_records=set(records)
    for i,row in enumerate(cat.get("interacoes_transversais",[])):
        prior=next((r for r in cat.get("registros_autoria",[]) if r["section"]=="transversal" and r["fields"]==row),None)
        add("transversal",prior["id"] if prior else "transversal-"+str(i),prior["name"] if prior else row["artefato_id"],row,{"catalog":"interacoes_transversais"})
    # Section references are catalog-backed choices, not free-form IDs.
    for sec in model["estrutura"]["secoes"]:
        add("flowSections",sec["id"],sec["titulo"],{},{"section":sec["id"]})
    if flsa:
        by_section={k:[r for r in cat.get("registros_autoria",[]) if r["section"]==k] for k in ("flowRelations","flowReferences","flowPolicies")}
        for kind,key,prefix in (("flowRelations","relations","relation-"),("flowReferences","references","reference-")):
            for i,row in enumerate(flsa[key]):
                prior=next((r for r in by_section[kind] if all(r["fields"].get(k)==v or k=="label" and not r["fields"].get(k) and r["name"]==v for k,v in row.items())),None)
                add(kind,prior["id"] if prior else prefix+str(i),prior["name"] if prior else row.get("label",row["targetId"]),row,{"catalog":key})
        for kind,key,prefix in (("section","formalSections","formal-"),("guide","guides","flow-guide-")):
            for i,ref in enumerate(flsa[key]):
                prior=next((r for r in by_section["flowPolicies"] if r["fields"].get("reference")==ref or kind=="section" and not r["fields"].get("reference") and "SEC-FLOW-"+digest(r["id"].encode())[:20]==ref),None)
                name=prior["name"] if prior else next((s["titulo"] for s in model["estrutura"]["secoes"] if s["id"]==ref),ref)
                fields={**(prior["fields"] if prior else {}),"targetKind":kind,"reference":ref}
                add("flowPolicies",prior["id"] if prior else prefix+str(i),name,fields,{"catalog":key})
    keys = ["macroatividades","contextos_adicionais","papeis","artefatos","operacoes","interacoes_transversais","responsabilidades_contextuais_macro","transicoes_macroatividades","grupos_paralelos_macroatividades","regras_mapa_macroatividades","fluxo_principal_mapa","grafo_execucao"]
    payload = {"schemaVersion":1,"processId":identity,"processVersion":version,"name":p["processo"]["nome"],
               "processFields":{k:p["processo"][k] for k in ("modelo_execucao","regra_transicao") if k in p["processo"]},
               "authoringRecords":records,"catalog":{k:cat[k] for k in keys if k in cat},"semanticMacros":semantic["macroatividades"],"blocks":active,
               "extensions":extensions,"experience":experience,"flow":flsa,"sourceFiles":provenance,"guideText":guide_text,"raciFocus":raci_focus}
    payload["legacySha256"] = digest(encode({k:v for k,v in payload.items() if k != "authoringRecords"}))
    if cat.get("associacoes_autoria"):
        payload["catalog"]["associacoes_autoria"] = cat["associacoes_autoria"]
    # Raw drafts saved in 7C are bound to the same verified source, before
    # this expanded projection. Compute the prior hash rather than accepting arbitrary hashes.
    payload["previousSha256"] = digest(encode({**payload,"authoringRecords":{k:v for k,v in records.items() if k in previous_records}}))
    content = encode(payload); hash_ = digest(content)
    out.mkdir(parents=True, exist_ok=True)
    (out/"package.json").write_bytes(content)
    (out/"manifest.json").write_bytes(encode({"schemaVersion":1,"processId":identity,"processVersion":version,"sha256":hash_,"package":"package.json"}))
    print(f"{identity} {version}: {len(cat['macroatividades'])} macros, {sum(len(m['subatividades']) for m in cat['macroatividades'])} activities, {len(content)} bytes, sha256 {hash_}")
    return {"processId":identity,"processVersion":version,"name":payload["name"],"macroCount":len(cat["macroatividades"]),"sha256":hash_,"package":"packages/"+hash_+".json"}

def generate_catalog(root, out):
    import shutil, tempfile
    root, out = pathlib.Path(root).resolve(), pathlib.Path(out).resolve()
    sys.path.insert(0,str(root))
    from tools.process_studio.catalog import registry_paths
    # Same singular-or-catalog contract as Explore.
    families = registry_paths(root/"process-content/releases.json")
    out.mkdir(parents=True,exist_ok=True)
    packages=out/"packages"
    packages.mkdir(exist_ok=True)
    entries=[]
    for registry in families.values():
        with tempfile.TemporaryDirectory() as tmp:
            temp=pathlib.Path(tmp)
            row=generate(root,temp,registry)
            shutil.copyfile(temp/"package.json",out/row["package"])
            if not entries:
                for name in ("package.json","manifest.json"): shutil.copyfile(temp/name,out/name)
            entries.append(row)
    for old in packages.glob("*.json"):
        if old.name not in {row["sha256"]+".json" for row in entries}: old.unlink()
    (out/"catalog.json").write_bytes(encode({"schemaVersion":1,"processes":entries}))

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=pathlib.Path,default=pathlib.Path(__file__).resolve().parents[3])
    parser.add_argument("--out",type=pathlib.Path,default=pathlib.Path(__file__).resolve().parents[1]/"public"/"official")
    args=parser.parse_args()
    generate_catalog(args.root,args.out)
