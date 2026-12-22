/* One accessible, top-layer condition disclosure shared by process and journey. */
(() => {
  const svgNS = 'http://www.w3.org/2000/svg';
  function icon() {
    const svg = document.createElementNS(svgNS, 'svg');
    for (const [key, value] of Object.entries({class:'artifact-condition-icon', viewBox:'0 0 24 24', fill:'none', stroke:'currentColor', 'stroke-width':'1.8','stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true',focusable:'false'})) svg.setAttribute(key,value);
    for (const [tag, attrs] of [['circle',{cx:6,cy:5,r:2}],['circle',{cx:6,cy:19,r:2}],['circle',{cx:18,cy:5,r:2}],['path',{d:'M6 7v10M18 7a12 12 0 0 1-12 12'}]]) {
      const node = document.createElementNS(svgNS,tag);
      for (const [key,value] of Object.entries(attrs)) node.setAttribute(key,value);
      svg.append(node);
    }
    return svg;
  }
  function makeBadge(item, artifact) {
    if (!item?.conditions?.some(c => c.conditional)) return null;
    const button=document.createElement('button');
    button.type='button';
    button.className='artifact-action action-'+item.tone+' artifact-action-conditional';
    button.dataset.operationConditions=JSON.stringify(item.conditions);
    button.dataset.operationTitle=artifact+' · '+item.label;
    button.setAttribute('aria-haspopup','dialog');
    button.setAttribute('aria-label',item.label+' — '+(item.conditions.some(c=>!c.conditional)?'inclui condição':'operação condicional')+'. Consultar condição de '+artifact);
    const text=document.createElement('span'); text.textContent=item.label;
    button.append(icon(),text);
    return button;
  }
  window.LivingArtifactConditions = {badge:makeBadge};
  let dialog, opener;
  function ensureDialog() {
    if (dialog) return dialog;
    dialog=document.createElement('dialog');
    dialog.className='artifact-condition-dialog';
    dialog.setAttribute('aria-labelledby','artifact-condition-title');
    dialog.innerHTML='<h2 id="artifact-condition-title"></h2><ul></ul><form method="dialog"><button autofocus>Fechar</button></form>';
    dialog.addEventListener('close',()=> {
      if(opener?.isConnected) opener.focus({preventScroll:true});
      opener=null;
    });
    dialog.addEventListener('click', event=>{
      if(event.target===dialog){
        const rect=dialog.getBoundingClientRect();
        if(event.clientX<rect.left||event.clientX>rect.right||event.clientY<rect.top||event.clientY>rect.bottom) dialog.close();
      }
    });
    document.body.append(dialog);
    return dialog;
  }
  document.addEventListener('click',event=>{
    const button=event.target.closest?.('[data-operation-conditions]');
    if(!button||event.defaultPrevented) return;
    event.preventDefault();
    event.stopPropagation();
    let conditions;
    try {conditions=JSON.parse(button.dataset.operationConditions);} catch {return;}
    if(!Array.isArray(conditions)||!conditions.length) return;
    const panel=ensureDialog();
    opener=button;
    panel.querySelector('h2').textContent=button.dataset.operationTitle;
    const list=panel.querySelector('ul'); list.replaceChildren();
    for(const condition of conditions){
      const li=document.createElement('li'), label=document.createElement('strong');
      label.textContent=condition.conditional?'Quando aplicável':'Operação prevista';
      li.append(label);
      const text=document.createElement('span');
      text.textContent=condition.condition||'Condição específica não detalhada na fonte.';
      li.append(text);
      if(condition.context&&condition.context!==condition.condition){
        const p=document.createElement('p');p.textContent=condition.context;li.append(p);
      }
      list.append(li);
    }
    if(!panel.open) panel.showModal();
  },true);
})();
