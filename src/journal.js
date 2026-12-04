/* Journal de bord des trades — rail Mes positions, ultra-simplifié.
   Source : data/journal_trades.json (id=dataJournal). Aucun P&L n'est recalculé ici. */
(function(){
  const KEY='apex-journal-open';
  const VIDE='non renseigné';

  function jData(){
    if(window.JOURNAL && window.JOURNAL.trades) return window.JOURNAL;
    try{
      const el=document.getElementById('dataJournal');
      if(el&&el.textContent&&el.textContent.trim()&&el.textContent.trim()!=='null')
        return JSON.parse(el.textContent);
    }catch(e){}
    return null;
  }
  function jEsc(s){
    return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');
  }
  function jFmt(v, d=2, suff=''){
    if(v==null||v==='') return '—';
    const n=Number(v);
    if(!Number.isFinite(n)) return '—';
    const t=n.toLocaleString('fr-FR',{minimumFractionDigits:d,maximumFractionDigits:d});
    return t+suff;
  }
  function jPnl(v, d=2){
    if(v==null||v==='') return '—';
    const n=Number(v);
    if(!Number.isFinite(n)) return '—';
    const sign=n>0?'+':'';
    return sign+jFmt(n,d,' $');
  }
  function jCls(v){
    if(v==null||v==='') return '';
    const n=Number(v);
    if(!Number.isFinite(n)||n===0) return 'is-flat';
    return n>0?'is-up':'is-down';
  }
  function jDate(t){
    const so=t.sortie||{};
    const d=so.date||t.date;
    if(!d) return '—';
    const [y,m,day]=d.split('-');
    const h=so.heure_libelle||so.heure||t.heure_libelle||t.heure;
    const short=(day||'')+'/'+(m||'');
    return h? short+' · '+String(h).replace(/^0/,'').replace(':',' h ') : short;
  }
  function jStatut(s){
    return s==='cloture'?'clos':s==='ordre_en_attente'?'en attente':s==='ouvert'?'ouvert':(s||'—');
  }
  function jIsOpen(){
    const c=document.getElementById('journalCard');
    return !!(c&&!c.classList.contains('pos-collapsed'));
  }
  function jSetOpen(on){
    const c=document.getElementById('journalCard');
    if(!c) return;
    c.classList.toggle('pos-collapsed', !on);
    const head=c.querySelector('.pos-rail-h');
    if(head) head.setAttribute('aria-expanded', on?'true':'false');
    try{ localStorage.setItem(KEY, on?'1':'0'); }catch(e){}
  }
  function jDetail(t){
    const r=t.raison_entree||{};
    const so=t.sortie||{};
    const ev=(t.evenements||[]).map(e=>{
      const bits=[e.type, e.date, e.heure, e.quantite!=null?('qté '+e.quantite):'', e.prix!=null?('@ '+e.prix):'', e.note||''].filter(Boolean);
      return jEsc(bits.join(' · '));
    }).join('<br>');
    const rows=[
      ['Compte', t.compte],
      ['Quantité', t.quantite],
      ['Prix d\'entrée', t.prix!=null?jFmt(t.prix, t.prix>=100?2:t.prix>=1?2:4,' $'):VIDE],
      ['Frais d\'entrée', t.frais!=null?jFmt(t.frais,2,' $'):VIDE],
      ['Montant', t.montant!=null?jFmt(t.montant,2,' $'):VIDE],
      ['Levier', t.levier!=null?('×'+t.levier):VIDE],
      ['Stop', t.stop!=null?t.stop:VIDE],
      ['Objectif', t.objectif!=null?t.objectif:VIDE],
      ['R prévu', t.r_prevu!=null?t.r_prevu:VIDE],
      ['Risque', t.risque_usd!=null?(jFmt(t.risque_usd,2,' $')+(t.risque_pct_patrimoine!=null?(' ('+String(t.risque_pct_patrimoine).replace('.',',')+' % du patrimoine)'):'')):VIDE],
      ['Note APEX à l\'entrée', r.note_apex!=null?(r.note_apex+' / 250'+(r.note_apex_date?(' ('+r.note_apex_date+')'):'')):VIDE],
      ['Signaux', r.signaux||VIDE],
      ['Source', r.source||VIDE],
      ['Sortie', so.date?(so.date+(so.heure?(' '+so.heure):'')+(so.prix!=null?(' @ '+so.prix):'')):VIDE],
      ['P&L', so.pnl_usd==null?VIDE:(jPnl(so.pnl_usd)+(so.pnl_qualite&&so.pnl_qualite!=='reel'?' ('+so.pnl_qualite+')':''))],
      ['R réalisé', t.r_realise!=null?t.r_realise:VIDE],
      ['Durée', t.duree||VIDE],
      ['Leçon', t.lecon||VIDE],
    ].filter(x=>x[1]!=null&&x[1]!=='').map(([k,v])=>`<div><dt>${jEsc(k)}</dt><dd>${jEsc(String(v))}</dd></div>`).join('');
    return `<div class="jnl-detail">${rows}${ev?`<div class="jnl-ev">${ev}</div>`:''}</div>`;
  }
  function jBilan(title, rows, avert, seuil){
    const nMin=seuil||30;
    const body=(rows||[]).map(r=>{
      const taux=r.taux_reussite_pct==null?'—':(String(r.taux_reussite_pct).replace('.',',')+' %');
      const pnl=r.pnl_usd==null?'—':jPnl(r.pnl_usd);
      const warn=r.echantillon_suffisant?'':' <span class="jnl-tiny">n&lt;'+nMin+'</span>';
      return `<tr><td>${jEsc(r.cle)}</td><td>${r.n}</td><td>${r.n_clos}</td><td>${taux}${warn}</td><td class="${jCls(r.pnl_usd)}">${pnl}</td></tr>`;
    }).join('');
    return `<details class="jnl-bilan"><summary>${jEsc(title)}</summary>
      <table class="jnl-mini"><thead><tr><th></th><th>n</th><th>clos</th><th>réussite</th><th>P&amp;L</th></tr></thead>
      <tbody>${body}</tbody></table>
      <p class="jnl-warn">${jEsc(avert||'')}</p>
    </details>`;
  }

  function journalRender(){
    const host=document.getElementById('mes-pos');
    if(!host) return;
    const J=jData();
    if(!J||!Array.isArray(J.trades)){
      const prev=document.getElementById('journalCard');
      if(prev) prev.remove();
      return;
    }
    const k=J.kpis||{};
    const avert=k.avertissement_echantillon||(J.bilans&&J.bilans.avertissement)||'';
    const nClos=k.n_clos||0;
    const taux=k.taux_reussite_pct==null?'—':(String(k.taux_reussite_pct).replace('.',',')+' %');
    const rows=J.trades.map((t,i)=>{
      const so=t.sortie||{};
      const pnl=so.pnl_usd;
      const q=so.pnl_qualite;
      const tip=[t.actif||t.ticker, t.support, t.compte, t.raison_entree&&t.raison_entree.source, t.lecon].filter(x=>x&&x!==VIDE).join(' · ');
      return `<article class="jnl-row" data-i="${i}" title="${jEsc(tip)}">
        <span class="jnl-date">${jEsc(jDate(t))}</span>
        <span class="jnl-tk">${jEsc(t.ticker||t.actif||'')}</span>
        <span class="jnl-sens is-${jEsc(t.sens||'')}">${jEsc(t.sens||'—')}</span>
        <span class="jnl-st is-${jEsc(t.statut||'')}">${jEsc(jStatut(t.statut))}</span>
        <span class="jnl-pnl ${jCls(pnl)}">${pnl==null?'—':jPnl(pnl)}${q&&q!=='reel'?'<small>'+jEsc(q)+'</small>':''}</span>
      </article>
      ${jDetail(t)}`;
    }).join('');
    const html=`<div class="card no-group" id="journalCard">
      <div class="pos-rail-h" role="button" tabindex="0" aria-expanded="false" aria-controls="journalBody">
        <span class="pos-chev" aria-hidden="true">▸</span>
        <h2>Journal</h2>
        <span class="pos-head-tot">${nClos}<small>clos</small></span>
      </div>
      <div class="pos-body gi-body" id="journalBody">
        <div class="jnl-kpis" title="${jEsc(k.note_pnl||'')}">
          <div><span class="l">Clos</span><b>${nClos}</b></div>
          <div><span class="l">Réussite</span><b>${jEsc(taux)}</b></div>
          <div><span class="l">P&amp;L réalisé</span><b class="${jCls(k.pnl_realise_total_usd)}">${jPnl(k.pnl_realise_total_usd)}</b></div>
          <div><span class="l">Gain moy.</span><b class="is-up">${k.gain_moyen_usd==null?'—':jPnl(k.gain_moyen_usd)}</b></div>
          <div><span class="l">Perte moy.</span><b class="is-down">${k.perte_moyenne_usd==null?'—':jPnl(k.perte_moyenne_usd)}</b></div>
        </div>
        <p class="jnl-warn">${jEsc(avert)} ${k.n_pnl_estime?jEsc(k.n_pnl_estime+' P&L estimé(s) déjà au site inclus dans le total. P&L relus comme réels : ')+jPnl(k.pnl_realise_reel_usd)+'.':''}</p>
        <div class="jnl-list">${rows||'<div class="gi-empty">Aucun trade au journal.</div>'}</div>
        ${jBilan('Bilan par mois', (J.bilans||{}).par_mois, avert, k.seuil_echantillon)}
        ${jBilan('Bilan par source', (J.bilans||{}).par_source, avert, k.seuil_echantillon)}
        ${jBilan('Bilan par type (support)', (J.bilans||{}).par_support, avert, k.seuil_echantillon)}
      </div>
    </div>`;
    let saved=null;
    try{ saved=localStorage.getItem(KEY); }catch(e){}
    const was=jIsOpen();
    const prev=document.getElementById('journalCard');
    if(prev) prev.outerHTML=html;
    else host.insertAdjacentHTML('beforeend', html);
    const card=document.getElementById('journalCard');
    if(!card) return;
    const open=was||saved==='1'||location.hash==='#journal';
    card.classList.toggle('pos-collapsed', !open);
    const head=card.querySelector('.pos-rail-h');
    if(head){
      head.setAttribute('aria-expanded', open?'true':'false');
      const tog=e=>{ e.preventDefault(); jSetOpen(!jIsOpen()); };
      head.addEventListener('click',tog);
      head.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();tog(e);}});
    }
    card.querySelectorAll('.jnl-row').forEach(row=>{
      row.addEventListener('click',()=>row.classList.toggle('is-open'));
    });
  }

  function journalInit(){
    journalRender();
    window.addEventListener('hashchange',()=>{
      if(location.hash==='#journal'){
        const host=document.getElementById('mes-pos');
        if(host){ host.classList.add('is-expanded'); document.body.classList.add('pos-list-open'); }
        jSetOpen(true);
        const c=document.getElementById('journalCard');
        if(c) c.scrollIntoView({block:'nearest'});
      }
    });
    if(location.hash==='#journal'){
      const host=document.getElementById('mes-pos');
      if(host){ host.classList.add('is-expanded'); document.body.classList.add('pos-list-open'); }
      jSetOpen(true);
    }
  }

  window.journalRender=journalRender;
  window.journalInit=journalInit;
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', journalInit);
  else journalInit();
})();
