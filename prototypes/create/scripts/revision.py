"""Reconcile an official base without regenerating its archival structure."""
import base64
import copy
import hashlib
import json
from pathlib import PurePosixPath

def dump(x):return json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
def idx(rows): return {r["id"]:r for r in rows}
def ensure(c,msg):
    if not c: raise ValueError(msg)

def reconcile(model,version,snapshot):
    base=model["base"]; srcver=base["processVersion"]; srcprefix=f"process-content/{srcver}/"; dstprefix=f"process-content/{version}/"
    ensure(snapshot and snapshot.get("projectionSha256")==base["sha256"],"Revisão base não corresponde à projeção carregada.")
    raw=snapshot["files"]
    for path,h in base["sourceFiles"].items():
        ensure(path in raw and hashlib.sha256(raw[path].encode()).hexdigest()==h,"Hash da fonte divergente: "+path)
    for path,h in snapshot.get("fileHashes",{}).items():
        ensure(path in raw and hashlib.sha256(raw[path].encode()).hexdigest()==h,"Hash da fonte divergente: "+path)
    registry=json.loads(raw["process-content/releases.json"])
    ensure(version not in {r["version"] for r in registry["versions"]},"Versão já registrada. Informe uma nova versão.")
    files={}
    oldflow=None
    for path,content in raw.items():
        if path.startswith(srcprefix): dest=dstprefix+path[len(srcprefix):]
        elif path.endswith("/"+srcver+".json"): dest=path[:-len(srcver+".json")]+version+".json"
        elif path.startswith("process-content/flow-management/catalogs/"): oldflow=json.loads(content);continue
        elif path=="process-content/experience.json":
            data=json.loads(content)
            if srcver in data["revisions"]:data["revisions"][version]=data["revisions"][srcver]
            files[path]=dump(data);continue
        else:continue
        ensure(not PurePosixPath(dest).is_absolute() and ".." not in PurePosixPath(dest).parts,"Caminho de fonte inválido")
        if dest.endswith(".json"):
            data=json.loads(content)
            if isinstance(data,dict):
                for k in ("processVersion","versao"):
                    if data.get(k)==srcver:data[k]=version
                if dest.endswith("/map.json"):data["processo"]["versao"]=version
                if dest.endswith("/changelog.json"):
                    data={"title":"Revisão candidata do editor visual","summary":"Alterações propostas a partir da versão "+srcver,"motivation":"Modelagem e homologação do processo.","highlights":["Minuta de autoria gerada e validada."],"impacts":["Sem promoção da vigência."],"transition":["Revisão e aprovação explícitas antes da publicação."]}
            content=dump(data)
        files[dest]=content
    for path,data in snapshot.get("binaries",{}).items():
        ensure(path.startswith(srcprefix) and ".." not in PurePosixPath(path).parts,"Caminho de asset inválido")
        content=base64.b64decode(data)
        ensure(hashlib.sha256(content).hexdigest()==snapshot.get("assetHashes",{}).get(path),"Hash de asset divergente: "+path)
        files[dstprefix+path[len(srcprefix):]]=content
    def get(name,default=None):return json.loads(files[dstprefix+name+".json"]) if dstprefix+name+".json" in files else copy.deepcopy(default)
    def put(name,data): files[dstprefix+name+".json"]=dump(data)
    def ext(name,default=None):
        p=f"process-content/{name}/{version}.json";return json.loads(files[p]) if p in files else copy.deepcopy(default)
    def save(name,data):files[f"process-content/{name}/{version}.json"]=dump(data)
    process=get("process"); p=process["processo"];cat=process["catalogo"];st=process["estrutura"];semantic=process["indices_semanticos"]
    pid=p["id"]; ensure(pid==model["processId"],"Identidade divergente")
    p.update({"versao_proposta":version,"estado":"minuta_process_as_code_em_validacao"})
    cat["versao"]=version
    draft=model["draft"]; edits=model.get("authoringEdits",{}); changed={(r["section"],r["id"]):r for r in draft.get("extended",{}).get("records",[])}
    associations={a["targetId"]:a["catalogs"] for a in model["associations"]}
    explicit={(r["targetId"],r["kind"]) for r in draft.get("catalogs",{}).get("links",[])}
    profiles={k:ext(k) for k in ("raci","role-profiles","enabler-methods","editorial")}
    versioned={"processId":pid,"processVersion":version};legacy={"processo_id":pid,"versao":version}
    profiles["raci"]=profiles["raci"] or {**versioned,"accountable":{},"notes":{}}
    profiles["role-profiles"]=profiles["role-profiles"] or {**versioned,"descriptions":{}}
    types=get("artifact-types",{**legacy,"tipos":{}})
    enablers=get("enablers",{**legacy,"habilitadores":[],"orientacoes":{},"ganhos":{},"orientacoes_processo":{}})
    guides=get("guides",{"schemaVersion":1,**versioned,"categories":[],"guides":[]})
    rolemap=get("role-map",None)
    macros=idx(cat["macroatividades"]); arts=idx(cat["artefatos"]);roles=idx(cat["papeis"])
    activities={a["id"]:a for m in macros.values() for a in m["subatividades"]}
    owners={a["id"]:m["id"] for m in macros.values() for a in m["subatividades"]}
    sems={m["macroatividade_id"]:m for m in semantic["macroatividades"]}
    sem_acts={a["atividade_id"]:a for m in sems.values() for a in m["subatividades"]}
    sections=idx(st["secoes"]);blocks=st["blocos"]
    # Exclusions are explicit, scoped to this candidate, and never inferred from
    # a missing row in a compact/imported authoring model.
    removed=draft.get("authoring",{}).get("removed",[])
    ensure(isinstance(removed,list) and all(isinstance(r,dict) and set(r)=={"kind","id"} and isinstance(r["id"],str) for r in removed),"Inventário de exclusões inválido.")
    ledger={(r["kind"],r["id"]) for r in removed}
    ensure(len(ledger)==len(removed),"Exclusões duplicadas.")
    base_sets={"macro":set(macros),"activity":set(activities),"roles":set(roles),"artifacts":set(arts),"enablers":set(idx(enablers["habilitadores"])),"guides":set(idx(guides["guides"]))}
    current={"macro":{m["id"] for m in model["process"]["macros"]},"activity":{a["id"] for m in model["process"]["macros"] for a in m["activities"]}}
    current.update({k:{r["id"] for r in model["catalogs"][k]} for k in ("roles","artifacts","enablers","guides")})
    ensure(ledger=={(k,i) for k,ids in base_sets.items() for i in ids-current[k]},"Exclusão de fonte oficial ausente ou divergente do inventário explícito.")
    ensure(current["macro"] and all(m["activities"] for m in model["process"]["macros"]),"O processo precisa de macroatividades com subatividades.")
    deleted=lambda k:{i for kind,i in ledger if kind==k}
    dead_macros,dead_acts=deleted("macro"),deleted("activity")
    dead_targets=dead_macros|dead_acts
    def drop_keys(obj,keys):
        if isinstance(obj,dict):
            for key in keys:obj.pop(key,None)
    def drop_block(bid):
        b=blocks.pop(bid,None)
        if b is None:return
        for line in b.get("linhas",[]):
            for cell in line.get("celulas",[]):
                for child in cell.get("bloco_ids",[]):drop_block(child)
        if profiles["editorial"]:
            profiles["editorial"]["paragraphs"]=[r for r in profiles["editorial"]["paragraphs"] if r["id"]!=bid]
    # Owned documentation and reverse indexes are part of the explicitly
    # confirmed removal. Other records are never silently rewritten.
    for aid in dead_acts:
        sa=sem_acts[aid];sid=sems[owners[aid]]["secao_id"]
        for bid in [sa["heading_bloco_id"],*sa["conteudo_bloco_ids"]]:
            sections[sid]["bloco_ids"]=[x for x in sections[sid]["bloco_ids"] if x!=bid]
            drop_block(bid)
        for art in arts.values():art["interacoes"]=[r for r in art["interacoes"] if r["atividade_id"]!=aid]
    for mid in dead_macros:
        # A macro may not delete documentation of an activity being moved out.
        ensure(all(a["id"] in dead_acts for a in macros[mid]["subatividades"]),"Mova e valide as atividades antes de excluir sua macroatividade.")
        sid=sems[mid]["secao_id"]
        for bid in list(sections[sid]["bloco_ids"]):drop_block(bid)
        st["secoes"]=[s for s in st["secoes"] if s["id"]!=sid]
        for n in st["navegacao"]:n["secao_ids"]=[x for x in n["secao_ids"] if x!=sid]
    for k in ("accountable","notes","consulted","informed"):drop_keys(profiles["raci"].get(k),dead_targets)
    for k in ("orientacoes","ganhos","orientacoes_processo"):drop_keys(enablers.get(k),dead_targets)
    drop_keys(cat.get("responsabilidades_contextuais_macro"),dead_macros)
    for k in deleted("roles"):
        roles.pop(k);drop_keys(profiles["role-profiles"]["descriptions"],{k})
        if rolemap:drop_keys(rolemap["roles"],{k})
    for k in deleted("artifacts"):arts.pop(k);drop_keys(types["tipos"],{k})
    enablers["habilitadores"]=[r for r in enablers["habilitadores"] if r["id"] not in deleted("enablers")]
    if profiles["enabler-methods"]:profiles["enabler-methods"]["metodos"]=[r for r in profiles["enabler-methods"]["metodos"] if r["habilitador"] not in deleted("enablers")]
    obsolete_guides=[r for r in guides["guides"] if r["id"] in deleted("guides")]
    guides["guides"]=[r for r in guides["guides"] if r["id"] not in deleted("guides")]
    for r in obsolete_guides:
        if r.get("content") and not any(g.get("content")==r["content"] for g in guides["guides"]):files.pop(dstprefix+r["content"],None)
    # Presentation coordinates and illustrated map assets are derived from the
    # surviving stations; logical graph/rules must be resolved by the author.
    if dead_macros or deleted("roles"):
        map_data=get("map",None)
        if map_data:
            map_data["stations"]=[r for r in map_data["stations"] if r["macroatividade_id"] not in dead_macros]
            map_data["edges"]=[r for r in map_data["edges"] if not {r["from"],r["to"]}&dead_macros]
            drop_keys(map_data.get("role_portraits"),deleted("roles"));put("map",map_data)
    # Remove own map entrance nodes, retaining group order and other members.
    def prune_steps(rows):
        out=[]
        for row in rows:
            if row.get("macroatividade_id") in dead_macros:continue
            if "etapas" in row:
                row["etapas"]=prune_steps(row["etapas"])
                if not row["etapas"]:continue
            out.append(row)
        return out
    if dead_macros and cat.get("fluxo_principal_mapa"):
        f=cat["fluxo_principal_mapa"];f["etapas"]=prune_steps(f["etapas"]);f["apoio"]=[i for i in f.get("apoio",[]) if i not in dead_macros]
    def block(sid,key,text,**kwargs):
        bid=sid+"-CREATE-"+hashlib.sha256(key.encode()).hexdigest()[:16]
        ensure(bid not in blocks,"Colisão de bloco")
        blocks[bid]={"id":bid,"secao_id":sid,"tipo":"paragrafo","texto":text,"estilo":"Normal","trechos":[{"texto":text}],**kwargs}
        sections[sid]["bloco_ids"].append(bid);return bid
    def text_edit(bid,text):
        b=blocks[bid]
        if b.get("texto")==text:return
        ensure(b.get("tipo")=="paragrafo" and not any(r.get("link") or r.get("imagem_id") for r in b.get("trechos",[])),"Edição de bloco com link/imagem exige edição estruturada: "+bid)
        b["texto"]=text;b["trechos"]=[{**(b.get("trechos") or [{}])[0],"texto":text}]
        if profiles["editorial"]:profiles["editorial"]["paragraphs"]=[r for r in profiles["editorial"]["paragraphs"] if r["id"]!=bid]
    def field(section,id):return changed.get((section,id),{}).get("fields",{})
    # Base fields are edited in place, not reconstructed from the lossy compact authoring projection.
    for key,value in edits.items():
        scope,id,k=key.split("::",2)
        if scope in ("macro","activity"):
            row=(macros if scope=="macro" else activities)[id]
            if k.startswith("block:"):text_edit(k[6:],value)
            elif k.startswith("rich:"):
                b=blocks[k[5:]]; original=b.get("trechos",[])
                ensure(b.get("tipo")=="paragrafo" and len(original)==len(value),"Estrutura de trecho rico divergente")
                for run,new in zip(original,value):
                    ensure(isinstance(new.get("texto"),str),"Texto rico inválido")
                    if "texto" in run or new["texto"]:run["texto"]=new["texto"]
                b["texto"]="".join(r.get("texto","") for r in original)
                if profiles["editorial"]:profiles["editorial"]["paragraphs"]=[r for r in profiles["editorial"]["paragraphs"] if r["id"]!=k[5:]]
            elif k=="novas_orientacoes":
                sem=sems[id] if scope=="macro" else sem_acts[id]
                sid=sems[id if scope=="macro" else owners[id]]["secao_id"]
                dest=sem["objetivo_bloco_ids" if scope=="macro" else "conteudo_bloco_ids"]
                for i,v in enumerate(value):dest.append(block(sid,id+"extra"+str(i),v))
            elif k=="accountable":profiles["raci"]["accountable"][id]=value
            elif k=="raci_note":profiles["raci"]["notes"][id]=value
            elif k.startswith("gain:") or k.startswith("orientation:"):
                fieldname="ganhos" if k.startswith("gain:") else "orientacoes"; refs=enablers.setdefault(fieldname,{}).setdefault(id,{})
                if value:refs[k.split(":",1)[1]]=value
                else:refs.pop(k.split(":",1)[1],None)
                if not refs:enablers[fieldname].pop(id,None)
            elif k=="grafo_relacoes":
                graph=cat["grafo_execucao"];graph["relacoes"]=[r for r in graph["relacoes"] if r["origem"]!=id]+value
                cat["transicoes_macroatividades"]=list(dict.fromkeys(tuple((r["origem"],r["destino"])) for r in graph["relacoes"]))
            elif k in ("artifactLinks","flow_contexts"):pass # effective relationships reconciled below
            elif k=="responsabilidades_contextuais":cat["responsabilidades_contextuais_macro"][id]=value
            else:row[k]=value
        elif scope=="artifacts":
            if k=="tipo_visual":types["tipos"][id]=value
            else:arts[id][k]=value
        elif scope=="roles":
            if k=="description":profiles["role-profiles"]["descriptions"][id]=value
            else:roles[id][k]=value
        elif scope=="enablers":
            if k.startswith("method:"):
                _,mid,f=k.split(":",2);idx(profiles["enabler-methods"]["metodos"])[mid][f]=value
            else:idx(enablers["habilitadores"])[id][k]=value
        elif scope=="guides":
            row=idx(guides["guides"])[id]
            if k=="content_text":files[dstprefix+row["content"]]=value
            else:row[k]=value
        elif scope=="flow":
            ensure(oldflow is not None,"Catálogo de fluxo ausente");idx(oldflow["entities"])[id][k]=value
        else:raise ValueError("Campo de revisão não reconciliado: "+key)
    # Project new records, then explicit changes from complementary inspectors.
    for r in model["catalogs"]["roles"]:
        if r["id"] not in roles:roles[r["id"]]={"id":r["id"],"nome":r["name"],"descricao":r["description"]}
        d=field("roleDetails",r["id"])
        if "description" in d or not r["official"] and r["description"]:
            desc=d.get("description",r["description"])
            if desc: profiles["role-profiles"]["descriptions"][r["id"]]=desc
            else: profiles["role-profiles"]["descriptions"].pop(r["id"],None)
        if "responsibilities" in d:roles[r["id"]]["responsabilidades"]=d["responsibilities"]
        if "roleMapping" in d:
            if d["roleMapping"]:
                rolemap=rolemap or {**versioned,"libraryVersion":"2.0","roles":{}}
                rolemap["roles"][r["id"]]=d["roleMapping"]
            elif rolemap:
                rolemap["roles"].pop(r["id"],None)
    cat["papeis"]=list(roles.values())
    for r in model["catalogs"]["artifacts"]:
        aid=r["id"];d=field("artifactDetails",aid)
        if aid not in arts:
            arts[aid]={"id":aid,"nome":r["name"],"finalidade":r["description"],"papeis":[],"interacoes":[],"consumidores_ou_participantes_contextuais":[]}
            types["tipos"][aid]=r["details"].get("classification") or "outro"
        if d:
            a=arts[aid]
            for k in ("finalidade","conteudo_minimo","criterios_suficiencia","representacoes","observacoes","tipo","escopo","aplicabilidade","referencias_processo"):
                if k in d:a[k]=d[k]
            for k,f in (("categoryId","categoria_id"),("templateIds","template_ids"),("referenceIds","referencia_ids_externas")):
                if k in d and d[k]:a[f]=d[k]
                elif k in d:a.pop(f,None)
            if "classification" in d:types["tipos"][aid]=d["classification"] or "outro"
            if "relatedArtifactIds" in d:
                prev={x.get("artefato_id"):x for x in a.get("relacionamentos",[])}
                a["relacionamentos"]=[prev.get(x,{"artefato_id":x}) for x in d["relatedArtifactIds"]]
    cat["artefatos"]=list(arts.values())
    for r in model["catalogs"]["enablers"]:
        id=r["id"];d=field("enablerDetails",id)
        if not r["official"]:
            enablers["habilitadores"].append({"id":id,"nome":r["name"],"descricao":r["description"],**{k:r["details"].get(k) for k in ("proposito","capacidades","beneficios","indicadores","orientacao","icone","tom")}})
        if d:
            row=idx(enablers["habilitadores"])[id]
            for k in ("proposito","capacidades","beneficios","indicadores","orientacao","icone","tom"):
                if k in d:row[k]=d[k]
            if "methods" in d:
                profiles["enabler-methods"]=profiles["enabler-methods"] or {**legacy,"metodos":[]}
                profiles["enabler-methods"]["metodos"]=[m for m in profiles["enabler-methods"]["metodos"] if m["habilitador"]!=id]+[{**m,"habilitador":id} for m in d["methods"]]
    for r in model["catalogs"]["guides"]:
        id=r["id"];d=field("guideDetails",id)
        if not r["official"]:
            d=r["details"];path=f"guides/{id}/index.md";ensure("/" not in id and ".." not in id,"ID de guia inválido")
            guides["guides"].append({"id":id,"title":r["name"],"summary":r["description"],"content":path})
        if d:
            row=idx(guides["guides"])[id]
            for k,f in (("categoryId","category"),("keywords","keywords"),("sources","sources"),("roleIds","roleIds"),("artifactIds","artifactIds"),("showFlow","showFlow")):
                if k in d:row[f]=d[k]
            if "content" in d:files[dstprefix+row["content"]]=d["content"]
    # Catalog lists and operating context records retain untouched properties.
    for section,key,container in (("templates","lista","templates"),("references","lista","referencias_externas_reutilizaveis"),("artifactCategories","categorias",None),("contexts","contextos_adicionais",None),("guideCategories","categories","guides")):
        target=guides if container=="guides" else cat[container] if container else cat
        records=target.setdefault(key,[]);index=idx(records)
        for (s,id),r in changed.items():
            if s!=section:continue
            row=index.get(id,{"id":id});row.update(r["fields"]);row["title" if section=="guideCategories" else "nome"]=r["name"]
            if id not in index:records.append(row)
            if profiles["editorial"] and section=="templates" and "referencia" in r["fields"]:profiles["editorial"]["templateReferences"]=[x for x in profiles["editorial"]["templateReferences"] if x["id"]!=id]
    # Move only through explicit structure edits. Existing sections and archival data are preserved.
    if model["process"]["name"]!=p["nome"]:p["nome"]=model["process"]["name"]
    settings=field("processSettings",pid)
    for k in ("modelo_execucao","regra_transicao"):
        if k in settings:p[k]=settings[k]
    if "modelo_execucao" not in settings and model["process"]["description"]!=p.get("modelo_execucao",""):p["modelo_execucao"]=model["process"]["description"]
    def add_macro(m):
        mid=m["id"];sid="SEC-CREATE-"+hashlib.sha256(mid.encode()).hexdigest()[:16]
        sec={"id":sid,"titulo":m["name"],"titulo_original":m["name"],"grupo":"Macroatividades","bloco_ids":[]}
        st["secoes"].append(sec);sections[sid]=sec
        next((n for n in st["navegacao"] if n["titulo"]=="Macroatividades"),st["navegacao"][0])["secao_ids"].append(sid)
        macros[mid]={"id":mid,"nome":m["name"],"natureza":"fluxo_principal","escopo_execucao":"item","guias":[],"papeis_contextuais":[],"subatividades":[]}
        sems[mid]={"macroatividade_id":mid,"secao_id":sid,"objetivo_bloco_ids":[block(sid,mid+"goal",m["description"])],"responsabilidades_contextuais_bloco_ids":[],"subatividades":[]}
        cat["fluxo_principal_mapa"]["etapas"].append({"macroatividade_id":mid})
    def add_activity(a,mid):
        aid=a["id"];sid=sems[mid]["secao_id"]
        h=block(sid,aid+"heading",a["name"],estilo="Heading2")
        content=[block(sid,aid+"goal",a["description"]),block(sid,aid+"flow","",tipo="referencia_estruturada",modo="fluxo_subatividade",referencia_catalogo={"atividade_id":aid})]
        activities[aid]={"id":aid,"nome":a["name"],"resultado_esperado":a["description"],"fluxo_artefatos":[],"guias":[]}
        sem_acts[aid]={"atividade_id":aid,"heading_bloco_id":h,"conteudo_bloco_ids":content,"catalogo_macroatividade_id":mid}
        owners[aid]=mid
    def move_tree(bid,sid):
        blocks[bid]["secao_id"]=sid
        for row in blocks[bid].get("linhas",[]):
            for cell in row["celulas"]:
                for child in cell["bloco_ids"]:move_tree(child,sid)
    for m in model["process"]["macros"]:
        mid=m["id"]
        new_macro=mid not in macros
        if new_macro:add_macro(m)
        row=macros[mid];sem=sems[mid];sid=sem["secao_id"];oldname=row["nome"];row["nome"]=m["name"]
        if oldname!=m["name"]:sections[sid]["titulo"]=m["name"]
        objective="\n".join(blocks[b].get("texto","") for b in sem["objetivo_bloco_ids"] if blocks[b].get("texto"))
        if m["description"]!=objective and not any(k.startswith(("macro::"+mid+"::block:","macro::"+mid+"::rich:")) for k in edits):
            ensure(len(sem["objetivo_bloco_ids"])==1,"Objetivo possui múltiplos blocos: edite as orientações individualmente.")
            text_edit(sem["objetivo_bloco_ids"][0],m["description"])
        md=field("activityDetails",mid)
        for k in ("natureza","escopo_execucao"):
            if md.get(k):row[k]=md[k]
        if new_macro:
            for i,v in enumerate(md.get("orientacoes",[])):
                sem["objetivo_bloco_ids"].append(block(sid,mid+"detail"+str(i),v))
        if (mid,"roles") in explicit or new_macro:
            row["papeis_contextuais"]=[r["entityId"] for r in associations[mid]["roles"]]
            cat.setdefault("responsabilidades_contextuais_macro",{})[mid]={r["entityId"]:r["description"] for r in associations[mid]["roles"] if r["description"]}
        if (mid,"guides") in explicit or new_macro:row["guias"]=[r["entityId"] for r in associations[mid]["guides"]]
        for a in m["activities"]:
            aid=a["id"]; new=aid not in activities
            if new:add_activity(a,mid)
            activity=activities[aid];sa=sem_acts[aid]
            old=owners[aid]
            if old!=mid:
                source=sections[sems[old]["secao_id"]];dest=sections[sid];ids=[sa["heading_bloco_id"],*sa["conteudo_bloco_ids"]]
                for b in ids:
                    source["bloco_ids"].remove(b);dest["bloco_ids"].append(b);move_tree(b,sid)
                sa["catalogo_macroatividade_id"]=mid;owners[aid]=mid
            if activity["nome"]!=a["name"]:text_edit(sa["heading_bloco_id"],a["name"]);activity["nome"]=a["name"]
            if activity.get("resultado_esperado")!=a["description"]:
                oldgoal=activity.get("resultado_esperado","")
                first=next((b for b in sa["conteudo_bloco_ids"] if blocks[b].get("texto")==oldgoal),None)
                if first:text_edit(first,a["description"])
                else:
                    bid=block(sid,aid+"revised-goal",a["description"]);sa["conteudo_bloco_ids"].insert(0,bid)
                activity["resultado_esperado"]=a["description"]
            d=field("activityDetails",aid)
            for k in ("aplicabilidade_execucao","nota_aplicabilidade","referencias_externas_contextuais"):
                if k in d:activity[k]=d[k]
            if d.get("accountable"):profiles["raci"]["accountable"][aid]=d["accountable"]
            if "raci_note" in d:
                if d["raci_note"]:profiles["raci"]["notes"][aid]=d["raci_note"]
                else:profiles["raci"]["notes"].pop(aid,None)
            if d.get("orientacoes") and d["orientacoes"]!=edits.get("activity::"+aid+"::novas_orientacoes"):
                for i,v in enumerate(d["orientacoes"]):sa["conteudo_bloco_ids"].append(block(sid,aid+"detail"+str(i),v))
            if new or (aid,"guides") in explicit:activity["guias"]=[r["entityId"] for r in associations[aid]["guides"]]
            if new or (aid,"roles") in explicit:activity["responsabilidades_contextuais"]={r["entityId"]:r["description"] for r in associations[aid]["roles"] if r["description"]}
            if new or (aid,"artifacts") in explicit or "activity::"+aid+"::artifactLinks" in edits:
                prev={art["id"]:next((r for r in art["interacoes"] if r["atividade_id"]==aid),{}) for art in arts.values()}
                for art in arts.values():art["interacoes"]=[r for r in art["interacoes"] if r["atividade_id"]!=aid]
                activity["fluxo_artefatos"]=[]
                for link in associations[aid]["artifacts"]:
                    detail=copy.deepcopy(link["detail"]); art=arts[link["entityId"]]
                    flow={k:v for k,v in detail.items() if k!="ocorrencias"};activity["fluxo_artefatos"].append(flow)
                    art["interacoes"].append({**prev[art["id"]],"atividade_id":aid,**{k:v for k,v in detail.items() if k!="artefato_id"}})
                    for o in detail["ocorrencias"]:
                        for role in o["papel_ids"]:
                            if role not in {r["papel_id"] for r in art["papeis"]}|set(art.get("consumidores_ou_participantes_contextuais",[])):
                                art["papeis"].append({"papel_id":role,"contribuicao":"Participação definida nas operações associadas."})
            if new or (aid,"enablers") in explicit:
                legacy_refs=enablers.setdefault("orientacoes",{}).get(aid,{})
                enablers.setdefault("ganhos",{})
                selected={l["entityId"]:l["description"] for l in associations[aid]["enablers"]}
                declared=enablers.get("orientacoes_processo",{}).get(aid,{})
                ensure(set(declared)<=selected.keys(),f"{aid}: remova a referência à orientação formal antes de desassociar o habilitador.")
                legacy_kept={eid:text for eid,text in legacy_refs.items() if eid in selected and selected[eid]==text}
                gains={eid:text for eid,text in selected.items() if text and eid not in legacy_kept}
                for name,refs in (("orientacoes",legacy_kept),("ganhos",gains)):
                    if refs: enablers[name][aid]=refs
                    else: enablers[name].pop(aid,None)
        # Macro enabler association uses existing orientation mechanism.
        if new_macro or (mid,"enablers") in explicit:
            ref={r["entityId"]:r["description"] for r in associations[mid]["enablers"] if r["description"]}
            if ref:enablers.setdefault("orientacoes",{})[mid]=ref
            else:enablers.get("orientacoes",{}).pop(mid,None)
        row["subatividades"]=[activities[a["id"]] for a in m["activities"]]
        sem["subatividades"]=[sem_acts[a["id"]] for a in m["activities"]]
    cat["macroatividades"]=[macros[m["id"]] for m in model["process"]["macros"]]
    semantic["macroatividades"]=[sems[m["id"]] for m in model["process"]["macros"]]
    # Keep unchanged structural references; additional links are formal versioned context records.
    cat["associacoes_autoria"]=[{"targetId":a["targetId"],"links":a["additional"]} for a in model["associations"] if a["additional"]]
    # Explicitly bind other governance edits via source records and preserve original block/row IDs.
    for (section,id),r in changed.items():
        if section=="principles":
            if id.startswith("principle-") and id.split("-")[-1].isdigit():
                i=int(id.split("-")[-1])-1
                if i<len(cat["principios"]):cat["principios"][i]=r["fields"]["description"];continue
            cat["principios"].append(r["fields"].get("description") or r["name"])
        elif section=="policies" and id in cat:cat[id].update(r["fields"])
        elif section in ("glossary","guidelines","risks","opportunities","indicators","criteria","playbooks","policies"):
            # Keep original rich table and block content; formal overlay is explicit, not a silent rewrite.
            cat.setdefault("registros_autoria",[]).append(r)
    if any(s=="transversal" for s,_ in changed):
        cat["interacoes_transversais"]=[copy.deepcopy(r["fields"]) for r in model["sections"].get("transversal",[])]
    reconcile_governance(process,model,profiles["editorial"])
    if rolemap and set(rolemap["roles"])!=set(roles):
        raise ValueError("Mapeamento de personagens incompleto: associe os novos papéis antes de gerar a revisão.")
    put("process",process);put("artifact-types",types)
    if enablers["habilitadores"]:put("enablers",enablers)
    elif deleted("enablers"):files.pop(dstprefix+"enablers.json",None)
    if guides["guides"]:put("guides",guides)
    elif deleted("guides"):files.pop(dstprefix+"guides.json",None)
    if rolemap:put("role-map",rolemap)
    for n,profile in profiles.items():
        if profile and (n!="role-profiles" or profile["descriptions"]) and (n!="enabler-methods" or profile["metodos"]):
            save(n,profile)
        elif n in ("role-profiles","enabler-methods"):
            files.pop(f"process-content/{n}/{version}.json",None)
    presentation=get("presentation",{})
    for (section,id),r in changed.items():
        if section=="mapSettings":presentation.update(r["fields"])
        if section=="macroPresentation":
            for k,f in (("shortTitle","shortTitles"),("coordinates","coordinates")):
                if k in r["fields"]:presentation.setdefault(f,{})[id]=r["fields"][k]
    for k in ("shortTitles","coordinates"):drop_keys(presentation.get(k),dead_macros)
    if dead_macros:
        presentation["paths"]=[r for r in presentation.get("paths",[]) if not set(r[:2])&dead_macros]
        # These fields mirror the operational topology and must not retain a
        # stale depiction of the removed station.
        presentation.pop("topology",None);presentation.pop("projecao_grafo",None)
    put("presentation",presentation)
    return files,process,oldflow


