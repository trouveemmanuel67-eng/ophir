/* ===== Accueil : patrimoine + lignes de secteurs (données déjà présentes, lecture seule) ===== */
const ETF_REF=(()=>{try{const el=document.getElementById('dataEtfRef');return el?JSON.parse(el.textContent):{};}catch(e){return {};}})();
function homeIsHorsSecteur(p){
  return !!(p&&(p.non_liquide||p.exclus_secteur||p.type==='rsu'||p.type==='tesla_plan'||p.ticker==='TSLA-RSU'));
}
function homeTabOf(p){
  if(p&&(p.non_liquide||p.exclus_secteur||p.type==='rsu'||p.type==='tesla_plan'||p.ticker==='TSLA-RSU')) return null;
  const tab=p&&p.tab;
  if(tab==='obligations'||tab==='energie'||tab==='crypto'||tab==='metaux'||tab==='liquidites'||tab==='immobilier'||tab==='actions') return tab;
  if(tab==='pays') return 'actions';
  const tv=(p&&(p.fiche_tv||p.tv_note||''))+''+(p&&p.ticker?','+p.ticker:'');
  if(/NASDAQ:ENPH|,ENPH$|^ENPH$/i.test(tv) || (p&&p.ticker==='ENPH')) return 'energie';
  if(p&&p.type==='bond') return 'obligations';
  if(p&&(p.type==='equity'||p.type==='etf')) return 'actions';
  return null;
}
function homeColor(note){
  if(note&&typeof note==='object'){
    if(note.v2||note.scale===280||note.scale===250||note.scale===270){
      const id=note.band||((typeof pilotBand==='function')?pilotBand(note.note, note).id:null);
      if(id==='orange') return 'jaune';
      return id||null;
    }
    if(note.note!=null) return homeColor(note.note);
  }
  const b=(typeof apexBand==='function')?apexBand(note):null;
  return b||null;
}
function homeCount(notes){
  const t={violet:0,rouge:0,jaune:0,vert:0,cyan:0,n:0};
  (notes||[]).forEach(s=>{const c=homeColor(s);if(!c)return;t[c]++;t.n++;});
  return t;
}
function homeNoteOf(item){
  if(!item) return null;
  const a=item.apex10||item.apex10_instrument||null;
  if(a&&a.note!=null&&a.display!=='–'&&Number.isFinite(Number(a.note))) return Number(a.note);
  return null;
}
function homeScoresOf(list, pick){
  const out=[];
  (list||[]).forEach(item=>{
    const it=pick?pick(item):item;
    const a=it&&(it.apex10||it.apex10_instrument);
    if(a&&(a.scale===250||a.total_max===250||a.v2)&&a.note!=null&&a.display!=='–'){
      out.push(a);
      return;
    }
    /* t506u : une note qui n'est pas sur 250 n'entre plus dans les compteurs de couleurs. */
  });
  return out;
}
function homeAvOf(id){
  if(id==='obligations'&&typeof OB!=='undefined'&&OB.av) return OB.av;
  if(id==='metaux'&&typeof MT!=='undefined'&&MT.av) return MT.av;
  if(id==='energie'&&typeof T2!=='undefined'&&T2.energie&&T2.energie.av) return T2.energie.av;
  if(typeof AV!=='undefined'&&AV[id]) return AV[id];
  return null;
}
function homeIndOf(id){
  if(id==='obligations'&&typeof OB!=='undefined'&&OB.ind) return OB.ind;
  if(id==='metaux'&&typeof MT!=='undefined'&&MT.ind) return MT.ind;
  if(typeof IND!=='undefined'&&IND[id]) return IND[id];
  return null;
}
function homeEsc(s){return String(s||'').replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;');}
function homeLastPair(v){
  if(!v) return null;
  if(Array.isArray(v)&&v.length>=2&&typeof v[0]==='string'&&typeof v[1]==='number') return v;
  if(v.last) return homeLastPair(v.last);
  return null;
}
function homeD(s){
  if(!s) return '';
  if(/^\d{4}-Q[1-4]$/.test(s)) return (typeof qfr==='function')?qfr(s):s;
  if(/^\d{4}-\d{2}$/.test(s)) return (typeof mfr==='function')?mfr(s):s;
  if(/^\d{4}-\d{2}-\d{2}$/.test(s)){
    const d=new Date(s+'T00:00:00');
    return isNaN(d)?s:d.toLocaleDateString('fr-FR',{day:'numeric',month:'short'});
  }
  return s;
}
function homePct1(v){
  if(v==null||!Number.isFinite(Number(v))) return '—';
  const n=Number(v);return (n>0?'+':n<0?'−':'')+Math.abs(n).toLocaleString('fr-FR',{minimumFractionDigits:1,maximumFractionDigits:1})+'\u00a0%';
}
function homeNum(v,d){
  if(v==null||!Number.isFinite(Number(v))) return '—';
  return Number(v).toLocaleString('fr-FR',{minimumFractionDigits:d,maximumFractionDigits:d});
}
function homeCashFromSource(src){
  if(!src) return {cash:null,cfd:null};
  const cash=src.match(/([0-9][0-9 \u00a0\u202f]*,[0-9]{2})\s*\$\s*de liquidités/i);
  const cfd=src.match(/compte CFD de\s*([0-9][0-9 \u00a0\u202f]*,[0-9]{2})\s*\$/i);
  const toNum=s=>s?Number(s.replace(/[ \u00a0\u202f]/g,'').replace(',','.')):null;
  return {cash:toNum(cash&&cash[1]),cfd:toNum(cfd&&cfd[1])};
}
function homeFx(){
  const fx=(typeof POS!=='undefined'&&POS&&POS.fx&&Number(POS.fx.taux)>0)?Number(POS.fx.taux):1.0944;
  return fx;
}
function homeFxTip(){
  const fxo=(typeof POS!=='undefined'&&POS&&POS.fx)?POS.fx:{};
  const taux=homeFx();
  const src=fxo.source_court||fxo.source||'taux EURUSD du 25/11/2026';
  const date=fxo.date||'2026-11-25';
  return 'Montants en $ (USD). Taux EURUSD '+String(taux).replace('.',',')+' au '+date+' ('+src+').';
}
function homeValUsd(p){
  if(!p) return null;
  if(p.valeur_usd!=null&&p.valeur_usd!==''&&Number.isFinite(Number(p.valeur_usd))) return Number(p.valeur_usd);
  const v=Number(p.valeur_eur);
  if(Number.isFinite(v)) return v*homeFx();
  return null;
}
function homeHeldMap(act){
  const map={actions:0,obligations:0,metaux:0,energie:0,crypto:0,liquidites:0,immobilier:0};
  act.forEach(p=>{
    const tab=homeTabOf(p);
    if(!tab||!(tab in map)) return;
    const v=homeValUsd(p);
    if(v!=null&&Number.isFinite(v)) map[tab]+=v;
  });
  return map;
}
function homeActionScores(){
  const scores=[];
  if(typeof PILOT!=='undefined'&&PILOT&&PILOT.pilotes){
    const seen=new Set();
    Object.keys(PILOT.pilotes).forEach(k=>{
      const p=PILOT.pilotes[k];
      const add=r=>{
        if(!r||r.total==null||seen.has(r.tv||r.ticker)) return;
        seen.add(r.tv||r.ticker||(k+':'+r.total));
        scores.push({v2:true, scale:250, note:r.total, band:r.band});
      };
      if(p&&p.etf) add(p.etf);
      (p&&p.actions||[]).forEach(add);
    });
    if(scores.length) return scores;
  }
  if(typeof SEC!=='undefined') homeScoresOf(SEC.sectors||SEC.secteurs).forEach(s=>scores.push(s));
  if(typeof PAYS!=='undefined') (PAYS.countries||PAYS.pays||[]).filter(c=>typeof paysEstDansUnivers!=='function'||paysEstDansUnivers(c)).forEach(c=>{
    if(c.head) homeScoresOf([c.head]).forEach(s=>scores.push(s));
    else homeScoresOf([c]).forEach(s=>scores.push(s));
    homeScoresOf(c.rows||[]).forEach(s=>scores.push(s));
  });
  return scores;
}
function homeBestWorst(act,n){
  const withPnl=act.filter(p=>p.pnl_pct!=null&&Number.isFinite(Number(p.pnl_pct)));
  const by=(a,b)=>Number(b.pnl_pct)-Number(a.pnl_pct);
  const best=[...withPnl].sort(by).slice(0,n);
  const worst=[...withPnl].sort((a,b)=>-by(a,b)).slice(0,n);
  return {best,worst};
}
function homeShortName(p){
  const nom=p.nom||p.titre||p.ticker||'—';
  if(nom==='Enphase Energy') return 'Enphase';
  if(nom==='AGNC Investment') return 'AGNC';
  return nom;
}
function homeBwBits(arr){
  if(!arr||!arr.length) return '—';
  return arr.map((p,i)=>{
    const pct=p.pnl_pct==null?'—':`<span class="${p.pnl_pct>=0?'up':'down'}">${posPct(p.pnl_pct)}</span>`;
    const sep=i?`<span class="sep">·</span>`:'';
    return `${sep}<span class="nm">${homeEsc(homeShortName(p))}</span>\u00a0${pct}`;
  }).join('');
}
function homeLab(ind){
  if(!ind||!ind.label) return '';
  return ind.label==='Peur extrême'?'Peur ext.':ind.label;
}
function homeSentMark(ind){
  if(!ind||ind.value==null) return null;
  const bits=[ind.title,ind.date&&homeD(ind.date)].filter(Boolean);
  return {text:`S ${fmt(ind.value,0)} ${homeLab(ind)}`.trim(), title:bits.join(' · ')};
}
function homeValMark(text, title){
  if(!text) return null;
  return {text, title:title||''};
}
function homeFlagsHTML(t){
  if(!t||!t.n) return '<div class="home-flags" title="Aucune fiche notée dans cet onglet">—</div>';
  const v2=t&&t.v2;
  const tip=`${t.cyan} cyan · ${t.vert} vert${t.vert>1?'s':''} · ${t.jaune} orange${t.jaune>1?'s':''} · ${t.rouge} rouge${t.rouge>1?'s':''} · ${t.violet} violet${t.violet>1?'s':''} (échelle −50 à 250 : <10 violet · 10–69 rouge · 70–129 orange · 130–189 vert · ≥190 cyan)`;
  return `<div class="home-flags" title="${tip}"><span><i class="c"></i>${t.cyan}</span><span><i class="g"></i>${t.vert}</span><span><i class="y"></i>${t.jaune}</span><span><i class="r"></i>${t.rouge}</span><span><i class="vi"></i>${t.violet}</span></div>`;
}
function homeSigHTML(av,tabId){
  const st=(tabId&&typeof sectionApexAvg==='function')?sectionApexAvg(tabId):null;
  const v2=st&&st.apexV2;
  if(v2&&v2.total!=null){
    const col=(typeof pilotHex==='function')?pilotHex(v2):(v2.hex||'#e6c27a');
    const mx=v2.total_max!=null?v2.total_max:250;
    return `<div class="home-sig apex10 apex10-pilot" style="color:${col}"><b>${v2.total}</b><small>/ ${mx}</small></div>`;
  }
  const a=(st&&st.apex10)||(av&&av.apex10)||null; /* t320u : pas de recalcul JS */
  if(a&&a.v2&&a.total!=null){
    const col=(typeof pilotHex==='function')?pilotHex(a):(a.hex||'#e6c27a');
    const mx=a.total_max!=null?a.total_max:250;
    return `<div class="home-sig apex10 apex10-pilot" style="color:${col}"><b>${a.total}</b><small>/ ${mx}</small></div>`;
  }
  if(a&&a.note!=null&&!(a.v2||a.scale===250)){
    return `<div class="home-sig apex10 apex10-na" title="Note APEX −50 à 250 non disponible"><b>–</b><small>/ 250</small></div>`;
  }
  if(!av||av.score==null||av.score==='') return `<div class="home-sig"><b>–</b></div>`;
  const col=(typeof avCol==='function')?avCol(av.score):'#e6c27a';
  const lab=av.label||'';
  return `<div class="home-sig"><b style="color:${col}">${sign(av.score,0)}</b><em style="color:${col}">${lab}</em></div>`;
}
function homeApexNorm(id){
  /* (note − min)/(max − min) sur l'échelle unique −50…250. */
  const st=(typeof sectionApexAvg==='function')?sectionApexAvg(id):null;
  const v2=st&&st.apexV2;
  const sc=(typeof PILOT!=='undefined'&&PILOT&&PILOT.scale)?PILOT.scale:null;
  const v2min=(sc&&sc.min!=null)?Number(sc.min):-50;
  const v2max=(sc&&sc.max!=null)?Number(sc.max):250;
  if(v2&&v2.total!=null&&Number.isFinite(Number(v2.total))){
    const mn=v2.total_min!=null?Number(v2.total_min):v2min;
    const mx=v2.total_max!=null?Number(v2.total_max):v2max;
    const span=mx-mn;
    return span>0?(Number(v2.total)-mn)/span:null;
  }
  const a=(st&&st.apex10)||null;
  if(a&&(a.v2||a.scale===250||a.scale===270||a.scale===280||a.total_max===250||a.total_max===270||a.total_max===280)&&a.total!=null&&Number.isFinite(Number(a.total))){
    const mn=a.total_min!=null?Number(a.total_min):v2min;
    const mx=a.total_max!=null?Number(a.total_max):(a.total_max!=null?Number(a.total_max):v2max);
    const span=mx-mn;
    return span>0?(Number(a.total)-mn)/span:null;
  }
  return null;
}
function homeHeldHTML(map,id){
  const v=map[id];
  if(v==null||!(v>0)) return `<div class="home-held" title="${homeEsc(homeFxTip())}">—</div>`;
  return `<div class="home-held" title="${homeEsc('Détenu en $ (USD). '+homeFxTip())}">${(typeof posAmt==='function')?posAmt(v,'USD'):homeNum(v,0)+'\u00a0$'}</div>`;
}
function homeSectorPositions(act,id){
  return (act||[]).filter(p=>homeTabOf(p)===id);
}
function homeEmpty(cls,tip){
  return `<div class="${cls} is-empty"${tip?` title="${homeEsc(tip)}"`:''}>—</div>`;
}
function homePnlHTML(stats){
  const pct=stats&&stats.pnl;
  if(pct==null||!Number.isFinite(Number(pct))) return homeEmpty('home-pnl','Gain ou perte latent : pas de prix de revient sur les positions du secteur');
  const n=Number(pct);
  const tip=stats.pnlPartial?'Gain ou perte latent, uniquement sur les lignes avec prix de revient':'Gain ou perte latent des positions du secteur';
  return `<div class="home-pnl" title="${homeEsc(tip)}"><span class="${n>=0?'up':'down'}">${(typeof posPct==='function')?posPct(n):homePct1(n)}</span></div>`;
}
function homePosYield(p){
  if(!p) return null;
  const keys=['rendement','rendement_pct','yield','yield_pct','dividende','dividend_yield','coupon','coupon_pct','rdt'];
  for(let i=0;i<keys.length;i++){
    const v=p[keys[i]];
    if(v==null||v==='') continue;
    const n=Number(v);
    if(Number.isFinite(n)) return n;
  }
  return null;
}
function homeYieldHTML(stats){
  const y=stats&&stats.yield;
  if(y==null||!Number.isFinite(Number(y))) return homeEmpty('home-rdt','Rendement / dividende ou coupon : donnée absente sur les positions, non inventée');
  const n=Number(y);
  return `<div class="home-rdt" title="Rendement / dividende ou coupon moyen pondéré des positions du secteur">${(typeof posPct==='function')?posPct(n):homePct1(n)}</div>`;
}
function homeIsCfd(p){
  return !!(p&&(p.type==='cfd'||String(p.ticker||'').indexOf('-CFD')>=0||p.cfd_badge));
}
function homeIncomeUsd(list){
  let sum=0, miss=false, any=false;
  (list||[]).forEach(p=>{
    if(homeIsCfd(p)) return; /* pas de dividende CFD inventé ; n'invalide pas le secteur */
    const w=homeValUsd(p);
    const y=homePosYield(p);
    if(y!=null&&w!=null&&Number.isFinite(w)){sum+=w*(Number(y)/100); any=true;}
    else if(w) miss=true;
  });
  if(!any||miss) return null;
  return sum;
}
function homeYieldAmtHTML(stats){
  const v=stats&&stats.incomeUsd;
  if(v==null||!Number.isFinite(Number(v))) return homeEmpty('home-rdt-an','Revenu annuel estimé en $ : Rdt inconnu sur au moins une ligne du secteur, non inventé');
  const n=Number(v);
  const tip='Revenu annuel estimé en $ (USD) : somme ligne à ligne de (détenu en $ × rendement). '+homeFxTip();
  return `<div class="home-rdt-an" title="${homeEsc(tip)}">${(typeof posAmt==='function')?posAmt(n,'USD'):homeNum(n,0)+'\u00a0$'}</div>`;
}
function homeParseParisDate(s){
  /* Une date seule (YYYY-MM-DD) n'est pas un minuit UTC : new Date('2026-11-24')
     décale le jour et, l'après-midi à Paris, Math.round(elapsed/86400000) passe à 1 j
     pour un achat du jour (t458u). */
  if(s==null||s==='') return null;
  const str=String(s).trim();
  const m=str.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if(m){
    const d=new Date(Number(m[1]), Number(m[2])-1, Number(m[3]), 12, 0, 0);
    return isNaN(d.getTime())?null:d;
  }
  const d=new Date(str);
  return isNaN(d.getTime())?null:d;
}
function homeParisYMD(d){
  try{
    return new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Paris',year:'numeric',month:'2-digit',day:'2-digit'}).format(d);
  }catch(e){
    const y=d.getFullYear(), mo=String(d.getMonth()+1).padStart(2,'0'), da=String(d.getDate()).padStart(2,'0');
    return y+'-'+mo+'-'+da;
  }
}
function homeCalendarDays(from, now){
  if(!from||!now) return null;
  const a=homeParisYMD(from), b=homeParisYMD(now);
  const [ay,am,ad]=a.split('-').map(Number);
  const [by,bm,bd]=b.split('-').map(Number);
  const n=(Date.UTC(by,bm-1,bd)-Date.UTC(ay,am-1,ad))/86400000;
  return Number.isFinite(n)?n:null;
}
function homePosBuyDate(p){
  /* Dates d'achat explicites seulement. date_ordre / date_execution d'une vente en attente sont ignorées. perf_1an_dates n'est pas une date d'achat. Les ordres d'achat en cours (déjà actifs) comptent s'ils ont une date. */
  if(!p) return null;
  const st=String(p.statut||'active').toLowerCase();
  if(st!=='active'&&st!=='en_attente') return null;
  const raw=p.date_entree||p.date_achat||p.date_ouverture||p.opened_at||p.purchase_date||null;
  let s=raw;
  if(s==null&&!p.vente_en_attente) s=p.date_execution||p.date_ordre||null;
  return homeParseParisDate(s);
}
function homeAgeTxt(days){
  if(days==null||!Number.isFinite(Number(days))||Number(days)<0) return null;
  const n=Number(days);
  if(n<45) return Math.round(n)+'\u00a0j';
  const mois=n/30.4375;
  if(mois<18) return mois.toLocaleString('fr-FR',{minimumFractionDigits:1,maximumFractionDigits:1})+'\u00a0mois';
  const ans=n/365.25;
  return ans.toLocaleString('fr-FR',{minimumFractionDigits:1,maximumFractionDigits:1})+'\u00a0an'+(ans>=1.95?'s':'');
}
function homeAgeHTML(stats){
  const txt=homeAgeTxt(stats&&stats.ageDays);
  if(!txt) return homeEmpty('home-age','Ancienneté : dates d’achat indisponibles (Revolut / XTB), non inventées');
  return `<div class="home-age" title="Ancienneté moyenne des positions, pondérée par le montant">${txt}</div>`;
}
function homeEtfHTML(id){
  const ref=(typeof ETF_REF!=='undefined'&&ETF_REF)?ETF_REF[id]:null;
  const tv=ref&&(ref.tv||ref.ticker);
  if(!tv) return homeEmpty('home-etf',(ref&&ref.pourquoi)?'Aucun ETF de référence disponible chez Revolut ou XTB':'Aucun ETF de référence configuré');
  const nom=ref.nom||'';
  const full=String(tv);
  const sym=full.indexOf(':')>=0?full.slice(full.indexOf(':')+1):full;
  const svg=(typeof CPSVG!=='undefined')?CPSVG:'<svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true"><rect x="5" y="1.5" width="8" height="10" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.3"/><rect x="2.5" y="4.5" width="8" height="10" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.3"/></svg>';
  /* Affiche le symbole (compact) ; le bouton copie le ticker TradingView complet (ex. XETR:VUAA). */
  return `<div class="home-etf" title="${homeEsc((nom?nom+' · ':'')+full)}"><span class="tvs"><code>${homeEsc(sym)}</code><button type="button" class="cp" data-c="${homeEsc(full)}" aria-label="Copier ${homeEsc(full)}" title="Copier ${homeEsc(full)}">${svg}</button></span></div>`;
}
function homeSentHTML(id){
  const ind=homeIndOf(id);
  if(!ind||ind.value==null||!Number.isFinite(Number(ind.value))) return homeEmpty('home-sent','Note Sentiment indisponible');
  const bits=['Note Sentiment',ind.title,ind.date&&homeD(ind.date),ind.label].filter(Boolean);
  return `<div class="home-sent" title="${homeEsc(bits.join(' · '))}">S\u00a0${fmt(ind.value,0)}</div>`;
}
function homeAvHTML(id){
  const av=homeAvOf(id);
  if(!av||av.score==null||av.score===''||!Number.isFinite(Number(av.score))) return homeEmpty('home-av','Note Achat / Vente indisponible');
  const col=(typeof avCol==='function')?avCol(av.score):'#e6c27a';
  const lab=av.label||'';
  const tip=['Note AV (Achat / Vente)',lab,av.date&&homeD(av.date)].filter(Boolean).join(' · ');
  return `<div class="home-av" title="${homeEsc(tip)}"><b style="color:${col}">${sign(av.score,0)}</b></div>`;
}
function sectionHypeAvg(id){
  /* APE-24 : moyenne d'attention (0–100) des actifs notés avec HYPE dans la section (H publiée en W48). */
  const vals=[];
  const add=v=>{const n=Number(v); if(v!=null&&v!==''&&Number.isFinite(n)) vals.push(n);};
  try{
    if(id==='actions'&&typeof PILOT!=='undefined'&&PILOT&&PILOT.by_tv){
      Object.keys(PILOT.by_tv).forEach(tv=>{const r=PILOT.by_tv[tv]; if(r&&r.ok!==false&&r.kind==='action'&&r.attention) add(r.attention.valeur);});
    }else if(id==='crypto'&&typeof T2!=='undefined'){
      const F=T2.crypto&&T2.crypto.fiches;
      ((F&&F.assets)||[]).forEach(s=>{const h=s&&s.apex10&&s.apex10.decomp&&s.apex10.decomp.hype; if(h) add(h.attention);});
    }else if(id==='metaux'&&typeof MT!=='undefined'){
      (MT.rows||[]).forEach(r=>(((r&&r.mlist)||{}).items||[]).forEach(i=>{if(i&&i.kind==='spot'){const P=i.apex10&&i.apex10.decomp&&i.apex10.decomp.points; if(P) add(P.attention);}}));
    }else if(id==='liquidites'&&typeof T2!=='undefined'){
      (((T2.liquidites||{}).fx||{}).assets||[]).forEach(a=>{const h=a&&a.etf_local&&a.etf_local.apex10&&a.etf_local.apex10.decomp&&a.etf_local.apex10.decomp.hype; if(h) add(h.attention);});
    }
  }catch(e){ return null; }
  if(!vals.length) return null;
  return {note:Math.round(vals.reduce((a,b)=>a+b,0)/vals.length), n:vals.length};
}
function homeHypeOf(id){
  /* Branchement H : moyenne d’attention de la section (sectionHypeAvg) ; sinon « – ». */
  if(typeof sectionHypeAvg==='function'){
    const v=sectionHypeAvg(id);
    if(v!=null&&typeof v==='object'){
      const n=v.note!=null?v.note:(v.hype!=null?v.hype:v.total);
      if(n!=null&&Number.isFinite(Number(n))) return Number(n);
    }else if(v!=null&&Number.isFinite(Number(v))) return Number(v);
  }
  return null;
}
function homeHypeHTML(id){
  const n=homeHypeOf(id);
  if(n==null||!Number.isFinite(Number(n))) return `<div class="home-hype is-empty" title="Note HYPE indisponible (indicateur d’attention non publié)">–</div>`;
  return `<div class="home-hype" title="Note HYPE : moyenne d’attention des actifs du secteur">${fmt(n,0)}</div>`;
}
function homeSectorStats(act,id){
  const list=homeSectorPositions(act,id);
  let val=0,valK=0,invK=0,unkInvest=false;
  let yNum=0,yDen=0,yMiss=false,yAny=false;
  let ageNum=0,ageDen=0,ageMiss=false,ageAny=false;
  const now=(typeof giNow==='function')?giNow():new Date();
  (list||[]).forEach(p=>{
    const vEur=Number(p.valeur_eur);
    const vUsd=homeValUsd(p);
    const w=vUsd!=null&&Number.isFinite(vUsd)&&vUsd>0?vUsd:null;
    if(w) val+=w;
    /* Latent : ratio en EUR (ou USD, c'est le même %), uniquement si prix de revient connu.
       Les CFD sans P/L relu n'entrent pas dans le latent (pas un 0 % inventé). */
    const inv=p.investi_eur;
    const cfd=homeIsCfd(p);
    if(!cfd && inv!=null&&inv!==''&&Number.isFinite(Number(inv))&&Number(inv)>0&&Number.isFinite(vEur)){valK+=vEur;invK+=Number(inv);}
    else if(!cfd && Number.isFinite(vEur)&&vEur>0) unkInvest=true;
    if(cfd){
      /* pas de rendement ni d'âge CFD inventés ; n'invalide pas la moyenne du secteur */
    }else{
      const y=homePosYield(p);
      if(y!=null&&w){yNum+=y*w;yDen+=w;yAny=true;}
      else if(w) yMiss=true;
      const d=homePosBuyDate(p);
      if(d&&w){
        const days=homeCalendarDays(d, now);
        if(Number.isFinite(days)&&days>=0){ageNum+=days*w;ageDen+=w;ageAny=true;}
        else ageMiss=true;
      }else if(w) ageMiss=true;
    }
  });
  const pnl=(invK>0)?(valK/invK-1)*100:null;
  /* Rendement et ancienneté : seulement si toutes les lignes détenues (hors CFD) ont la donnée. */
  const yieldPct=(yAny&&!yMiss&&yDen>0)?yNum/yDen:null;
  const ageDays=(ageAny&&!ageMiss&&ageDen>0)?ageNum/ageDen:null;
  const incomeUsd=homeIncomeUsd(list);
  return {list,val,pnl,pnlPartial:!!(unkInvest&&invK>0),yield:yieldPct,incomeUsd,ageDays};
}
function homeBarHTML(id, norm){
  const n=(norm!=null&&Number.isFinite(Number(norm)))?Number(norm):homeApexNorm(id);
  if(n==null||!Number.isFinite(Number(n))) return `<div class="home-bar is-empty" title="Note APEX indisponible"></div>`;
  const pct=Math.max(0,Math.min(100,Number(n)*100));
  return `<div class="home-bar" title="Échelle APEX −50 à 250 (violet · rouge · orange · vert · cyan)"><i style="left:${pct.toFixed(1)}%"></i></div>`;
}
function homeCard({id,label,short,counts,stats}){
  const av=homeAvOf(id);
  const full=label||short;
  const held={};held[id]=stats&&stats.val;
  return `<a class="card home-card no-acc no-group" href="#${id}" title="${homeEsc('Ouvrir l’onglet '+full)}">
    <h2 title="${homeEsc(full)}">${homeEsc(label||short)}</h2>
    <div class="home-note">
    ${homeSigHTML(av,id)}
    ${homeBarHTML(id)}
    </div>
    <div class="home-meta">
    ${homeHeldHTML(held,id)}
    ${homePnlHTML(stats)}
    ${homeYieldHTML(stats)}
    ${homeYieldAmtHTML(stats)}
    ${homeEtfHTML(id)}
    ${homeSentHTML(id)}
    ${homeAvHTML(id)}
    ${homeHypeHTML(id)}
    ${homeAgeHTML(stats)}
    ${homeFlagsHTML(counts)}
    <div class="home-go" aria-hidden="true">→</div>
    </div>
  </a>`;
}
function homeBook(list){
  let val=0,valK=0,invK=0,unk=false;
  (list||[]).forEach(p=>{
    const v=Number(p.valeur_eur);
    if(!Number.isFinite(v)) return;
    val+=v;
    const inv=p.investi_eur;
    if(inv!=null&&inv!==''&&Number.isFinite(Number(inv))){valK+=v;invK+=Number(inv);}
    else unk=true;
  });
  const pct=(invK>0)?(valK/invK-1)*100:null;
  return {val,pct,star:!!(unk&&invK>0),unkAll:!!(unk&&invK<=0)};
}
function homePctHTML(pct,star){
  if(pct==null||!Number.isFinite(Number(pct))) return '—';
  const html=`<span class="${Number(pct)>=0?'up':'down'}">${posPct(pct)}</span>`;
  return star?html+'<sup class="home-star" title="hors Bitcoin">*</sup>':html;
}
function homeKv(label, amount, pctHtml, tip){
  return `<div class="home-kv"${tip?` title="${homeEsc(tip)}"`:''}><span class="l">${homeEsc(label)}</span><b>${amount}</b>${pctHtml?`<small>${pctHtml}</small>`:''}</div>`;
}
function homeIncomeSum(cards){
  let sum=0, any=false, miss=false;
  (cards||[]).forEach(c=>{
    const v=c&&c.stats&&c.stats.incomeUsd;
    if(v!=null&&Number.isFinite(Number(v))){sum+=Number(v); any=true;}
    else if(c&&c.stats&&c.stats.val>0) miss=true;
  });
  return {sum,any,miss};
}
function homeIncomeAmt(cards){
  const s=homeIncomeSum(cards);
  if(!s.any) return '—';
  return (typeof posAmt==='function')?posAmt(s.sum,'USD'):homeNum(s.sum,0)+'\u00a0$';
}
function homeIncomeTip(cards){
  const s=homeIncomeSum(cards);
  return homeFxTip()+' Revenu annuel estimé = somme des secteurs dont le Rdt est connu sur toutes les lignes (hors CFD). Les secteurs en « — » ne sont pas interpolés.'+(s.miss?' Certains secteurs n\'ont pas de Rdt complet.':'');
}
function homeCfdCompteUsd(){
  const T=(typeof POS!=='undefined'&&POS&&POS.totaux)||{};
  const off=(T.officiels&&T.officiels.revolut)||(T.courtiers&&T.courtiers.revolut)||{};
  const v=off.cfd_compte_usd!=null?off.cfd_compte_usd:off.cfd_usd;
  return (v!=null&&Number.isFinite(Number(v)))?Number(v):null;
}
function homeCfdExpoSum(list){
  let s=0,any=false;
  (list||[]).forEach(p=>{
    if(!p||p.type!=='cfd') return;
    const v=p.exposition_usd!=null&&p.exposition_usd!==''?Number(p.exposition_usd):homeValUsd(p);
    if(v!=null&&Number.isFinite(v)&&v>0){s+=v;any=true;}
  });
  return any?s:null;
}
function homePosWeight(p,cfdAcct,cfdExpoSum){
  if(!p) return null;
  if(p.type==='cash'||p.tab==='liquidites') return null;
  const v=homeValUsd(p);
  if(v==null||!Number.isFinite(v)||!(v>0)) return null;
  if(p.type==='cfd'){
    if(cfdAcct!=null&&cfdExpoSum&&cfdExpoSum>0) return v/cfdExpoSum*cfdAcct;
    return null;
  }
  return v;
}
function homePosPublishedRec(p){
  /* Notes déjà publiées, sans recalcul : SHORT pour les shorts, sinon note d'achat / onglet. */
  if(!p) return null;
  if(typeof posBlocOf==='function'&&posBlocOf(p)==='short'){
    if(typeof posShortRec==='function'){
      const s=posShortRec(p);
      if(s&&s.note!=null) return {total:Number(s.note),total_max:250,scale:250,kind:'short',ligne:s.ligne||''};
    }
    return null;
  }
  if(typeof posApexRec==='function'){
    const rec=posApexRec(p);
    if(rec&&rec.total!=null&&Number.isFinite(Number(rec.total))) return rec;
  }
  if(p.apex_score!=null&&Number.isFinite(Number(p.apex_score))){
    return {total:Number(p.apex_score),total_max:250,scale:250,kind:'achat'};
  }
  return null;
}
function homeGlobalNote(cards){
  /* Moyenne pondérée des notes APEX déjà publiées des positions détenues (actives, y compris vente en attente).
     Poids = valeur USD ; pour les CFD, prorata du solde officiel du compte CFD (pas l'exposition).
     Cash sans note exclu. Les notes des titres ne sont pas recalculées. */
  const P=(typeof POS!=='undefined'&&POS)?POS:{positions:[]};
  const held=(P.positions||[]).filter(p=>p&&(p.statut==='active'||p.statut==='en_attente'));
  const cfdAcct=homeCfdCompteUsd();
  const cfdExpoSum=homeCfdExpoSum(held);
  let num=0,den=0,n=0;
  held.forEach(p=>{
    const rec=homePosPublishedRec(p);
    const w=homePosWeight(p,cfdAcct,cfdExpoSum);
    if(!rec||rec.total==null||!Number.isFinite(Number(rec.total))||w==null) return;
    num+=Number(rec.total)*w;
    den+=w;
    n++;
  });
  if(!den||!n) return null;
  const total=Math.round(num/den);
  return {total,n,poids:den,total_min:-50,total_max:250,v2:true,scale:250};
}
function homeLatentOf(T){
  const pct=(T&&T.perf_debut_pct!=null&&Number.isFinite(Number(T.perf_debut_pct)))?Number(T.perf_debut_pct):null;
  const inv=(T&&T.investi_usd!=null&&Number.isFinite(Number(T.investi_usd)))?Number(T.investi_usd):null;
  const amt=(pct!=null&&inv!=null)?inv*(pct/100):null;
  return {pct,amt};
}
function homeMoreKvs(pairs){
  return (pairs||[]).map(p=>`<div class="home-more-kv"><span class="l">${homeEsc(p.l)}</span><b>${p.v}</b></div>`).join('');
}
function homeMoreCard(href,title,pairs,tip){
  return `<a class="card home-more-card no-acc no-group" href="${homeEsc(href)}" title="${homeEsc(tip||('Ouvrir '+title))}">
    <h3>${homeEsc(title)}</h3>
    <div class="home-more-kvs">${homeMoreKvs(pairs)}</div>
    <span class="home-go" aria-hidden="true">→</span>
  </a>`;
}
function homeMorePctW(v){
  if(v==null||!Number.isFinite(Number(v))) return '—';
  return Number(v).toLocaleString('fr-FR',{minimumFractionDigits:1,maximumFractionDigits:1})+'\u00a0%';
}
function homeMoreUsd(v){
  if(v==null||!Number.isFinite(Number(v))||!(Number(v)>0)) return '—';
  return (typeof posAmt==='function')?posAmt(v,'USD'):homeNum(v,0)+'\u00a0$';
}
function homeMorePnlTxt(stats){
  const pct=stats&&stats.pnl;
  if(pct==null||!Number.isFinite(Number(pct))) return '—';
  const n=Number(pct);
  const txt=(typeof posPct==='function')?posPct(n):homePct1(n);
  return `<span class="${n>=0?'up':'down'}">${txt}</span>`;
}
function homeMoreWeight(valUsd){
  const T=(typeof POS!=='undefined'&&POS&&POS.totaux)||{};
  const tot=T.total_usd!=null&&Number.isFinite(Number(T.total_usd))?Number(T.total_usd):null;
  if(valUsd==null||!Number.isFinite(Number(valUsd))||!(Number(valUsd)>0)||!tot||!(tot>0)) return '—';
  return homeMorePctW(100*Number(valUsd)/tot);
}
function homeMoreWeightTip(){
  return 'Poids = détenu du bloc / patrimoine total affiché en haut (même total que Mes positions). '+homeFxTip();
}
function homeSectorDash(card){
  const id=card&&card.id, label=card&&(card.label||card.short)||'';
  const stats=card&&card.stats||{};
  const val=stats.val;
  const tip=['Ouvrir l’onglet '+label, homeMoreWeightTip()].join(' · ');
  return homeMoreCard('#'+id,label,[
    {l:'Détenu',v:homeMoreUsd(val)},
    {l:'Poids',v:homeMoreWeight(val)},
    {l:'Latent',v:homeMorePnlTxt(stats)}
  ],tip);
}
function homePlcDash(){
  const L=(typeof PLC!=='undefined'&&Array.isArray(PLC.lignes))?PLC.lignes:[];
  const by={};
  L.forEach(l=>{
    const c=l&&l.devise;
    if(!c||l.solde==null||!Number.isFinite(Number(l.solde))) return;
    by[c]=(by[c]||0)+Number(l.solde);
  });
  const fmt=(n,c)=>(typeof plcAmt==='function')?plcAmt(n,c):((c==='EUR'?homeNum(n,2)+'\u00a0€':c==='USD'?homeNum(n,2)+'\u00a0$':homeNum(n,2)+'\u00a0'+c));
  const keys=['EUR','USD'].filter(c=>c in by).concat(Object.keys(by).filter(c=>c!=='EUR'&&c!=='USD').sort());
  const shown=keys.filter(c=>Math.abs(by[c])>0.004);
  const use=shown.length?shown:keys;
  const tot=use.map(c=>fmt(by[c],c));
  let usd=0, any=false;
  use.forEach(c=>{
    const n=Number(by[c]);
    if(!Number.isFinite(n)) return;
    if(c==='USD'){usd+=n;any=true;}
    else if(c==='EUR'){usd+=n*homeFx();any=true;}
    else any=true;
  });
  const heldTxt=tot.length?tot.join(' · '):'—';
  const poids=any?homeMoreWeight(usd):'—';
  const tip=[typeof PLC!=='undefined'&&PLC.releve_libelle?('Relevé '+PLC.releve_libelle):'',homeMoreWeightTip(),'Latent non calculé sur les livrets (pas de prix de revient), non inventé.'].filter(Boolean).join(' · ');
  return homeMoreCard('#placements','Placements',[
    {l:'Détenu',v:heldTxt},
    {l:'Poids',v:poids},
    {l:'Latent',v:'—'}
  ],tip||'Ouvrir l’onglet Placements');
}
function homeImmoDash(card){
  const stats=card&&card.stats||{};
  const val=stats.val;
  const biens=(typeof IMMO!=='undefined'&&IMMO&&IMMO.biens)?IMMO.biens:{};
  const list=Object.keys(biens).map(k=>biens[k]).filter(Boolean);
  let best=null;
  list.forEach(b=>{
    const p=b.meilleure_proba_pct;
    if(p==null||!Number.isFinite(Number(p))) return;
    if(!best||Number(p)>Number(best.meilleure_proba_pct)) best=b;
  });
  const fen=best&&best.meilleure_label?best.meilleure_label:(best&&best.meilleure_periode?best.meilleure_periode:null);
  const proba=best&&best.meilleure_proba_pct!=null&&Number.isFinite(Number(best.meilleure_proba_pct))?Number(best.meilleure_proba_pct):null;
  const note=best&&best.meilleure_note!=null&&Number.isFinite(Number(best.meilleure_note))?Number(best.meilleure_note):null;
  const fenShown=fen?(fen+(proba!=null?(' · '+homeMorePctW(proba)):'')):'—';
  const bits=list.map(b=>{
    const n=b.meilleure_note!=null?('note '+b.meilleure_note+'/250'):'';
    const p=b.meilleure_proba_pct!=null?homeMorePctW(b.meilleure_proba_pct):'';
    return [b.titre||b.id, b.meilleure_label, p, n].filter(Boolean).join(' ');
  });
  const tip=['Ouvrir l’onglet Immobilier', bits.join(' · '), (typeof IMMO!=='undefined'&&IMMO&&IMMO.avertissement)||'', homeMoreWeightTip()].filter(Boolean).join(' · ');
  const kvs=[
    {l:'Détenu',v:homeMoreUsd(val)},
    {l:'Poids',v:homeMoreWeight(val)},
    {l:'Latent',v:homeMorePnlTxt(stats)}
  ];
  if(fenShown&&fenShown!=='—') kvs.push({l:'Fenêtre',v:fenShown});
  return homeMoreCard('#immobilier','Immobilier',kvs,tip);
}
function homePeaDash(){
  const pea=(typeof POS!=='undefined'&&POS&&POS.pea_xtb)||{};
  const P=(typeof PEA!=='undefined'&&PEA&&PEA.projection)||{};
  const val=pea.valeur_eur;
  const pnl=pea.pnl_eur;
  let mens=null;
  if(typeof peaMensuel==='function'){
    const M=peaMensuel();
    if(M&&M.monthly!=null&&Number.isFinite(Number(M.monthly))) mens=Number(M.monthly);
  }else if(P.versement_mensuel_eur!=null&&Number.isFinite(Number(P.versement_mensuel_eur))) mens=Number(P.versement_mensuel_eur);
  const fmtEur=(v,d)=>{
    if(v==null||!Number.isFinite(Number(v))) return '—';
    if(typeof peaEur==='function') return peaEur(v,d);
    return homeNum(v,d)+'\u00a0€';
  };
  const fmtSigne=(v,d)=>{
    if(v==null||!Number.isFinite(Number(v))) return '—';
    if(typeof peaSigneEur==='function') return peaSigneEur(v,d);
    const n=Number(v);return (n>0?'+':n<0?'−':'')+Math.abs(n).toLocaleString('fr-FR',{minimumFractionDigits:d,maximumFractionDigits:d})+'\u00a0€';
  };
  const tip=[pea.note||'',P.regle||''].filter(Boolean).join(' · ')||'Ouvrir l’onglet PEA';
  return homeMoreCard('#pea','PEA',[
    {l:'Valeur',v:fmtEur(val,2)},
    {l:'Latent',v:fmtSigne(pnl,2)},
    {l:'Versement / mois',v:mens==null?'—':fmtEur(mens,0)}
  ],tip);
}
function homeScnDash(){
  const T=(typeof SCN!=='undefined'&&Array.isArray(SCN.themes))?SCN.themes:[];
  const th=T.find(x=>x&&x.statut!=='bientôt')||null;
  const score=th&&th.jauge&&th.jauge.score!=null&&Number.isFinite(Number(th.jauge.score))?Number(th.jauge.score):null;
  const mx=th&&th.jauge&&th.jauge.max!=null&&Number.isFinite(Number(th.jauge.max))?Number(th.jauge.max):null;
  const resume=(th&&(th.jauge&&th.jauge.resume||th.verdict))||'';
  const tip=[th&&th.titre,resume,th&&th.donnees_au?('Données au '+th.donnees_au):''].filter(Boolean).join(' · ')||'Ouvrir l’onglet Scénarios';
  return homeMoreCard('#scenarios','Scénarios',[
    {l:'Thème',v:th&&th.titre?th.titre:'—'},
    {l:'Avancement',v:(score!=null&&mx!=null)?(score+' / '+mx):'—'}
  ],tip);
}
function homeMpDash(){
  const F=(typeof MP!=='undefined'&&Array.isArray(MP.fonds))?MP.fonds:[];
  const notes=F.map(f=>f&&f.apex10&&f.apex10.total).filter(n=>n!=null&&Number.isFinite(Number(n))).map(Number);
  const lo=notes.length?Math.min.apply(null,notes):null;
  const hi=notes.length?Math.max.apply(null,notes):null;
  const tip=(typeof MP!=='undefined'&&MP.titre?MP.titre+' · ':'')+(F.length?F.length+' fonds ELTIF. Notes déjà calculées, non recalculées.':'')||'Ouvrir l’onglet Marché privé';
  return homeMoreCard('#marche-prive','Marché privé',[
    {l:'Fonds',v:F.length?String(F.length):'—'},
    {l:'Notes',v:(lo!=null&&hi!=null)?(lo===hi?String(lo)+' / 250':String(lo)+' – '+String(hi)+' / 250'):'—'}
  ],tip);
}
function homeBdgDash(){
  const B=(typeof POS!=='undefined'&&POS&&POS.budget)||{};
  const bm=B.budget_mensuel||{};
  const cap=bm.capacite_actuelle||{};
  const rev=bm.revenus||{};
  const dep=bm.depenses_recurrentes||{};
  const fmt=(v)=>{
    if(v==null||!Number.isFinite(Number(v))) return '—';
    if(typeof bdgAmtEuroSigned==='function') return bdgAmtEuroSigned(v);
    const n=Number(v);return (n>0?'+':n<0?'−':'')+Math.abs(n).toLocaleString('fr-FR',{minimumFractionDigits:0,maximumFractionDigits:0})+'\u00a0€';
  };
  const fmtAbs=(v)=>{
    if(v==null||!Number.isFinite(Number(v))) return '—';
    if(typeof bdgAmtEuro==='function') return bdgAmtEuro(v);
    return Number(v).toLocaleString('fr-FR',{minimumFractionDigits:0,maximumFractionDigits:0})+'\u00a0€';
  };
  const capV=cap.eur;
  const defic=!!(cap.deficitaire||bm.deficitaire);
  const mois=bm.mois_reference_libelle||bm.titre||'';
  const tip=[mois?('Référence '+mois):''].filter(Boolean).join(' · ')||'Ouvrir le Budget';
  return homeMoreCard('#budget','Budget',[
    {l:'Dépenses',v:fmtAbs(dep.moyenne_eur)}
  ],tip);
}
function homeMoreHTML(cards){
  const by={};
  (cards||[]).forEach(c=>{if(c&&c.id) by[c.id]=c;});
  const sector=(id)=>homeSectorDash(by[id]||{id:id,label:id,stats:{}});
  return `<div class="home-more">
    ${sector('actions')}
    ${sector('obligations')}
    ${sector('metaux')}
    ${sector('energie')}
    ${sector('crypto')}
    ${sector('liquidites')}
    ${homePlcDash()}
    ${homeImmoDash(by.immobilier)}
    ${homePeaDash()}
    ${homeScnDash()}
    ${homeMpDash()}
    ${homeBdgDash()}
  </div>`;
}

function homeResultatOf(T){
  const R=(T&&T.resultat)||{};
  const pick=(o)=>{
    const v=(o&&o.eur!=null&&Number.isFinite(Number(o.eur)))?Number(o.eur):null;
    return {eur:v,raison:(o&&o.raison)||'',depuis:(o&&o.depuis)||'',jusqu:(o&&o.jusqu)||''};
  };
  return {mois:pick(R.mois),annee:pick(R.annee)};
}
function homeResultatTxt(r){
  if(!r||r.eur==null) return '—';
  const n=r.eur;
  const txt=(n>0?'+':n<0?'−':'')+Math.abs(n).toLocaleString('fr-FR',{minimumFractionDigits:0,maximumFractionDigits:0})+'\u00a0€';
  return `<span class="${n>0?'up':n<0?'down':''}">${txt}</span>`;
}
function homeResultatDate(s){
  const m=/^(\d{4})-(\d{2})-(\d{2})/.exec(String(s||''));
  return m?(m[3]+'/'+m[2]+'/'+m[1]):'';
}
function homeResultatTip(res){
  const part=(nom,r)=>{
    if(r.eur==null) return nom+' : pas encore calculable'+(r.raison?' ('+r.raison+')':'')+'.';
    const d1=homeResultatDate(r.depuis), d2=homeResultatDate(r.jusqu);
    return nom+' : du '+d1+' au '+d2+', variation du patrimoine corrigée des dépôts et retraits.';
  };
  return 'Résultat = variation de la valeur du patrimoine, moins les dépôts et plus les retraits. '+part('Mois',res.mois)+' '+part('Année',res.annee);
}

function homeHeroHTML(P,cards){
  const T=(P&&P.totaux)||{};
  const totU=T.total_usd!=null&&Number.isFinite(Number(T.total_usd))?Number(T.total_usd):null;
  const totE=T.total_eur!=null&&Number.isFinite(Number(T.total_eur))?Number(T.total_eur):null;
  const totTxt=totU!=null?((typeof posAmt==='function')?posAmt(totU,'USD'):homeNum(totU,0)+'\u00a0$'):'—';
  const totEur=totE!=null?((typeof posAmt==='function')?posAmt(totE,'EUR'):homeNum(totE,0)+'\u00a0€'):'';
  const res=homeResultatOf(T);
  const resMois=homeResultatTxt(res.mois);
  const resAnnee=homeResultatTxt(res.annee);
  const inc=homeIncomeAmt(cards);
  const g=homeGlobalNote(cards);
  let noteHtml='<b>—</b><small>/ 250</small>';
  let bar='';
  let noteCol='';
  if(g&&g.total!=null){
    const meta={v2:true,scale:250,total_min:-50,total_max:250,total:g.total};
    const col=(typeof pilotHex==='function')?pilotHex(meta):((typeof pilotBand==='function'&&pilotBand(g.total,meta)||{}).hex)||'#e6c27a';
    noteCol=` style="color:${col}"`;
    noteHtml=`<b style="color:${col}">${g.total}</b><small>/ 250</small>`;
    const span=g.total_max-g.total_min;
    const norm=span>0?(g.total-g.total_min)/span:null;
    bar=homeBarHTML(null,norm);
  }else{
    bar=homeBarHTML(null,null);
  }
  const totTip=(T.entete_detail||'Total en dollars de toutes les positions : le patrimoine retient le solde du compte CFD, pas l\'exposition ; Tesla RSU compris, sans double compte.')+' '+homeFxTip();
  const resTip=homeResultatTip(res);
  const noteTip=g?('Moyenne pondérée des notes APEX déjà publiées des positions détenues ('+g.n+' ligne'+(g.n>1?'s':'')+' notée'+(g.n>1?'s':'')+', échelle −50 à 250). Poids = valeur en dollars ; CFD au prorata du solde officiel du compte, pas de l’exposition. Cash sans note exclu. Vente en attente encore détenue, incluse. Aucune note de titre n’est recalculée.'):'Aucune note de position disponible.';
  return `<div class="card home-hero no-acc no-group" id="homeHero">
    <div class="home-sum">
      <div class="home-sum-k" title="${homeEsc(totTip)}"><span class="l">Patrimoine</span><b class="home-big">${totTxt}</b>${totEur?`<small>${totEur}</small>`:''}</div>
      <div class="home-sum-k home-sum-res" title="${homeEsc(resTip)}"><div><span class="l">Résultat mois</span><b>${resMois}</b></div><div><span class="l">Résultat année</span><b>${resAnnee}</b></div></div>
      <div class="home-sum-k" title="${homeEsc(homeIncomeTip(cards))}"><span class="l">Revenu / an</span><b>${inc}</b></div>
      <div class="home-sum-k home-sum-note" title="${homeEsc(noteTip)}"><span class="l">Note APEX</span><div class="home-note"${noteCol}>${noteHtml}${bar}</div></div>
    </div>
  </div>`;
}
function renderAccueil(el){
  const P=(typeof POS!=='undefined'&&POS)?POS:{positions:[],totaux:{},courtiers:{}};
  const T=P.totaux||{};
  const C=(T.courtiers)||{};
  const act=(P.positions||[]).filter(p=>p.statut==='active'||p.statut==='en_attente');
  const pend=(P.positions||[]).filter(p=>p.statut==='en_attente');
  const held=homeHeldMap(act);
  const nAct=P.n_actives!=null?P.n_actives:act.length;
  /* Le bandeau « Patrimoine et positions » a été retiré le 23/11/2026 :
     le total figure dans l'en-tête du panneau repliable « Mes positions ». */

  const cards=[
    {id:'actions',label:'Actions',short:'Actions',counts:(()=>{const c=homeCount(homeActionScores());c.v2=true;return c;})()},
    {id:'obligations',label:'Obligations',short:'Oblig.',counts:homeCount(homeScoresOf((typeof OB!=='undefined'&&OB.segments)||[]))},
    {id:'metaux',label:'Métaux précieux',short:'Métaux',counts:(()=>{const c=homeCount(homeScoresOf((typeof MT!=='undefined'&&MT.rows)||[]));c.v2=true;c.scale=250;return c;})()},
    {id:'energie',label:'Énergie',short:'Énergie',counts:homeCount(homeScoresOf((typeof T2!=='undefined'&&T2.energie&&T2.energie.assets)||[]))},
    {id:'crypto',label:'Crypto',short:'Crypto',counts:(()=>{const c=homeCount(homeScoresOf((typeof T2!=='undefined'&&T2.crypto&&T2.crypto.fiches&&T2.crypto.fiches.assets)||[]));c.v2=true;return c;})()},
    {id:'liquidites',label:'Liquidités',short:'Liq.',counts:homeCount(homeScoresOf((typeof T2!=='undefined'&&T2.liquidites&&T2.liquidites.fx&&(T2.liquidites.fx.assets||T2.liquidites.fx.pairs))||[]))},
    {id:'immobilier',label:'Immobilier',short:'Immo',counts:homeCount(homeScoresOf([(typeof AV!=='undefined'&&AV.immobilier)||null]))}
  ];
  cards.forEach(c=>{ c.stats=homeSectorStats(act,c.id); });
  cards.sort((a,b)=>{
    const sa=homeApexNorm(a.id),sb=homeApexNorm(b.id);
    if(sa==null&&sb==null) return String(a.label||'').localeCompare(String(b.label||''),'fr');
    if(sa==null) return 1;
    if(sb==null) return -1;
    if(sb!==sa) return sb-sa;
    return String(a.label||'').localeCompare(String(b.label||''),'fr');
  });

  el.innerHTML=`
    ${homeHeroHTML(P,cards)}
    <div class="home-table-scroll">
      <div class="home-table">
        <div class="home-table-h" aria-hidden="true">
          <span>Secteur</span><span>Note APEX</span><span>Détenu</span><span>Latent</span><span>Rdt</span><span>Rdt/an $</span><span>ETF</span><span>Sent.</span><span>AV</span><span>Hype</span><span>Âge</span><span>Drap.</span><span></span>
        </div>
        ${cards.map(homeCard).join('')}
      </div>
    </div>
    ${homeMoreHTML(cards)}`;
}
function homeIncomeFoot(cards){
  let sum=0, any=false, miss=false;
  (cards||[]).forEach(c=>{
    const v=c&&c.stats&&c.stats.incomeUsd;
    if(v!=null&&Number.isFinite(Number(v))){sum+=Number(v); any=true;}
    else if(c&&c.stats&&c.stats.val>0) miss=true;
  });
  const amt=(any)?((typeof posAmt==='function')?posAmt(sum,'USD'):homeNum(sum,0)+'\u00a0$'):'—';
  const tip=homeFxTip()+' Revenu annuel estimé = somme des secteurs dont le Rdt est connu sur toutes les lignes (hors CFD). Les secteurs en « — » ne sont pas interpolés.'+(miss?' Certains secteurs n\'ont pas de Rdt complet.':'');
  return `<div class="home-income-foot" title="${homeEsc(tip)}"><span class="l">Revenu annuel estimé</span><b>${amt}</b></div>`;
}
