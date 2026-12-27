// Canvas projection, semantic drawing, grouping and hit testing.
import { clusterNodes } from './graph-view.js';
import { edgeStyle, symbolUrl } from './visual-style.js';

export function createCanvasView(canvas, nodes, positions, invalidate = () => {}) {
  const ctx = canvas.getContext('2d');
  const images = new Map();
  let drawnNodes = [], drawnEdges = [], drawnLabels = [], groups = new Map();
  let known = new Set(), introduced = new Map();
  const motion = !matchMedia('(prefers-reduced-motion: reduce)').matches;

  function image(url) {
    if (!images.has(url)) {
      const img = new Image();
      img.onload = invalidate;
      images.set(url, img);
      img.src = url;
    }
    const img = images.get(url);
    return img.complete && img.naturalWidth ? img : null;
  }

  function project(point, scale, { mode, camera, width, height }) {
    const center = camera.center || positions.get(camera.target) || { x: 0, y: 0, z: 0 };
    const px = point.x - center.x, py = point.y - center.y, pz = point.z - center.z;
    if (mode === '2d') {
      return { x: width / 2 + camera.x + px * scale, y: height / 2 + camera.y + py * scale, z: 0, scale: 1 };
    }
    const sy = Math.sin(camera.yaw), cy = Math.cos(camera.yaw);
    const sp = Math.sin(camera.pitch), cp = Math.cos(camera.pitch);
    const x = px * cy + pz * sy, depth = pz * cy - px * sy;
    const y = py * cp - depth * sp, z = py * sp + depth * cp;
    const factor = 1450 / Math.max(350, 1450 - z);
    return { x: width / 2 + camera.x + x * scale * factor,
      y: height / 2 + camera.y + y * scale * factor, z, scale: factor };
  }

  function curve(edge, a, b, parallels) {
    const pair = [edge.start, edge.end].sort();
    const siblings = parallels.get(pair.join('|')) || [edge.key];
    const offset = (siblings.indexOf(edge.key) - (siblings.length - 1) / 2) * 10;
    if (edge.start === edge.end) return [a, { x: a.x - 36, y: a.y - 30 - offset },
      { x: a.x, y: a.y - 37 - offset }, { x: a.x + 36, y: a.y - 30 - offset }, a];
    const length = Math.hypot(b.x - a.x, b.y - a.y) || 1;
    const skew = offset * (edge.start === pair[0] ? 1 : -1);
    const cx = (a.x + b.x) / 2 - (b.y - a.y) / length * skew;
    const cy = (a.y + b.y) / 2 + (b.x - a.x) / length * skew;
    return [0, .2, .4, .6, .8, 1].map(t => ({
      x: (1 - t) ** 2 * a.x + 2 * t * (1 - t) * cx + t ** 2 * b.x,
      y: (1 - t) ** 2 * a.y + 2 * t * (1 - t) * cy + t ** 2 * b.y,
    }));
  }

  function circular(x, y, r) {
    ctx.beginPath();
    ctx.arc(x, y, r, 0, 2 * Math.PI);
  }

  function draw(state) {
    const { width, height, pixelRatio, camera, selection, showLabels, visibleNodes,
      visibleEdges, emphasis, parallels, showGroups } = state;
    if (!ctx || !width || !height) return false;
    const styles = getComputedStyle(document.documentElement);
    const color = (family, key) => styles.getPropertyValue(`--map-${family}-${key}`).trim();
    const theme = key => styles.getPropertyValue(`--map-${key}`).trim();
    const now = performance.now();
    const next = new Set(visibleNodes);
    for (const key of next) if (!known.has(key)) introduced.set(key, now);
    for (const key of introduced.keys()) if (!next.has(key) || now - introduced.get(key) > 220) introduced.delete(key);
    known = next;
    const opacity = key => motion && introduced.has(key) ? .18 + .82 * Math.min(1, (now - introduced.get(key)) / 220) : 1;
    const extent = visibleNodes.reduce((bounds, key) => {
      const point = project(positions.get(key), 1, { ...state, camera: { ...camera, x: 0, y: 0 } });
      return [Math.max(bounds[0], Math.abs(point.x - width / 2)), Math.max(bounds[1], Math.abs(point.y - height / 2))];
    }, [205, 150]);
    const scale = Math.min(Math.max(1, width - 72) / (2 * extent[0]),
      Math.max(1, height - 78) / (2 * extent[1])) * camera.zoom;
    const placed = new Map(visibleNodes.map(key => {
      const point = project(positions.get(key), scale, state);
      const node = nodes.get(key);
      const base = node.kind === 'macro' ? 20 : node.kind === 'activity' ? 13 : visibleNodes.length > 90 ? 8 : 14;
      point.radius = Math.max(6, Math.min(35, base * point.scale * Math.sqrt(camera.zoom)));
      if (key === selection) point.radius = Math.max(point.radius, 24);
      return [key, point];
    }));
    const clustered = clusterNodes(placed, nodes, { enabled: showGroups, zoom: camera.zoom, selection });
    groups = clustered.groups;
    const representative = key => clustered.membership.get(key) || key;
    const pointFor = key => groups.get(key) || placed.get(key);
    ctx.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
    ctx.clearRect(0, 0, width, height);
    // Quiet constellation rings centered on the visible macro core.
    const origin = project({ x: 0, y: 0, z: 0 }, scale, state);
    ctx.strokeStyle = theme('border');
    ctx.lineWidth = 1;
    ctx.globalAlpha = .55;
    ctx.setLineDash([2, 7]);
    for (const distance of [160, 295, 440, 590]) {
      ctx.beginPath();
      ctx.ellipse(origin.x, origin.y, Math.max(1, distance * scale), Math.max(1, distance * scale * .73), 0, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.setLineDash([]);
    const bundles = new Set();
    drawnEdges = [];
    for (const edge of visibleEdges) {
      const a = representative(edge.start), b = representative(edge.end);
      const aggregated = a !== edge.start || b !== edge.end;
      if (aggregated) {
        if (a === b) continue;
        const identity = [edge.kind, ...(edge.directed ? [a,b] : [a,b].sort())].join('|');
        if (bundles.has(identity)) continue;
        bundles.add(identity);
      }
      const active = edge.key === selection || edge.start === selection || edge.end === selection;
      drawnEdges.push({ edge, active, aggregated, end: pointFor(b),
        points: curve(edge, pointFor(a), pointFor(b), parallels) });
    }
    drawnEdges.sort((a,b) => Number(a.active) - Number(b.active));
    for (const { edge, active, aggregated, end, points } of drawnEdges) {
      const style = edgeStyle(edge.kind);
      ctx.strokeStyle = color('edge', style.family) || theme('secondary');
      ctx.fillStyle = ctx.strokeStyle;
      ctx.globalAlpha = (active ? .98 : selection ? .075 : visibleEdges.length > 150 ? .13 : .65)
        * Math.min(opacity(edge.start), opacity(edge.end));
      ctx.lineWidth = active ? 2.8 : aggregated ? 1.4 : 1.25;
      // Typed cycle graphs distinguish exceptional returns, support and
      // routine iterations without changing the historical graph palette.
      const classification = edge.kind === 'transition' ? edge.records[0]?.fields['Classificação'] : null;
      ctx.setLineDash(classification === 'Retorno excepcional' ? [7, 5]
        : classification === 'Apoio' ? [2, 4]
        : classification === 'Ciclo normal' ? []
        : style.dash.length ? style.dash : edge.directed && !aggregated ? [] : [3, 4]);
      ctx.beginPath();
      points.forEach((p, i) => i ? ctx.lineTo(p.x,p.y) : ctx.moveTo(p.x,p.y));
      ctx.stroke();
      if (edge.directed && !aggregated && (active || visibleEdges.length < 70)) {
        const a = points.at(-2), b = points.at(-1);
        const angle = Math.atan2(b.y-a.y,b.x-a.x);
        const x = b.x - Math.cos(angle) * (end.radius+2), y = b.y - Math.sin(angle)*(end.radius+2);
        ctx.beginPath(); ctx.moveTo(x,y);
        for (const off of [-.48,.48]) ctx.lineTo(x-9*Math.cos(angle+off),y-9*Math.sin(angle+off));
        ctx.closePath(); ctx.fill();
      }
    }
    ctx.setLineDash([]);
    drawnNodes = [...placed].filter(([key]) => !clustered.membership.has(key));
    drawnNodes.push(...groups);
    drawnNodes.sort((a,b) => a[1].z-b[1].z || Number(a[0] === selection)-Number(b[0] === selection));
    // Selected node is always on top of its neighbors.
    drawnNodes.sort((a,b) => Number(a[0] === selection)-Number(b[0] === selection));
    drawnLabels = [];
    for (const [key, p] of drawnNodes) {
      const group = groups.get(key), node = nodes.get(key), kind = group?.kind || node.kind;
      const { x,y,radius:r } = p;
      const tint = color('node', kind) || theme('focus');
      const active = key === selection || emphasis.has(key);
      if (x < -r-30 || y < -r-30 || x > width+r+30 || y > height+r+30) continue;
      ctx.globalAlpha = (!selection || active ? 1 : .23) * (group ? 1 : opacity(key));
      // Shadow and highlight are visual depth cues, not business state.
      if (r >= 13 || active) {
        ctx.shadowColor = '#160f2940'; ctx.shadowBlur = active ? 14 : 6; ctx.shadowOffsetY = 3;
      }
      circular(x,y,r);
      ctx.fillStyle = tint; ctx.fill();
      ctx.shadowBlur = 0; ctx.shadowOffsetY = 0; ctx.shadowColor = 'transparent';
      ctx.strokeStyle = theme('surface'); ctx.lineWidth = 1.65; ctx.stroke();
      if (active) {
        circular(x,y,r+4); ctx.strokeStyle = tint; ctx.lineWidth = key === selection ? 2.7 : 1.25; ctx.stroke();
      }
      const portrait = !group && node.visual?.portraits?.[0] && r >= 12 ? image(node.visual.portraits[0]) : null;
      const symbol = image(symbolUrl(group ? kind : node.visual?.symbol || kind));
      if (portrait) {
        ctx.save(); circular(x,y,r-2); ctx.clip();
        const ratio = Math.max(2*r/portrait.naturalWidth,2*r/portrait.naturalHeight);
        const w=portrait.naturalWidth*ratio,h=portrait.naturalHeight*ratio;
        ctx.drawImage(portrait,x-w/2,y-h/2,w,h); ctx.restore();
      } else if (symbol) {
        const size = r * 1.48;
        ctx.drawImage(symbol,x-size/2,y-size/2,size,size);
      } else {
        ctx.fillStyle = '#fff'; circular(x,y,Math.max(1,r/3)); ctx.fill();
      }
      if (!group && node.kind === 'ticket' && node.visual?.badge && r >= 14) {
        const badge = node.visual.badge;
        ctx.font = '700 8px system-ui';
        const badgeWidth = ctx.measureText(badge).width + 7;
        const bx = x-badgeWidth/2, by = y+r-5;
        ctx.fillStyle = theme('surface');
        ctx.beginPath(); ctx.roundRect(bx,by,badgeWidth,12,4); ctx.fill();
        ctx.strokeStyle=tint; ctx.lineWidth=1; ctx.stroke();
        ctx.fillStyle=theme('text'); ctx.fillText(badge,bx+3.5,by+9);
      }
      if (group) {
        const bx=x+r*.73, by=y-r*.72;
        circular(bx,by,9); ctx.fillStyle=theme('surface'); ctx.fill();
        ctx.strokeStyle=tint; ctx.lineWidth=1; ctx.stroke();
        ctx.fillStyle=theme('text'); ctx.font='700 10px system-ui'; ctx.textAlign='center';
        ctx.fillText(String(group.members.length),bx,by+3.5); ctx.textAlign='left';
      }
    }
    const density = drawnNodes.length;
    for (const [key,{ x,y,radius }] of [...drawnNodes].sort((a,b) =>
      Number(b[0]===selection)-Number(a[0]===selection) ||
      Number(nodes.get(b[0])?.kind==='macro')-Number(nodes.get(a[0])?.kind==='macro'))) {
      const group=groups.get(key), node=nodes.get(key), macro=node?.kind==='macro';
      if (!showLabels || group || (density>45 && camera.zoom<1.65 && !group && key!==selection && !macro)) continue;
      if (camera.zoom<1.4 && selection && key!==selection && !emphasis.has(key) && !macro) continue;
      const full=key===selection || (macro && width>350) || camera.zoom>=1.7 || density<12;
      const name=group ? String(group.members.length) : full ? node.name : node.visual?.badge || node.id;
      ctx.font = `${macro || key===selection ? 650 : 550} 12px system-ui`;
      const max = Math.min(ctx.measureText(name).width, Math.min(width-16,180));
      const left=Math.max(8,Math.min(x-max/2,width-max-8)), top=y+radius+5;
      if (top<0 || top+16>height || x<0 || x>width ||
        drawnLabels.some(box=>left<box.right+5 && left+max>box.left-5 && top<box.top+18 && top+16>box.top)) continue;
      drawnLabels.push({key,left,right:left+max,top});
      ctx.globalAlpha=selection && !emphasis.has(key) ? .45 : 1;
      ctx.fillStyle=theme('surface'); ctx.beginPath(); ctx.roundRect(left-4,top-1,max+8,18,5); ctx.fill();
      ctx.fillStyle=theme('text'); ctx.fillText(name,left,top+12,max);
    }
    ctx.globalAlpha=1;
    return motion && introduced.size>0;
  }

  function distanceToSegment(x,y,a,b) {
    const dx=b.x-a.x,dy=b.y-a.y,length=dx*dx+dy*dy;
    const t=length?Math.min(1,Math.max(0,((x-a.x)*dx+(y-a.y)*dy)/length)):0;
    return Math.hypot(x-a.x-dx*t,y-a.y-dy*t);
  }
  function hit(event) {
    const {left,top}=canvas.getBoundingClientRect(), x=event.clientX-left,y=event.clientY-top;
    for (let i=drawnNodes.length-1;i>=0;i--) {
      const [key,p]=drawnNodes[i];
      if (Math.hypot(x-p.x,y-p.y)<p.radius+5) return key;
    }
    const label=drawnLabels.find(box=>x>=box.left && x<=box.right && y>=box.top && y<=box.top+16);
    if (label) return label.key;
    let closest,distance=8;
    for (const {edge,points,aggregated} of drawnEdges) {
      if (aggregated) continue; // never select a fictitious aggregate edge
      for (let i=1;i<points.length;i++) {
        const next=distanceToSegment(x,y,points[i-1],points[i]);
        if (next<distance) { closest=edge.key; distance=next; }
      }
    }
    return closest;
  }
  return {draw,hit,group:key=>groups.get(key),groupCount:()=>groups.size};
}
