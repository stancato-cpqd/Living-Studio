"""Validate and compile external scenario + profile into a self-contained HTML.
Requires Python jsonschema and Node.js. No network or runtime dependencies in HTML.
"""
from pathlib import Path
import argparse,base64,json,subprocess,sys,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
import configuration
from presentation_assets import manifest as load_manifest
from markdown_it import MarkdownIt
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1]; R=ROOT/'runtime'; SRC=R/'src'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def schema(name,data):
    validator=Draft202012Validator(read(ROOT/'contracts'/name)); validator.check_schema(validator.schema)
    errors=list(validator.iter_errors(data))
    if errors:
        e=errors[0]; raise ValueError(f'{name}: /'+ '/'.join(map(str,e.absolute_path))+' — '+e.message)
def require(ok,msg):
    if not ok:raise ValueError(msg)
def artifact_documents(s):
    root=(ROOT/'scenarios'/'documents').resolve()
    events={e['id']:e for e in s['events']}
    parser=MarkdownIt('commonmark',{'html':False,'linkify':False}).enable(['table','strikethrough'])
    # Offline, inert document preview: links and images are text, not network requests.
    parser.renderer.rules['link_open']=lambda *args: '<span class="md-link">'
    parser.renderer.rules['link_close']=lambda *args: '</span>'
    from html import escape
    parser.renderer.rules['image']=lambda tokens,i,*args: '<span class="md-image">[Imagem: '+escape(tokens[i].content)+']</span>'
    pending=[]
    def fence(tokens,i,options,env):
        t=tokens[i]
        if t.info.strip().split()[:1]!=["mermaid"]: return original_fence(tokens,i,options,env)
        pending.append(t.content);return f'<div data-sg-mermaid="{len(pending)-1}"></div>'
    original_fence=parser.renderer.rules["fence"]
    parser.renderer.rules["fence"]=fence
    result={}
    for event_id,rel in s.get('artifactDocuments',{}).items():
        require(event_id in events and events[event_id]['type'] in ('artifact.create','artifact.revise'), 'Documento deve referenciar criação ou revisão: '+event_id)
        path=(root/rel).resolve()
        require(path.is_relative_to(root) and path.is_file() and path.suffix=='.md','Markdown inválido ou inexistente: '+rel)
        require(path.stat().st_size<=262144,'Markdown excede 256 KiB: '+rel)
        source=path.read_text(encoding='utf-8')
        result[event_id]={'source':source,'html':parser.render(source),'filename':path.name}
    if pending:
        from mermaid_render import render_many
        rendered=render_many(tuple(pending))
        for doc in result.values():
            for i,(source,diagram) in enumerate(zip(pending,rendered)):
                placeholder=f'<div data-sg-mermaid="{i}"></div>'
                if "svg" in diagram:
                    uri="data:image/svg+xml;base64,"+base64.b64encode(diagram["svg"].encode()).decode()
                    html=f'<figure class="mermaid-figure"><div class="mermaid-tools"><strong>Mermaid</strong><button type="button" data-diagram-zoom="-1" aria-label="Reduzir diagrama">−</button><button type="button" data-diagram-zoom="1" aria-label="Ampliar diagrama">+</button><button type="button" data-diagram-expand aria-pressed="false">Expandir</button></div><div class="mermaid-scroll" tabindex="0"><img alt="Diagrama Mermaid" src="{uri}"></div></figure>'
                else:
                    html='<figure class="mermaid-figure mermaid-error"><strong>Não foi possível renderizar o diagrama</strong><p>'+escape(diagram["error"])+'</p><pre><code>'+escape(source)+'</code></pre></figure>'
                doc["html"]=doc["html"].replace(placeholder,html)
    return result
