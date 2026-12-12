/* Soft Glass v0.3 — shared virtual clock and pure motion primitives. No dependencies. */
(function(root){
'use strict';
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const lerp=(a,b,p)=>a+(b-a)*p;
const smooth=p=>{p=clamp(p);return p*p*(3-2*p)};
const ease=p=>1-Math.pow(1-clamp(p),3);
const segment=(t,a,b,reduced=false)=>reduced?Number(t>=a):clamp((t-a)/(b-a));
const presets={gentle:{stiffness:120,damping:22,mass:1},playful:{stiffness:180,damping:15,mass:.8},weighted:{stiffness:90,damping:24,mass:1.4}};
// Analytic damped oscillator, initial displacement -1, initial velocity 0.
function response(t,{stiffness:k,damping:c,mass:m}){
 const w=Math.sqrt(k/m),z=c/(2*Math.sqrt(k*m));
 if(z<.999){const a=z*w,wd=w*Math.sqrt(1-z*z);return 1-Math.exp(-a*t)*(Math.cos(wd*t)+a/wd*Math.sin(wd*t));}
 if(z<=1.001)return 1-Math.exp(-w*t)*(1+w*t);
 const s=Math.sqrt(z*z-1),r1=-w*(z-s),r2=-w*(z+s);return 1+(r2*Math.exp(r1*t)-r1*Math.exp(r2*t))/(r1-r2);
}
function spring(p,params){p=clamp(p);if(p===0||p===1)return p; // blend to exact terminal rest, no discontinuous snap
 const raw=response(p*1.5,params);return lerp(raw,1,smooth((p-.78)/.22));}
function flight(p,from,to,arc,params){p=clamp(p);const u=smooth(p),h=Math.sin(Math.PI*u),sign=Math.sign(to.x-from.x)||1;const anticipate=p<.12?Math.sin(Math.PI*p/.12)*-6*sign:0;const settle=p>.78?spring((p-.78)/.22,params):0;const settleWindow=p>.78?Math.sin(Math.PI*(p-.78)/.22):0;const bounce=10*(settle-smooth((p-.78)/.22))*settleWindow;const lift=clamp(spring(clamp(p/.22),params),0,1.2)*h;return {x:lerp(from.x,to.x,u)+anticipate+sign*bounce,y:lerp(from.y,to.y,u)-arc*h-3*bounce,rotation:-5*lift+3*bounce/10,scale:1+.055*lift};}
function hermite(p,start,end,v,duration,arc=0){p=clamp(p);const p2=p*p,p3=p2*p;const h00=2*p3-3*p2+1,h10=p3-2*p2+p,h01=-2*p3+3*p2;const bump=16*p2*(1-p)*(1-p);return {x:h00*start.x+h10*v.x*duration+h01*end.x,y:h00*start.y+h10*v.y*duration+h01*end.y-arc*bump,rotation:lerp(start.rotation||0,0,smooth(p)),scale:lerp(start.scale||1,1,smooth(p))};}
class VirtualClock{
 constructor(duration,render){this.duration=duration;this.render=render;this.time=0;this.rate=1;this.playing=false;this.last=null;this.raf=null;this.tick=this.tick.bind(this);}
 draw(){this.render(this.time,this);}
 tick(now){if(!this.playing)return; if(this.last!==null)this.time=Math.min(this.duration,this.time+Math.max(0,now-this.last)*this.rate);this.last=now;if(this.time>=this.duration){this.playing=false;this.last=null;}this.draw();if(this.playing)this.raf=requestAnimationFrame(this.tick);}
 play(){if(this.playing)return;if(this.time>=this.duration)this.time=0;this.playing=true;this.last=null;this.draw();this.raf=requestAnimationFrame(this.tick);}
 pause(){this.playing=false;this.last=null;if(this.raf!==null)cancelAnimationFrame(this.raf);this.raf=null;this.draw();}
 seek(t){this.time=clamp(t,0,this.duration);this.last=null; if(this.time>=this.duration&&this.playing)this.pause();else this.draw();}
 setRate(rate){this.rate=clamp(rate,.1,4);this.last=null;this.draw();}
 setDuration(duration){const p=this.time/this.duration;this.duration=duration;this.seek(p*duration);}
}
const api={clamp,lerp,smooth,ease,segment,presets,response,spring,flight,hermite,VirtualClock};if(typeof module==='object'&&module.exports)module.exports=api;else root.SGMotion=api;
})(typeof globalThis!=='undefined'?globalThis:this);
