import {useEffect,useMemo,useState} from 'react';
import {ReactFlow,Background,Controls,Handle,Position,MarkerType,applyNodeChanges,type Node,type Edge,type NodeProps,type NodeChange,type Connection} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import {transitionLabel,type Draft,type Transition} from './model';

type FlowNode = Node<{name:string;macro:string;origin:boolean},'activity'>;
const nodeTypes={activity:ActivityNode};
function ActivityNode({data,selected}:NodeProps<FlowNode>){return <div className={'flow-node '+(selected?'flow-selected ':'')+(data.origin?'flow-origin':'')}>
 <Handle type="target" position={Position.Left} className="port" aria-label="Entrada"/>
 <div className="flow-node-macro">{data.macro}</div><strong>{data.name}</strong>
 <Handle type="source" position={Position.Right} className="port" aria-label="Saída"/>
 </div>;}
type Props={draft:Draft;selectedActivity?:string;selectedEdge?:string;origin?:string;dark:boolean;onActivity:(id:string)=>void;onTransition:(id:string)=>void;onConnect:(source:string,target:string)=>void;};
export default function Flow({draft,selectedActivity,selectedEdge,origin,dark,onActivity,onTransition,onConnect}:Props){
 const createNodes=(previous:FlowNode[]=[])=>draft.macros.flatMap((m,mi)=>m.activities.map((a,ai)=>{
 const prev=previous.find(n=>n.id===a.id);
 return {...prev,id:a.id,type:'activity' as const,position:prev?.position??{x:mi*340,y:ai*145},data:{name:a.name,macro:m.name,origin:origin===a.id},selected:selectedActivity===a.id,ariaLabel:a.name+' — '+m.name};
 }));
 const [nodes,setNodes]=useState<FlowNode[]>(()=>createNodes());
 useEffect(()=>{setNodes(previous=>createNodes(previous));},[draft.macros,origin,selectedActivity]);
 const edges=useMemo<Edge[]>(()=>draft.transitions.map(t=>makeEdge(t,selectedEdge===t.id,dark)),[draft.transitions,selectedEdge,dark]);
 function onNodesChange(changes:NodeChange<FlowNode>[]){setNodes(previous=>applyNodeChanges(changes,previous));}
 function connect(c:Connection){if(c.source&&c.target)onConnect(c.source,c.target);}
 return <div className="flow-area">{nodes.length? <ReactFlow<FlowNode,Edge> nodes={nodes} edges={edges} nodeTypes={nodeTypes} onNodesChange={onNodesChange} onNodeClick={(_,n)=>onActivity(n.id)} onEdgeClick={(_,e)=>onTransition(e.id)} onConnect={connect} isValidConnection={c=>c.source!==c.target} nodesConnectable nodesDraggable elementsSelectable deleteKeyCode={null} fitView fitViewOptions={{padding:.20,maxZoom:1}} minZoom={.2} maxZoom={2} colorMode={dark?'dark':'light'} proOptions={{hideAttribution:false}} ariaLabelConfig={{ 'node.a11yDescription.default':'Atividade. Enter seleciona; setas movem a posição visual.', 'edge.a11yDescription.default':'Transição. Enter seleciona.' }} onNodeDoubleClick={(_,n)=>onActivity(n.id)}>
 <Background gap={18} size={1}/><Controls showInteractive={false} position="bottom-left"/>
 </ReactFlow>:<div className="empty"><div className="empty-icon">◇</div><h3>Sem atividades no fluxo</h3><p>Crie atividades na estrutura para começar a conectar.</p></div>}</div>
}
function makeEdge(t:Transition,selected:boolean,dark:boolean):Edge{
 const color=t.kind==='conditional'?(dark?'#f7bc65':'#a76a12'):t.kind==='otherwise'?(dark?'#bc93f6':'#7952b3'):(dark?'#79b8ef':'#356d9c');
 const label=transitionLabel(t);return {id:t.id,source:t.source,target:t.target,type:'smoothstep',selected,selectable:true,interactionWidth:24,ariaLabel:'Transição '+label,label:t.kind==='direct'?undefined:label.length>28?label.slice(0,26)+'…':label,markerEnd:{type:MarkerType.ArrowClosed,color,width:18,height:18},style:{stroke:color,strokeWidth:selected?3.5:2.2,strokeDasharray:t.kind==='otherwise'?'7 4':undefined},labelStyle:{fill:dark?'#fff':color,fontWeight:700,fontSize:11},labelBgStyle:{fill:dark?'#25364a':'#fff',fillOpacity:.96},labelBgPadding:[6,4],labelBgBorderRadius:5};
}
