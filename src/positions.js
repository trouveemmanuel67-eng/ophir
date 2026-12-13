/* ===== Positions : positions.json (XTB + livre Revolut 19/11, inchangé) + positions_revolut.json + positions_revolutx.json ===== */
const POS=(()=>{try{return JSON.parse(document.getElementById('data11').textContent);}catch(e){return {positions:[]};}})();
let POS_RV=(()=>{try{const el=document.getElementById('data14');return el?JSON.parse(el.textContent):null;}catch(e){return null;}})();
let POS_RX=(()=>{try{const el=document.getElementById('data13');return el?JSON.parse(el.textContent):null;}catch(e){return null;}})();
function posMergeRevolut(rv){
  const R=rv||POS_RV;
  if(!R||!Array.isArray(R.positions)||!R.positions.length) return;
  const others=(POS.positions||[]).filter(p=>p.courtier!=='revolut');
  POS.positions=R.positions.map(p=>Object.assign({},p)).concat(others);
  if(R.liquidites) POS.liquidites=R.liquidites;
  POS._rvMerged=true;
}
function posIsHeld(p){
  const st=String((p&&p.statut)||'active').toLowerCase();
  return st==='active'||st==='en_attente';
}
function posRecompute(){
  const held=(POS.positions||[]).filter(posIsHeld);
  const T=POS.totaux||(POS.totaux={});
  const prevXtb=(T.courtiers&&T.courtiers.xtb)?Object.assign({},T.courtiers.xtb):null;
  const C={};
  let te=0,tu=0,ie=0,iu=0,vk=0,ik=0;
  held.forEach(p=>{
    const c=p.courtier||'revolut';
    const e=Number(p.valeur_eur)||0, u=Number(p.valeur_usd)||0;
    const eI=p.investi_eur, uI=p.investi_usd;
    const o=C[c]||(C[c]={valeur_eur:0,valeur_usd:0,investi_eur:0,investi_usd:0,val_known:0,n:0,statut:'ok'});
    o.valeur_eur+=e;o.valeur_usd+=u;o.n++;
    if(eI!=null&&eI!==''&&Number.isFinite(Number(eI))){o.investi_eur+=Number(eI);o.val_known+=e;}
    if(uI!=null&&uI!==''&&Number.isFinite(Number(uI))) o.investi_usd+=Number(uI);
    te+=e;tu+=u;
    if(eI!=null&&eI!==''&&Number.isFinite(Number(eI))){vk+=e;ik+=Number(eI);}
    if(uI!=null&&uI!==''&&Number.isFinite(Number(uI))) iu+=Number(uI);
  });
  Object.keys(C).forEach(c=>{
    const o=C[c];
    ['valeur_eur','valeur_usd','investi_eur','investi_usd'].forEach(k=>o[k]=Math.round((o[k]+1e-12)*100)/100);
    if(o.investi_eur>0) o.perf_debut_pct=Math.round(((o.val_known/o.investi_eur-1)*100)*10+1e-9)/10;
    delete o.val_known;
  });
  if(prevXtb){
    C.xtb=Object.assign({},prevXtb,C.xtb||{});
    if(POS_RV&&!(C.xtb.compte)) {/* conserve les champs XTB du livre */}
  }
  T.somme_lignes_eur=Math.round((te+1e-12)*100)/100;
  T.somme_lignes_usd=Math.round((tu+1e-12)*100)/100;
  T.total_eur=T.somme_lignes_eur;
  T.total_usd=T.somme_lignes_usd;
  T.investi_eur=Math.round((ik+1e-12)*100)/100;
  T.investi_usd=Math.round((iu+1e-12)*100)/100;
  T.courtiers=C;
  T.perf_debut_pct=ik>0?Math.round(((vk/ik-1)*100)*10+1e-9)/10:null;
  /* Totaux officiels des captures : ils priment sur la somme des lignes
     (le patrimoine retient le solde du compte CFD, pas l'exposition notionnelle). */
  const off=T.officiels||POS.totaux&&POS.totaux.officiels;
  if(off){
    if(off.liquide_usd!=null) T.liquide_usd=off.liquide_usd;
    if(off.liquide_eur!=null) T.liquide_eur=off.liquide_eur;
    if(off.patrimoine_usd!=null){ T.patrimoine_usd=off.patrimoine_usd; T.total_usd=off.patrimoine_usd; }
    if(off.patrimoine_eur!=null){ T.patrimoine_eur=off.patrimoine_eur; T.total_eur=off.patrimoine_eur; }
    if(off.entete_detail) T.entete_detail=off.entete_detail;
    if(off.tesla_plan) T.tesla_plan=off.tesla_plan;
    ['revolut','xtb','revolutx'].forEach(k=>{
      if(!off[k]) return;
      C[k]=Object.assign({},C[k]||{},off[k]);
    });
    T.courtiers=C;
    if(Object.prototype.hasOwnProperty.call(off,'perf_debut_pct')){
      T.perf_debut_pct=(off.perf_debut_pct==null||off.perf_debut_pct==='')?null:Number(off.perf_debut_pct);
    }else if(off.revolut&&off.revolutx&&off.xtb){
      const iu=(Number(off.revolut.investi_usd)||0)+(Number(off.revolutx.investi_usd)||0)+(Number(off.xtb.investi_usd)||0);
      const vu=(Number(off.revolut.valeur_usd)||0)+(Number(off.revolutx.valeur_usd)||0)+(Number(off.xtb.valeur_usd)||0);
      if(iu>0) T.perf_debut_pct=Math.round(((vu/iu-1)*100)*10+1e-9)/10;
      T.investi_usd=Math.round((iu+1e-12)*100)/100;
    }
  }
  POS.n_actives=(POS.positions||[]).filter(p=>p.statut==='active').length;
  POS.n_en_attente=(POS.positions||[]).filter(p=>p.statut==='en_attente').length;
  const totU=T.total_usd||0;
  if(totU>0) POS.positions.forEach(p=>{
    const v=Number(p.valeur_usd!=null?p.valeur_usd:p.valeur)||0;
    p.poids_pct=Math.round((1000*v/totU)+1e-9)/10;
  });
  const bits=[];
  if(POS_RV&&POS_RV.releve_libelle) bits.push(POS_RV.releve_libelle);
  if(POS.xtb_releve_libelle) bits.push(POS.xtb_releve_libelle);
  if(POS_RX&&POS_RX.releve_libelle) bits.push(POS_RX.releve_libelle);
  if(bits.length) POS.releve_libelle=bits.join(' · ');
}
function posApplyOverlays(){
  posMergeRevolut(POS_RV);
  posMergeRevolutX(POS_RX);
  posRecompute();
}
function posMergeRevolutX(rx){
  const R=rx||POS_RX;
  if(!R||!Array.isArray(R.positions)||!R.positions.length) return;
  const base=POS.positions||[];
  if(base.some(p=>p.courtier==='revolutx')) return;
  const extra=R.positions.map(p=>Object.assign({},p));
  if(typeof T2!=='undefined'&&T2.crypto&&T2.crypto.fiches&&T2.crypto.fiches.assets){
    extra.forEach(p=>{
      const a=(T2.crypto.fiches.assets||[]).find(x=>x.sym===p.ticker||x.tv===p.fiche_tv);
      if(a&&a.av&&a.av.score!=null){
        p.apex_score=a.av.score;p.apex_label=a.av.label||null;
        const s=Number(a.av.score);
        p.apex10=a.apex10||null; /* t320u : pas de recalcul JS */
        p.drapeau=p.apex10&&p.apex10.flag?p.apex10.flag:p.apex_label;
        p.drapeau_code=(p.apex10&&p.apex10.flag)||'none';
      }
    });
  }
  POS.positions=base.concat(extra);
  const T=POS.totaux||(POS.totaux={});
  const addEur=Number(R.totaux&&R.totaux.valeur_eur)||extra.reduce((s,p)=>s+(Number(p.valeur_eur)||0),0);
  const addUsd=Number(R.totaux&&R.totaux.valeur_usd)||extra.reduce((s,p)=>s+(Number(p.valeur_usd)||0),0);
  T.total_eur=(Number(T.total_eur)||0)+addEur;
  T.total_usd=(Number(T.total_usd)||0)+addUsd;
  T.courtiers=T.courtiers||{};
  T.courtiers.revolutx={valeur_eur:addEur,valeur_usd:addUsd,n:extra.length,statut:'ok',libelle:R.releve_libelle||'Revolut X'};
  const tot=T.total_usd||0;
  if(tot>0) POS.positions.forEach(p=>{
    const v=Number(p.valeur_usd!=null?p.valeur_usd:p.valeur)||0;
    p.poids_pct=Math.round((1000*v/tot)+1e-9)/10;
  });
  POS.n_actives=POS.positions.filter(p=>p.statut==='active').length;
}
const posSym=d=>d==='USD'?'$':d==='EUR'?'€':d==='CAD'?'C$':d;
const posAmt=(n,d)=>{
  const v=Math.round(n);
  return v.toLocaleString('fr-FR')+'\u00a0'+posSym(d);
};
const posPct=p=>{
  if(p==null||p==='') return '—';
  const s=p<0?-1:1, a=Math.abs(Number(p));
  const r=Math.round(a*10+1e-9)/10; /* 1 décimale, arrondi 0,5 vers le haut */
  const t=(s<0?'−':'+')+r.toFixed(1).replace('.',',');
  return t+'\u00a0%';
};
const posFlagCol={green:'#22c55e',orange:'#ff9a1f',red:'#ff2d2d',cyan:'#00e5ff',none:'#888'};
const posCourtNom={revolut:'Revolut',xtb:'XTB',revolutx:'Revolut X',tesla:'Tesla'};
posApplyOverlays();
function posOfTv(tv){
  if(!tv||!POS.positions) return [];
  return POS.positions.filter(p=>p.fiche_tv===tv || p.tv_note===tv);
}
function posCourtLabel(p){
  const raw=(posCourtNom[p&&p.courtier]||(p&&p.courtier)||'Revolut');
  return String(raw).toUpperCase();
}
function posActifCarre(list){
  if(!list||!list.length) return '';
  const seen=new Set(), courts=[];
  list.forEach(p=>{
    const c=posCourtLabel(p);
    if(c&&!seen.has(c)){ seen.add(c); courts.push(c); }
  });
  const court=courts.join(' · ')||'REVOLUT';
  const devises=[...new Set(list.map(p=>p.devise||'USD'))];
  let amt;
  if(devises.length===1){
    const sum=list.reduce((s,p)=>s+(Number(p.valeur)||0),0);
    amt=posAmt(sum, devises[0]);
  }else{
    amt=list.map(p=>posAmt(p.valeur,p.devise)).join(' · ');
  }
  let pnl=null, hasPnl=false;
  const withInv=list.filter(p=>p.pnl_valeur!=null&&p.investi!=null&&Number(p.investi));
  if(withInv.length===list.length&&list.length){
    const inv=withInv.reduce((s,p)=>s+Number(p.investi),0);
    const pv=withInv.reduce((s,p)=>s+Number(p.pnl_valeur),0);
    if(inv){ pnl=100*pv/inv; hasPnl=true; }
  }else if(list.every(p=>p.pnl_pct!=null&&p.pnl_pct!=='')){
    if(list.length===1){ pnl=Number(list[0].pnl_pct); hasPnl=true; }
    else{
      const w=list.reduce((s,p)=>s+(Number(p.valeur)||0),0);
      if(w){ pnl=list.reduce((s,p)=>s+Number(p.pnl_pct)*(Number(p.valeur)||0),0)/w; hasPnl=true; }
    }
  }
  const cls='pos-carre'+(hasPnl?(pnl>=0?' is-gain':' is-loss'):' is-na');
  const pct=hasPnl?posPct(pnl):'–';
  const tip=[amt,court,hasPnl?posPct(pnl):'',...list.map(p=>[p.fiche_note,p.fiche_proxy?'Ce n’est pas le titre exact détenu.':''].filter(Boolean).join(' '))].filter(Boolean).join(' · ').replace(/"/g,'&quot;');
  return `<span class="${cls}" title="${tip}"><b>${amt}</b><span class="pos-carre-c">${court}</span><span class="pos-carre-p">${pct}</span></span>`;
}
function posOrdreTip(p){
  const court=posCourtNom[p.courtier]||p.courtier||'Revolut';
  const exp=p.expiration?String(p.expiration).replace('T',' ').replace(':00+01:00','').replace('+01:00',''):'';
  return (p.fiche_note||('Ordre d’achat au marché chez '+court))+(exp?' · expiration '+exp+' (Europe/Paris)':'');
}
function posOrdreMark(list){
  const pend=(list||[]).filter(p=>p.statut==='en_attente');
  if(!pend.length) return '';
  const tip=pend.map(posOrdreTip).filter(Boolean).join(' · ').replace(/"/g,'&quot;');
  return `<span class="pos-mark pos-mark-ordre" title="${tip}">ordre</span>`;
}
function posBadgeHTML(p){
  if(p.statut==='en_attente') return posActifCarre([p])+posOrdreMark([p]);
  return posActifCarre([p]);
}
function posBadges(tv){
  const L=posOfTv(tv); if(!L.length) return '';
  const pending=L.filter(p=>p.statut==='en_attente');
  const active=L.filter(p=>p.statut!=='en_attente');
  const all=active.concat(pending);
  const parts=[];
  if(all.length) parts.push(posActifCarre(all));
  if(pending.length) parts.push(posOrdreMark(pending));
  return `<span class="pos-badges">${parts.join('')}</span>`;
}
function posOpenFiche(tab,tv){
  const go=()=>{
    const el=document.querySelector('[data-pos-tv="'+tv+'"]');
    if(!el) return;
    el.closestAll=el.closest;
    let n=el;
    while(n&&n!==document){
      if(n.tagName==='DETAILS'&&!n.open) n.open=true;
      if(n.classList&&n.classList.contains('card')&&n.classList.contains('acc')&&typeof accToggle==='function')
        accToggle(n,true,false);
      n=n.parentElement;
    }
    el.classList.add('pos-flash');
    el.scrollIntoView({behavior:'smooth',block:'center'});
    setTimeout(()=>el.classList.remove('pos-flash'),2200);
  };
  const cur=(location.hash||'').slice(1);
  if(tab && cur!==tab){
    location.hash=tab;
    setTimeout(go,350); setTimeout(go,900);
  } else go();
}
function apex10FromKnown(tv){
  /* t344u : relire une note déjà calculée (onglets), sans recalcul. */
  if(!tv||tv==='pas de note') return null;
  /* APE-24 : métaux au comptant Revolut (XAU…) = ligne « au comptant » de l'onglet Métaux. */
  const MET_ALIAS={XAU:'OANDA:XAUUSD',XAG:'OANDA:XAGUSD',XPT:'OANDA:XPTUSD',XPD:'OANDA:XPDUSD'};
  if(MET_ALIAS[String(tv).toUpperCase()]) tv=MET_ALIAS[String(tv).toUpperCase()];
  const ok=a=>a&&a.note!=null&&a.display!=='–'?a:null;
  const scan=(arr,getTv,getA)=>{
    if(!arr) return null;
    for(const x of arr){ if(getTv(x)===tv){ const r=ok(getA(x)); if(r) return r; } }
    return null;
  };
  /* Onglets d'abord (notes publiées Obligations / Métaux / etc.), puis barres génériques. */
  if(typeof T2!=='undefined'){
    let r=scan((T2.energie&&T2.energie.assets)||[],a=>a.tv||a.sym,a=>a.apex10); if(r) return r;
    const F=T2.crypto&&T2.crypto.fiches;
    r=scan((F&&F.assets)||[],a=>a.tv||a.sym||a.key,a=>a.apex10); if(r) return r;
    r=scan((T2.liquidites&&T2.liquidites.fx&&T2.liquidites.fx.assets)||[],a=>a.tv||a.sym||a.pair,a=>a.apex10); if(r) return r;
  }
  if(typeof OB!=='undefined'){
    for(const s of (OB.segments||[])){
      if(s.tv===tv){ const r=ok(s.apex10_panier)||(s.apex10&&s.apex10.cap!=='moyenne'?ok(s.apex10):null); if(r) return r; }
      const r=scan(s.list||[],x=>x.tv,x=>x.apex10); if(r) return r;
    }
  }
  if(typeof MT!=='undefined'){
    for(const row of (MT.rows||[])){
      const ml=row.mlist||{};
      const r=scan([ml.head].concat(ml.items||[],ml.etc_detenus_masques||[]).filter(Boolean),it=>it.tv||it.ticker,it=>it.apex10);
      if(r) return r;
    }
  }
  const bars=(typeof APEX_BARS!=='undefined'&&APEX_BARS.bars)?APEX_BARS.bars:{};
  if(ok((bars[tv]||{}).apex10)) return bars[tv].apex10;
  return null;
}
function posIsEquity(p){
  if(!p) return false;
  if(p.type==='equity') return true;
  if(p.tab==='actions'||p.tab==='pays') return true;
  return false;
}
function posTvKeys(p){
  /* fiche, ticker, symbole nu et alias métaux — pour CFD (MSTR-CFD, NASDAQ:MSTR) et XAU. */
  const raw=[p&&p.fiche_tv,p&&p.tv_note,p&&p.tv,p&&p.sous_jacent,p&&p.ticker].filter(k=>k&&k!=='pas de note');
  const out=[];
  const add=x=>{ if(x&&out.indexOf(x)<0) out.push(x); };
  const MET={XAU:'OANDA:XAUUSD',XAG:'OANDA:XAGUSD',XPT:'OANDA:XPTUSD',XPD:'OANDA:XPDUSD'};
  raw.forEach(k=>{
    const s=String(k);
    add(s);
    const base=s.replace(/-CFD$/i,'');
    add(base);
    const bare=base.indexOf(':')>=0?base.split(':').pop():base;
    add(bare);
    const met=MET[String(bare).toUpperCase()];
    if(met) add(met);
  });
  return out;
}
function posPilotRec(p){
  if(!p||typeof pilotRec!=='function') return null;
  for(const k of posTvKeys(p)){
    const r=pilotRec(k);
    if(r&&r.total!=null) return r;
  }
  return null;
}
function posShortData(){
  if(typeof SHORT!=='undefined'&&SHORT) return SHORT;
  if(typeof POS!=='undefined'&&POS._shortCache!==undefined) return POS._shortCache;
  let d=null;
  try{ const el=document.getElementById('dataShort'); if(el) d=JSON.parse(el.textContent); }catch(e){}
  if(typeof POS!=='undefined') POS._shortCache=d;
  return d;
}
function posShortRec(p){
  const sh=posShortData();
  const by=(sh&&sh.by_tv)||{};
  for(const k of posTvKeys(p)){
    if(by[k]&&by[k].note!=null) return by[k];
  }
  return null;
}
function posApexRec(p){
  /* SHORT : uniquement la note SHORT. LONG : note d'achat PILOT, sinon apex10 (crypto, métaux, etc.). */
  if(!p) return null;
  if(posBlocOf(p)==='short'){
    const s=posShortRec(p);
    if(s&&s.note!=null){
      return {total:s.note,total_max:250,scale:250,ligne:s.ligne||'',kind:'short',display:String(s.note)};
    }
    return null;
  }
  const rec=posPilotRec(p);
  if(rec&&rec.total!=null) return Object.assign({kind:'achat'}, rec);
  const a=posApex10Of(p);
  if(a&&a.note!=null&&(a.scale===250||a.total_max===250||a.v2)){
    const tot=a.total!=null?a.total:a.note;
    return {total:tot,total_max:250,scale:250,ligne:a.ligne||'',kind:'achat',hex:a.hex,display:a.display||String(tot)};
  }
  return null;
}
function posApex10Of(p){
  if(p&&p.apex10&&p.apex10.note!=null) return p.apex10;
  for(const key of posTvKeys(p)){
    const rec=apex10FromKnown(key);
    if(rec) return rec;
  }
  if(false&&p&&p.apex_score!=null) return null; /* t320u : pas de recalcul JS */
  return null;
}
function posFlagHTML(p){
  const rec=posPilotRec(p);
  if(rec&&rec.total!=null){
    const b=(typeof pilotBand==='function')?pilotBand(rec.total):{id:rec.band||'',hex:rec.hex||'#888'};
    const code=b.id||rec.band||'none';
    if(!code||code==='none') return '–';
    return `<span class="pos-flag pos-${code}"><i style="background:${b.hex||rec.hex}"></i></span>`;
  }
  const a=posApex10Of(p);
  const code=(a&&a.flag)||p.drapeau_code;
  if(!code||code==='none') return '–';
  const col=(a&&a.hex)||posFlagCol[code]||'#888';
  return `<span class="pos-flag pos-${code}"><i style="background:${col}"></i></span>`;
}
function posNoteHTML(p){
  const rec=posApexRec(p);
  if(rec&&rec.total!=null){
    const col=(typeof pilotHex==='function')?pilotHex(rec):(rec.hex||'#e6c27a');
    const mx=rec.total_max!=null?rec.total_max:250;
    const tip=((rec.kind==='short'?'Note SHORT ':'Note APEX ')+rec.total+'/'+mx+(rec.ligne?(' · '+rec.ligne):'')).replace(/"/g,'&quot;');
    const tag=rec.kind==='short'?' <em class="pos-short-tag">SHORT</em>':'';
    return `<span class="apex10 apex10-pilot" style="color:${col}" title="${tip}"><b>${rec.total}</b><small>/ ${mx}</small>${tag}</span>`;
  }
  if(p.apex_score==null) return '–';
  const lab=p.apex_label?` ${p.apex_label}`:'';
  const sign=p.apex_score>0?'+':'';
  return `${sign}${Number(p.apex_score).toLocaleString('fr-FR',{minimumFractionDigits:1,maximumFractionDigits:1})}${lab}`;
}
function posIsOpen(){return document.body.classList.contains('pos-open');}
function posSetOpen(on,persist){
  document.body.classList.toggle('pos-open',!!on);
  const b=document.getElementById('posReopen');
  if(b) b.setAttribute('aria-expanded', on?'true':'false');
  const ov=document.getElementById('pos-overlay');
  if(ov) ov.hidden=!on;
  if(persist!==false){ try{ localStorage.setItem('apex-pos-open', on?'1':'0'); }catch(e){} }
}
function posInitToggle(){
  const b=document.getElementById('posReopen');
  if(b) b.hidden=true;
  const ov=document.getElementById('pos-overlay');
  if(ov && !ov._posBound){
    ov._posBound=true;
    ov.addEventListener('click',()=>{posSetListOpen(false); if(typeof giSetListOpen==='function') giSetListOpen(false);});
  }
  /* Le bouton Mes positions reste toujours visible : plus de masquage par la croix. */
  posSetOpen(true,false);
  posApplyListState();
}
const POS_LIST_KEY='apex-pos-list';
function posListIsOpen(){
  const c=document.getElementById('mesPosCard');
  return !!(c&&!c.classList.contains('pos-collapsed'));
}
function posSyncListChrome(on){
  document.body.classList.toggle('pos-list-open',!!on);
  const giOn=typeof giListIsOpen==='function'&&giListIsOpen();
  const gsOn=typeof gsListIsOpen==='function'&&gsListIsOpen();
  const irOn=typeof irListIsOpen==='function'&&irListIsOpen();
  const evtOn=typeof evtListIsOpen==='function'&&evtListIsOpen();
  const narOn=typeof narListIsOpen==='function'&&narListIsOpen();
  document.body.classList.toggle('gi-list-open',!!giOn);
  document.body.classList.toggle('gs-list-open',!!gsOn);
  document.body.classList.toggle('ir-list-open',!!irOn);
  document.body.classList.toggle('evt-list-open',!!evtOn);
  document.body.classList.toggle('nar-list-open',!!narOn);
  const rail=document.getElementById('mes-pos');
  if(rail) rail.classList.toggle('is-expanded',!!on||!!giOn||!!gsOn||!!irOn||!!evtOn||!!narOn);
  const ov=document.getElementById('pos-overlay');
  if(ov){
    const mobile=window.matchMedia('(max-width:1099px)').matches;
    ov.hidden=!(mobile&&(on||giOn||gsOn||irOn||evtOn||narOn));
  }
}
function posApplyListState(force){
  const c=document.getElementById('mesPosCard'); if(!c) return;
  let saved=null;
  try{ saved=localStorage.getItem(POS_LIST_KEY); }catch(e){}
  const on=force!==undefined?force:(saved==='1'); /* replié par défaut */
  c.classList.toggle('pos-collapsed',!on);
  const h=c.querySelector('.pos-rail-h');
  if(h){ h.setAttribute('aria-expanded',on?'true':'false'); }
  posSyncListChrome(on);
}
function posSetListOpen(on,persist){
  const c=document.getElementById('mesPosCard'); if(!c) return;
  c.classList.toggle('pos-collapsed',!on);
  const h=c.querySelector('.pos-rail-h');
  if(h) h.setAttribute('aria-expanded',on?'true':'false');
  posSyncListChrome(on);
  if(persist!==false){ try{ localStorage.setItem(POS_LIST_KEY,on?'1':'0'); }catch(e){} }
}
function posLinePerf(p, kind){
  if(p.statut==='en_attente') return `<span class="pos-na" title="Ordre en cours : le pourcentage vaut 0 jusqu’à l’exécution">+0,0 %</span>`;
  if(kind==='debut'&&(p.type==='cfd'||p.cfd_badge)&&p.perf_debut_pct==null){
    const lab=p.a_confirmer?'à confirmer':'P/L non relu';
    return `<span class="pos-na" title="${(p.fiche_note||'P/L de cette ligne CFD non relu : cours actuel et/ou quantité manquants, non inventés.').replace(/"/g,'&quot;')}">${lab}</span>`;
  }
  if(kind==='debut'&&(p.non_liquide||p.type==='rsu')&&p.perf_debut_pct==null){
    return `<span class="pos-na" title="${(p.perf_1an_note||p.fiche_note||'Non liquide, P/L non calculé.').replace(/"/g,'&quot;')}">${p.perf_1an_libelle||'non liquide'}</span>`;
  }
  if(kind==='debut') return p.perf_debut_pct==null?'—':`<span class="${p.perf_debut_pct>=0?'up':'down'}">${posPct(p.perf_debut_pct)}</span>`;
  if(p.perf_1an_pct==null){
    const lab=p.perf_1an_libelle||'à venir';
    return `<span class="pos-na" title="${(p.perf_1an_note||'').replace(/"/g,'&quot;')}">${lab}</span>`;
  }
  const tip=(p.perf_1an_note||p.perf_1an_libelle||'').replace(/"/g,'&quot;');
  return `<span class="${p.perf_1an_pct>=0?'up':'down'}" title="${tip}">${posPct(p.perf_1an_pct)}<small> 52 sem. actif</small></span>`;
}
function posTickerCourt(p){
  if(p&&p.sous_jacent) return String(p.sous_jacent);
  if(p&&p.ticker){
    const tk=String(p.ticker);
    return tk.replace(/-CFD$/,'');
  }
  if(p&&p.ticker) return String(p.ticker);
  const tv=p&&(p.fiche_tv||p.tv_note||'');
  if(tv&&String(tv).indexOf(':')>=0) return String(tv).slice(String(tv).lastIndexOf(':')+1);
  if(tv) return String(tv);
  return (p&&p.nom)?String(p.nom):'—';
}
function posTvBare(s){
  if(!s||s==='pas de note') return '';
  const t=String(s).replace(/-CFD$/i,'');
  return t.indexOf(':')>=0?t.slice(t.lastIndexOf(':')+1):t;
}
function posTvIsFull(s){
  return !!(s&&s!=='pas de note'&&String(s).indexOf(':')>=0);
}
function posTvChartSymbol(p){
  /* Symbole du graphique APEX (Price Note). CASH / PEA : pas de lien. */
  if(!p) return '';
  const tick=String((p.ticker)||'').toUpperCase().replace(/-CFD$/,'');
  if(tick==='CASH'||tick==='PEA'||tick.indexOf('CASH-')===0) return '';
  if(p.type==='cash'||p.tab==='liquidites'||p.reglement) return '';
  /* Symbole propre de l'instrument (ETP, action) avant l'alias du sous-jacent. */
  if(posTvIsFull(p.tv_note)) return String(p.tv_note);
  if(posTvIsFull(p.fiche_tv)) return String(p.fiche_tv);
  if(posTvIsFull(p.tv)) return String(p.tv);
  const CHART={BTC:'BITSTAMP:BTCUSD',ETH:'BITSTAMP:ETHUSD',XAU:'TVC:GOLD',WAT:'NYSE:WAT',ED:'NYSE:ED',DLTR:'NASDAQ:DLTR'};
  if(CHART[tick]) return CHART[tick];
  const fromFiche=posTvBare(p.fiche_tv).toUpperCase();
  if(CHART[fromFiche]) return CHART[fromFiche];
  const und=String((p.sous_jacent)||'').toUpperCase().replace(/-CFD$/,'');
  if(CHART[und]) return CHART[und];
  return '';
}
function posTvChartUrl(sym){
  if(!sym) return '';
  return 'https://www.tradingview.com/chart/lGi0h59c/?symbol='+encodeURIComponent(sym);
}
function posTvCopy(p){
  /* Symbole TradingView complet (graphique APEX). CASH / PEA n'en ont pas : pas de bouton copier. */
  const tick=String((p&&p.ticker)||'').toUpperCase();
  if(tick==='CASH'||tick==='PEA') return '';
  const tv=posTvChartSymbol(p);
  if(tv) return tv;
  const fiche=p&&p.fiche_tv;
  if(!fiche||fiche==='pas de note') return '';
  return String(fiche);
}
function posShortName(p){
  let n=p.nom||p.ticker||'—';
  const map={
    'Enphase Energy':'Enphase','AGNC Investment':'AGNC','Annaly Capital Management':'Annaly',
    'Porsche Automobil Holding SE':'Porsche','Hermès International':'Hermès','Fanuc Corporation':'Fanuc',
    'Mercedes-Benz Group AG':'Mercedes','Global X Uranium UCITS ETF':'Uranium',
    'Invesco Preferred Shares UCITS ETF (EUR Hdg)':'Preferred Shares',
    'Etablissements Maurel et Prom':'Maurel & Prom','Booking Holdings':'Booking',
    'Caterpillar Inc.':'Caterpillar','Broadcom Inc.':'Broadcom',
    'Liquidités Revolut':'Liquidités','Xtrackers Euro High Yield Corporate Bond Dist ETF':'High Yield €',
    'Xtrackers II US Treasuries 10+ UCITS ETF 1D':'Treasuries 10+'
  };
  if(map[n]) return map[n];
  n=n.replace(/\s+(janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)\s+(\d{4})/i,' $2');
  n=n.replace(/^US Treasury\s+/,'T ');
  n=n.replace(/^Dow Chemical\s+/,'Dow ');
  n=n.replace(/\s+UCITS ETF(?:\s*\([^)]+\))?$/i,'');
  n=n.replace(/\s+(Corporation|International|Group AG|Holding SE)$/i,'');
  return n;
}
function posVenteFold(p){
  if(!p||!p.vente_en_attente) return '';
  const tit=String(p.vente_en_attente_libelle||p.vente_en_attente_note||'Vente en attente').replace(/</g,'');
  const dev=p.devise||'EUR';
  const bits=[];
  if(p.vente_credit_estime!=null) bits.push('Crédit estimé '+(typeof posAmt==='function'?posAmt(p.vente_credit_estime,dev):p.vente_credit_estime+' €'));
  if(p.vente_valeur_estimee!=null) bits.push('valeur négociée estimée '+(typeof posAmt==='function'?posAmt(p.vente_valeur_estimee,dev):p.vente_valeur_estimee+' €'));
  const frais=p.vente_frais_estime!=null?p.vente_frais_estime:(p.vente_frais_usd!=null?p.vente_frais_usd:p.vente_frais_eur);
  const fraisDev=p.vente_frais_usd!=null||(p.vente_frais_estime!=null&&(p.devise||'')==='USD')?'USD':(p.vente_frais_eur!=null?'EUR':(p.devise||'EUR'));
  if(frais!=null) bits.push('frais '+(typeof posAmt==='function'?posAmt(frais,fraisDev):frais+' '+fraisDev));
  if(p.vente_prix_estime!=null) bits.push('prix estimé '+(typeof posAmt==='function'?posAmt(p.vente_prix_estime,dev):p.vente_prix_estime+' €'));
  const extra=p.vente_en_attente_detail||'Pas encore exécuté.';
  const body=(bits.join(' · ')+(bits.length?'. ':'')+extra).replace(/</g,'');
  return `<details class="pos-fold"><summary>${tit.replace(/"/g,'&quot;')}</summary><p>${body}</p></details>`;
}
function posApexChip(p){
  const rec=posApexRec(p);
  if(rec&&rec.total!=null){
    const col=(typeof pilotHex==='function')?pilotHex(rec):(rec.hex||'#e6c27a');
    const mx=rec.total_max!=null?rec.total_max:250;
    const lab=rec.kind==='short'?'Note SHORT':'Note APEX';
    const tip=(lab+' '+rec.total+'/'+mx+(rec.ligne?(' · '+rec.ligne):'')).replace(/"/g,'&quot;');
    if(rec.kind==='short'){
      /* Mention explicite « SHORT » sous la note (colonne étroite, lisible sur mobile). */
      return `<span class="pos-chip pos-chip-short apex10 apex10-pilot" style="color:${col};border-color:${col}" title="${tip}"><span class="pos-chip-n">${rec.total}<small>/${mx}</small></span><em class="pos-short-tag">SHORT</em></span>`;
    }
    return `<span class="pos-chip apex10 apex10-pilot" style="color:${col};border-color:${col}" title="${tip}">${rec.total}<small>/${mx}</small></span>`;
  }
  if(p.apex_score==null||p.apex_score==='') return '';
  const col=(typeof avCol==='function')?avCol(p.apex_score):(posFlagCol[p.drapeau_code]||'#e6c27a');
  const lab=p.apex_label||'';
  const sg=p.apex_score>0?'+':'';
  const txt=sg+Number(p.apex_score).toLocaleString('fr-FR',{minimumFractionDigits:1,maximumFractionDigits:1});
  const tip=[txt,lab,p.drapeau].filter(Boolean).join(' \u00b7 ');
  return `<span class="pos-chip" style="color:${col};border-color:${col}" title="${tip.replace(/"/g,'&quot;')}">${txt}</span>`;
}

function posAmtDec(n,d){
  if(n==null||n==='') return '—';
  const v=Number(n);
  if(!Number.isFinite(v)) return '—';
  return v.toLocaleString('fr-FR',{minimumFractionDigits:2,maximumFractionDigits:2})+' '+posSym(d);
}
function posMoneyUsdEur(usd,eur){
  const a=(usd==null||usd==='')?'':posAmtDec(usd,'USD');
  const b=(eur==null||eur==='')?'':posAmtDec(eur,'EUR');
  if(!a||a==='—') return b||'—';
  if(!b||b==='—') return a;
  return a+' / '+b;
}
function posExpoBtcHTML(){
  const E=(POS&&POS.totaux&&POS.totaux.exposition_btc)||{};
  const txt=E.libelle||'';
  if(!txt) return '';
  const tip=(E.note||txt).replace(/"/g,'&quot;');
  return '<div class="pos-cfd-expo pos-btc-expo" title="'+tip+'">'+String(txt).replace(/</g,'')+'</div>';
}
function posExpoCfdHTML(){
  let E=window.EXPO_CFD;
  if(!E){
    try{
      const el=document.getElementById('dataExpoCfd');
      if(el&&el.textContent&&el.textContent.trim()&&el.textContent.trim()!=='null')
        E=JSON.parse(el.textContent);
    }catch(e){ E=null; }
  }
  const lignes=(E&&E.lignes)||[];
  if(!lignes.length) return '';
  const L=lignes[lignes.length-1];
  const txt=L.libelle||'';
  if(!txt) return '';
  const alerts=L.alertes||[];
  const tip=(L.note||txt).replace(/"/g,'&quot;');
  const cls=alerts.length?' pos-cfd-risk is-alert':'';
  return '<div class="pos-cfd-expo'+cls+'" title="'+tip+'">'+String(txt).replace(/</g,'')+'</div>';
}
function posCfdAlertHTML(){
  /* Encadré rouge retiré (t672u). Encart neutre : exposition à part, patrimoine = solde. */
  const al=POS.cfd_alerte||{};
  const rev=((POS.totaux||{}).courtiers||{}).revolut||{};
  const expo=al.exposition_usd!=null?al.exposition_usd:rev.cfd_exposition_usd;
  const solde=al.valeur_usd!=null?al.valeur_usd:rev.cfd_compte_usd;
  if(expo==null&&solde==null) return '';
  const pct=rev.cfd_compte_pct!=null?rev.cfd_compte_pct:rev.cfd_pct;
  const bits=[];
  if(expo!=null) bits.push('Exposition '+posAmt(expo,'USD'));
  if(solde!=null) bits.push('solde du compte '+posAmt(solde,'USD')+(pct!=null?' ('+posPct(pct)+')':''));
  const tip=(al.libelle||al.note||"Le patrimoine retient le solde du compte CFD, pas l'exposition.").replace(/"/g,'&quot;');
  return '<div class="pos-cfd-expo" title="'+tip+'">'+bits.join(' · ')+'</div>';
}
function posFraisCfdHTML(){
  /* Encart détaillé retiré : le tableau des frais vit dans le panneau Budget. */
  return '';
}
function posBlocOf(p){
  const tk=String((p&&p.ticker)||'').toUpperCase();
  if((p&&p.type)==='cash'||(p&&p.tab)==='liquidites'||tk==='CASH'||tk==='PEA'||tk==='CASH-XTB'||tk.indexOf('CASH-')===0||(p&&p.reglement)) return 'cash';
  if((p&&p.type)==='rsu'||(p&&p.non_liquide)) return 'hors';
  if((p&&p.type)==='cfd'&&p.sens==='short') return 'short';
  const badge=String((p&&p.cfd_badge)||'');
  if(badge.indexOf('CFD S')>=0||/\bS x/.test(badge)) return 'short';
  return 'long';
}
function posBlocTot(list){
  const usd=list.reduce((s,p)=>s+(Number(p.valeur_usd!=null?p.valeur_usd:p.devise==='USD'?p.valeur:0)||0),0);
  const inv=list.reduce((s,p)=>s+(Number(p.investi_usd!=null?p.investi_usd:0)||0),0);
  let pnl=null;
  const tradable=list.filter(p=>p.type!=='cash'&&!p.non_liquide&&p.type!=='rsu'&&p.investi_usd!=null&&Number(p.investi_usd)>0);
  if(tradable.length){
    const i=tradable.reduce((s,p)=>s+Number(p.investi_usd),0);
    const v=tradable.reduce((s,p)=>s+Number(p.valeur_usd||0),0);
    if(i) pnl=100*(v/i-1);
  }
  return {usd, pnl};
}
function posBlocHead(label, list, extra){
  const t=posBlocTot(list);
  const amt=posAmt(t.usd,'USD');
  const pct=t.pnl==null?'':(` <small class="${t.pnl>=0?'up':'down'}">${posPct(t.pnl)}</small>`);
  return `<div class="pos-bloc-h"><h3>${label}</h3><span class="pos-bloc-tot">${amt}${pct}</span>${extra||''}</div>`;
}
function posVentesHTML(){
  const V=(POS&&POS.ventes_2026_11_25)||{};
  const ops=V.operations||[];
  let html='';
  if(ops.length){
    const tot=V.totaux||{};
    const lines=ops.map(o=>{
      const px=o.devise==='EUR'?posAmt(o.prix_achat,'EUR'):posAmt(o.prix_achat,'USD');
      const cr=o.devise==='EUR'?posAmt(o.credit,'EUR'):posAmt(o.credit,'USD');
      const pnl=o.pnl_usd!=null?`<span class="${Number(o.pnl)>=0?'up':'down'}">${posAmt(o.pnl_usd,'USD')} / ${posAmt(o.pnl_eur,'EUR')}</span>`:'—';
      const when=(o.heure||'').replace(/^(\d{1,2}):(\d{2}).*/,'$1 h $2');
      return `<li><span class="pos-vente-l">${(o.heure?when+' · ':'')+(o.ticker||'')+' · vente '+(o.quantite!=null?String(o.quantite).replace('.',','):'')+' @ '+(o.devise==='EUR'?posAmt(o.prix_vente,'EUR'):posAmt(o.prix_vente,'USD'))+' · achat '+px+' · crédit '+cr}</span><span class="pos-vente-m">${pnl}</span></li>`;
    }).join('');
    const tPnl=`<span class="${Number(tot.pnl_realise_usd)<0?'down':'up'}">${posAmt(tot.pnl_realise_usd,'USD')} / ${posAmt(tot.pnl_realise_eur,'EUR')}</span>`;
    html+=`<div class="pos-bloc pos-bloc-ventes" id="pos-ventes">
    <details class="pos-ventes">
      <summary>Ventes du 25/11, règlement le 27/11 · P&L réalisé ${tPnl}</summary>
      <ul class="pos-vente-list">${lines}</ul>
      <p class="note">P&L réalisé = crédit net (après frais) − prix de revient du livre. ${tot.note_lvmh||''} ${tot.note_bkng||''}</p>
    </details>
  </div>`;
  }
  return html+posVentesCryptoHTML();
}
function posVentesCryptoHTML(){
  const C=(POS&&POS.clotures_crypto_2026_12_01)||{};
  const lignes=C.lignes||[];
  if(!lignes.length&&C.pnl_realise_usd==null) return '';
  const lines=lignes.map(o=>{
    const dev=o.devise==='EUR'?'EUR':'USD';
    const q=o.quantite!=null?String(o.quantite).replace('.',','):'';
    const px=o.prix!=null?posAmt(o.prix,dev):'';
    const net=o.net!=null?posAmt(o.net,dev):'';
    const pnlUsd=o.pnl_usd, pnlEur=o.pnl_eur;
    const pnl=(pnlUsd!=null||pnlEur!=null)?`<span class="${Number(o.pnl)>=0?'up':'down'}">${pnlUsd!=null?posAmt(pnlUsd,'USD'):'—'}${pnlEur!=null?' / '+posAmt(pnlEur,'EUR'):''}</span>`:'—';
    return `<li><span class="pos-vente-l">${(o.paire||o.ticker||'')+' · vente '+q+(px?' @ '+px:'')+' · net '+net}</span><span class="pos-vente-m">${pnl}</span></li>`;
  }).join('');
  const tPnl=`<span class="${Number(C.pnl_realise_usd)<0?'down':'up'}">${posAmt(C.pnl_realise_usd,'USD')} / ${posAmt(C.pnl_realise_eur,'EUR')}</span>`;
  const locate=C.produit_btc_a_localiser?' 1 014 € de vente BTC à localiser (produit net 1 014,49 € non ajouté au patrimoine, Revolut X EUR = 0).':'';
  return `<div class="pos-bloc pos-bloc-ventes" id="pos-ventes-crypto">
    <details class="pos-ventes">
      <summary>Ventes crypto du 01/12 · P&L réalisé ${tPnl}</summary>
      <ul class="pos-vente-list">${lines}</ul>
      <p class="note">${C.source||'API Revolut X.'} P&L = net après frais − coût de la part vendue.${locate}</p>
    </details>
  </div>`;
}
function posBtcLocateHTML(){
  const C=(POS&&POS.clotures_crypto_2026_12_01)||{};
  if(!C.produit_btc_a_localiser) return '';
  return '<div class="pos-locate">1 014 € de vente BTC à localiser</div>';
}

function posParseDate(s){
  if(!s) return null;
  const str=String(s).trim();
  if(/^\d{4}-\d{2}-\d{2}$/.test(str)){
    const [y,m,d]=str.split('-').map(Number);
    return new Date(y,m-1,d,0,0,0);
  }
  const d=new Date(str);
  return isNaN(d.getTime())?null:d;
}
function posFmtJJMMAA(s){
  const d=posParseDate(s);
  if(!d) return '';
  try{
    return new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Paris',day:'2-digit',month:'2-digit',year:'2-digit'}).format(d);
  }catch(e){
    const dd=String(d.getDate()).padStart(2,'0');
    const mo=String(d.getMonth()+1).padStart(2,'0');
    const yy=String(d.getFullYear()).slice(-2);
    return dd+'/'+mo+'/'+yy;
  }
}
function posFmtDateTip(s){
  const d=posParseDate(s);
  if(!d) return '';
  const day=posFmtJJMMAA(s);
  const hasTime=/T\d{2}:/.test(String(s))||/\d{2}:\d{2}/.test(String(s));
  if(!hasTime) return day;
  let hm='';
  try{
    hm=new Intl.DateTimeFormat('fr-FR',{timeZone:'Europe/Paris',hour:'2-digit',minute:'2-digit',hour12:false}).format(d);
  }catch(e){
    hm=String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0');
  }
  hm=String(hm).replace(/:/,' h ').replace(/\s*h\s*/,' h ');
  return day+' '+hm;
}
function posEntryRaw(p){
  if(!p||posBlocOf(p)==='cash') return null;
  if(p.date_execution) return p.date_execution;
  if(p.date_entree) return p.date_entree;
  if(p.date_achat) return p.date_achat;
  if(p.date_ouverture) return p.date_ouverture;
  if(p.opened_at) return p.opened_at;
  if(p.purchase_date) return p.purchase_date;
  if(p.vente_en_attente) return null;
  if(p.date_ordre) return p.date_ordre;
  return null;
}
function posRenfortRaw(p){
  if(!p) return null;
  const cands=[p.date_renfort_2,p.date_renfort].filter(Boolean);
  if(!cands.length) return null;
  cands.sort((a,b)=>{
    const da=posParseDate(a), db=posParseDate(b);
    return (db?db.getTime():0)-(da?da.getTime():0);
  });
  return cands[0];
}
function posEntryTs(p){
  const d=posParseDate(posEntryRaw(p));
  return d?d.getTime():NaN;
}
function posSortByEntry(list){
  return (list||[]).slice().sort((a,b)=>{
    const ta=posEntryTs(a), tb=posEntryTs(b);
    const aMiss=!Number.isFinite(ta), bMiss=!Number.isFinite(tb);
    if(aMiss&&bMiss) return 0;
    if(aMiss) return 1;
    if(bMiss) return -1;
    return tb-ta;
  });
}
/* Mes positions : LONG par note d'achat /250 et SHORT par note SHORT /250, croissantes (la plus faible en haut
   = prochaines sorties à examiner) ; sans note tout en haut ; égalités : entrée la plus récente d'abord. */
function posNoteValue(p){
  const r=posApexRec(p);
  const v=r&&r.total!=null?Number(r.total):NaN;
  return Number.isFinite(v)?v:NaN;
}
function posSortByNote(list){
  const base=posSortByEntry(list);
  const idx=new Map(base.map((p,i)=>[p,i]));
  return base.slice().sort((a,b)=>{
    const na=posNoteValue(a), nb=posNoteValue(b);
    const aMiss=!Number.isFinite(na), bMiss=!Number.isFinite(nb);
    if(aMiss&&bMiss) return idx.get(a)-idx.get(b);
    if(aMiss) return -1;
    if(bMiss) return 1;
    if(na!==nb) return na-nb;
    return idx.get(a)-idx.get(b);
  });
}
function posDateHTML(p){
  const raw=posEntryRaw(p);
  const txt=raw?posFmtJJMMAA(raw):'';
  const shown=txt||'—';
  const bits=[];
  if(txt) bits.push(posFmtDateTip(raw));
  const ren=posRenfortRaw(p);
  if(ren) bits.push('renfort '+posFmtDateTip(ren));
  const tip=bits.join(' · ');
  return `<span class="pos-dt${txt?'':' is-none'}"${tip?` title="${tip.replace(/"/g,'&quot;')}"`:''}>${shown}</span>`;
}

function renderMesPositions(){
  const host=document.getElementById('mes-pos'); if(!host) return;
  const L=POS.positions||[];
  const act=L.filter(p=>p.statut==='active'||p.statut==='en_attente');
  const pend=[];
  const T=POS.totaux||{};
  const C=T.courtiers||{};
  const rev=C.revolut||{};
  const xtb=C.xtb||{};
  const rxC=C.revolutx||{};
  const fx=POS.fx||{};
  const row=p=>{
    const mon=(p.valeur==null||p.valeur==='')
      ? (p.a_confirmer?'à confirmer':'—')
      : posAmt(p.valeur,p.devise);
    const court=posCourtNom[p.courtier]||p.courtier||'';
    const cx=p.courtier==='revolutx'?'RX':p.courtier==='xtb'?'X':p.courtier==='tesla'?'T':'R';
    const abbr=posTickerCourt(p);
    const nom=p.nom||abbr;
    const tipNom=String(nom).replace(/"/g,'&quot;');
    const tvChart=posTvChartSymbol(p);
    const tvHref=posTvChartUrl(tvChart);
    const go=tvHref
      ? `<a class="pos-link" href="${tvHref.replace(/"/g,'&quot;')}" target="_blank" rel="noopener" title="${tipNom}">${abbr.replace(/</g,'')}</a>`
      : `<span class="pos-nm" title="${tipNom}">${abbr.replace(/</g,'')}</span>`;
    const tvCopy=posTvCopy(p);
    const cp=tvCopy?((typeof ophirCopyBtn==='function')?ophirCopyBtn(tvCopy):`<button type="button" class="cp" data-c="${String(tvCopy).replace(/"/g,'&quot;')}" aria-label="Copier ${String(tvCopy).replace(/"/g,'&quot;')}" title="Copier ${String(tvCopy).replace(/"/g,'&quot;')}">⎘</button>`):'';
    const poids=p.poids_pct==null?'—':posPct(p.poids_pct).replace('+','');
    const sell=p.vente_en_attente?`<span class="pos-mark pos-mark-sell" title="${(p.vente_en_attente_note||'Vente en attente').replace(/"/g,'&quot;')}">vente</span>`:'';
    const ordre=''; /* t478u : plus de badge ORDRE dans Mes positions ; les en_attente restent dans la liste */
    const stale=p.non_reverifie?`<span class="pos-mark pos-mark-stale" title="Non revérifié le ${String(p.non_reverifie).replace(/"/g,'&quot;')}"></span>`:'';
    const cfd=p.cfd_badge?`<span class="pos-mark pos-mark-cfd" title="${(p.fiche_note||p.cfd_badge).replace(/"/g,'&quot;')}">${String(p.cfd_badge).replace(/</g,'')}</span>`:'';
    const rsu=p.rsu_badge?`<span class="pos-mark pos-mark-rsu" title="${(p.fiche_note||'Tesla RSU, non liquide').replace(/"/g,'&quot;')}">${String(p.rsu_badge).replace(/</g,'')}</span>`:'';
    const tip=[p.nom,p.ticker&&p.ticker!==p.nom?p.ticker:'',court,p.vente_en_attente_note||'',p.non_reverifie_note||'',p.fiche_note||''].filter(Boolean).join(' \u00b7 ');
    const posTv=p.fiche_tv||p.tv_note||p.ticker||'';
    return `<article class="pos-row pos-row-c ${p.statut==='en_attente'?'is-pend':''}${p.vente_en_attente?' is-sell':''}${p.fiche_tv?' has-fiche':''}"${posTv?` data-pos-tv="${String(posTv).replace(/"/g,'&quot;')}"`:''} title="${tip.replace(/"/g,'&quot;')}">
      <span class="pos-cx pos-cx-${cx.toLowerCase()}" title="${court}">${cx}</span>
      <span class="pos-id">${go}${cp}${posDateHTML(p)}${cfd}${rsu}${sell}${ordre}${stale}</span>
      <b class="pos-m">${mon}</b>
      <span class="pos-p">${poids}</span>
      <span class="pos-d">${posLinePerf(p,'debut')}</span>
      ${posApexChip(p)||(posBlocOf(p)==='long'||posBlocOf(p)==='short'?'<span class="pos-chip pos-chip-nonote" title="Aucune note APEX disponible pour cette position">sans note</span>':'<span class="pos-chip is-empty"></span>')}
      ${posVenteFold(p)}
    </article>`;
  };
  const totDeb=T.perf_debut_pct==null?'—':`<span class="${T.perf_debut_pct>=0?'up':'down'}">${posPct(T.perf_debut_pct)}</span>`;
  const xtbPending=xtb.statut==='a_integrer'||!xtb.n;
  const tesla=T.tesla_plan||{};
  const fxNote=(()=>{
    const bits=[];
    if(fx.taux) bits.push('EUR/USD '+String(fx.taux).replace('.',','));
    if(fx.cadusd) bits.push('CAD/USD '+String(fx.cadusd).replace('.',','));
    if(fx.eurcad) bits.push('EUR/CAD '+String(fx.eurcad).replace('.',','));
    if(!bits.length) return '';
    return 'Conversion '+bits.join(', ')+' au '+fx.date+' ('+(fx.source_court||fx.source||'Yahoo')+', Europe/Paris).';
  })();
  const headTip=[T.entete_detail||((POS.totaux&&POS.totaux.officiels&&POS.totaux.officiels.entete_detail)||''),POS.desc||('Relevé '+(POS.releve_libelle||'')),fxNote,xtbPending?'XTB n\u2019est pas encore intégré.':'',T.perf_1an_note||'',tesla.note||''].filter(Boolean).join(' ');
  const revTip=(()=>{
    const bits=[];
    if(rev.compte_courtage_usd!=null) bits.push('Courtage '+posAmt(rev.compte_courtage_usd,'USD')+' ('+posPct(rev.compte_courtage_pct)+').');
    if(rev.matieres_usd!=null) bits.push('Métaux '+posAmt(rev.matieres_usd,'USD')+' ('+posPct(rev.matieres_pct)+').');
    const expo=rev.cfd_exposition_usd!=null?rev.cfd_exposition_usd:rev.cfd_usd;
    if(expo!=null){
      let s='Exposition CFD '+posAmt(expo,'USD');
      if(rev.cfd_compte_usd!=null){
        s+=' — capital du compte '+posAmt(rev.cfd_compte_usd,'USD');
        if(rev.cfd_pct!=null) s+=' ('+posPct(rev.cfd_pct)+')';
      }
      bits.push(s+'.');
    }
    bits.push("Le patrimoine retient le solde du compte CFD, pas l\'exposition.");
    return bits.join(' ');
  })();
  const html=`<div class="card no-group" id="mesPosCard">
    <div class="pos-rail-h" role="button" tabindex="0" aria-expanded="false" aria-controls="posBody" title="${headTip.replace(/"/g,'&quot;')}">
      <span class="pos-chev" aria-hidden="true">▸</span>
      <h2>Mes positions</h2>
      <span class="pos-head-tot">${posAmt(T.total_usd||0,'USD')} <small>${totDeb}</small></span>
    </div>
    <div class="pos-body" id="posBody">
      <div class="pos-total">
        <div class="pos-total-v" title="${((T.entete_detail||((POS.totaux&&POS.totaux.officiels&&POS.totaux.officiels.entete_detail)||'Total en dollars de toutes les positions : le patrimoine retient le solde du compte CFD, pas l\'exposition ; Tesla RSU compris, sans double compte.'))+' '+headTip).replace(/"/g,'&quot;')}">${posAmt(T.total_usd||0,'USD')} <small>${totDeb}</small></div>
        ${posCfdAlertHTML()}
        ${posExpoCfdHTML()}
        ${posExpoBtcHTML()}
        ${posBtcLocateHTML()}
      </div>
      ${(()=>{
        const long=act.filter(p=>posBlocOf(p)==='long');
        const sh=act.filter(p=>posBlocOf(p)==='short');
        const cash=act.filter(p=>posBlocOf(p)==='cash');
        const hors=act.filter(p=>posBlocOf(p)==='hors');
        const bloc=(id,label,list)=>!list.length?'':(`<div class="pos-bloc" data-pos-bloc="${id}">${posBlocHead(label,list)}<div class="pos-list">${((id==='long'||id==='short')?posSortByNote(list):posSortByEntry(list)).map(row).join('')}</div></div>`);
        return bloc('long','LONG',long)+bloc('short','SHORT',sh)+bloc('cash','CASH',cash)+bloc('hors','Non liquide',hors)+posVentesHTML();
      })()}
    </div>
  </div>`;
  const prev=document.getElementById('mesPosCard');
  if(prev) prev.outerHTML=html;
  else host.insertAdjacentHTML('afterbegin', html);
  const card=document.getElementById('mesPosCard');
  if(!card) return;
  card.querySelectorAll('a.pos-link').forEach(a=>a.addEventListener('click',()=>{
    if(window.matchMedia('(max-width:1099px)').matches) posSetListOpen(false);
  }));
  const head=card.querySelector('.pos-rail-h');
  if(head){
    const tog=e=>{
      e.preventDefault();
      posSetListOpen(!posListIsOpen());
    };
    head.addEventListener('click',tog);
    head.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();tog(e);}});
  }
  posApplyListState();
  if(typeof giRender==='function') giRender();
  if(typeof journalRender==='function') journalRender();
}
/* recharge éventuelle depuis positions.json (mise à jour sans reconstruire index.html) */
function posInit(){
  const apply=(base,rv,rx)=>{
    if(base&&base.positions){Object.keys(base).forEach(k=>{if(k!=='_rvMerged'&&k!=='_rxMerged') POS[k]=base[k];});}
    if(rv&&rv.positions) POS_RV=rv;
    if(rx&&rx.positions) POS_RX=rx;
    posApplyOverlays();
    renderMesPositions(); posInitToggle();
    if(typeof renderAccueil==='function'){
      const el=document.getElementById('paccueil')||document.getElementById('accueil');
      if(el&&document.body.classList.contains('home-on')) renderAccueil(el);
    }
  };
  renderMesPositions();
  posInitToggle();
  try{
    Promise.all([
      fetch(apexAssetUrl('positions.json'),{cache:'no-store'}).then(r=>r.ok?r.json():null).catch(()=>null),
      fetch(apexAssetUrl('positions_revolut.json'),{cache:'no-store'}).then(r=>r.ok?r.json():null).catch(()=>null),
      fetch(apexAssetUrl('positions_revolutx.json'),{cache:'no-store'}).then(r=>r.ok?r.json():null).catch(()=>null)
    ]).then(([base,rv,rx])=>{if((base&&base.positions)||(rv&&rv.positions)||(rx&&rx.positions)) apply(base,rv,rx);});
  }catch(e){}
}
