"""Optional typed execution graph, separate from a version's presentation projection."""

KINDS = {'sequencia', 'retorno', 'ciclo', 'acionamento', 'habilitacao', 'consolidacao'}
SCOPES = {'solucao','entrega_ou_item','capacidade_compartilhada','item','versao_software'}


def groups(flow):
    """Collect stable group IDs and recursively resolve their real member stations."""
    seen = {}
    def visit(node):
        if 'macroatividade_id' in node:
            return [node['macroatividade_id']]
        key = node.get('id')
        if not isinstance(key, str) or not key or key in seen:
            raise ValueError('Agrupamento sem ID único')
        seen[key] = None
        members = [member for child in node['etapas'] for member in visit(child)]
        seen[key] = {'members': members, 'title': node['titulo'], 'kind': node['tipo']}
        return members
    for node in flow['etapas']:
        visit(node)
    return seen


def validate_execution_graph(catalog, macros):
    graph = catalog.get('grafo_execucao')
    if graph is None:
        return
    if graph.get('schema_version') != 1:
        raise ValueError('Versão do grafo de execução desconhecida')
    flow = catalog['fluxo_principal_mapa']
    grouped = groups(flow)
    if set(grouped) & macros.keys():
        raise ValueError('ID de grupo conflita com estação')
    support = set(flow['apoio'])
    for key, macro in macros.items():
        if macro.get('natureza') != ('habilitacao' if key in support else 'fluxo_principal'):
            raise ValueError(f'Natureza incompatível com o fluxo: {key}')
        if macro.get('escopo_execucao') not in SCOPES:
            raise ValueError(f'Escopo desconhecido: {key}')
    seen = set()
    for r in graph['relacoes']:
        if not isinstance(r.get('id'), str) or not r['id'] or r['id'] in seen or r.get('tipo') not in KINDS:
            raise ValueError('Relação sem ID único ou tipo conhecido')
        seen.add(r['id'])
        if r.get('origem') not in macros or r.get('destino') not in macros or not r.get('condicao'):
            raise ValueError('Relação sem estações ou condição válidas')
        if r['tipo'] in {'sequencia','consolidacao'} and ({r['origem'],r['destino']} & support):
            raise ValueError('Habilitação não pode ser passagem compulsória')
        if r['tipo'] == 'habilitacao' and r['origem'] not in support:
            raise ValueError('Habilitação deve partir de uma capacidade')
        if r['tipo'] == 'acionamento' and r['destino'] not in support:
            raise ValueError('Acionamento precisa apontar para habilitação')
        if r['tipo'] == 'ciclo' and (
                macros[r['origem']]['escopo_execucao'] != macros[r['destino']]['escopo_execucao']
                or {r['origem'], r['destino']} & support):
            raise ValueError('Ciclo normal deve permanecer no mesmo escopo de trabalho')


    validate_detailed_graph(catalog, macros)

    # A formal record's participants must cover every declared operation.
    roles={p['id'] for p in catalog['papeis']}
    for artifact in catalog['artefatos']:
        participants={r['papel_id'] for r in artifact['papeis']} | set(artifact.get('consumidores_ou_participantes_contextuais',[]))
        if not participants <= roles:
            raise ValueError(f"Papel desconhecido na ficha {artifact['id']}")
        for interaction in artifact['interacoes']:
            for occurrence in interaction['ocorrencias']:
                declared=set(occurrence['papel_ids'])
                actual={r['papel_id'] for op in occurrence['por_operacao'] for r in op['responsabilidades']}
                if declared != actual or not actual <= participants:
                    raise ValueError(f"Papéis divergentes na operação de {artifact['id']}")
                if set(occurrence['operacoes']) != {op['operacao'] for op in occurrence['por_operacao']}:
                    raise ValueError(f"Operações divergentes na ficha {artifact['id']}")


