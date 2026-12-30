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
    if rolemap and set(rolemap["roles"])!=set(roles):
        raise ValueError("Mapeamento de personagens incompleto: associe os novos papéis antes de gerar a revisão.")
    put("process",process);put("artifact-types",types)
    if enablers["habilitadores"]:put("enablers",enablers)
    if guides["guides"]:put("guides",guides)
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
    put("presentation",presentation)
    return files,process,oldflow
