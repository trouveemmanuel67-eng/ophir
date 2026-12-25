/* ===== Onglet SCAN INVEST : mouvements 13F de 5 grands investisseurs ===== */
const SI=(()=>{try{return JSON.parse(document.getElementById('dataScanInvest').textContent);}catch(e){return {investisseurs:[]};}})();

function siEsc(s){
  return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
function siFlux(musd){
  const n=Number(musd);
  if(!Number.isFinite(n)) return 'n.c.';
  const sign=n>0?'+':(n<0?'−':'');
  const abs=Math.abs(n);
  if(abs>=1000){
    return sign+(abs/1000).toLocaleString('fr-FR',{minimumFractionDigits:1,maximumFractionDigits:1})+' Md$';
  }
  return sign+abs.toLocaleString('fr-FR',{maximumFractionDigits:abs>=100?0:1})+' M$';
}
function siMds(mds){
  const n=Number(mds);
  if(!Number.isFinite(n)) return 'n.c.';
  return n.toLocaleString('fr-FR',{minimumFractionDigits:1,maximumFractionDigits:1})+' Md$';
}
function siPct(pct, action){
  if(action==='Nouvel achat'||pct==null) return 'Nouveau';
  const n=Number(pct);
  if(!Number.isFinite(n)) return '';
  const sign=n>0?'+':(n<0?'−':'');
  return sign+Math.abs(n).toLocaleString('fr-FR',{maximumFractionDigits:1})+' %';
}
function siRow(r, isBuy){
  const cls=isBuy?'si-buy':'si-sell';
  const tagCls=r.action==='Nouvel achat'?'si-tag-new':(r.action==='Vente totale'?'si-tag-exit':'si-tag-chg');
  return `<li class="si-row ${cls}">
    <div class="si-row-main">
      <span class="si-titre">${siEsc(r.titre)}</span>
      <span class="si-tag ${tagCls}">${siEsc(r.action)}</span>
    </div>
    <div class="si-row-nums">
      <b class="si-flux">${siEsc(siFlux(r.flux_estime_musd))}</b>
      <span class="si-pct">${siEsc(siPct(r.delta_pct, r.action))}</span>
    </div>
  </li>`;
}
function siCard(inv){
  const buys=(inv.achats||[]).map(r=>siRow(r,true)).join('')||'<li class="si-empty">Aucun achat majeur déclaré</li>';
  const sells=(inv.ventes||[]).map(r=>siRow(r,false)).join('')||'<li class="si-empty">Aucune vente majeure déclarée</li>';
  const shorts=(inv.shorts||[]).map(r=>`<li class="si-row si-short">
    <div class="si-row-main">
      <span class="si-titre">${siEsc(r.titre)}</span>
      <span class="si-tag si-tag-short">${siEsc(r.marche)}</span>
    </div>
    <div class="si-row-nums">
      <b class="si-flux">${Number(r.part_capital_pct).toLocaleString('fr-FR',{minimumFractionDigits:1,maximumFractionDigits:2})} % du capital</b>
      <span class="si-pct">${siEsc(r.date_fr)}</span>
    </div>
  </li>`).join('');
  const shortBody=inv.short_info
    ? `<ul class="si-list">${shorts}</ul>${inv.shorts_total>shorts.length?`<p class="si-short-more">${Number(inv.shorts_total).toLocaleString('fr-FR')} sociétés au total, les 6 plus fortes déclarations sont affichées.</p>`:''}`
    : '<p class="si-empty">Pas d’info SHORT publiée à son nom.</p>';
  const tops=(inv.top_positions||[]).map(p=>`<li><b>${siEsc(p.titre)}</b><span>${siEsc(siMds(p.valeur_mds_usd))} · ${Number(p.poids_pct).toLocaleString('fr-FR',{maximumFractionDigits:1})} %</span></li>`).join('');
  const entite=inv.note_entite?`<p class="si-note-entite">${siEsc(inv.note_entite)}</p>`:'';
  const secLink=inv.source_sec_url?`<a class="si-sec-link" href="${siEsc(inv.source_sec_url)}" target="_blank" rel="noopener noreferrer">Voir le dépôt officiel SEC 13F ↗</a>`:'';
  return `<article class="si-card" data-si-id="${siEsc(inv.id)}">
    <div class="si-head">
      <div class="si-id">
        <h3>${siEsc(inv.nom)}</h3>
        <p class="si-profil">${siEsc(inv.profil||'')}</p>
      </div>
      <div class="si-meta">
        <span class="si-pill">Portefeuille 13F : <b>${siEsc(siMds(inv.valeur_totale_mds_usd))}</b></span>
        <span class="si-pill">Période : <b>${siEsc(inv.trimestre)}</b> (vs ${siEsc(inv.trimestre_precedent)})</span>
        <span class="si-pill">Déposé le <b>${siEsc(inv.date_depot_fr)}</b></span>
      </div>
    </div>
    ${entite}
    <div class="si-cols">
      <div class="si-col si-col-buy">
        <h4><span class="si-dot si-dot-up" aria-hidden="true"></span>Achat</h4>
        <ul class="si-list">${buys}</ul>
      </div>
      <div class="si-col si-col-sell">
        <h4><span class="si-dot si-dot-down" aria-hidden="true"></span>Vendu</h4>
        <ul class="si-list">${sells}</ul>
      </div>
      <div class="si-col si-col-short">
        <h4><span class="si-dot si-dot-short" aria-hidden="true"></span>SHORT</h4>
        ${shortBody}
      </div>
    </div>
    <details class="si-det">
      <summary>Plus grosses positions du portefeuille (${Number(inv.nb_positions||0).toLocaleString('fr-FR')} lignes)</summary>
      <ul class="si-top-pos">${tops}</ul>
      <div class="si-det-foot">${secLink}</div>
    </details>
  </article>`;
}
function renderScanInvest(el){
  const L=Array.isArray(SI.investisseurs)?SI.investisseurs:[];
  const filtBtns=['<button type="button" class="si-fbtn on" data-f="all">Tous (5)</button>']
    .concat(L.map(inv=>`<button type="button" class="si-fbtn" data-f="${siEsc(inv.id)}">${siEsc(inv.nom)}</button>`)).join('');
  el.innerHTML=`<div class="card si-wrap no-acc">
    <h2>SCAN INVEST — 5 grands investisseurs</h2>
    <p class="si-intro">Ce que les 5 plus grands investisseurs américains achètent (<span class="si-c-up">Achat</span>), vendent (<span class="si-c-down">Vendu</span>) et, quand l’info existe, vendent à découvert (<span class="si-c-short">SHORT</span>).</p>
    <div class="si-delay">
      <b>Important — délai de publication :</b> ${siEsc(SI.delai_13f_note||'Les déclarations 13F arrivent jusqu’à 45 jours après la fin du trimestre.')}
    </div>
    <div class="si-filters" role="group" aria-label="Filtrer par investisseur">${filtBtns}</div>
    <div class="si-grid">${L.map(siCard).join('')}</div>
    <p class="si-methode">${siEsc(SI.methode_note||'')}</p>
    <p class="si-methode">${siEsc(SI.short_note||'')}</p>
    <p class="src">Source : ${siEsc(SI.source||'SEC EDGAR Form 13F-HR')}${SI.date_collecte_fr?(' · Données relevées le '+siEsc(SI.date_collecte_fr)):''}.</p>
  </div>`;
  el.querySelectorAll('.si-fbtn').forEach(btn=>{
    btn.addEventListener('click',()=>{
      const f=btn.dataset.f;
      el.querySelectorAll('.si-fbtn').forEach(b=>b.classList.toggle('on',b===btn));
      el.querySelectorAll('.si-card').forEach(card=>{
        card.hidden=(f!=='all'&&card.dataset.siId!==f);
      });
    });
  });
}
