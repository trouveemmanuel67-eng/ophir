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

  function jN(v,d=2){ return jFmt(v,d); }
  function jSens(s){ return s==='short'?'short':s==='long'?'long':'—'; }
  function jBilanCfd(list){
    return (list||[]).map(b=>{
      const t=b.totaux||{}, c=b.cash||{}, st=b.stats||{}, ls=b.long_short||{}, po=b.positions_ouvertes_30_11||{}, sp=st.par_actif||{};
      const tr=(k,v,cls)=>`<tr><td>${jEsc(k)}</td><td class="${cls||''}">${v}</td></tr>`;
      const totaux=[
        tr('PnL brut (clôtures)', jPnl(t.pnl_brut_usd)+' · '+jFmt(t.pnl_brut_eur,2,' €'), jCls(t.pnl_brut_usd)),
        tr('Gains / pertes', jPnl(t.gains_usd)+' / '+jPnl(t.pertes_usd)),
        tr('Overnight ('+t.n_lignes_overnight+' lignes)', jPnl(t.overnight_usd), jCls(t.overnight_usd)),
        tr('Frais de trading (relevé CFDs)', jPnl(t.frais_trading_usd), jCls(t.frais_trading_usd)),
        tr('Net (PnL brut + overnight + frais)', '<b>'+jPnl(t.net_usd)+'</b>', jCls(t.net_usd)),
        tr('Net selon le seul résumé P&L (frais de trading 0 $)', jPnl(t.net_selon_resume_pnl_usd), jCls(t.net_selon_resume_pnl_usd)),
      ].join('');
      const cash=[
        tr('Valeur du compte au 01/11', jFmt(c.valeur_debut_usd,2,' $')),
        tr('Dépôts ('+c.n_depots+')', jPnl(c.depots_usd)),
        tr('Retraits ('+c.n_retraits+')', jPnl(c.retraits_usd)),
        tr('Flux de cash nets', jPnl(c.net_usd)),
        tr('PnL non réalisé début → fin', jFmt(c.non_realise_debut_usd,2,' $')+' → '+jFmt(c.non_realise_fin_usd,2,' $')),
        tr('Marge investie début → fin', jFmt(c.marge_debut_usd,2,' $')+' → '+jFmt(c.marge_fin_usd,2,' $')),
        tr('Valeur du compte au 30/11', jFmt(c.valeur_fin_usd,2,' $')),
        tr('Variation', jPnl(c.variation_usd)),
        tr('Résiduel non expliqué', jPnl(c.residuel_usd)),
      ].join('');
      const par=(b.par_sous_jacent||[]).map(r=>`<tr><td>${jEsc(r.ticker)}</td><td>${r.n_lots}</td><td class="${jCls(r.pnl_usd)}">${jPnl(r.pnl_usd)}</td><td>${jSens(r.sens)}</td><td>×${r.levier}</td><td>${jN(r.duree_moy_jours,1)} j</td></tr>`).join('');
      const stats=[
        tr('Lots clôturés / actifs', st.n_lots+' / '+sp.n),
        tr('Taux de réussite', jFmt(st.taux_reussite_pct,1,' %')+' ('+st.n_gains+' sur '+st.n_lots+' lots) · '+jFmt(sp.taux_reussite_pct,1,' %')+' ('+sp.n_gains+' sur '+sp.n+' actifs)'),
        tr('Gain moyen', jPnl(st.gain_moyen_usd)+' (lots) · '+jPnl(sp.gain_moyen_usd)+' (actifs)','is-up'),
        tr('Perte moyenne', jPnl(st.perte_moyenne_usd)+' (lots) · '+jPnl(sp.perte_moyenne_usd)+' (actifs)','is-down'),
        tr('Plus gros gain', jEsc(st.plus_gros_gain.ticker)+' '+jPnl(st.plus_gros_gain.usd)+' (lot) · '+jEsc(sp.plus_gros_gain.ticker)+' '+jPnl(sp.plus_gros_gain.usd)+' (actif)','is-up'),
        tr('Plus grosse perte', jEsc(st.plus_grosse_perte.ticker)+' '+jPnl(st.plus_grosse_perte.usd)+' (lot) · '+jEsc(sp.plus_grosse_perte.ticker)+' '+jPnl(sp.plus_grosse_perte.usd)+' (actif)','is-down'),
        tr('Part des pertes venant de NKE et MSTR', jFmt(st.part_pertes_nke_mstr_pct,1,' %')+' ('+jPnl(st.pertes_nke_mstr_usd)+')'),
        tr('Durée moyenne de détention', jN(st.duree_moy_jours,1)+' j (lots)'),
      ].join('');
      const lsRow=(k,x,o)=>`<tr><td>${k}</td><td>${x.n_lots}</td><td class="${jCls(x.pnl_usd)}">${jPnl(x.pnl_usd)}</td><td>${jPnl(x.frais_trading_usd)}</td><td>${o}</td></tr>`;
      const lsRows=lsRow('Longs ('+(ls.long.actifs||[]).join(', ')+')',ls.long,'non ventilé')+lsRow('Shorts ('+(ls.short.actifs||[]).join(', ')+')',ls.short,'non ventilé')
        +`<tr><td>Total</td><td>${(ls.long.n_lots||0)+(ls.short.n_lots||0)}</td><td class="${jCls(t.pnl_brut_usd)}">${jPnl(t.pnl_brut_usd)}</td><td>${jPnl(t.frais_trading_usd)}</td><td>${jPnl(ls.overnight_usd)}</td></tr>`;
      const ouv=(po.lignes||[]).map(r=>`<tr><td>${jEsc(r.ticker)}</td><td>${jSens(r.sens)}</td><td>${r.n_lots}</td><td>${jN(r.qte,r.qte%1?2:0)}</td><td>${jN(r.exposition_releve_usd)}</td><td>${jN(r.marge_releve_usd)}</td><td>×${r.levier}</td></tr>`).join('');
      return `<details class="jnl-bilan jnl-bilan-cfd" id="bilanCfd-${jEsc(b.cle)}"><summary>${jEsc(b.titre)}</summary>
        <p class="jnl-warn">${jEsc(b.compte)} · ${jEsc(b.periode)} · sources : relevés Revolut P&amp;L Statement et CFDs Statement générés le 08/12/2026.</p>
        <p class="jnl-sub">Totaux du mois</p><table class="jnl-mini jnl-kv"><tbody>${totaux}</tbody></table>
        <p class="jnl-sub">Flux de cash et valeur du compte</p><table class="jnl-mini jnl-kv"><tbody>${cash}</tbody></table>
        <p class="jnl-warn">${jEsc(c.explication||'')}</p>
        <p class="jnl-sub">Par sous-jacent (clôtures)</p>
        <table class="jnl-mini"><thead><tr><th></th><th>trades</th><th>PnL</th><th>sens</th><th>levier</th><th>durée moy.</th></tr></thead><tbody>${par}</tbody></table>
        <p class="jnl-sub">Statistiques</p><table class="jnl-mini jnl-kv"><tbody>${stats}</tbody></table>
        <p class="jnl-warn">${jEsc(st.avertissement||'')}</p>
        <p class="jnl-sub">Longs contre shorts</p>
        <table class="jnl-mini"><thead><tr><th></th><th>lots</th><th>PnL</th><th>frais trading</th><th>overnight</th></tr></thead><tbody>${lsRows}</tbody></table>
        <p class="jnl-warn">${jEsc(ls.overnight_ventile||'')} ${jEsc(ls.rappel||'')}</p>
        <p class="jnl-sub">Positions ouvertes au 30/11 (Portfolio breakdown)</p>
        <table class="jnl-mini"><thead><tr><th></th><th>sens</th><th>lots</th><th>qté</th><th>Exposure</th><th>Margin</th><th>levier</th></tr></thead><tbody>${ouv}</tbody></table>
        <p class="jnl-warn">${po.n_lignes} lignes, ${po.n_actifs} actifs · Exposure ${jFmt(po.total_exposition_releve_usd,2,' $')} · marge investie ${jFmt(po.total_marge_releve_usd,2,' $')}. ${jEsc(po.note||'')}</p>
        <p class="jnl-sub">Leçons</p><ul class="jnl-list-l">${(b.lecons||[]).map(x=>'<li>'+jEsc(x)+'</li>').join('')}</ul>
        <p class="jnl-sub">Écarts et points à noter</p><ul class="jnl-list-l">${(b.ecarts||[]).map(x=>'<li>'+jEsc(x)+'</li>').join('')}</ul>
      </details>`;
    }).join('');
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
        ${jBilanCfd(J.bilans_cfd)}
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
