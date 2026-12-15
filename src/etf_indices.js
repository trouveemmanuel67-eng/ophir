/* ===== Onglet Actions : ETF d'indices à rendement (distribuants), Revolut, hors PEA ===== */
const ETFIDX=(()=>{try{return JSON.parse(document.getElementById('dataEtfIdx').textContent)||{etfs:[]};}catch(e){return {etfs:[]};} })();
function etfIdxNote(e){
  const a=e&&e.apex10;
  if(!a||a.total==null){
    const why=(a&&a.erreur)?('Note APEX non calculée : '+a.erreur):'Note APEX non calculée';
    return '<span class="pea-apex" title="'+peaEsc(why)+'"><div class="apex10 apex10-pilot apex10-na"><b>n.c.</b><small>/ 250</small></div></span>';
  }
  return peaNote(e);
}
function etfIdxRow(e,i){
  const yld=e.rendement_actuel_pct==null?'—':peaPct(e.rendement_actuel_pct);
  const rev=e.revolut==='oui'?'Revolut : oui (vu le 17/11/2026)':'Revolut : disponibilité à vérifier';
  const meta=[e.indice,e.isin,rev,'compte-titres, hors PEA',
    e.encours_meur!=null?(Number(e.encours_meur).toLocaleString('fr-FR')+'\u00a0M€'):null].filter(Boolean).join(' · ');
  const tv=e.tv?(' · <span class="pea-tvwrap"><span class="pea-tv" title="Symbole TradingView">'+peaEsc(e.tv)+'</span><button type="button" class="pea-cp" data-c="'+peaEsc(e.tv)+'" aria-label="Copier '+peaEsc(e.tv)+'" title="Copier">'+PEA_CP_SVG+'</button></span>'):'';
  const a=e.apex10||{};
  const tip=(a.ligne||(a.decomp&&a.decomp.texte)||'')+(e.revolut_source?(' — '+e.revolut_source):'');
  return '<article class="pea-row etfidx-row'+(e.revolut==='oui'?'':' etfidx-averif')+'" title="'+peaEsc(tip)+'">'
    +'<span class="pea-rk">'+(i+1)+'</span>'
    +'<span class="pea-nm">'+peaEsc(e.nom)+'</span>'
    +'<b class="pea-yld" title="Rendement de distribution actuel (justETF)">'+peaEsc(yld)+'</b>'
    +'<span class="pea-ter">TER '+peaPct(e.ter_pct)+'</span>'
    +'<span class="pea-pol">'+peaEsc(peaPol(e))+'</span>'
    +etfIdxNote(e)
    +'<span class="pea-meta">'+peaEsc(meta)+tv+'</span>'
    +'</article>';
}
function renderEtfIndices(el){
  const L=Array.isArray(ETFIDX.etfs)?ETFIDX.etfs:[];
  if(!el||!L.length) return;
  const html='<div class="card pea-card etfidx-card no-group no-acc" id="etfIndices">'
    +'<h2>'+peaEsc(ETFIDX.titre||"ETF d'indices à rendement · Revolut")+'</h2>'
    +'<p class="pea-intro">'+peaEsc(ETFIDX.intro||'')+'</p>'
    +'<div class="pea-colh" aria-hidden="true"><span>#</span><span>Fonds</span><span>Rendement</span><span>Frais</span><span>Distribution</span><span>Note</span></div>'
    +'<div class="pea-list">'+L.map(etfIdxRow).join('')+'</div>'
    +'<p class="pea-legende">'+peaEsc(ETFIDX.note_legende||'')+'</p>'
    +'<p class="pea-warn">'+peaEsc(ETFIDX.avertissement||'')+'</p>'
    +'<div class="src">Sources : justETF (fiches des ETF, '+peaEsc(dfr(ETFIDX.generated||''))+'), Yahoo Finance (clôtures hebdo). Notes calculées avec <code>src/build_etf_indices.py</code>.</div>'
    +'</div>';
  el.insertAdjacentHTML('beforeend',html);   /* après USA et France, hors bloc CHIFFRES */
}