def validate(s,p,workflow=None):
    schema('scenario.schema.json',s);schema('presentation.schema.json',p);artifact_documents(s)
    if workflow is not None: schema('workflow.schema.json',workflow); s={**s,'config':{**s.get('config',{}),'workflow':workflow}}
    manifest=load_manifest(p); roles={c['id'] for c in manifest['characters']}; assets={a['id'] for a in manifest['scenes']}
    require(set(s.get('actorAvatars',{}).values())<=roles,'Avatar de ator sem asset');
    for e in s['events']:
        if e['type'] in ('issue.assign','issue.participant.add','issue.executor.set'):
            person=e['payload'].get('person')
            if person:
                role=s.get('actorAvatars',{}).get(person['id'],person['id'])
                if role in roles: require((role=='ai-agent')==(person['kind']=='ai'),'Identidade visual incompatível com o tipo do participante: '+person['id'])
    levels=(workflow or s.get('config',{}).get('workflow') or read(ROOT/'workflows/cpqd.json'))['levels']
    explicit='processStages' in s
    chapters={c['id']:c for c in s['chapters']}; require(len(chapters)==len(s['chapters']),'Capítulos duplicados')
    stages={c['id']:c for c in s.get('processStages',s['chapters'])}
    require(len(stages)==len(s.get('processStages',s['chapters'])),'Etapas duplicadas')
    require(all(c.get('flightLevel') in levels for c in stages.values()),'Flight Level de etapa inexistente no perfil')
    if not explicit: require(set(chapters)<=assets,'Capítulo sem asset')
    ids={e['id']:i+1 for i,e in enumerate(s['events'])};require(len(ids)==len(s['events']),'Eventos duplicados')
    priority_defaults=read(ROOT/'presentation/action-priorities.json')
    for eid in s.get('actionPresentation',{}).get('overrides',{}):
        require(eid in ids and s['events'][ids[eid]-1]['type'] in priority_defaults,'Prioridade referencia evento sem Action Chip: '+eid)
    for scene,actors in p['anchors'].items():
        require(scene in assets,'Cena sem asset: '+scene)
        for actor,a in actors.items():
            require(actor in roles and a[4]>0 and a[5]>0 and a[2]+a[4]<=1.000001 and a[3]+a[5]<=1.000001,'Âncora inválida: '+scene+'/'+actor)
    for ticket,versions in s.get('planSchedules',{}).items():
        created=next((i for i,e in enumerate(s['events'],1) if (e['type'] in ('issue.create','solution.propose','defect.find') and e['payload'].get('id')==ticket) or (e['type']=='experiment.record' and e['id']==ticket)),None)
        require(created is not None,'Plano referencia item inexistente: '+ticket)
        used_events=set()
        for v in versions:
            require(v['atEvent'] in ids and ids[v['atEvent']]>=created and v['start']<=v['end'] and v['atEvent'] not in used_events,'Planejamento inválido: '+ticket)
            used_events.add(v['atEvent'])
    seen=set(); prev=0; used=[]; beats=[]; overrides={}
    for i,b in enumerate(s['beats']):
        require(b['id'] not in seen,'Quadro duplicado: '+b['id']);seen.add(b['id']);c=b['chapter'];a=b['speaker'];require(c in chapters,'Capítulo não declarado: '+c);require(a in roles,'Papel inexistente: '+a)
        if c not in used:used.append(c)
        cursor=0 if b['throughEvent'] is None else ids.get(b['throughEvent']);require(cursor is not None and cursor>=prev,'Cursor inválido ou regressivo: '+b['id']);prev=cursor
        if explicit:
            require('scene' in b and 'processStage' in b,'Quadro sem scene/processStage: '+b['id'])
            stage=b['processStage'];require(stage is None or stage in stages,'Etapa inexistente: '+b['id'])
            require(b.get('flightLevel',stages.get(stage,{}).get('flightLevel')) in levels,'Flight Level inexistente ou ausente fora do processo: '+b['id'])
            visual=b['scene']
        else:
            require(not any(k in b for k in ('scene','processStage','flightLevel')),'Declare processStages para desacoplar o roteiro')
            visual=p['visualOverrides'].get(c,{}).get(a,c)
        require(visual in assets and a in p['anchors'].get(visual,{}),'Sem âncora do falante: '+b['id']+' '+visual+'/'+a)
        if visual!=c:overrides[str(i)]=visual
        beats.append([cursor,c,a,b['text']])
    notice_ids=set()
    for n in s.get('notices',[]):
        require(n['id'] not in notice_ids and n['id'] not in seen, 'ID de aviso duplicado: '+n['id']);notice_ids.add(n['id'])
        require(n['beforeBeat'] in seen, 'Aviso sem quadro de referência: '+n['beforeBeat'])
    require(used==list(chapters),'Ordem da primeira visita deve seguir chapters; todos devem ser usados')
    require(prev==len(s['events']),'Último quadro deve cobrir todos os eventos')
    # Ensure reducer, not a second implementation, is the authority for semantic rules.
    code="const E=require(process.argv[1]);let s=JSON.parse(require('fs').readFileSync(0,'utf8'));try{let x=E.initial(s.config);for(const e of s.events){try{x=E.apply(x,e)}catch(err){throw Error(e.id+' ['+e.type+']: '+err.message)}};console.log(JSON.stringify({events:x.index,metrics:E.metrics(x)}))}catch(e){console.error(e.message);process.exit(1)}"
    res=subprocess.run(['node','-e',code,str(SRC/'engine.js')],input=json.dumps(s,ensure_ascii=False),text=True,capture_output=True)
    require(res.returncode==0,'Reducer rejeitou cenário: '+res.stderr.strip())
    return beats,overrides,json.loads(res.stdout)