# Native governance records use the same table/paragraph and semantic-index
# contracts as the imported process. Stable source IDs are never regenerated.
GOVERNANCE_TABLES = {
    "risks": ("riscos", "Riscos", "Risco", "titulo", ["ID","Risco","Consequência potencial","Controle de referência","Macroatividade"]),
    "opportunities": ("oportunidades", "Oportunidades", "Oportunidade", "titulo", ["ID","Fonte","Oportunidade","Benefício esperado","Ação de potencialização"]),
    "indicators": ("dimensoes_indicadores", "Indicadores", "Dimensão", "dimensao", ["Dimensão","Indicadores e drivers"]),
    "criteria": ("criterios_prontidao_conclusao", "Critérios DoR e DoD", "Nível / item", "nivel_item", ["Nível / item","Condições de referência"]),
}
NATIVE_GOVERNANCE = set(GOVERNANCE_TABLES) | {"glossary","guidelines","playbooks"}

def reconcile_governance(source, model, editorial=None):
    from difflib import SequenceMatcher
    st=source["estrutura"]; sem=source["indices_semanticos"]; blocks=st["blocos"]
    sections=idx(st["secoes"])
    authored={(r["section"],r["id"]) for r in model["draft"].get("extended",{}).get("records",[])}
    def uid(value):return hashlib.sha256(value.encode()).hexdigest()[:20]
    def section(key,title):
        sid="SEC-CREATE-"+uid("governance:"+key)
        if sid not in sections:
            sec={"id":sid,"titulo":title,"titulo_original":title,"grupo":"Governança","bloco_ids":[]}
            sections[sid]=sec;st["secoes"].append(sec)
            nav=next((n for n in st["navegacao"] if n["titulo"]=="Governança"),None)
            if nav is None:
                nav={"id":"NAV-CREATE-GOVERNANCE","titulo":"Governança","secao_ids":[]};st["navegacao"].append(nav)
            nav["secao_ids"].append(sid)
        return sid
    def paragraph(sid,key,value,top=True,style="Normal"):
        bid=sid+"-CREATE-"+uid(key)
        ensure(bid not in blocks,"Colisão de bloco de governança: "+key)
        blocks[bid]={"id":bid,"secao_id":sid,"tipo":"paragrafo","estilo":style,"texto":value,"trechos":[{"texto":value}]}
        if top:sections[sid]["bloco_ids"].append(bid)
        return bid
    def block_text(bid):
        b=blocks[bid]
        if b["tipo"]=="tabela":
            return "\n".join(" | ".join(" ".join(block_text(k) for k in c["bloco_ids"]) for c in row["celulas"]) for row in b["linhas"])
        return b.get("texto",b.get("descricao",""))
    def edit(bid,value):
        b=blocks[bid]
        if block_text(bid)==value:return
        ensure(b["tipo"]=="paragrafo","Edição de governança requer um parágrafo: "+bid)
        runs=b.get("trechos",[])
        old=b.get("texto","")
        ensure(runs and "".join(r.get("texto","") for r in runs)==old and not any(r.get("imagem_id") for r in runs),"Trechos estruturados não podem ser substituídos: "+bid)
        # Reassign only changed characters; unchanged runs keep formatting and links.
        owners=[i for i,r in enumerate(runs) for _ in r.get("texto","")]
        result=[""]*len(runs)
        for op,a,z,c,d in SequenceMatcher(None,old,value,autojunk=False).get_opcodes():
            if op=="equal":
                for j in range(a,z):result[owners[j]]+=old[j]
            else:
                touched=set(owners[a:z])
                if c!=d:
                    target=owners[a] if a<len(owners) else owners[-1] if owners else 0
                    touched.add(target);result[target]+=value[c:d]
                ensure(not any(runs[i].get("link") or runs[i].get("imagem_id") for i in touched),"Edição alteraria link ou imagem da fonte: "+bid)
        for run,new in zip(runs,result):run["texto"]=new
        b["texto"]=value
        if editorial:editorial["paragraphs"]=[r for r in editorial["paragraphs"] if r["id"]!=bid]
    def edit_many(ids,value):
        if "\n".join(block_text(i) for i in ids)==value:return
        if len(ids)==1:edit(ids[0],value);return
        parts=value.split("\n")
        ensure(len(parts)==len(ids),"Preserve a quantidade de parágrafos da fonte ao editar este registro.")
        for bid,txt in zip(ids,parts):edit(bid,txt)
    def headers(table):
        return [" ".join(block_text(i) for i in c["bloco_ids"]) for c in table["linhas"][0]["celulas"]]
    def append_row(table,values):
        bid=table["id"];sid=table["secao_id"];n=max((r["numero"] for r in table["linhas"]),default=0)+1
        cells=[]
        for i,v in enumerate(values):
            cid=f"{bid}-L{n:03}-C{i+1:02}"
            cells.append({"id":cid,"bloco_ids":[paragraph(sid,cid,v,False)]})
        table["linhas"].append({"numero":n,"celulas":cells});return n
    def new_table(sid,key,labels):
        bid=sid+"-CREATE-"+uid("table:"+key)
        ensure(bid not in blocks,"Colisão de tabela: "+key)
        table={"id":bid,"secao_id":sid,"tipo":"tabela","primeira_linha_cabecalho":True,"linhas":[]}
        blocks[bid]=table;sections[sid]["bloco_ids"].append(bid);append_row(table,labels)
        return table
    def apply_cells(row,values):
        table=blocks[row["tabela_id"]]
        labels=headers(table)
        ensure(set(values)<=set(labels),"Coluna não pertence à tabela oficial: "+", ".join(set(values)-set(labels)))
        cells=next(r["celulas"] for r in table["linhas"] if r["numero"]==row["linha"])
        for label,cell in zip(labels,cells):
            if label in values:edit_many(cell["bloco_ids"],values[label])
    def columns(record):
        cols=record["fields"].get("columns",[])
        ensure(all(isinstance(c.get("label"),str) and isinstance(c.get("text"),str) for c in cols),"Colunas inválidas")
        ensure(len({c["label"] for c in cols})==len(cols),"Colunas duplicadas")
        return {c["label"]:c["text"] for c in cols}
    canonical=set()
    for kind,(key,title,namecol,namekey,labels) in GOVERNANCE_TABLES.items():
        rows=sem.setdefault(key,[]); existing=idx(rows)
        for r in model["sections"].get(kind,[]):
            rid=r["id"]; f=r["fields"]; row=existing.get(rid)
            if row is not None:canonical.add((kind,rid))
            if (kind,rid) not in authored and model.get("base"):continue
            vals=columns(r)
            # The index and corresponding title cell must agree.
            name=f.get("nivel_item") or r["name"] if kind=="criteria" else r["name"]
            vals[namecol]=name
            if kind=="opportunities":vals["Fonte"]=f.get("categoria") or vals.get("Fonte","")
            if row:
                apply_cells(row,{k:v for k,v in vals.items() if k in headers(blocks[row["tabela_id"]]) or v})
            else:
                if "ID" in labels:vals["ID"]=rid
                sid=section(kind,title); paragraph(sid,rid+"heading",f.get("categoria") or r["name"],style="Heading2")
                table=new_table(sid,rid,[*labels,*[k for k in vals if k not in labels]])
                row={"id":rid,"secao_id":sid,"tabela_id":table["id"],"linha":append_row(table,[vals.get(k,"") for k in headers(table)])}
                if kind=="criteria":row.pop("secao_id")
                rows.append(row)
            row[namekey]=name
            for k in ("categoria","carater","tipo"):
                if k in f:row[k]=vals["Fonte"] if kind=="opportunities" and k=="categoria" else f[k]
            canonical.add((kind,rid))
    groups=sem.setdefault("diretrizes",[])
    for r in model["sections"].get("guidelines",[]):
        rid=r["id"];f=r["fields"];match=next(((g,x) for g in groups for x in g["regras"]+g.get("controles",[]) if x["id"]==rid),None)
        if match:canonical.add(("guidelines",rid))
        if model.get("base") and ("guidelines",rid) not in authored:continue
        vals=columns(r); control=f.get("kind")=="control"
        if match:
            g,row=match
            ensure(not f.get("group") or f["group"]==g["titulo"],"Alteração de grupo requer uma nova diretriz; grupo da fonte preservado.")
            if "tabela_id" in row:
                if not control:vals["Natureza"]=f.get("natureza",row["natureza"])
                apply_cells(row,{k:v for k,v in vals.items() if k in headers(blocks[row["tabela_id"]]) or v})
            else:edit(row["bloco_id"],vals.get("Diretriz") or r["name"])
            if not control:row["natureza"]=f.get("natureza",row["natureza"])
        else:
            g=next((g for g in groups if g["titulo"]==(f.get("group") or "Diretrizes")),None)
            if g is None:
                sid=section("guidelines:"+str(f.get("group") or "Diretrizes"),f.get("group") or "Diretrizes")
                g={"id":"DIR-CREATE-"+uid(sid),"secao_id":sid,"titulo":f.get("group") or "Diretrizes","regras":[],"controles":[]};groups.append(g)
            sid=g["secao_id"];labels=["Controle","Evidência ou verificação"] if control else ["Natureza","Diretriz"]
            label="Controle" if control else "Diretriz"
            vals[label]=vals.get(label) or r["name"]
            if not control:vals["Natureza"]=f.get("natureza") or "R"
            table=new_table(sid,rid,[*labels,*[k for k in vals if k not in labels]])
            row={"id":rid,"tabela_id":table["id"],"linha":append_row(table,[vals.get(k,"") for k in headers(table)])}
            if not control:row["natureza"]=vals["Natureza"]
            g.setdefault("controles" if control else "regras",[]).append(row)
        canonical.add(("guidelines",rid))
    for kind,key,title in (("glossary","glossario","Glossário"),("playbooks","playbooks_referencia","Playbooks")):
        rows=sem.setdefault(key,[]); existing=idx(rows)
        for r in model["sections"].get(kind,[]):
            rid=r["id"];f=r["fields"];row=existing.get(rid)
            if row:canonical.add((kind,rid))
            if model.get("base") and (kind,rid) not in authored:continue
            if kind=="glossary":
                if row:
                    old=block_text(row["bloco_id"]);term=row["termo"]
                    desc=old[len(term):].lstrip(" —–:-") if old.startswith(term) else old
                    if term!=r["name"] or desc!=f.get("description",""):
                        edit(row["bloco_id"],r["name"]+" — "+f.get("description",""))
                    row["termo"]=r["name"]
                    if "definicao" in row:row["definicao"]=f.get("description","")
                else:
                    sid=section(kind,title);bid=paragraph(sid,rid,r["name"]+" — "+f.get("description",""))
                    rows.append({"id":rid,"termo":r["name"],"bloco_id":bid,"secao_id":sid})
            else:
                if row:
                    if row["titulo"]!=r["name"]:edit(row["heading_bloco_id"],r["name"])
                    row["titulo"]=r["name"];edit_many(row["conteudo_bloco_ids"],f.get("content",""))
                else:
                    sid=section(kind,title)
                    rows.append({"id":rid,"titulo":r["name"],"secao_id":sid,"contexto_ids":[],"heading_bloco_id":paragraph(sid,rid+"heading",r["name"],style="Heading2"),"conteudo_bloco_ids":[paragraph(sid,rid+"content",f.get("content",""))]})
            canonical.add((kind,rid))
    # Playbook context is a native relationship; descriptions remain in the
    # complementary link contract. Respect explicit removals from either view.
    targets={a["targetId"] for a in model["associations"]}
    for row in sem.get("playbooks_referencia",[]):
        rid=row["id"]
        old=row.get("contexto_ids",[])
        linked=[a["targetId"] for a in model["associations"] if any(l["section"]=="playbooks" and l["recordId"]==rid for l in a["additional"])]
        row["contexto_ids"]=[x for x in old if x not in targets or x in linked]+[x for x in linked if x not in old]
    # Policies without a predefined native catalog contract get a formal
    # document section, rather than inventing a schema for an existing policy.
    for r in model["sections"].get("policies",[]):
        if r["id"] in source["catalogo"] or (model.get("base") and ("policies",r["id"]) not in authored):continue
        sid=section("policy:"+r["id"],r["name"])
        sec=sections[sid];sec["titulo"]=r["name"]
        value="\n".join(f"{k}: {v if isinstance(v,str) else json.dumps(v,ensure_ascii=False)}" for k,v in r["fields"].items())
        if sec["bloco_ids"]:edit(sec["bloco_ids"][0],value)
        else:paragraph(sid,r["id"],value)
    return canonical


