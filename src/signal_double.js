/* Signal double cyan / double violet (APEX Kijun + APEX CMA, hebdo) — 01/01/2027.
   Données : data/signal_double_kijun_cma.json (src/signal_double_kijun_cma.py), embarquées dans #dataSignalDouble.
   Ajoute un badge sur les lignes d'actifs, un détail sur les lignes dépliables et une carte récapitulative.
   N'intervient pas dans la note APEX. */
(function(){
  const el=document.getElementById('dataSignalDouble');
  let SD=null;
  try{ SD=el?JSON.parse(el.textContent):null; }catch(e){ SD=null; }
  if(!SD||!SD.actifs) return;
  const A=SD.actifs, AL=SD.alias||{};
  const ACH='Double cyan – ACHAT', VEN='Double violet – VENTE';
  const dfr=iso=>{ if(!iso) return ''; const p=String(iso).slice(0,10).split('-'); return p.length===3?p[2]+'/'+p[1]+'/'+p[0]:iso; };
  const num=(v,d)=>{ if(v==null||isNaN(v)) return 'n.d.'; const a=Math.abs(v); const k=d||(a>=1?2:4); return Number(v).toLocaleString('fr-FR',{minimumFractionDigits:0,maximumFractionDigits:k}); };
  const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  function lookup(key){
    if(!key) return null;
    const k=String(key).trim();
    if(A[k]) return A[k];
    const up=k.toUpperCase();
    if(AL[up]&&A[AL[up]]) return A[AL[up]];
    let bare=up.includes(':')?up.split(':').pop():up;
    bare=bare.replace(/-CFD$/,'');
    if(AL[bare]&&A[AL[bare]]) return A[AL[bare]];
    return null;
  }
  function tip(r){
    if(!r||!r.ok) return 'Signal double cyan / double violet : données insuffisantes';
    return r.etat+' · depuis la semaine du '+dfr(r.depuis)+' · APEX Kijun '+num(r.kijun)+' ('+r.kijun_zone+', indice '+num(r.kijun_indice,1)+') · APEX CMA '+r.cma_zone+' (indice '+num(r.cma_indice,1)+') · cours '+num(r.cours)+' '+(r.devise||'')+' · hebdo, semaine du '+dfr(r.semaine);
  }
  function badge(r, compact){
    if(!r||!r.ok) return '';
    if(compact&&r.etat!==ACH&&r.etat!==VEN) return '';
    const cls=r.etat===ACH?'sd-achat':(r.etat===VEN?'sd-vente':'sd-neutre');
    let txt;
    if(r.etat===ACH) txt='▲ Double cyan – ACHAT';
    else if(r.etat===VEN) txt='▼ Double violet – VENTE';
    else txt='Kijun '+r.kijun_zone+' · CMA '+r.cma_zone;
    return '<span class="sd-badge '+cls+'" title="'+esc(tip(r))+'">'+esc(txt)+'</span>';
  }
  function detail(r){
    if(!r||!r.ok) return '';
    return '<div class="sd-detail" title="'+esc(tip(r))+'"><b>Signal double cyan / violet (hebdo)</b> '+badge(r)
      +'<span>depuis la semaine du '+dfr(r.depuis)+'</span>'
      +'<span>APEX Kijun '+num(r.kijun)+' · <i class="sd-z sd-z-'+esc(r.kijun_zone)+'">'+esc(r.kijun_zone)+'</i></span>'
      +'<span>APEX CMA <i class="sd-z sd-z-'+esc(r.cma_zone)+'">'+esc(r.cma_zone)+'</i></span>'
      +'<span>cours '+num(r.cours)+' '+esc(r.devise||'')+'</span></div>';
  }
  function keyOf(node){
    if(node.dataset&&node.dataset.posTv) return node.dataset.posTv;
    const l=node.querySelector&&node.querySelector('[data-tv]');
    if(l&&l.dataset.tv) return l.dataset.tv;
    const c=node.querySelector&&node.querySelector('.tvs code, .pea-tv');
    if(c) return c.textContent.trim();
    return null;
  }
  function place(node, r){
    const compact=node.matches('.gi-row, .pos-row');
    const b=badge(r, compact);
    if(!b) return;
    let id=node;
    if(node.matches('.gi-row')) id=node.querySelector('.gi-id')||node;
    else if(node.matches('.pos-row')) id=node; /* badge sur sa propre ligne de la grille */
    else if(node.matches('article.etfidx-row, article.pea-row')) id=node.querySelector('.pea-nm')||node;
    else id=node.querySelector('.fl-id, .fl-h, .sr-c')||node;
    id.insertAdjacentHTML('beforeend', b);
    if(node.matches('li, div.sec')||node.tagName==='DETAILS') node.insertAdjacentHTML('beforeend', detail(r));
  }
  const SEL='[data-pos-tv], li.fl-row, .gi-row, article.pos-row, article.etfidx-row, article.pea-row';
  function decorate(root){
    const nodes=[];
    if(root.nodeType===1&&root.matches&&root.matches(SEL)) nodes.push(root);
    if(root.querySelectorAll) root.querySelectorAll(SEL).forEach(n=>nodes.push(n));
    nodes.forEach(n=>{
      if(n.dataset.sdDone) return;
      n.dataset.sdDone='1';
      if(n.parentElement&&n.parentElement.closest('[data-sd-done="1"]')) return;
      const r=lookup(keyOf(n));
      if(r) place(n,r);
    });
  }
  function rowLine(r){
    const t=r.tv.split(':').pop();
    return '<li class="sd-li" title="'+esc(tip(r))+'"><b>'+esc(t)+'</b> <span class="sd-nom">'+esc(r.nom||'')+'</span>'
      +'<span class="sd-depuis">depuis la semaine du '+dfr(r.depuis)+'</span><span class="sd-cours">cours '+num(r.cours)+' '+esc(r.devise||'')+'</span>'
      +'<span class="sd-zones">Kijun '+esc(r.kijun_zone)+' · CMA '+esc(r.cma_zone)+'</span></li>';
  }
  function card(){
    if(document.getElementById('signalDoubleCard')) return;
    const host=document.getElementById('mes-pos');
    if(!host) return;
    const all=Object.values(A);
    const ach=all.filter(r=>r.ok&&r.etat===ACH).sort((a,b)=>a.tv.localeCompare(b.tv));
    const ven=all.filter(r=>r.ok&&r.etat===VEN).sort((a,b)=>a.tv.localeCompare(b.tv));
    const nd=all.filter(r=>!r.ok);
    const sem=(all.find(r=>r.semaine)||{}).semaine;
    const html='<div class="card no-group sd-card" id="signalDoubleCard">'
      +'<details><summary class="sd-sum"><span class="sd-title">Signal double cyan / violet</span><span class="sd-count"><span class="sd-badge sd-achat">▲ '+ach.length+'</span> <span class="sd-badge sd-vente">▼ '+ven.length+'</span></span></summary>'
      +'<p class="sd-legende">'+esc(SD.legende||'')+'</p>'
      +'<p class="note sd-meta">Hebdo, semaine du '+dfr(sem)+' · '+all.length+' actifs suivis · calcul du '+esc(SD.generated||'')+' (heure de Paris). Ce signal ne change pas la note APEX. Survolez un badge pour le détail.</p>'
      +'<h3 class="sd-h sd-h-achat">▲ Double cyan – ACHAT ('+ach.length+')</h3>'
      +'<ul class="sd-list">'+(ach.map(rowLine).join('')||'<li class="sd-li">Aucun actif</li>')+'</ul>'
      +'<h3 class="sd-h sd-h-vente">▼ Double violet – VENTE ('+ven.length+')</h3>'
      +'<ul class="sd-list">'+(ven.map(rowLine).join('')||'<li class="sd-li">Aucun actif</li>')+'</ul>'
      +(nd.length?'<p class="note">Données insuffisantes : '+nd.map(r=>esc(r.tv.split(':').pop())).join(', ')+'.</p>':'')
      +'</details></div>';
    host.insertAdjacentHTML('beforeend', html);
  }
  function run(){
    try{ decorate(document); card(); }catch(e){ console.warn('signal double', e); }
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', run); else run();
  window.addEventListener('load', run);
  try{
    let pending=false;
    new MutationObserver(()=>{
      if(pending) return;
      pending=true;
      setTimeout(()=>{ pending=false; run(); }, 150);
    }).observe(document.documentElement,{childList:true,subtree:true});
  }catch(e){}
  window.apexSignalDouble={lookup:lookup, badge:badge};
})();
