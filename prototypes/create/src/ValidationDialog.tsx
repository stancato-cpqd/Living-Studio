import {useEffect,useRef} from 'react';

export type ValidationResult={ok:boolean;checks:string[];warnings:string[];error?:string};
export default function ValidationDialog({result,onClose,onGenerate}:{result:ValidationResult;onClose:()=>void;onGenerate:()=>void}){
 const dialog=useRef<HTMLDialogElement>(null);
 useEffect(()=>{dialog.current?.showModal();},[]);
 return <dialog ref={dialog} className="review-dialog validation-dialog" aria-labelledby="check-title" onCancel={e=>{e.preventDefault();onClose();}}>
  <div className="review-head"><div><h2 id="check-title">Validação da minuta</h2><p>Conferência estrutural antes de gerar o pacote oficial.</p></div><button onClick={onClose}>Fechar</button></div>
  <div className="validation-content">
   <div className={'validation-outcome '+(result.ok?(result.warnings.length?'warning':'success'):'failure')} role="status"><strong>{result.ok?(result.warnings.length?'Minuta válida com avisos':'Minuta estruturalmente válida'):'Minuta com erros'}</strong><p>{result.ok?'A estrutura e as referências verificadas estão consistentes.':'Corrija o problema indicado antes de gerar o pacote.'}</p></div>
   {result.checks.length>0&&<><h3>Verificações concluídas</h3><ul>{result.checks.map(check=><li key={check}>✓ {check}</li>)}</ul></>}
   {result.error&&<div className="material-error" role="alert"><strong>Erro encontrado</strong><pre>{result.error}</pre></div>}
   {result.warnings.length>0&&<><h3>Avisos de fluxo ({result.warnings.length})</h3><ul>{result.warnings.map((warning,i)=><li key={i}>{warning}</li>)}</ul></>}
   <p className="hint">O download dos JSONs oficiais exige uma validação completa pelo motor canônico. A validação estrutural não publica conteúdo nem confirma a aprovação normativa.</p>
  </div>
  <div className="validation-actions"><button onClick={onClose}>Voltar ao editor</button><button className="primary" disabled={!result.ok} onClick={onGenerate}>Gerar pacote validado</button></div>
 </dialog>;
}