def deletion_reference_check(model,files,source,version,*,after_flow=False):
    """Fail closed on unresolved structured references in candidate sources."""
    removed=model.get("draft",{}).get("authoring",{}).get("removed",[])
    if not removed:return
    import re
    ids={r["id"] for r in removed}
    found=[]
    def match(value):
        if value in ids:return value
        # Path/fragment references and composite operation keys.
        for i in ids:
            if len(i)>1 and re.search(r"(?:^|[/#])"+re.escape(i)+r"(?:$|[/#?.])",value):return i
        return None
    def scan(v,path):
        if isinstance(v,dict):
            for k,x in v.items():
                if match(k):found.append(path+"/"+k)
                scan(x,path+"/"+k)
        elif isinstance(v,list):
            for i,x in enumerate(v):scan(x,path+"/"+str(i))
        elif isinstance(v,str) and match(v):found.append(path+" ("+v[:90]+")")
    native=copy.deepcopy(source)
    # Audit snapshots are historical evidence, never operational references.
    native.pop("historico_migracao",None);native.pop("validacao_migracao",None)
    native["catalogo"].pop("validacoes",None)
    scan(native,"process.json")
    for path,content in files.items():
        if not path.endswith(".json") or path.endswith("/process.json"):continue
        if path.endswith("/experience.json"):
            obj=json.loads(content);profile=obj.get("profiles",{}).get(obj.get("revisions",{}).get(version),{})
            scan(profile,"experience.json/perfil da candidata");continue
        if not after_flow and ("/relevance/" in path or "/flow-management/" in path):continue
        if "/editorial/" in path:
            # Editorial entries may contain references as text; structured IDs
            # on retained paragraphs are still checked.
            pass
        scan(json.loads(content),path)
    if found:raise ValueError("Exclusão bloqueada — referências remanescentes (remova ou substitua antes):\n"+"\n".join(dict.fromkeys(found)))