def validate_detailed_graph(catalog, macros):
    """Validate the optional authored activity graph without changing the macro BPMN."""
    detailed = catalog.get("grafo_execucao", {}).get("bpmn_detalhado")
    if detailed is None:
        return
    if detailed.get("schemaVersion") != 1:
        raise ValueError("Versão de grafo detalhado desconhecida")
    owners = {a["id"]: mid for mid, m in macros.items() for a in m["subatividades"]}
    controls = {c["id"]: c for c in detailed.get("controls", [])}
    nodes = {n["id"]: n for n in detailed.get("nodes", [])}
    if (len(nodes) != len(detailed.get("nodes", [])) or len(controls) != len(detailed.get("controls", []))
            or owners.keys() & controls.keys() or nodes.keys() != owners.keys() | controls.keys()):
        raise ValueError("Cobertura de nós do grafo detalhado inválida")
    kinds = {"start":"startEvent","end":"endEvent","decision":"exclusiveGateway","parallel-split":"parallelGateway","parallel-join":"parallelGateway"}
    for key, node in nodes.items():
        if key in owners:
            if node.get("macro") != owners[key] or node.get("kind") != "task":
                raise ValueError("Atividade detalhada fora da macroatividade")
        elif node.get("kind") != kinds.get(controls[key].get("kind")) or controls[key].get("macroId") not in (None, *macros):
            raise ValueError("Controle detalhado inválido")
        if any(type(node.get(v)) is not int or node[v] < 0 for v in ("column","row")):
            raise ValueError("Posição BPMN inválida")
    edges=set(); ids=set(); otherwise=set()
    for edge in detailed.get("flows", []):
        src,dst=edge.get("source"),edge.get("target"); key=edge.get("id"); kind=edge.get("kind")
        if not key or key in ids or src not in nodes or dst not in nodes or src==dst or (src,dst) in edges:
            raise ValueError("Conexão detalhada inválida")
        if controls.get(src,{}).get("kind")=="end" or controls.get(dst,{}).get("kind")=="start":
            raise ValueError("Conexão incompatível com evento")
        if kind not in ("direct","conditional","otherwise") or kind=="conditional" and not edge.get("condition"):
            raise ValueError("Condição detalhada inválida")
        if kind=="otherwise":
            if src in otherwise: raise ValueError("Mais de uma saída alternativa")
            otherwise.add(src)
        ids.add(key); edges.add((src,dst))
    positions=detailed.get("layout",[])
    if len({p.get("id") for p in positions})!=len(positions) or any(p.get("id") not in nodes for p in positions):
        raise ValueError("Layout detalhado inválido")


def projection(catalog, profile):
    """Resolve presentation aggregation against authoritative relationships."""
    group_index = groups(catalog['fluxo_principal_mapa'])
    macros = {m['id'] for m in catalog['macroatividades']}
    relations = {r['id']: r for r in catalog['grafo_execucao']['relacoes']}
    used = set()
    result = []
    def members(key):
        if key in group_index: return set(group_index[key]['members'])
        if key in macros: return {key}
        raise ValueError(f'Extremo de agregação desconhecido: {key}')
    for a in profile.get('agregacoes', []):
        source, target = members(a['origem']), members(a['destino'])
        ids = a['relacoes']
        if not ids or used.intersection(ids) or len(set(ids)) != len(ids):
            raise ValueError('Agregação vazia ou duplicada')
        for key in ids:
            if key not in relations:
                raise ValueError(f'Relação desconhecida: {key}')
            r = relations[key]
            if r['origem'] not in source or r['destino'] not in target or r['tipo'] != a['tipo']:
                raise ValueError(f'Agregação incompatível com relação real: {key}')
        if len({relations[key]['condicao'] for key in ids}) != 1:
            raise ValueError('Agregação mistura condições distintas')
        used.update(ids)
        result.append({**a, 'members': sorted(source|target)})
    return group_index, result, used


