// Opt-in raster dialogue geometry; the original player still owns rendering,
// text animation, interaction, timing and the final conservative tail clipping.
function siteProtectedRects(stage,sr,anchors,ox,oy,iw,ih) {
  const faces=Object.values(anchors).map(v=>({x:ox+v[2]*iw,y:oy+v[3]*ih,w:v[4]*iw,h:v[5]*ih}));
  const labels=['cinematicHeading','sceneLabel','chatToggle'].flatMap(id=>{
    const el=document.getElementById(id);
    if(!el||el.hidden||getComputedStyle(el).display==='none')return [];
    const r=el.getBoundingClientRect();
    return r.width&&r.height?[{x:r.left-sr.left,y:r.top-sr.top,w:r.width,h:r.height}]:[];
  });
  return {faces,labels};
}
function siteExpandCandidates(xs,ys,bw,bh,stage,sr,point,anchors,ox,oy,iw,ih) {
  const {faces,labels}=siteProtectedRects(stage,sr,anchors,ox,oy,iw,ih);
  for(const r of [...faces,...labels]){
    for(const gap of [10,26,44]){
      xs.push(r.x-bw-gap,r.x+r.w+gap);
      ys.push(r.y-bh-gap,r.y+r.h+gap);
    }
  }
}
function sitePlacementPenalty(x,y,w,h,point,stage,sr,anchors,ox,oy,iw,ih) {
  const {faces,labels}=siteProtectedRects(stage,sr,anchors,ox,oy,iw,ih);
  const overlap=r=>Math.max(0,Math.min(x+w,r.x+r.w)-Math.max(x,r.x))*Math.max(0,Math.min(y+h,r.y+r.h)-Math.max(y,r.y));
  const faceArea=faces.reduce((n,r)=>n+overlap(r),0),labelArea=labels.reduce((n,r)=>n+overlap(r),0);
  const small=stage.clientWidth<480,clearance=small?8:12,cap=small?12:18;
  const clampTo=(n,a,b)=>Math.max(a,Math.min(n,b));
  const dx=point.x-(x+w/2),dy=point.y-(y+h/2);
  const horizontal=Math.abs(dx)/(w/2)>Math.abs(dy)/(h/2);
  let p1,p2;
  if(horizontal){
    const ex=dx<0?x+1:x+w-1,ey=clampTo(point.y,y+13,y+h-13);
    p1=[ex,ey-7];p2=[ex,ey+7];
  }else{
    const ey=dy<0?y+1:y+h-1,ex=clampTo(point.x,x+14,x+w-14);
    p1=[ex-8,ey];p2=[ex+8,ey];
  }
  const bx=(p1[0]+p2[0])/2,by=(p1[1]+p2[1])/2;
  const vx=point.x-bx,vy=point.y-by,d=Math.hypot(vx,vy);
  const safe=(px,py)=>faces.every(r=>Math.hypot(Math.max(r.x-px,0,px-r.x-r.w),Math.max(r.y-py,0,py-r.y-r.h))>=clearance+2)
    && labels.every(r=>px<r.x-2||px>r.x+r.w+2||py<r.y-2||py>r.y+r.h+2)
    && px>=0&&py>=0&&px<=stage.clientWidth&&py<=stage.clientHeight;
  let hasTail=false;
  // A conservative six-pixel cue is enough; never force a tail across a face.
  for(let len=Math.min(cap,Math.floor(d-clearance));len>=6&&!hasTail;len--){
    const tx=bx+vx/(d||1)*len,ty=by+vy/(d||1)*len;
    hasTail=[p1,p2].every(edge=>Array.from({length:len+1},(_,j)=>j/len)
      .every(f=>safe(edge[0]*(1-f)+tx*f,edge[1]*(1-f)+ty*f)));
  }
  // Prefer zero overlap and then a visible safe cue. In an impossible layout,
  // minimize face overlap first; do not sacrifice legibility to force a tail.
  return (faceArea>0?1e9+faceArea*10000:0)+(labelArea>0?1e7+labelArea*100:0)+(hasTail?0:100000);
}
