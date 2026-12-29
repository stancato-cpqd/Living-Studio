// This banner exists only in Create's private preview shells.
(() => {
 const root=new URL('./',location.href);
 const params=new URLSearchParams(location.search);
 const query=new URLSearchParams({process:params.get('process')||'',version:params.get('version')||''});
 function show(){
  if(document.querySelector('#candidate-preview-banner'))return;
  const panel=document.createElement('aside');
  panel.id='candidate-preview-banner';
  panel.setAttribute('aria-label','Prévia de minuta');
  panel.style.cssText='position:fixed;z-index:10000;bottom:12px;right:12px;max-width:calc(100% - 24px);padding:8px 12px;border:1px solid #92702a;border-radius:8px;background:#fff5d6;color:#352600;font:14px system-ui;box-shadow:0 2px 12px #0002;display:flex;align-items:center;gap:10px;flex-wrap:wrap';
  const status=document.createElement('strong');status.textContent='Minuta · não publicada';panel.append(status);
  for(const [name,label] of [['explore-2d.html','2D'],['explore-3d.html','3D'],['explore-classic.html','Clássico']]){
   const link=document.createElement('a');link.href=new URL(name,root);link.href+='?'+query;link.textContent=label;panel.append(link);
  }
  const back=document.createElement('a');back.href=new URL('../../../',root);back.textContent='Voltar ao editor';panel.append(back);
  document.body.append(panel);
 }
 show();
 new MutationObserver(show).observe(document.body,{childList:true});
})();
