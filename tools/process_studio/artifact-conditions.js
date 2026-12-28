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

  let tooltip, activeBadge, hideTimer;
  let tabIntent = false;
  let keyboardBadge = null;
  let suppressPoint = null;
  let lastMousePoint = null;
  let hoverDismissed = false;
  const responsibilitySelector = '[data-responsibility]';
  const contributionSelector = '[data-role-contribution]';
  const roleSelector = '[data-role-responsibility], [data-badge-context]';
  const badgeSelector = responsibilitySelector + ', ' + contributionSelector + ', ' + roleSelector;
  let touchRole = null;
  function clearHideTimer() {
    clearTimeout(hideTimer);
    hideTimer = null;
  }
  function dismissResponsibility() {
    clearHideTimer();
    if (!activeBadge) return;
    activeBadge.removeAttribute('aria-describedby');
    if (tooltip?.matches(':popover-open')) tooltip.hidePopover();
    activeBadge = null;
    keyboardBadge = null;
  }
  function positionResponsibility() {
    if (!activeBadge || !tooltip) return;
    const anchor = activeBadge.getBoundingClientRect();
    const {width, height} = tooltip.getBoundingClientRect();
    const top = anchor.bottom + height + 10 <= innerHeight
      ? anchor.bottom + 4 : anchor.top - height - 4;
    tooltip.style.left = Math.max(8, Math.min(anchor.left, innerWidth - width - 8)) + 'px';
    tooltip.style.top = Math.max(8, Math.min(top, innerHeight - height - 8)) + 'px';
  }
  function showResponsibility(badge, {keyboard = false} = {}) {
    clearHideTimer();
    if (badge === activeBadge) {
      if (keyboard) keyboardBadge = badge;
      return;
    }
    dismissResponsibility();
    if (!tooltip) {
      tooltip = document.createElement('div');
      tooltip.id = 'responsibility-tooltip';
      tooltip.setAttribute('popover', 'manual');
      tooltip.setAttribute('role', 'tooltip');
    }
    tooltip.replaceChildren();
    const isRoleLink = badge.matches(roleSelector);
    if (isRoleLink || badge.matches(responsibilitySelector)) {
      let details;
      try { details = JSON.parse(badge.dataset.badgeContext || badge.dataset.roleResponsibility || badge.dataset.responsibility); } catch { return; }
      if (!Array.isArray(details) || !details.length) return;
      for (const detail of details) {
        const row = document.createElement('div');
        const operation = document.createElement('strong');
        operation.textContent = [detail.responsibility, detail.operation].filter(Boolean).join(' · ');
        row.append(operation);
        const context = detail.context && (isRoleLink ? detail.context : 'Contexto da operação · ' + detail.context);
        for (const value of [detail.description, detail.condition, context]) {
          if (!value) continue;
          const text = document.createElement('p');
          text.textContent = value;
          row.append(text);
        }
        tooltip.append(row);
      }
    } else {
      const contribution = badge.dataset.roleContribution?.trim();
      if (!contribution) return;
      const text = document.createElement('p');
      text.textContent = contribution;
      tooltip.append(text);
    }
    const host = badge.closest('dialog') || document.body;
    if (tooltip.parentElement !== host) host.append(tooltip);
    activeBadge = badge;
    keyboardBadge = keyboard ? badge : null;
    tooltip.showPopover();
    positionResponsibility();
    badge.setAttribute('aria-describedby', tooltip.id);
  }
  function handlePointerHover(event) {
    if (event.pointerType !== 'mouse') return;
    const point = [event.clientX, event.clientY];
    const moved = !lastMousePoint || point.some((value, i) => value !== lastMousePoint[i]);
    // Closing a top-layer popover can itself produce pointerover events on
    // the newly exposed badge. Escape must stay dismissed until mouse motion.
    if (hoverDismissed) {
      if (event.type !== 'pointermove' || !moved) return;
      hoverDismissed = false;
    }
    lastMousePoint = point;
    if (suppressPoint) {
      if (event.clientX === suppressPoint[0] && event.clientY === suppressPoint[1]) return;
      suppressPoint = null;
    }
    if (tooltip?.contains(event.target)) {
      clearHideTimer();
      return;
    }
    const badge = event.target.closest?.(badgeSelector);
    if (badge) showResponsibility(badge);
  }
  document.addEventListener('pointerover', handlePointerHover);
  document.addEventListener('pointermove', handlePointerHover);
  document.addEventListener('pointerdown', event => {
    tabIntent = false;
    hoverDismissed = false;
    suppressPoint = [event.clientX, event.clientY];
    touchRole = event.pointerType === 'touch' ? event.target.closest?.(roleSelector) : null;
    if (!(touchRole && touchRole === activeBadge) &&
        !event.target.closest?.(responsibilitySelector) && !tooltip?.contains(event.target)) {
      dismissResponsibility();
    }
  }, true);
  document.addEventListener('pointerout', event => {
    if (!activeBadge || event.pointerType !== 'mouse') return;
    if ((activeBadge.contains(event.target) || tooltip?.contains(event.target)) &&
        !activeBadge.contains(event.relatedTarget) && !tooltip?.contains(event.relatedTarget)) {
      if (activeBadge === keyboardBadge && activeBadge === document.activeElement) return;
      clearHideTimer();
      hideTimer = setTimeout(() => {
        if (activeBadge && !(activeBadge === keyboardBadge && activeBadge === document.activeElement)) {
          dismissResponsibility();
        }
      }, 120);
    }
  });
  document.addEventListener('focusin', event => {
    const intentionalTab = tabIntent;
    tabIntent = false;
    const badge = event.target.closest?.(badgeSelector);
    if (!badge) {
      if (activeBadge) dismissResponsibility();
      return;
    }
    if (badge.hasAttribute('data-responsibility')) {
      if (badge.matches(':focus-visible')) showResponsibility(badge, {keyboard: true});
      else if (badge !== activeBadge) dismissResponsibility();
    } else if (intentionalTab) {
      showResponsibility(badge, {keyboard: true});
    } else if (badge !== activeBadge) {
      dismissResponsibility();
    }
  });
  document.addEventListener('focusout', event => {
    if (activeBadge && activeBadge === keyboardBadge &&
        !activeBadge.contains(event.relatedTarget) && !tooltip?.contains(event.relatedTarget)) {
      dismissResponsibility();
    }
  });
  // On a touch screen, the first tap reveals the role's context; a second
  // tap on the same role follows the existing link. Mouse and keyboard
  // activation keep their usual navigation.
  document.addEventListener('click', event => {
    const role = event.target.closest?.(roleSelector);
    const isTouch = role && (event.pointerType === 'touch' || role === touchRole);
    touchRole = null;
    if (!isTouch || event.defaultPrevented) return;
    if (role === activeBadge) {
      dismissResponsibility();
      return;
    }
    event.preventDefault();
    event.stopImmediatePropagation();
    showResponsibility(role);
  }, true);
  document.addEventListener('click', event => {
    const badge = event.target.closest?.(responsibilitySelector);
    if (badge) showResponsibility(badge, {keyboard: badge === document.activeElement});
    else if (!tooltip?.contains(event.target)) dismissResponsibility();
  });
  window.addEventListener('keydown', event => {
    tabIntent = event.isTrusted && event.key === 'Tab';
    if (tabIntent) hoverDismissed = false;
    if (event.key !== 'Escape' || !activeBadge) return;
    event.preventDefault();
    // The contextual tooltip is the innermost disclosure, before map shortcuts.
    event.stopImmediatePropagation();
    hoverDismissed = true;
    dismissResponsibility();
  }, true);
  document.addEventListener('keyup', event => {
    if (event.key === 'Tab') tabIntent = false;
  }, true);
  document.addEventListener('close', dismissResponsibility, true);
  document.addEventListener('toggle', event => {
    if (!event.target.open && activeBadge && event.target.contains(activeBadge)) {
      dismissResponsibility();
    }
  }, true);
  document.addEventListener('process:navigation-highlight', dismissResponsibility, true);
  window.addEventListener('resize', dismissResponsibility);
  window.addEventListener('scroll', event => {
    if (event.target === tooltip || !activeBadge) return;
    if (activeBadge === keyboardBadge && activeBadge === document.activeElement) {
      positionResponsibility();
    } else if (activeBadge.hasAttribute('data-badge-context')) {
      // Bringing a compact link into view can still emit a scroll event after
      // pointerover. Keep the new contextual tooltip attached while visible.
      const rect = activeBadge.getBoundingClientRect();
      if (rect.bottom > 0 && rect.top < innerHeight && rect.right > 0 && rect.left < innerWidth)
        positionResponsibility();
      else dismissResponsibility();
    } else dismissResponsibility();
  }, true);
})();
