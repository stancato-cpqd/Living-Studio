import {useEffect,useMemo,useRef,useState} from 'react';
import {ReactFlow,Background,Controls,Handle,Position as PortPosition,MarkerType,applyNodeChanges,type Node,type Edge,type NodeProps,type NodeChange,type Connection,type ReactFlowInstance} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import {transitionLabel,allNodes,controlLabels,resolvedPositions,type Draft,type ControlKind,type Transition,type Position} from './model';
type FlowNode = Node<{name:string;macro:string;origin:boolean;kind:'activity'|ControlKind},'element'>;
const nodeTypes={element:ElementNode};
function ElementNode({data,selected}:NodeProps<FlowNode>){
 const control=data.kind!=='activity';
 const sign=data.kind==='decision'?'×':data.kind==='parallel-split'?'＋':data.kind==='parallel-join'?'＋':data.kind==='start'?'▶':data.kind==='end'?'■':'';
 return <div className={'flow-node '+(control?'control-node '+data.kind+' ':'')+(selected?'flow-selected ':'')+(data.origin?'flow-origin':'')}>
 {data.kind!=='start'&&<><Handle id="in-left" type="target" position={PortPosition.Left} className="port" aria-label="Entrada"/><Handle id="in-right" type="target" position={PortPosition.Right} className="routing-port"/><Handle id="in-top" type="target" position={PortPosition.Top} className="routing-port"/><Handle id="in-bottom" type="target" position={PortPosition.Bottom} className="routing-port"/></>}
 {control?<><span className="control-shape"><span>{sign}</span></span><div className="control-node-text"><small>{controlLabels[data.kind as ControlKind]}</small><strong>{data.name}</strong></div></>:<><div className="flow-node-macro">{data.macro}</div><strong>{data.name}</strong></>}
 {data.kind!=='end'&&<><Handle id="out-right" type="source" position={PortPosition.Right} className="port" aria-label="Saída"/><Handle id="out-left" type="source" position={PortPosition.Left} className="routing-port"/><Handle id="out-top" type="source" position={PortPosition.Top} className="routing-port"/><Handle id="out-bottom" type="source" position={PortPosition.Bottom} className="routing-port"/></>}
 </div>;
}
type Props={readOnly?:boolean;draft:Draft;selectedNode?:string;selectedEdge?:string;origin?:string;dark:boolean;fitVersion:number;onNode:(id:string)=>void;onNodeDoubleClick?:(id:string)=>void;onTransition:(id:string)=>void;onConnect:(source:string,target:string)=>void;onPositions:(p:Position[])=>void;};
export default function Flow({readOnly=false,draft,selectedNode,selectedEdge,origin,dark,fitVersion,onNode,onNodeDoubleClick,onTransition,onConnect,onPositions}:Props){
 const instance=useRef<ReactFlowInstance<FlowNode,Edge>|null>(null);
 const pos=useMemo(()=>new Map(resolvedPositions(draft).map(p=>[p.id,p])),[draft]);
 const createNodes=(previous:FlowNode[]=[]):FlowNode[]=>allNodes(draft).map(a=>{
  const prev=previous.find(n=>n.id===a.id),c=draft.controls.find(c=>c.id===a.id);
  const m=c?draft.macros.find(m=>m.id===c.macroId):draft.macros.find(m=>m.activities.some(x=>x.id===a.id));
  return {...prev,id:a.id,type:'element' as const,position:{x:pos.get(a.id)?.x??0,y:pos.get(a.id)?.y??0},data:{name:a.name,macro:m?.name??'',kind:c?.kind??'activity',origin:origin===a.id},selected:selectedNode===a.id,ariaLabel:a.name+(c?' — '+controlLabels[c.kind]:' — '+(m?.name??''))};
 });
 const [nodes,setNodes]=useState<FlowNode[]>(()=>createNodes());
 useEffect(()=>{setNodes(previous=>createNodes(previous));},[draft,origin,selectedNode]);
 useEffect(()=>{if(fitVersion>0){const timer=setTimeout(()=>void instance.current?.fitView({padding:.18,maxZoom:1,duration:250}),80);return ()=>clearTimeout(timer);}},[fitVersion]);
 const edges=useMemo<Edge[]>(()=>{const positions=new Map(nodes.map(n=>[n.id,n.position]));const counts=new Map<string,number>();return draft.transitions.map(t=>{const a=positions.get(t.source),b=positions.get(t.target);const index=counts.get(t.source)??0;counts.set(t.source,index+1);return makeEdge(t,selectedEdge===t.id,dark,a,b,index);});},[draft.transitions,selectedEdge,dark,nodes]);
 function onNodesChange(changes:NodeChange<FlowNode>[]){setNodes(previous=>applyNodeChanges(changes,previous));const completed=changes.flatMap(c=>c.type==='position'&&c.position&&c.dragging!==true?[{id:c.id,x:c.position.x,y:c.position.y}]:[]);if(!readOnly&&completed.length)onPositions(completed);}
 function connect(c:Connection){if(!readOnly&&c.source&&c.target)onConnect(c.source,c.target);}
 return <div className="flow-area">{nodes.length? <ReactFlow<FlowNode,Edge> nodes={nodes} edges={edges} nodeTypes={nodeTypes} onInit={i=>{instance.current=i;}} onNodesChange={onNodesChange} onNodeClick={(_,n)=>onNode(n.id)} onEdgeClick={(_,e)=>onTransition(e.id)} onConnect={connect} isValidConnection={c=>c.source!==c.target&&draft.controls.find(n=>n.id===c.source)?.kind!=='end'&&draft.controls.find(n=>n.id===c.target)?.kind!=='start'} nodesConnectable={!readOnly} nodesDraggable={!readOnly} elementsSelectable deleteKeyCode={null} fitView fitViewOptions={{padding:.16,maxZoom:1}} minZoom={.08} maxZoom={2} colorMode={dark?'dark':'light'} proOptions={{hideAttribution:false}} ariaLabelConfig={{ 'node.a11yDescription.default':'Elemento de fluxo. Enter seleciona; setas movem a posição visual.', 'edge.a11yDescription.default':'Transição. Enter seleciona.' }} onNodeDoubleClick={(_,n)=>onNodeDoubleClick?.(n.id)}>
 <Background gap={18} size={1}/><Controls showInteractive={false} position="bottom-left"/>
 </ReactFlow>:<div className="empty"><div className="empty-icon">◇</div><h3>Sem elementos no fluxo</h3><p>Crie atividades, eventos ou pontos de decisão para começar.</p></div>}</div>
}
function makeEdge(t:Transition,selected:boolean,dark:boolean,a?:{x:number;y:number},b?:{x:number;y:number},index=0):Edge & {pathOptions:{offset:number;borderRadius:number}}{
 const dx=(b?.x??0)-(a?.x??0),dy=(b?.y??0)-(a?.y??0);
 const vertical=Math.abs(dy)>Math.abs(dx)*.8&&Math.abs(dy)>80;
 const sourceHandle=vertical?(dy>0?'out-bottom':'out-top'):(dx>=0?'out-right':'out-left');
 const targetHandle=vertical?(dy>0?'in-top':'in-bottom'):(dx>=0?'in-left':'in-right');
 const color=t.kind==='conditional'?(dark?'#f7bc65':'#a76a12'):t.kind==='otherwise'?(dark?'#bc93f6':'#7952b3'):(dark?'#79b8ef':'#356d9c');
 const label=transitionLabel(t);return {id:t.id,source:t.source,target:t.target,sourceHandle,targetHandle,type:'smoothstep',pathOptions:{offset:16+(index%4)*10,borderRadius:10},selected,selectable:true,interactionWidth:24,ariaLabel:'Transição '+label,label:t.kind==='direct'?undefined:label.length>28?label.slice(0,26)+'…':label,markerEnd:{type:MarkerType.ArrowClosed,color,width:18,height:18},style:{stroke:color,strokeWidth:selected?3.5:2.2,strokeDasharray:t.kind==='otherwise'?'7 4':undefined},labelStyle:{fill:dark?'#fff':color,fontWeight:700,fontSize:12},labelBgStyle:{fill:dark?'#25364a':'#fff',fillOpacity:.96},labelBgPadding:[6,4],labelBgBorderRadius:5};
}
