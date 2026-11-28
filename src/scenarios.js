/* ===== Onglet Scénarios : anticipation de flux (thème actif : dévaluation des monnaies) ===== */
const SCN=(()=>{try{return JSON.parse(document.getElementById('dataScenarios').textContent);}catch(e){return {themes:[],sources:{}};}})();
let scnTheme=null;
function scEsc(s){return String(s==null?'':s).replace(/ (%|\$|T\$|Md\$|pb)(?![A-Za-zÀ-ÿ])/g,'\u00a0$1').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');}
function scBand(n){return n>=190?'#00e5ff':n>=130?'#22c55e':n>=70?'#ff8c1a':n>=10?'#ff2d2d':'#9d54ff';}
function scSrc(ids){
  return (ids||[]).map(i=>{const s=(SCN.sources||{})[i];return s?`<a class="sc-s" href="${scEsc(s.u)}" target="_blank" rel="noopener" title="${scEsc(s.l)}">${i}</a>`:'';}).join('');
}
function scPosMap(){
  const m={};let tot=0;
  try{const d=JSON.parse(document.getElementById('data11').textContent);(d.positions||[]).forEach(p=>{m[p.id]=p.valeur_usd;});tot=(d.totaux||{}).total_usd||0;}catch(e){}
  try{const d=JSON.parse(document.getElementById('data13').textContent);(d.positions||[]).forEach(p=>{m[p.id]=p.valeur_usd;});}catch(e){}
  return {m,tot};
}
function scPosTxt(ids,P){
  if(!ids||!ids.length) return '<span class="sc-pos sc-pos0">pas en position</span>';
  let v=0,n=0;ids.forEach(i=>{if(P.m[i]!=null){v+=P.m[i];n++;}});
  if(!n) return '<span class="sc-pos sc-pos0">pas en position</span>';
  const pct=P.tot?(v/P.tot*100):null;
  return `<span class="sc-pos">${Math.round(v).toLocaleString('fr-FR')} $${pct!=null?' · '+pct.toFixed(1).replace('.',',')+' %':''}</span>`;
}
function scGauge(g){
  const pct=Math.max(0,Math.min(100,g.score/g.max*100));
  const rows=(g.criteres||[]).map(c=>{
    const ic=c.etat==='ok'?'●':c.etat==='mi'?'◐':'○';
    return `<li class="sc-c-${c.etat}"><span class="sc-ic">${ic}</span><b>${scEsc(c.nom)}</b> <i>${c.pts}/2</i><p>${scEsc(c.txt)} ${scSrc(c.s)}</p></li>`;
  }).join('');
  return `<div class="sc-gauge">
    <div class="sc-g-top"><span class="sc-g-t">${scEsc(g.titre)}</span><span class="sc-g-v"><b>${g.score}</b>/${g.max}</span></div>
    <div class="sc-g-bar"><i style="left:${pct}%"></i></div>
    <div class="sc-g-sc"><span>scénario absent</span><span>en cours</span><span>confirmé</span></div>
    <p class="sc-g-r">${scEsc(g.resume)}</p>
    <details class="sc-det"><summary>Pourquoi ${g.score}/${g.max} ?</summary><ul class="sc-crit">${rows}</ul><p class="sc-mut">${scEsc(g.note_methode)}</p></details>
  </div>`;
}
function scKpis(th){
  const t=th.cles.map((k,i)=>`<button type="button" class="sc-k sc-k-${k.c}" data-i="${i}" title="${scEsc(k.h)}">
    <span>${scEsc(k.l)}</span><b>${scEsc(k.v)}</b><small>${scEsc(k.d)}</small></button>`).join('');
  return `<div class="sc-kpis">${t}</div><div class="sc-kdet" hidden></div>
    <p class="sc-leg"><i class="sc-k-ok"></i> favorable au scénario <i class="sc-k-mi"></i> neutre <i class="sc-k-ko"></i> contraire · touche un chiffre pour le détail</p>`;
}
function scContr(c){
  const it=c.items.map(x=>`<div class="sc-ct"><span>${scEsc(x.a)}</span><b>${scEsc(x.v)}</b><em>${scEsc(x.e)}</em><p>${scEsc(x.x)} ${scSrc(x.s)}</p></div>`).join('');
  return `<div class="sc-contr"><div class="sc-c-h">Lecture à contre-courant · <b>${scEsc(c.verdict)}</b></div><div class="sc-cts">${it}</div><p class="sc-mut">${scEsc(c.avertissement)}</p></div>`;
}
function scList(L){
  return `<ul class="sc-ul">${L.map(x=>`<li><b>${scEsc(x.t)}</b> — <span>${scEsc(x.x)}</span> ${scSrc(x.s)}</li>`).join('')}</ul>`;
}
function scActifs(a,P){
  const g=a.gagnants.map(x=>`<li><span class="sc-n" style="background:${scBand(x.note)}" title="Note APEX /250 · ${scEsc(x.nl)}">${x.note}</span>
    <div><b>${scEsc(x.n)}</b>${x.levier?' <em class="sc-lev">levier</em>':''} ${scPosTxt(x.pos,P)}<p>${scEsc(x.x)}</p></div></li>`).join('');
  const l=a.perdants.map(x=>`<li><span class="sc-n sc-n0">▼</span><div><b>${scEsc(x.n)}</b> ${scPosTxt(x.pos,P)}<p>${scEsc(x.x)}</p></div></li>`).join('');
  const h=a.hors_these;
  return `<div class="sc-cols"><div><h4 class="sc-up">Gagnants si le scénario avance</h4><ul class="sc-al">${g}</ul></div>
    <div><h4 class="sc-dn">Perdants ou vulnérables</h4><ul class="sc-al">${l}</ul>
    <h4 class="sc-nt">Hors thèse</h4><ul class="sc-al"><li><span class="sc-n sc-n0">≠</span><div><b>${scEsc(h.n)}</b> ${scPosTxt(h.pos,P)}<p>${scEsc(h.x)}</p></div></li></ul></div></div>
    <p class="sc-mut">${scEsc(a.note)}</p>`;
}
function scSignaux(th){
  const r=th.signaux.map(x=>`<div class="sc-sg"><div class="sc-sg-n"><b>${scEsc(x.n)}</b> ${scSrc(x.s)}<em>${scEsc(x.now)}</em></div>
    <div class="sc-sg-r"><div class="sc-up"><span>Avance si</span>${scEsc(x.pos)}</div><div class="sc-dn"><span>Recule si</span>${scEsc(x.neg)}</div></div></div>`).join('');
  return `<div class="sc-sgs">${r}</div>
    <h4 class="sc-nt">Si le scénario est faux</h4><ul class="sc-ul sc-risk">${th.risques.map(x=>`<li>${scEsc(x)}</li>`).join('')}</ul>`;
}
function scBlock(num,titre,resume,body,open){
  return `<details class="sc-blk"${open?' open':''}><summary><span class="sc-bn">${num}</span><span class="sc-bt">${scEsc(titre)}</span><span class="sc-br">${scEsc(resume)}</span></summary><div class="sc-bb">${body}</div></details>`;
}
function scTheme(th,P){
  if(th.statut==='bientôt') return `<div class="sc-soon">Thème « ${scEsc(th.titre)} » : bientôt disponible.</div>`;
  const srcs=Object.keys(SCN.sources||{}).map(k=>`<li><a href="${scEsc(SCN.sources[k].u)}" target="_blank" rel="noopener"><b>${k}</b> ${scEsc(SCN.sources[k].l)}</a></li>`).join('');
  return `<div class="sc-head"><h3>${scEsc(th.titre)}</h3><p>${scEsc(th.accroche)}</p><small>Données au ${scEsc(th.donnees_au)}</small></div>
    ${scGauge(th.jauge)}
    <p class="sc-verdict">${scEsc(th.verdict)}</p>
    ${scKpis(th)}
    ${scContr(th.contrarien)}
    ${scBlock('①','Déjà intégré par le marché',th.integre.length+' points',scList(th.integre),false)}
    ${scBlock('②','Ce à quoi il ne pense pas encore',th.non_pense.length+' points',scList(th.non_pense),false)}
    ${scBlock('③','Gagnants et perdants','watchlist et positions',scActifs(th.actifs,P),false)}
    ${scBlock('④','Signaux à surveiller et risques',th.signaux.length+' signaux',scSignaux(th),false)}
    <details class="sc-blk sc-blk-s"><summary><span class="sc-bn">⑤</span><span class="sc-bt">Sources et données non trouvées</span><span class="sc-br">${Object.keys(SCN.sources||{}).length} sources</span></summary>
      <div class="sc-bb"><ol class="sc-src">${srcs}</ol><h4 class="sc-nt">Non trouvé</h4><ul class="sc-ul">${th.non_trouve.map(x=>`<li>${scEsc(x)}</li>`).join('')}</ul></div></details>`;
}
function renderScenarios(el){
  const T=SCN.themes||[];
  const act=T.find(t=>t.statut!=='bientôt')||T[0];
  scnTheme=scnTheme||(act&&act.id);
  const P=scPosMap();
  const chips=T.map(t=>`<button type="button" class="sc-chip${t.id===scnTheme?' on':''}${t.statut==='bientôt'?' off':''}" data-id="${scEsc(t.id)}" ${t.statut==='bientôt'?'disabled aria-disabled="true"':''}>${scEsc(t.titre)}${t.statut==='bientôt'?' <small>bientôt</small>':''}</button>`).join('');
  const draw=()=>{
    const th=T.find(t=>t.id===scnTheme)||act;
    el.querySelector('.sc-body').innerHTML=scTheme(th,P);
    el.querySelectorAll('.sc-chip').forEach(c=>c.classList.toggle('on',c.dataset.id===th.id));
    const kd=el.querySelector('.sc-kdet');
    el.querySelectorAll('.sc-k').forEach(b=>b.addEventListener('click',()=>{
      const k=th.cles[+b.dataset.i];
      const same=b.classList.contains('sel');
      el.querySelectorAll('.sc-k').forEach(x=>x.classList.remove('sel'));
      if(same){kd.hidden=true;return;}
      b.classList.add('sel');kd.hidden=false;
      kd.innerHTML=`<b>${scEsc(k.l)}</b> · ${scEsc(k.h)} ${scSrc(k.s)}`;
    }));
  };
  el.innerHTML=`<div class="card sc-wrap no-acc">
    <h2>Scénarios</h2>
    <p class="sc-intro">Ce que le marché a déjà intégré, ce à quoi il n'a pas pensé, et qui en profite avant les autres.</p>
    <div class="sc-chips">${chips}</div>
    <div class="sc-body"></div>
    <p class="sc-mut sc-warn">${scEsc(SCN.avertissement||'')}</p>
  </div>`;
  el.querySelectorAll('.sc-chip:not(.off)').forEach(c=>c.addEventListener('click',()=>{scnTheme=c.dataset.id;draw();}));
  draw();
}
