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
    if (!item?.conditions?.length) return null;
    const group=document.createDocumentFragment();
    for (const flow of ['normal','alternativo']) {
      const conditions=item.conditions.filter(c => (c.flow || 'normal') === flow);
      if (!conditions.length) continue;
      const alternate=flow==='alternativo';
      const actionable=alternate||conditions.some(c=>c.conditional||c.condition||c.context);
      const badge=document.createElement(actionable?'button':'span');
      badge.className='artifact-action action-'+item.tone;
      if(actionable){
        badge.type='button';
        badge.classList.add('artifact-action-disclosure');
        if(alternate) badge.classList.add('artifact-action-alternative');
        badge.dataset.operationConditions=JSON.stringify(conditions);
        badge.dataset.operationTitle=artifact+' · '+item.label;
        badge.setAttribute('aria-haspopup','dialog');
        badge.setAttribute('aria-label',item.label+(alternate?' — fluxo alternativo':'')+'. Consultar condições e contexto de '+artifact);
      }
      const text=document.createElement('span'); text.textContent=item.label;
      if(alternate) badge.append(icon());
      badge.append(text);
      group.append(badge);
    }
    return group;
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
      label.textContent=(condition.flow==='alternativo'?'Fluxo alternativo · ':'')+(condition.conditional?'Quando aplicável':'Operação prevista');
      li.append(label);
      const text=document.createElement('span');
      text.textContent=condition.condition||(condition.conditional?'Condição específica não detalhada na fonte.':'Conforme a atividade prevista.');
      li.append(text);
      if(condition.context&&condition.context!==condition.condition){
        const p=document.createElement('p');p.textContent=condition.context;li.append(p);
      }
      list.append(li);
    }
    if(!panel.open) panel.showModal();
  },true);

  let tooltip, activeBadge;
  const badgeSelector = '[data-responsibility]';
  function dismissResponsibility() {
    if (!activeBadge) return;
    activeBadge.removeAttribute('aria-describedby');
    tooltip.hidePopover();
    activeBadge = null;
  }
  function showResponsibility(badge) {
    if (badge === activeBadge) return;
    dismissResponsibility();
    if (!tooltip) {
      tooltip = document.createElement('div');
      tooltip.id = 'responsibility-tooltip';
      tooltip.setAttribute('popover', 'manual');
      tooltip.setAttribute('role', 'tooltip');
      document.body.append(tooltip);
    }
    const details = JSON.parse(badge.dataset.responsibility);
    tooltip.replaceChildren();
    for (const detail of details) {
      const row = document.createElement('div');
      const operation = document.createElement('strong');
      operation.textContent = detail.operation;
      row.append(operation);
      for (const value of [detail.description, detail.condition,
          detail.context && 'Contexto da operação · ' + detail.context]) {
        if (!value) continue;
        const text = document.createElement('p');
        text.textContent = value;
        row.append(text);
      }
      tooltip.append(row);
    }
    activeBadge = badge;
    tooltip.showPopover();
    const anchor = badge.getBoundingClientRect();
    const {width, height} = tooltip.getBoundingClientRect();
    tooltip.style.left = Math.max(8, Math.min(anchor.left, innerWidth - width - 8)) + 'px';
    tooltip.style.top = Math.max(8, anchor.bottom + height + 8 <= innerHeight
      ? anchor.bottom - 1 : anchor.top - height + 1) + 'px';
    badge.setAttribute('aria-describedby', tooltip.id);
  }
  document.addEventListener('pointerover', event => {
    const badge = event.target.closest?.(badgeSelector);
    if (badge && event.pointerType === 'mouse') showResponsibility(badge);
  });
  document.addEventListener('pointerout', event => {
    if (!activeBadge || event.pointerType !== 'mouse') return;
    if ((activeBadge.contains(event.target) || tooltip.contains(event.target)) &&
        !activeBadge.contains(event.relatedTarget) && !tooltip.contains(event.relatedTarget) &&
        activeBadge !== document.activeElement) dismissResponsibility();
  });
  document.addEventListener('focusin', event => {
    const badge = event.target.closest?.(badgeSelector);
    if (badge?.matches(':focus-visible')) showResponsibility(badge);
    else if (badge !== activeBadge) dismissResponsibility();
  });
  document.addEventListener('click', event => {
    const badge = event.target.closest?.(badgeSelector);
    if (badge) showResponsibility(badge);
    else if (!tooltip?.contains(event.target)) dismissResponsibility();
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || !activeBadge) return;
    event.preventDefault();
    event.stopPropagation();
    dismissResponsibility();
  }, true);
  window.addEventListener('resize', dismissResponsibility);
  window.addEventListener('scroll', event => {
    if (event.target !== tooltip) dismissResponsibility();
  }, true);
})();