def build(s,p,out,workflow=None,terminology=None,metrics_profile=None):
    if metrics_profile is not None: configuration.validate("metrics-profile",metrics_profile)
    if terminology is None: terminology=configuration.resolve()["terminology"]
    configuration.validate("terminology",terminology)
    beats,overrides,result=validate(s,p,workflow)
    if workflow is not None: s={**s,'config':{**s.get('config',{}),'workflow':workflow}}
    manifest=load_manifest(p)
    def uri(rel):
        path=R/rel;return 'data:image/'+('webp' if path.suffix=='.webp' else 'png')+';base64,'+base64.b64encode(path.read_bytes()).decode()
    cast=[dict(id=c['id'],role=c['role'],avatar=uri(c['avatar']),body=uri(c['body'])) for c in manifest['characters']]
    chapters={c['id']:[c['title'],c['subtitle'],c['description'],str(i+1).zfill(2)] for i,c in enumerate(s['chapters'])}
    explicit='processStages' in s
    stages=s.get('processStages',s['chapters']); stage_by={c['id']:c for c in stages}
    dimensions=[dict(chapter=b['chapter'],stage=b['processStage'] if explicit else b['chapter'],scene=b['scene'] if explicit else overrides.get(str(i),b['chapter']),level=b.get('flightLevel',stage_by.get(b.get('processStage') if explicit else b['chapter'],{}).get('flightLevel'))) for i,b in enumerate(s['beats'])]
    data=dict(metricsProfile=metrics_profile,terminology=terminology,actionPriorities={**read(ROOT/'presentation/action-priorities.json'),**s.get('actionPresentation',{}).get('defaults',{})},actionPriorityOverrides=s.get('actionPresentation',{}).get('overrides',{}),decoupled=explicit,processStages=stages,beatDimensions=dimensions,artifactDocuments=artifact_documents(s),actorAvatars=s.get('actorAvatars',{}),scenario={k:v for k,v in s.items() if k not in ('chapters','beats','metricLabels','contractVersion','actorAvatars','notices','artifactDocuments','processStages')},beats=beats,beatIds=[b['id'] for b in s['beats']],notices=s.get('notices',[]),chapterOrder=list(chapters),chapterLevels={c['id']:c.get('flightLevel') for c in s['chapters']},metricLabels=s.get('metricLabels',{}),presentation=dict(id=p["id"],chapters=chapters,anchors=p['anchors'],introMs=p['introMs'],dialogueMs=p['dialogueMs'],visualOverrides=overrides,narrative=p.get('narrative',{}),layout=p.get('layout',{}),onboarding=p.get('onboarding',{}),sound=p.get('sound',{})),beatNarrative=[b.get('narrative',{}) for b in s['beats']],cast=cast,scenes={a['id']:uri(a['file']) for a in manifest['scenes']})
    html=(SRC/'index.html').read_text(); rep={'TOKENS':(SRC/'tokens.css').read_text(),'STYLES':(SRC/'app.css').read_text(),'DATA':'const DATA='+json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+';','ENGINE':(SRC/'engine.js').read_text(),'CLOCK':(SRC/'clock.js').read_text(),'NARRATIVE':(SRC/'narrative.js').read_text(),'APP':(SRC/'onboarding.js').read_text()+'\n'+(SRC/'sound.js').read_text()+'\n'+(SRC/'roadmap.js').read_text()+'\n'+(SRC/'app.js').read_text()}
    html=re.sub(r'/\*([A-Z]+)\*/',lambda m:rep.get(m.group(1),m.group(0)),html)
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(html,encoding='utf-8');return result
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('--scenario',type=Path,default=ROOT/'scenarios/antifraude.ownership.demo.json');cli.add_argument('--profile',type=Path,default=ROOT/'presentation/soft-glass.profile.json');cli.add_argument('--out',type=Path,default=ROOT/'examples/simulation-lab.html');cli.add_argument('--workflow',type=Path);cli.add_argument('--validate-only',action='store_true');args=cli.parse_args()
    try:
        s,p=read(args.scenario),read(args.profile);w=read(args.workflow) if args.workflow else None;result=validate(s,p,w)[2] if args.validate_only else build(s,p,args.out,w);print(json.dumps(result,ensure_ascii=False))
    except (ValueError,OSError) as e:print(str(e),file=sys.stderr);sys.exit(1)
