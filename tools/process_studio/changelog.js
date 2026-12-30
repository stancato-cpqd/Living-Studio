(() => {
  const runtime = window.livingStudioClassicRuntime;
  const root = document.querySelector('[data-cl-history]');
  if (!root) return;

  const fold = text => (text || '').normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('pt-BR');
  const esc = text => String(text ?? '')
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

  const STATUS_META = {
    added: ['Adicionado', '+'],
    changed: ['Alterado', '~'],
    removed: ['Removido', '−'],
  };

  const CATEGORY_ORDER = [
    ['processo', 'Processo'],
    ['macroatividades', 'Macroatividades'],
    ['atividades', 'Atividades'],
    ['papeis', 'Papéis'],
    ['responsabilidades', 'Responsabilidades'],
    ['artefatos', 'Artefatos'],
    ['operacoes-artefatos', 'Operações de artefatos'],
    ['fluxos', 'Fluxos e conexões'],
    ['habilitadores', 'Habilitadores'],
    ['guias', 'Guias e técnicas'],
    ['glossario', 'Glossário'],
    ['diretrizes', 'Diretrizes e referências'],
  ];
  const CATEGORY_RANK = Object.fromEntries(CATEGORY_ORDER.map(([id], idx) => [id, idx]));

  function statusIcon(status) {
    if (status === 'added') {
      return '<svg class="cl-icon" viewBox="0 0 20 20" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M10 4v12M4 10h12"/></svg>';
    }
    if (status === 'removed') {
      return '<svg class="cl-icon" viewBox="0 0 20 20" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 10h12"/></svg>';
    }
    return '<svg class="cl-icon" viewBox="0 0 20 20" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M13.5 3.5 16.5 6.5 7 16H4v-3l9.5-9.5Z"/></svg>';
  }

  /* Bind filters and copy-JSON inside any comparison scope. */
  function bindScope(scope) {
    if (!scope || scope.dataset.clBound) return;
    scope.dataset.clBound = '1';

    const buttons = [...scope.querySelectorAll('[data-cl-status]')];
    const catSelect = scope.querySelector('[data-cl-category]');
    const queryInput = scope.querySelector('[data-cl-query]');
    const statusText = scope.querySelector('[data-cl-status-text]');
    const emptyBox = scope.querySelector('[data-cl-empty]');
    const resetBtn = scope.querySelector('[data-cl-reset]');
    const items = [...scope.querySelectorAll('[data-cl-item]')];
    const sections = [...scope.querySelectorAll('[data-cl-category-section]')];
    const total = items.length;
    let activeStatus = 'all';

    function applyFilters() {
      const cat = catSelect ? catSelect.value : '';
      const q = fold(queryInput ? queryInput.value.trim() : '');
      let visible = 0;
      const perCat = new Map();

      for (const item of items) {
        const matchStatus = activeStatus === 'all' || item.dataset.status === activeStatus;
        const matchCat = !cat || item.dataset.category === cat;
        const matchQuery = !q || fold(item.dataset.search).includes(q);
        const show = matchStatus && matchCat && matchQuery;
        item.hidden = !show;
        if (show) {
          visible += 1;
          perCat.set(item.dataset.category, (perCat.get(item.dataset.category) || 0) + 1);
        }
      }
      for (const sec of sections) {
        const count = perCat.get(sec.dataset.clCategorySection) || 0;
        sec.hidden = count === 0;
        const badge = sec.querySelector('[data-cl-cat-count]');
        if (badge) badge.textContent = `(${count})`;
      }
      if (statusText) {
        statusText.textContent = `Exibindo ${visible} de ${total} alterações`;
      }
      if (emptyBox) {
        emptyBox.hidden = visible > 0;
      }
    }

    for (const btn of buttons) {
      btn.addEventListener('click', () => {
        activeStatus = btn.dataset.clStatus;
        for (const other of buttons) {
          other.setAttribute('aria-pressed', String(other === btn));
        }
        applyFilters();
      });
    }
    catSelect?.addEventListener('change', applyFilters);
    queryInput?.addEventListener('input', applyFilters);
    resetBtn?.addEventListener('click', () => {
      activeStatus = 'all';
      for (const btn of buttons) {
        btn.setAttribute('aria-pressed', String(btn.dataset.clStatus === 'all'));
      }
      if (catSelect) catSelect.value = '';
      if (queryInput) queryInput.value = '';
      applyFilters();
      queryInput?.focus();
    });

    const copyBtn = scope.querySelector('[data-cl-copy-json]');
    const pre = scope.querySelector('.cl-json code');
    const feedback = scope.querySelector('.cl-copy-feedback');
    copyBtn?.addEventListener('click', async () => {
      if (!pre) return;
      try {
        await navigator.clipboard.writeText(pre.textContent);
        if (feedback) feedback.textContent = 'JSON copiado.';
      } catch {
        if (feedback) feedback.textContent = 'Selecione e copie o bloco abaixo.';
      }
    });
  }

  for (const scope of root.querySelectorAll('[data-cl-scope]')) {
    bindScope(scope);
  }

  /* Preserve scroll position when collapsing a version card's detail. */
  for (const details of root.querySelectorAll('.cl-release-details')) {
    details.addEventListener('toggle', () => {
      if (!details.open) {
        details.closest('.release-card')?.scrollIntoView({ block: 'nearest' });
      }
    });
  }

  /* Lazy snapshot loader (works over https://, http:// and file://). */
  const snapshotCache = new Map();
  const pendingLoads = new Map();

  window.__livingStudioSnapshot = snap => {
    if (!snap || !snap.version) return;
    snapshotCache.set(snap.version, snap);
    const waiter = pendingLoads.get(snap.version);
    if (waiter) {
      pendingLoads.delete(snap.version);
      waiter.resolve(snap);
    }
  };

  function loadSnapshot(version) {
    if (runtime) return runtime.snapshot(version);
    if (snapshotCache.has(version)) return Promise.resolve(snapshotCache.get(version));
    if (pendingLoads.has(version)) return pendingLoads.get(version).promise;
    let resolve, reject;
    const promise = new Promise((res, rej) => { resolve = res; reject = rej; });
    pendingLoads.set(version, { promise, resolve, reject });
    const script = document.createElement('script');
    script.src = `../${encodeURIComponent(version)}/changelog-snapshot.js`;
    script.async = true;
    script.onerror = () => {
      pendingLoads.delete(version);
      reject(new Error(`Snapshot indisponível para v${version}`));
    };
    document.head.append(script);
    return promise;
  }

  /* Deterministic semantic diff in JS for arbitrary version pairs. */
  function deepEqual(a, b) {
    if (a === b) return true;
    if (Array.isArray(a) && Array.isArray(b)) {
      return a.length === b.length && a.every((v, i) => deepEqual(v, b[i]));
    }
    if (a && b && typeof a === 'object' && typeof b === 'object') {
      const ka = Object.keys(a), kb = Object.keys(b);
      return ka.length === kb.length && ka.every(k => Object.hasOwn(b, k) && deepEqual(a[k], b[k]));
    }
    return false;
  }

  function wordDiff(oldStr, newStr) {
    const a = (oldStr || '').match(/\S+|\s+/g) || [];
    const b = (newStr || '').match(/\S+|\s+/g) || [];
    // Fast prefix/suffix trim + LCS for readable word-level diff without heavy cost.
    let start = 0;
    while (start < a.length && start < b.length && a[start] === b[start]) start++;
    let endA = a.length - 1, endB = b.length - 1;
    while (endA >= start && endB >= start && a[endA] === b[endB]) { endA--; endB--; }
    const prefix = a.slice(0, start).join('');
    const suffix = a.slice(endA + 1).join('');
    const midA = a.slice(start, endA + 1).join('');
    const midB = b.slice(start, endB + 1).join('');
    const before = [], after = [];
    if (prefix) { before.push(['equal', prefix]); after.push(['equal', prefix]); }
    if (midA) before.push(['del', midA]);
    if (midB) after.push(['ins', midB]);
    if (suffix) { before.push(['equal', suffix]); after.push(['equal', suffix]); }
    return [before, after];
  }

  function diffField(label, oldVal, newVal) {
    if (deepEqual(oldVal, newVal)) return null;
    if (Array.isArray(oldVal) || Array.isArray(newVal)) {
      const oldList = Array.isArray(oldVal) ? oldVal : (oldVal ? [oldVal] : []);
      const newList = Array.isArray(newVal) ? newVal : (newVal ? [newVal] : []);
      const oldSet = new Set(oldList), newSet = new Set(newList);
      const added = newList.filter(x => !oldSet.has(x));
      const removed = oldList.filter(x => !newSet.has(x));
      return {
        label, kind: 'list', before: oldList, after: newList, added, removed,
        reordered: !added.length && !removed.length && !deepEqual(oldList, newList),
      };
    }
    const oldStr = oldVal == null ? '' : String(oldVal);
    const newStr = newVal == null ? '' : String(newVal);
    const [beforeSegments, afterSegments] = wordDiff(oldStr, newStr);
    return { label, kind: 'text', before: oldStr, after: newStr, beforeSegments, afterSegments };
  }

  function buildSummary(status, category, fields, opts) {
    if (status === 'added') return `Novo elemento adicionado em ${category}.`;
    if (status === 'removed') return `Elemento removido de ${category}.`;
    const notes = [];
    if (opts.renamed && opts.oldName && opts.newName) {
      notes.push(`Renomeado de "${opts.oldName}" para "${opts.newName}".`);
    }
    if (opts.moved && opts.oldCtx && opts.newCtx) {
      notes.push(`Movido de "${opts.oldCtx}" para "${opts.newCtx}".`);
    }
    const changed = fields.filter(f => f.label !== 'Nome' && f.label !== 'Macroatividade');
    if (changed.length === 1) {
      const f = changed[0];
      if (f.kind === 'text' && f.before && f.after && f.before.length <= 40 && f.after.length <= 40) {
        notes.push(`${f.label} alterado de "${f.before}" para "${f.after}".`);
      } else {
        notes.push(`${f.label} atualizado.`);
      }
    } else if (changed.length > 1 && changed.length <= 3) {
      const labels = changed.map(f => f.label);
      notes.push(`${labels.slice(0, -1).join(', ')} e ${labels.at(-1)} atualizados.`);
    } else if (changed.length > 3) {
      notes.push(`${changed[0].label}, ${changed[1].label} e mais ${changed.length - 2} campos atualizados.`);
    }
    return notes.join(' ') || 'Conteúdo semântico atualizado.';
  }

  function compareSnapshots(oldSnap, newSnap, journeysMeta) {
    const oldV = oldSnap.version, newV = newSnap.version;
    if (oldV === newV) {
      return {
        processId: newSnap.processId, processName: newSnap.processName,
        fromVersion: oldV, toVersion: newV, sameVersion: true,
        counts: { added: 0, changed: 0, removed: 0, total: 0 },
        categories: [], items: [], journeyImpacts: [],
      };
    }
    const beforeMap = oldSnap.records || {}, afterMap = newSnap.records || {};
    const keys = [...new Set([...Object.keys(beforeMap), ...Object.keys(afterMap)])].sort();
    const items = [];
    const changedIds = new Map();
    let broad = false;

    for (const key of keys) {
      const a = beforeMap[key], b = afterMap[key];
      if (a && b && deepEqual(a.fields, b.fields)) continue;
      let status, rec, fields, renamed = false, moved = false, oldName = '', oldCtx = '', links = {};
      if (!a) {
        status = 'added'; rec = b;
        fields = Object.entries(rec.fields).map(([label, after]) => ({
          label, kind: Array.isArray(after) ? 'list' : 'text', after,
        }));
        links = { after: rec.url ? '../' + rec.url : '' };
      } else if (!b) {
        status = 'removed'; rec = a;
        fields = Object.entries(rec.fields).map(([label, before]) => ({
          label, kind: Array.isArray(before) ? 'list' : 'text', before,
        }));
        links = { before: rec.url ? '../' + rec.url : '' };
      } else {
        status = 'changed'; rec = b;
        const fieldKeys = [...new Set([...Object.keys(a.fields), ...Object.keys(b.fields)])];
        fields = fieldKeys.map(fk => diffField(fk, a.fields[fk], b.fields[fk])).filter(Boolean);
        if (!fields.length) continue;
        oldName = a.name;
        renamed = oldName !== b.name;
        oldCtx = a.context || '';
        moved = rec.categoryId === 'atividades' && a.fields.Macroatividade && b.fields.Macroatividade &&
          a.fields.Macroatividade !== b.fields.Macroatividade;
        links = {
          before: a.url ? '../' + a.url : '',
          after: b.url ? '../' + b.url : '',
        };
      }
      const summary = buildSummary(status, rec.category, fields, {
        renamed, oldName, newName: rec.name, moved, oldCtx, newCtx: rec.context || '',
      });
      const relatedIds = [...new Set([...(a?.relatedIds || []), ...(b?.relatedIds || [])])].sort();
      const item = {
        key, status, categoryId: rec.categoryId, category: rec.category,
        id: rec.id, name: rec.name, oldName: renamed ? oldName : '', renamed, moved,
        context: rec.context || '', oldContext: moved ? oldCtx : '',
        summary, fields, links, relatedIds,
      };
      items.push(item);
      for (const rid of relatedIds) {
        if (!changedIds.has(rid)) changedIds.set(rid, []);
        changedIds.get(rid).push({ id: rid, name: rec.name, category: rec.category, status });
      }
      if (['processo', 'macroatividades', 'fluxos', 'diretrizes'].includes(rec.categoryId)) broad = true;
    }

    const sRank = { added: 0, changed: 1, removed: 2 };
    items.sort((x, y) => (CATEGORY_RANK[x.categoryId] ?? 99) - (CATEGORY_RANK[y.categoryId] ?? 99)
      || sRank[x.status] - sRank[y.status]
      || x.context.localeCompare(y.context, 'pt-BR')
      || x.name.localeCompare(y.name, 'pt-BR')
      || x.id.localeCompare(y.id));

    const counts = {
      added: items.filter(x => x.status === 'added').length,
      changed: items.filter(x => x.status === 'changed').length,
      removed: items.filter(x => x.status === 'removed').length,
      total: items.length,
    };

    const categories = CATEGORY_ORDER.map(([id, title]) => {
      const catItems = items.filter(x => x.categoryId === id);
      return catItems.length ? { id, title, counts: { total: catItems.length }, items: catItems } : null;
    }).filter(Boolean);

    const journeyImpacts = [];
    for (const j of journeysMeta || []) {
      if (j.processVersion !== oldV) continue;
      const used = new Set(j.usedIds || []);
      const hits = [...used].filter(id => changedIds.has(id)).sort();
      const matched = [];
      const seen = new Set();
      for (const hid of hits) {
        for (const row of changedIds.get(hid)) {
          const token = `${hid}:${row.status}`;
          if (seen.has(token)) continue;
          seen.add(token);
          matched.push({ ...row, statusLabel: STATUS_META[row.status][0] });
        }
      }
      let state, note;
      if (hits.length) {
        state = 'review_migration';
        note = `Revisar ${hits.join(', ')} ao migrar para v${newV}.`;
      } else if (broad && counts.total) {
        state = 'general_review';
        note = `Mudanças estruturais ou diretrizes gerais alteradas; revisar se desejar migrar para v${newV}.`;
      } else {
        state = 'no_direct_impact';
        note = `Sem referência direta alterada entre v${oldV} e v${newV}.`;
      }
      journeyImpacts.push({
        id: j.id, title: j.title, processVersion: j.processVersion, url: j.url,
        state, historicalNote: `Permanece válida na versão original v${oldV}.`, note, matched,
      });
    }

    return {
      processId: newSnap.processId, processName: newSnap.processName,
      fromVersion: oldV, toVersion: newV, sameVersion: false,
      counts, categories, items, journeyImpacts,
    };
  }

  function renderSegments(segs) {
    return (segs || []).map(([op, text]) => {
      const t = esc(text);
      if (op === 'del') return `<del class="cl-diff-del">${t}</del>`;
      if (op === 'ins') return `<ins class="cl-diff-ins">${t}</ins>`;
      return t;
    }).join('');
  }

  function renderVal(val, highlightSet, cls) {
    if (Array.isArray(val)) {
      if (!val.length) return '<p class="cl-empty-val">Nenhum item</p>';
      return '<ul class="cl-val-list">' + val.map(entry => {
        const hit = highlightSet && highlightSet.has(entry);
        const prefix = hit ? (cls.includes('ins') ? '+ ' : '− ') : '';
        return `<li${hit ? ` class="${cls}"` : ''}>${prefix}${esc(entry)}</li>`;
      }).join('') + '</ul>';
    }
    return val ? `<p class="cl-val-text">${esc(val)}</p>` : '<p class="cl-empty-val">—</p>';
  }

  function renderField(f, status) {
    const head = `<h5 class="cl-field-label">${esc(f.label)}</h5>`;
    if (status === 'added') return `<div class="cl-field">${head}<div class="cl-single-pane">${renderVal(f.after)}</div></div>`;
    if (status === 'removed') return `<div class="cl-field">${head}<div class="cl-single-pane">${renderVal(f.before)}</div></div>`;
    let beforeHtml, afterHtml, note = '';
    if (f.kind === 'list') {
      beforeHtml = renderVal(f.before, new Set(f.removed), 'cl-list-del');
      afterHtml = renderVal(f.after, new Set(f.added), 'cl-list-ins');
      if (f.reordered) note = '<p class="cl-reorder-note">Ordem dos itens alterada.</p>';
    } else {
      beforeHtml = f.before ? `<p class="cl-val-text">${renderSegments(f.beforeSegments)}</p>` : '<p class="cl-empty-val">Não definido</p>';
      afterHtml = f.after ? `<p class="cl-val-text">${renderSegments(f.afterSegments)}</p>` : '<p class="cl-empty-val">Removido</p>';
    }
    return `<div class="cl-field">${head}${note}<div class="cl-compare-grid">`
      + `<div class="cl-pane cl-pane--before"><span class="cl-pane-title">Antes</span>${beforeHtml}</div>`
      + `<div class="cl-pane cl-pane--after"><span class="cl-pane-title">Depois</span>${afterHtml}</div>`
      + '</div></div>';
  }

  function renderComparison(model) {
    const { fromVersion: oldV, toVersion: newV, counts, categories, items, journeyImpacts } = model;
    if (model.sameVersion) {
      return '<p class="cl-empty-state">As versões selecionadas são iguais. Nenhuma alteração a exibir.</p>';
    }
    const impactsHtml = journeyImpacts.length ? (
      '<section class="cl-impacts" aria-label="Jornadas potencialmente afetadas"><h3>Jornadas potencialmente afetadas</h3>'
      + '<p class="cl-impacts-intro">Alterações no processo não invalidam jornadas históricas; os apontamentos abaixo apoiam uma eventual revisão de migração.</p>'
      + '<ul class="cl-impact-list">' + journeyImpacts.map(e => {
        const chips = e.matched.length ? '<ul class="cl-impact-elements">' + e.matched.map(m =>
          `<li><span class="cl-status cl-status--${m.status}">${esc(m.statusLabel)}</span> ${esc(m.name)} <span class="cl-item-id">${esc(m.id)}</span></li>`
        ).join('') + '</ul>' : '';
        return `<li class="cl-impact-card cl-impact-card--${e.state}"><div class="cl-impact-head">`
          + `<span>${esc(e.title)}</span><span class="cl-impact-version">Vinculada à v${esc(e.processVersion)}</span></div>`
          + `<p class="cl-impact-valid">${esc(e.historicalNote)}</p><p class="cl-impact-note">${esc(e.note)}</p>${chips}</li>`;
      }).join('') + '</ul></section>'
    ) : '';

    if (counts.total === 0) {
      return `<div class="cl-panel-body" data-cl-scope><p class="cl-empty-state">Nenhuma alteração semântica identificada entre v${esc(oldV)} e v${esc(newV)}.</p>${impactsHtml}</div>`;
    }

    const catOptions = categories.map(c => `<option value="${esc(c.id)}">${esc(c.title)} (${c.counts.total})</option>`).join('');
    const controls = '<div class="cl-controls" data-cl-controls>'
      + '<div class="cl-filter-group" role="group" aria-label="Filtrar por tipo de alteração">'
      + `<button type="button" class="cl-filter-btn" data-cl-status="all" aria-pressed="true">Todas (${counts.total})</button>`
      + `<button type="button" class="cl-filter-btn cl-filter-btn--added" data-cl-status="added" aria-pressed="false">Adicionados (${counts.added})</button>`
      + `<button type="button" class="cl-filter-btn cl-filter-btn--changed" data-cl-status="changed" aria-pressed="false">Alterados (${counts.changed})</button>`
      + `<button type="button" class="cl-filter-btn cl-filter-btn--removed" data-cl-status="removed" aria-pressed="false">Removidos (${counts.removed})</button>`
      + '</div><div class="cl-filter-fields">'
      + `<label class="cl-select-wrap"><span>Categoria</span><select data-cl-category><option value="">Todas as categorias</option>${catOptions}</select></label>`
      + '<label class="cl-search-wrap"><span>Buscar</span><input type="search" data-cl-query placeholder="Nome ou identificador"></label>'
      + `</div><p class="cl-filter-status" role="status" data-cl-status-text>Exibindo ${counts.total} de ${counts.total} alterações</p></div>`;

    const sectionsHtml = categories.map(cat => {
      const rendered = cat.items.map(item => {
        const sLabel = STATUS_META[item.status][0];
        const tags = (item.renamed ? '<span class="cl-tag">Renomeado</span>' : '')
          + (item.moved ? '<span class="cl-tag">Movido</span>' : '');
        const ctx = item.context ? `<span class="cl-item-context">${esc(item.context)}</span>` : '';
        const links = [];
        if (item.status === 'added' && item.links.after) links.push(`<a data-release-switch href="${esc(runtime ? runtime.link(item.links.after) : item.links.after)}">Abrir elemento</a>`);
        else if (item.status === 'removed' && item.links.before) links.push(`<a data-release-switch href="${esc(runtime ? runtime.link(item.links.before) : item.links.before)}">Abrir na v${esc(oldV)}</a>`);
        else if (item.status === 'changed') {
          if (item.links.after) links.push(`<a data-release-switch href="${esc(runtime ? runtime.link(item.links.after) : item.links.after)}">Abrir na v${esc(newV)}</a>`);
          if (item.links.before) links.push(`<a data-release-switch href="${esc(runtime ? runtime.link(item.links.before) : item.links.before)}">Abrir na v${esc(oldV)}</a>`);
        }
        const detailLabel = item.status === 'changed' ? 'Comparar antes e depois' : 'Ver detalhes';
        const searchBlob = [item.name, item.oldName, item.id, item.category, item.context, item.summary].filter(Boolean).join(' ');
        return `<article class="cl-item cl-item--${item.status}" data-cl-item data-status="${item.status}" data-category="${esc(item.categoryId)}" data-search="${esc(searchBlob)}">`
          + `<div class="cl-item-head"><span class="cl-status cl-status--${item.status}">${statusIcon(item.status)}<span>${sLabel}</span></span>`
          + `<h4 class="cl-item-title">${esc(item.name)}</h4>${tags}<span class="cl-item-id">${esc(item.id)}</span></div>`
          + `${ctx}<p class="cl-item-summary">${esc(item.summary)}</p>`
          + `<div class="cl-item-footer"><details class="cl-item-diff"><summary>${detailLabel}</summary>`
          + `<div class="cl-diff-body">${item.fields.map(f => renderField(f, item.status)).join('')}</div></details>`
          + `<div class="cl-item-links">${links.join('')}</div></div></article>`;
      }).join('');
      return `<section class="cl-category" data-cl-category-section="${esc(cat.id)}">`
        + `<h3 class="cl-category-title">${esc(cat.title)} <span class="cl-category-count" data-cl-cat-count>(${cat.counts.total})</span></h3>`
        + `<div class="cl-category-items">${rendered}</div></section>`;
    }).join('');

    const techJson = JSON.stringify({
      processId: model.processId, fromVersion: oldV, toVersion: newV, counts,
      items: items.map(i => ({
        status: i.status, category: i.category, id: i.id, name: i.name, context: i.context,
        renamed: i.renamed, moved: i.moved,
        fields: i.fields.map(({ beforeSegments, afterSegments, ...rest }) => rest),
      })),
    }, null, 2);

    return `<div class="cl-panel-body" data-cl-scope>${impactsHtml}${controls}${sectionsHtml}`
      + '<div class="cl-empty-state" data-cl-empty hidden><p>Nenhuma alteração corresponde aos filtros selecionados.</p>'
      + '<button type="button" class="theme-button" data-cl-reset>Limpar filtros</button></div>'
      + '<details class="cl-technical"><summary>Ver dados técnicos</summary>'
      + '<div class="cl-technical-bar"><button type="button" class="theme-button" data-cl-copy-json>Copiar JSON</button>'
      + '<span class="cl-copy-feedback" role="status" aria-live="polite"></span></div>'
      + `<pre class="cl-json"><code>${esc(techJson)}</code></pre></details></div>`;
  }

  /* Bind arbitrary version comparison form */
  const form = root.querySelector('[data-cl-compare-form]');
  const resultBox = root.querySelector('[data-cl-custom-result]');
  const metaScript = root.querySelector('[data-cl-meta]');
  const journeysMeta = metaScript ? JSON.parse(metaScript.textContent || '[]') : [];

  if (form && resultBox) {
    const fromSelect = form.elements.de;
    const toSelect = form.elements.para;
    const swapBtn = form.querySelector('[data-cl-swap]');

    async function runComparison(fromV, toV, { updateUrl = true } = {}) {
      resultBox.hidden = false;
      resultBox.innerHTML = '<p class="cl-filter-status">Carregando comparação...</p>';
      if (updateUrl && history.replaceState) {
        try {
          const url = new URL(location.href);
          url.searchParams.set('de', fromV);
          url.searchParams.set('para', toV);
          history.replaceState(null, '', url);
        } catch {}
      }
      try {
        const [oldSnap, newSnap] = fromV === toV
          ? [await loadSnapshot(fromV), await loadSnapshot(toV)]
          : await Promise.all([loadSnapshot(fromV), loadSnapshot(toV)]);
        const model = compareSnapshots(oldSnap, newSnap, journeysMeta);
        const c = model.counts;
        const metrics = model.sameVersion ? '' : (
          `<div class="cl-metrics">`
          + `<span class="cl-metric cl-metric--added">+ ${c.added} adicionados</span>`
          + `<span class="cl-metric cl-metric--changed">~ ${c.changed} alterados</span>`
          + `<span class="cl-metric cl-metric--removed">− ${c.removed} removidos</span></div>`
        );
        resultBox.innerHTML = `<div class="cl-custom-head"><h2>Comparação direta: v${esc(fromV)} → v${esc(toV)}</h2>`
          + '<button type="button" class="cl-btn" data-cl-close-custom>Voltar ao histórico</button></div>'
          + metrics + renderComparison(model);
        bindScope(resultBox.querySelector('[data-cl-scope]'));
        resultBox.querySelector('[data-cl-close-custom]')?.addEventListener('click', () => {
          resultBox.hidden = true;
          resultBox.innerHTML = '';
          if (history.replaceState) {
            try {
              const url = new URL(location.href);
              url.searchParams.delete('de');
              url.searchParams.delete('para');
              history.replaceState(null, '', url);
            } catch {}
          }
          fromSelect.focus();
        });
      } catch (err) {
        resultBox.innerHTML = `<div class="cl-custom-head"><h2>Comparação indisponível</h2>`
          + '<button type="button" class="cl-btn" data-cl-close-custom>Fechar</button></div>'
          + `<p class="cl-empty-state">${esc(err.message || 'Não foi possível carregar os snapshots selecionados.')}</p>`;
        resultBox.querySelector('[data-cl-close-custom]')?.addEventListener('click', () => {
          resultBox.hidden = true;
          fromSelect.focus();
        });
      }
    }

    form.addEventListener('submit', event => {
      event.preventDefault();
      runComparison(fromSelect.value, toSelect.value);
    });

    swapBtn?.addEventListener('click', () => {
      const tmp = fromSelect.value;
      fromSelect.value = toSelect.value;
      toSelect.value = tmp;
    });

    const params = new URLSearchParams(location.search);
    const qFrom = params.get('de');
    const qTo = params.get('para');
    if (qFrom && qTo &&
        [...fromSelect.options].some(o => o.value === qFrom) &&
        [...toSelect.options].some(o => o.value === qTo)) {
      fromSelect.value = qFrom;
      toSelect.value = qTo;
      runComparison(qFrom, qTo, { updateUrl: false });
    }
  }
})();