def layout_execution(profile, catalog, presentation):
    """Lay out the declared sequence and lateral capabilities without ID-specific logic.

    Secondary relations are shown as accessible contextual records, not crossing lines.
    """
    flow = catalog['fluxo_principal_mapa']
    gs, aggregates, covered = projection(catalog, presentation)
    rows = []
    def visit(node):
        if 'macroatividade_id' in node:
            rows.append([node['macroatividade_id']])
        elif node['tipo'] == 'paralelo' and all('macroatividade_id' in n for n in node['etapas']):
            rows.append([n['macroatividade_id'] for n in node['etapas']])
        else:
            for child in node['etapas']: visit(child)
    for node in flow['etapas']: visit(node)
    by_id = {n['macroatividade_id']:n for n in profile['stations']}
    # Reserve a symmetric canvas around the main axis, with a lateral support
    # lane. A capacity must never move the primary sequence off its center.
    station_width = 164
    main_width = max(420, 195 * max(map(len,rows)) + 40)
    width = max(main_width, 2 * (main_width // 2 + 116)) if flow['apoio'] else main_width
    primary_x = width//2
    for i,row in enumerate(rows):
        y=220+235*i
        for j,key in enumerate(row):
            x=primary_x+(2*j-len(row)+1)*95
            by_id[key]={**by_id[key],'x':x,'y':y,'width':station_width,'rules':()}
    bounds={}
    for key, group in gs.items():
        nodes=[by_id[k] for k in group['members']]
        bounds[key]={'x':min(n['x']-station_width/2 for n in nodes)-14,
                     'y':min(n['y']-station_width*.95 for n in nodes)-35,
                     'right':max(n['x']+station_width/2 for n in nodes)+14,
                     'bottom':max(n['y'] for n in nodes)+20,
                     'title':group['title'], 'kind':group['kind'], 'wide': len({n['x'] for n in nodes}) > 1}
    for i,key in enumerate(flow['apoio']):
        agg=next((a for a in aggregates if a['origem']==key),None)
        target=bounds.get(agg['destino']) if agg else None
        y=(target['y']+target['bottom'])/2+station_width*.4 if target else 220+235*i
        if i:
            y=max(y, last_support_y+190)
        last_support_y=y
        by_id[key]={**by_id[key],'x':width-104,'y':y,'width':station_width,'rules':()}
    height=max(max(n['y'] for n in by_id.values())+45,max((b['bottom'] for b in bounds.values()),default=0)+26)
    def station_edge(a,b):
        x,y=a['x'],a['y']+5
        tx,ty=b['x'],b['y']-station_width*.95
        mid=(y+ty)/2
        return f'M{x} {y} V{mid} H{tx} V{ty}'
    def endpoint(key):
        if key in bounds: return bounds[key]
        n=by_id[key]
        return {'x':n['x']-station_width/2,'right':n['x']+station_width/2,'y':n['y']-station_width*.95,'bottom':n['y']}
    edges=[]
    # Cross-group sequence edges are a visual projection only: all original
    # conditions remain distinct in the selected stations' contextual lists.
    # The outer visible group owns a station; parallel subgroups are not drawn.
    owner = {}
    for group, data in gs.items():
        if data['kind'] != 'paralelo':
            for member in data['members']:
                owner.setdefault(member, group)
    derived = {}
    for r in catalog['grafo_execucao']['relacoes']:
        if r['tipo']=='sequencia' and r['id'] not in covered:
            a,b=r['origem'],r['destino']
            source,target=owner.get(a,a),owner.get(b,b)
            if source == target or (source == a and target == b):
                edges.append({'from':a,'to':b,'path':station_edge(by_id[a],by_id[b]),'return':False,'conditional':False})
            else:
                entry=derived.setdefault((source,target),{'origem':source,'destino':target,
                    'tipo':'sequencia','members':set()})
                entry['members'].update((a,b))
    for a in [*aggregates, *({**d,'members':sorted(d['members'])} for d in derived.values())]:
        source,target=endpoint(a['origem']),endpoint(a['destino'])
        if a['tipo']=='habilitacao':
            y=(source['y']+source['bottom'])/2
            ty=max(target['y']+8,min(target['bottom']-8,y))
            sx,tx=source['x'],target['right']
            mid=(sx+tx)/2
            path=f'M{sx} {y} H{mid} V{ty} H{tx}'
        else:
            sx=(source['x']+source['right'])/2;tx=(target['x']+target['right'])/2
            y,ty=source['bottom'],target['y']; mid=(y+ty)/2
            path=f'M{sx} {y} V{ty}' if sx==tx else f'M{sx} {y} V{mid} H{tx} V{ty}'
        edge={'from':a['origem'],'to':a['destino'],'path':path,'return':False,
          'conditional':a['tipo']=='habilitacao','members':a['members'],'kind':a['tipo']}
        if a.get('rotulo') and a['tipo']!='habilitacao':
            edge['label']={'text':a['rotulo'],'x':max(sx,tx)+9,'y':mid-3}
        edges.append(edge)
    # A normal backward cycle between vertically adjacent members of the same
    # work group is a solid path, distinct from a contextual exceptional return.
    for relation in catalog['grafo_execucao']['relacoes']:
        if relation['tipo'] != 'ciclo':
            continue
        source, target = relation['origem'], relation['destino']
        a, b = by_id[source], by_id[target]
        if source == target or owner.get(source) != owner.get(target):
            continue  # Internal release cycles are described in the contextual list.
        if a['x'] == b['x'] and 0 < a['y'] - b['y'] <= 235:
            x = a['x'] - station_width / 2
            side = x - 24
            sy, ty = a['y'] - station_width * .46, b['y'] - station_width * .46
            edges.append({'from': source, 'to': target,
                          'path': f'M{x} {sy} H{side} V{ty} H{x}',
                          'return': False, 'conditional': False, 'kind': 'ciclo'})
    # Individual lateral enablement routes share a corridor; show only in focus.
    contextual=[]
    for relation in catalog['grafo_execucao']['relacoes']:
        if relation['tipo'] not in {'habilitacao','acionamento'}: continue
        source,target=relation['origem'],relation['destino']
        a,b=by_id[source],by_id[target]
        # Use the list fallback when both stations occupy the same lane or the path would intersect artwork.
        if abs(a['x']-b['x']) < station_width+24: continue
        direction=1 if b['x']>a['x'] else -1
        sx,tx=a['x']+direction*station_width/2,b['x']-direction*station_width/2
        sy,ty=a['y']-station_width*.46,b['y']-station_width*.46
        mid=(sx+tx)/2
        blocked=False
        for k,n in by_id.items():
            if k in {source,target}:continue
            lo,hi=n['x']-station_width/2,n['x']+station_width/2
            top,bottom=n['y']-station_width*.95,n['y']
            if (lo<mid<hi and min(sy,ty)<bottom and max(sy,ty)>top
                or top<sy<bottom and min(sx,mid)<hi and max(sx,mid)>lo
                or top<ty<bottom and min(mid,tx)<hi and max(mid,tx)>lo):
                blocked=True
        if blocked:continue
        contextual.append({'from':source,'to':target,'path':f'M{sx} {sy} H{mid} V{ty} H{tx}',
                         'return':False,'conditional':True,'contextual':True,'kind':relation['tipo']})
    return {**profile,'stations':list(by_id.values()),'world':{'width':width,'height':height},
            'edges':edges,'groups':[b for b in bounds.values() if b['kind'] != 'paralelo'],'parallel_rows':(),'has_rules':False,
            'context_relations':catalog['grafo_execucao']['relacoes'], 'context_edges':contextual,
            'group_titles':{key:g['title'] for key,g in gs.items()}}
