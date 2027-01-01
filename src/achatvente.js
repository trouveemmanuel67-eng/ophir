/* t614u : sentiment maison par secteur / classe (injecté par build.py). */
const APEX_SENT=/*__SENTDATA__*/null;
/* ===== Compteur ACHAT / VENTE (aiguille en demi-cercle, score −100 … +100) ===== */
const AV=JSON.parse(document.getElementById('data4').textContent);
const AVZ=[[-100,-60,'#ff2d2d','Vente forte'],[-60,-20,'#ff9a1f','Vente'],[-20,20,'#e6c27a','Neutre'],[20,60,'#22c55e','Achat'],[60,100,'#00e5ff','Achat fort']];
const avPos=s=>s==null?50:(Math.max(-100,Math.min(100,s))+100)/2;   // −100 → 0 % (gauche), +100 → 100 % (droite)
const avCol=(s,a=1)=>gcol(avPos(s),a);                   // même dégradé que la barre de sentiment
const APEX10_ROUGE={w1:1,w3:1,w5:1,deb_5:1,new1:1,bear_135:1,a:1,fin_a:1,b:1};
const APEX10_VERTE={fin_2:1,fin_2_conf:1,fin_4:1,fin_4_conf:1,fin_c:1,fin_c_conf:1,c:1,c_mid:1};
const APEX10_BONUS05={fin_2:1,fin_4:1,fin_c:1,c:1,c_mid:1};
const APEX10_BONUS10={fin_2_conf:1,fin_4_conf:1,fin_c_conf:1};
function fmtApex10(n){
  if(n==null||n==='') return '–';
  const x=Math.round(Number(n));
  return String(x);
}
function apex10EllKey(ell){
  if(!ell) return null;
  return (typeof ell==='string')?ell:(ell.key||null);
}
function apex10EllFiable(ell){
  return !!(ell && typeof ell==='object' && (ell.manuel||ell.override||ell.source==='manuel'));
}
function apex10Compute(av,fond,ell,divergence){
  /* t320u / t337u : la note APEX /100 vient du JSON, pas d'un recalcul JS.
     Conservé uniquement comme filet de sécurité, déjà converti sur 100. */
  if(av==null||av==='') return {note:null,display:'–',hex:null,pos:null,cap:'',flag:null};
  const lo=-60,hi=60,x=Math.max(lo,Math.min(hi,Number(av)));
  const timing=(x-lo)/(hi-lo)*100;
  let brut=timing;
  if(fond!=null&&fond!=='') brut=0.5*timing+0.5*Number(fond);
  let n=brut; const cap=[];
  if(fond!=null&&fond!==''&&Number(fond)<40){n=n-20*(40-Number(fond))/40;cap.push('fondamental');}
  const key=apex10EllKey(ell);
  const fiable=apex10EllFiable(ell);
  if(fiable&&key&&APEX10_ROUGE[key]){n=Math.min(n,40);cap.push('elliott');}
  if(fiable){
    if(key&&APEX10_BONUS05[key]){n=n+5;cap.push('bonus');}
    else if(key&&APEX10_BONUS10[key]){n=n+10;cap.push('bonus');}
  }
  n=Math.max(0,Math.min(100,Math.round(n)));
  if(n>=80){
    const avFort=Number(av)>=60;
    const divOk=divergence!=null&&Number(divergence)>0;
    const ellOk=fiable&&key&&APEX10_VERTE[key];
    if(!(avFort&&(divOk||ellOk))){n=75;cap.push('cyan');}
  }
  return {note:n,display:fmtApex10(n),pos:n,hex:(typeof apexHexOf==='function')?apexHexOf(n):null,flag:(typeof apexFlagTV==='function')?apexFlagTV(n):null,cap:cap.join('+')};
}
function apex10Col(a){
  if(!a||a.note==null) return '#8a8a8a';
  if(typeof apexHexOf==='function') return apexHexOf(a.note);
  if(a.hex) return a.hex;
  return (typeof gcol==='function')?gcol(a.pos!=null?a.pos:a.note):'#e6c27a';
}
function apexNoteHTML(a){
  if(a&&(a.v2||a.total_max===280||a.scale===280||a.total_max===250||a.scale===250||a.total_max===270||a.scale===270)&&a.total!=null){
    const col=(typeof pilotHex==='function')?pilotHex(a):(a.hex||'#e6c27a');
    const mx=a.total_max!=null?a.total_max:250;
    return `<div class="apex10 apex10-pilot" style="color:${col}"><b>${a.total}</b><small>/ ${mx}</small></div>`;
  }
  /* t506u : une note qui n'est pas sur 250 n'est plus affichée (– / 250). */
  return `<div class="apex10 apex10-pilot apex10-na" title="Note APEX −50 à 250 non disponible"><b>–</b><small>/ 250</small></div>`;
}
/* Barre fusionnée : une seule barre dégradée, échelle Achat / Vente (−100 → +100) au-dessus, Sentiment (0 → 100) en dessous.
   Curseur blanc = Achat / Vente, curseur gris (rond) = Sentiment. Deux échelles linéaires distinctes sur la même largeur. */
function dualBar(sv,sl,av,al,cls='',compact=false,apex){
  const ap=avPos(av),sp=Math.max(0,Math.min(100,sv)),T=[-60,-20,20,60];
  const bar=`<div class="db ${cls}" role="img" aria-label="Achat / Vente ${sign(av,0)} (${al}) sur −100 à +100 ; sentiment ${fmt(sv,0)} (${sl}) sur 0 à 100">
   ${compact?`<div class="db-tk db-tk1"><i class="db-e0">−100 · Vente</i>${T.map(v=>`<i class="db-t${Math.abs(v)}" style="left:${avPos(v)}%">${v>0?'+':'−'}${Math.abs(v)}</i>`).join('')}<i style="left:50%">0</i><i class="db-e1">Achat · +100</i></div>`
   :`<div class="db-sc db-top"><span>−100 · Vente</span><span>Neutre · 0</span><span>Achat · +100</span></div>
   <div class="db-tk">${T.map(v=>`<i style="left:${avPos(v)}%">${v>0?'+':'−'}${Math.abs(v)}</i>`).join('')}</div>`}
   <div class="db-g"><div class="ind-bar"></div>${T.map(v=>`<i class="av-tick" style="left:${avPos(v)}%"></i>`).join('')}<div class="db-mid"></div>
    <div class="db-cur db-s" style="left:${sp}%;color:${gmir(sp)}" data-p="${sp}" title="Sentiment ${fmt(sv,0)} · ${sl} (couleur du dégradé miroir à cette position)">S</div><div class="db-cur db-a" style="left:${ap}%;color:${gsol(ap)}" data-p="${ap}" title="Achat / Vente ${sign(av,0)} · ${al} (couleur de la barre à cette position)">AV</div></div>
   <div class="db-sc db-bot"><span>0 · Peur extrême</span><span>Neutre</span><span>Euphorie · 100</span></div>
   ${compact?`<div class="db-leg"><span><i class="db-dot db-a" style="color:${gsol(ap)}">AV</i>Achat/Vente <b class="sc-t" style="color:${gsol(ap)}">${sign(av,0)} ${al}</b></span><span><i class="db-dot db-s" style="color:${gmir(sp)}">S</i>Sentiment <b class="sc-t" style="color:${gmir(sp)}">${fmt(sv,0)} ${sl}</b></span></div>`:''}
  </div>`;
  if(apex===undefined) return bar;
  return `<div class="apex-block">${apexNoteHTML(apex)}<div class="apex-rest">${bar}</div></div>`;
}
function avBar(score,mn,mx,avg,cls){   // barre horizontale −100 … +100, même rendu que la jauge de sentiment
  const p=v=>avPos(v)+'%';
  return `<div class="${cls}" role="img" aria-label="Achat / Vente : ${fmt(score,0)} sur une échelle de −100 à +100">
    ${mn!=null?`<div class="ind-range" style="left:${p(mn)};width:${Math.max(.5,avPos(mx)-avPos(mn))}%" title="plage 1 an"></div>`:''}
    <div class="ind-bar"></div>${[-60,-20,20,60].map(v=>`<i class="av-tick" style="left:${p(v)}"></i>`).join('')}
    ${avg!=null?`<div class="ind-avg" style="left:${p(avg)}" title="moyenne 1 an"></div>`:''}
    <div class="ind-cur" style="left:${p(score)};box-shadow:0 0 10px ${avCol(score,.9)}"></div></div>`;
}
let avChart=null;
function renderAchatVente(tabId){
  const box=document.getElementById('av'),g=AV[tabId];
  if(avChart){avChart.destroy();const i=charts.indexOf(avChart);if(i>=0)charts.splice(i,1);avChart=null;}
  if(!g){box.innerHTML='';return;}
  const cmax=Math.max(...g.components.map(c=>Math.abs(c.contrib||0)),1);
  const rows=g.components.map(c=>{const n=c.note;return `<div class="av-c"><div class="av-cl"><span>${c.nom}</span><b style="color:${n==null?'#888':avCol(n)}">${n==null?(c.facultatif?'non comptée':'n.d.'):sign(n,0)}</b></div>
    <div class="av-cb"><div class="av-mid"></div>${n==null?'':`<i style="${n>=0?'left:50%':'right:50%'};width:${Math.abs(n)/2}%;background:${avCol(n)}"></i>`}</div>
    <div class="av-cd">valeur ${c.valeur} · poids ${pw(c.poids)} % · contribution <b>${c.contrib==null?(c.facultatif?'non comptée':'retirée'):sign(c.contrib,1)}</b></div></div>`;}).join('');
  box.innerHTML=`<div class="card av-card"><h2>Achat / Vente</h2>
   <div class="av-sens">${g.sens}</div>
   <div class="av-val"><span style="color:${avCol(g.score)};text-shadow:0 0 14px ${avCol(g.score,.55)}">${sign(g.score,0)}</span><em style="color:${avCol(g.score)}">${g.label}</em></div>
   <div class="ind-date">score de −100 à +100 · au ${dshort(g.date)} (dernière bougie hebdomadaire clôturée)</div>
   ${avBar(g.score,g.min[1],g.max[1],g.avg,'ind-gauge av-gauge')}
   <div class="ind-scale av-scale"><span>−100 · Vente</span><span>Neutre · 0</span><span>Achat · +100</span></div>
   <div class="ind-legend"><i class="lg-avg"></i> moyenne · <i class="lg-rng"></i> plage min–max 1 an · <i class="lg-cur"></i> score actuel</div>
   <div class="ind-stats" style="margin-top:8px"><div><span>Moyenne 12 mois</span><b>${sign(g.avg,0)}</b></div><div><span>Min</span><b>${sign(g.min[1],0)}</b><small>${dshort(g.min[0])}</small></div><div><span>Max</span><b>${sign(g.max[1],0)}</b><small>${dshort(g.max[0])}</small></div></div>
   <div class="ind-spark" style="height:100px"><canvas id="cAv"></canvas></div>
   <div class="ind-sub"><div class="ind-subt">Composantes (note de −100 à +100)</div>${rows}</div>
   ${g.missing.length?`<div class="note">Composante(s) retirée(s) faute de donnée : ${g.missing.join(', ')}. Le score est recalculé sur les autres.</div>`:''}
   <details class="ind-meth"><summary>Méthode</summary><p>${apexPlain(g.method)}</p>
     <p>Score = Σ (poids × note) ÷ Σ (poids des composantes disponibles). Zones : ≤ −60 vente forte · −60 à −20 vente · −20 à +20 neutre · +20 à +60 achat · ≥ +60 achat fort.</p>
     <ul>${g.components.map(c=>`<li><b>${c.nom}</b> (${pw(c.poids)} %) : ${c.regle}</li>`).join('')}</ul>
     <p>Sources : ${g.sources.map(s=>lnk(s[1],s[0])).join(' · ')}. Calcul reproductible avec <code>src/build_achatvente.py</code>.</p></details>

  </div>`;
  const h=g.history;
  avChart=new Chart(document.getElementById('cAv'),{type:'bar',data:{labels:h.map(x=>dshort(x[0])),datasets:[{data:h.map(x=>x[1]),backgroundColor:h.map(x=>avCol(x[1])),borderWidth:0,barPercentage:1,categoryPercentage:.9}]},
    options:{maintainAspectRatio:false,animation:false,plugins:{legend:{display:false},tooltip:{callbacks:{label:c=>' '+sign(c.parsed.y,1)+' · '+(AVZ.find(z=>c.parsed.y<=z[1])||AVZ[4])[3]}}},scales:{x:{ticks:{maxTicksLimit:4,maxRotation:0,font:{size:10}},grid:{display:false}},y:{min:-100,max:100,ticks:{stepSize:50,font:{size:10}}}}}});
  charts.push(avChart);
}

/* Moyenne des notes −50..250 affichées d'une section (bandeau NOTE APEX), t506u */
function labAv(s){
  s=Number(s);
  return s<=-60?'Vente forte':s<=-20?'Vente':s<20?'Neutre':s<60?'Achat':'Achat fort';
}
function labS(v){
  v=Number(v);
  return v<25?'Peur extrême':v<45?'Peur':v<=55?'Neutre':v<=75?'Avidité':'Euphorie';
}
function apex10FromAvg(notes){
  const xs=(notes||[]).map(Number).filter(Number.isFinite);
  if(!xs.length) return null;
  const n=Math.max(-50,Math.min(250,Math.round(xs.reduce((a,b)=>a+b,0)/xs.length)));
  const b=(typeof pilotBand==='function')?pilotBand(n):{hex:'#e6c27a',id:''};
  return {
    v2:true, note:n, total:n, total_min:-50, total_max:250, scale:250, display:String(n), pos:n,
    hex:b.hex, band:b.id, cap:'moyenne', n_moy:xs.length, ok:true,
    detail:'Moyenne des notes −50 à 250 affichées des actifs de la section, arrondie au point.'
  };
}
function meanNum(xs){
  const a=(xs||[]).map(Number).filter(Number.isFinite);
  if(!a.length) return null;
  return a.reduce((x,y)=>x+y,0)/a.length;
}
function assetApexNote(o){
  if(!o) return null;
  const a=o.apex10;
  if(a&&a.note!=null&&a.display!=='–') return Number(a.note);
  return null;
}
function sectionApexItems(tabId){
  const out=[];
  const push=(o,opts)=>{
    if(!o) return;
    let note=assetApexNote(o);
    const av=o.av&&o.av.score!=null&&o.av.score!==''?Number(o.av.score):null;
    let se=null;
    if(o.sent&&o.sent.value!=null&&o.sent.value!=='') se=Number(o.sent.value);
    else if(o.ind&&o.ind.value!=null) se=Number(o.ind.value);
    if(false&&note==null&&opts&&opts.fromAv){ /* t320u : plus de calcul de note côté JS */
      const r=null;
      if(r&&r.note!=null) note=r.note;
    }
    if(note==null) return;
    const a10=o.apex10||{};
    out.push({note,av,sent:se,name:o.nom||o.name||o.code||'',scale:Number(a10.scale!=null?a10.scale:a10.total_max),src:o,apex10:a10});
  };
  if(tabId==='actions'&&typeof SEC!=='undefined') (SEC.sectors||[]).forEach(s=>push(s));
  else if(tabId==='obligations'&&typeof OB!=='undefined') (OB.segments||[]).forEach(s=>push(s));
  else if(tabId==='metaux'&&typeof MT!=='undefined') (MT.rows||[]).forEach(s=>push(s));
  else if(tabId==='energie'&&typeof T2!=='undefined'){
    ((T2.energie&&T2.energie.assets)||[]).forEach(s=>{if(s&&s.ok) push(s);});
  }
  else if(tabId==='crypto'&&typeof T2!=='undefined'){
    const F=T2.crypto&&T2.crypto.fiches;
    const list=(F&&F.assets)||[];
    list.forEach(s=>push(s));
  }
  else if(tabId==='liquidites'&&typeof T2!=='undefined'){
    ((T2.liquidites&&T2.liquidites.fx&&T2.liquidites.fx.assets)||[]).forEach(s=>push(s,{fromAv:true}));
  }
  return out;
}
function bakedSectionApex(tabId){
  if(tabId==='actions'&&typeof SEC!=='undefined'&&SEC.apex10&&SEC.apex10.note!=null) return SEC.apex10;
  if(tabId==='obligations'&&typeof OB!=='undefined'&&OB.apex10&&OB.apex10.note!=null) return OB.apex10;
  if(tabId==='metaux'&&typeof MT!=='undefined'&&MT.apex10&&MT.apex10.note!=null) return MT.apex10;
  if(tabId==='energie'&&typeof T2!=='undefined'&&T2.energie&&T2.energie.apex10&&T2.energie.apex10.note!=null) return T2.energie.apex10;
  if(tabId==='crypto'&&typeof T2!=='undefined'){
    const F=T2.crypto&&T2.crypto.fiches;
    if(F&&F.apex10&&F.apex10.note!=null) return F.apex10;
  }
  if(tabId==='liquidites'){
    const L=(typeof T2!=='undefined'&&T2.liquidites)||{};
    if(L.fx&&L.fx.apex10&&L.fx.apex10.note!=null) return L.fx.apex10;
    if(typeof AV!=='undefined'&&AV.liquidites&&AV.liquidites.apex10&&AV.liquidites.apex10.note!=null) return AV.liquidites.apex10;
  }
  if(tabId==='immobilier'&&typeof AV!=='undefined'&&AV.immobilier&&AV.immobilier.apex10&&AV.immobilier.apex10.note!=null) return AV.immobilier.apex10;
  return null;
}

/* t613u : lecture du bloc fondamental et de la MM40 hebdo, pour la légende des barres. */
const FOND_POINT_KEYS=['fondamental','Fondamental','Fond.','Fond. oblig.','Fond. énergie','Fond. energie','Fond. devise','Fond. épargne','Fond. epargne','Fond. immobilier','Qualité ETC','Qualite ETC','qualite_etc','qualité_etc'];
function _numOrNull(v){
  if(v==null||v==='') return null;
  const n=Number(v);
  return Number.isFinite(n)?n:null;
}
function fondOf(rec){
  if(!rec) return null;
  const dec=rec.decomp||{};
  const blocks=[rec.fond,rec.fondamental,dec.fondamental,dec.fond,dec.qualite_etc,dec.qualite,rec.qualite_etc];
  let points=null,max=null,hasBlock=false,fromQualite=false,absent=false;
  for(const b of blocks){
    if(b==null||b==='') continue;
    if(typeof b==='number'){
      if(Number.isFinite(b)){points=b;hasBlock=true;}
      continue;
    }
    if(typeof b==='object'){
      const hasEls=Array.isArray(b.elements)&&b.elements.length;
      const p=_numOrNull(b.points);
      const m=_numOrNull(b.max);
      if(p==null&&m==null&&!hasEls&&!b.etat) continue;
      hasBlock=true;
      if(p!=null) points=p;
      if(m!=null) max=m;
      if(b===dec.qualite_etc||b===rec.qualite_etc||b===dec.qualite) fromQualite=true;
      if((b.etat==='n.c.'||b.etat==='nc'||b.etat==='absent')&&p==null) absent=true;
      break;
    }
  }
  const pts=rec.points||dec.points||{};
  if(points==null&&pts){
    for(const k of FOND_POINT_KEYS){
      if(!Object.prototype.hasOwnProperty.call(pts,k)) continue;
      const p=_numOrNull(pts[k]);
      if(p==null) continue; /* clé nulle dans un points partagé ≠ bloc fondamental (ex. spots métaux) */
      points=p;
      if(/qualit|etc/i.test(k)) fromQualite=true;
      break;
    }
  }
  if(points==null&&!hasBlock&&!absent) return null;
  if(max==null&&fromQualite) max=45;
  if(max==null){
    for(const b of blocks){
      if(b&&Array.isArray(b.elements)&&b.elements.length){
        const s=b.elements.reduce((a,e)=>a+(e&&e.max!=null?Number(e.max):0),0);
        if(s>0){max=s;break;}
      }
    }
  }
  if(max==null){
    if(pts['Fond. oblig.']!=null||pts['Fond. énergie']!=null||pts['Fond. energie']!=null||pts['Fond. devise']!=null||pts['Fond. épargne']!=null||pts['Fond. epargne']!=null||pts['Fond. immobilier']!=null) max=90;
    else if(fromQualite) max=45;
    else if(rec.fond&&typeof rec.fond==='object'&&rec.fond.max!=null) max=_numOrNull(rec.fond.max);
  }
  if(max==null) max=90;
  if(points==null) return {points:null,max,absent:true};
  return {points,max};
}
function mm40Of(rec){
  if(!rec) return null;
  const dec=rec.decomp||{};
  const b=rec.mm40||dec.mm40;
  const pts=rec.points||dec.points||{};
  let points=null;
  if(typeof b==='number') points=_numOrNull(b);
  else if(b&&typeof b==='object') points=_numOrNull(b.points);
  if(points==null) points=_numOrNull(pts.mm40!=null?pts.mm40:pts['MM40 hebdo']);
  if(points==null&&!b) return null;
  return {points,max:b&&typeof b==='object'?_numOrNull(b.max):null,ecart_pct:b&&typeof b==='object'?b.ecart_pct:null};
}
/* 20/12/2026 : Fusion V2 (bonus +5 par confirmation, max +10) et ATR (information) : lecture dans la note. */
function fusionOf(rec){
  if(!rec) return null;
  const d=rec.decomp||{};
  const f=rec.fusion||d.fusion;
  return (f&&typeof f==='object')?f:null;
}
function atrOf(rec){
  if(!rec) return null;
  const d=rec.decomp||{};
  const a=rec.atr||d.atr;
  return (a&&typeof a==='object'&&a.atr_pct!=null)?a:null;
}
function fusionTip(f){
  const bits=['Fusion V2 : bonus de poids faible, jamais bloquant (+5 par confirmation, maximum +10). Le pilier reste le MACD hebdo : '+f.barres_rouges+' barres rouges (le bonus n’existe qu’à partir de 3).'];
  bits.push('Volume des 3 dernières semaines : '+(f.volume_rel==null?'n.d.':('× '+fmt(f.volume_rel,2)+' sa moyenne'))+' (seuil × 1,2) '+(f.volume_ok?'→ confirmation +5':'→ pas de confirmation'));
  bits.push('Baisse depuis le plus haut 13 semaines : '+(f.baisse_atr==null?'n.d.':(fmt(f.baisse_atr,1)+' ATR'))+' (seuil 3 ATR) '+(f.atr_ok?'→ confirmation +5':'→ pas de confirmation'));
  if(f.applique!=null&&f.bonus&&!f.applique) bits.push('Note plafonnée à 100 / 250 (plafond fonda) : bonus non compté.');
  return bits.join(' · ').replace(/"/g,'&quot;');
}
function fusionPartHTML(rec){
  const f=fusionOf(rec);
  if(!f||!f.pilier) return '';
  const pts=(f.applique!=null)?f.applique:f.bonus;
  const txt=pts>0?('+'+pts):'0';
  return '<span class="pilot-fu" title="'+fusionTip(f)+'">Fusion <b class="sc-t">'+txt+'</b></span>';
}
function atrPaliersTxt(a){
  const ps=(a.paliers||[]).map(function(x){return x.prix==null?'–':fmt(x.prix,x.prix>=100?1:2);});
  return ps.join(' / ');
}
function atrTip(a){
  const bits=['ATR 14 hebdo (information, hors note, pas de stop) : '+fmt(a.atr_pct,1)+' % du cours.'];
  if(a.taille_rel!=null) bits.push('Taille relative × '+fmt(a.taille_rel,2)+' (proportionnelle à 1 / ATR, référence ATR '+fmt(a.reference_pct||8,0)+' %).');
  bits.push('Achat en 3 tranches à cours limité (un tiers chacune) : '+atrPaliersTxt(a)+' (cours, − 1 ATR, − 2 ATR).');
  return bits.join(' ').replace(/"/g,'&quot;');
}
function atrPartHTML(rec, compact){
  const a=atrOf(rec);
  if(!a) return '';
  const sz=(a.taille_rel!=null)?(' · taille × '+fmt(a.taille_rel,2)):'';
  const pal=compact?'':(' · paliers '+atrPaliersTxt(a));
  return '<span class="pilot-atr" title="'+atrTip(a)+'">ATR <b class="sc-t">'+fmt(a.atr_pct,1)+' %</b>'+sz+pal+'</span>';
}
function tauxOf(rec){
  if(!rec) return null;
  const dec=rec.decomp||{};
  const b=rec.taux||dec.taux;
  const pts=rec.points||dec.points||{};
  if(b&&typeof b==='object'){
    const points=_numOrNull(b.points);
    const max=_numOrNull(b.max);
    if(points==null&&!b.etat) return null;
    return {points,max:max!=null?max:75,etat:b.etat,valeur:b.valeur,nom:b.nom,
      min_10y:b.min_10y,max_10y:b.max_10y,min_date:b.min_date,max_date:b.max_date,
      date:b.date,source:b.source,adaptation:b.adaptation,raison:b.raison,url:b.url};
  }
  const p=_numOrNull(pts.Taux!=null?pts.Taux:pts.taux);
  if(p==null) return null;
  return {points:p,max:75};
}
function tauxTip(t){
  if(!t) return '';
  const pts=t.points==null?'–':String(t.points);
  const mx=t.max!=null?t.max:75;
  const bits=['Taux '+pts+'/'+mx];
  if(t.etat==='neutre') bits.push('neutre'+(t.raison?(' : '+t.raison):''));
  else if(t.nom||t.valeur!=null){
    const v=t.valeur!=null?(String(t.valeur).replace('.',',')+' %'):'';
    bits.push((t.nom||'taux')+(v?(' '+v):'')+(t.date?(' au '+t.date):''));
    if(t.min_10y!=null&&t.max_10y!=null){
      bits.push('min 10 ans '+String(t.min_10y).replace('.',',')+' %'+(t.min_date?(' ('+t.min_date+')'):'')+' · max '+String(t.max_10y).replace('.',',')+' %'+(t.max_date?(' ('+t.max_date+')'):''));
    }
  }
  if(t.adaptation) bits.push(t.adaptation);
  if(t.source) bits.push(t.source);
  return bits.join(' · ');
}
function avgFond(recs){
  const xs=(recs||[]).map(fondOf).filter(f=>f&&f.points!=null&&f.max!=null);
  if(!xs.length) return null;
  const maxes=[...new Set(xs.map(f=>f.max))];
  if(maxes.length!==1) return null;
  return {points:Math.round(xs.reduce((a,f)=>a+f.points,0)/xs.length),max:maxes[0],n:xs.length,moyenne:true};
}
function avgMm40(recs){
  const xs=(recs||[]).map(mm40Of).filter(m=>m&&m.points!=null);
  if(!xs.length) return null;
  return {points:Math.round(xs.reduce((a,m)=>a+m.points,0)/xs.length),n:xs.length,moyenne:true};
}
function attachAvgFondMm40(target,kids){
  if(!target) return target;
  const f=avgFond(kids);
  const m=avgMm40(kids);
  if(f){
    target.fond=f;
    target.points=Object.assign({},target.points||{},{fondamental:f.points});
  }
  if(m){
    target.mm40=m;
    target.points=Object.assign({},target.points||{},{mm40:m.points,'MM40 hebdo':m.points});
  }
  return target;
}


function sentZone(v){
  v=Number(v);
  return !Number.isFinite(v)?'–':(v<25?'Peur extrême':v<45?'Peur':v<=55?'Neutre':v<=75?'Avidité':'Euphorie');
}
function sentLookup(cle){
  const S=typeof APEX_SENT!=='undefined'?APEX_SENT:((typeof RG_SENT!=='undefined')?RG_SENT:null);
  if(!S||!cle||cle==='cnn'||cle==='moyenne') return null;
  if(String(cle).indexOf('us:')===0) return (S.secteurs_us||{})[cle.slice(3)]||null;
  if(String(cle).indexOf('eu:')===0) return (S.secteurs_eu||{})[cle.slice(3)]||null;
  return (S.classes||{})[cle]||null;
}
function houseSentOf(rec){
  const rs=rec&&rec.sentiment;
  const ptsOf=o=>{
    if(!o) return null;
    const n=Number(o.points);
    return Number.isFinite(n)?n:null;
  };
  if(rs&&rs.valeur!=null&&rs.cle!=='cnn'&&!rs.repli_cnn){
    return {valeur:Number(rs.valeur),zone:rs.zone||sentZone(rs.valeur),nom:rs.nom||'secteur',cle:rs.cle,points:ptsOf(rs)};
  }
  if(rs&&rs.cle&&rs.cle!=='cnn'){
    const d=sentLookup(rs.cle);
    if(d&&d.value!=null) return {valeur:Number(d.value),zone:d.label||sentZone(d.value),nom:rs.nom||d.court||rs.cle,cle:rs.cle,points:ptsOf(rs)||ptsOf(d)};
  }
  return null;
}
function attachAvgSent(target,kids){
  const xs=(kids||[]).map(k=>houseSentOf(k)||(k&&houseSentOf(k.apex10))).filter(Boolean);
  if(!target||!xs.length) return target;
  const keys=[];
  xs.forEach(s=>{if(s.cle&&keys.indexOf(s.cle)<0)keys.push(s.cle);});
  const val=xs.reduce((a,s)=>a+Number(s.valeur),0)/xs.length;
  const nom=keys.length===1?(xs[0].nom):('moyenne de '+xs.length);
  const ps=xs.map(s=>s.points).filter(p=>p!=null&&Number.isFinite(Number(p))).map(Number);
  let pts=null;
  if(ps.length===xs.length){
    const uniq=[...new Set(ps)];
    pts=uniq.length===1?uniq[0]:Math.round(ps.reduce((a,b)=>a+b,0)/ps.length);
  }
  target.sentiment={cle:keys.length===1?keys[0]:'moyenne',nom:nom,valeur:Math.round(val*10)/10,zone:sentZone(val),points:pts,moyenne:true,n:xs.length,repli_cnn:false};
  return target;
}

function apexV2FromAvg(totals,hypes){
  const xs=(totals||[]).map(Number).filter(Number.isFinite);
  if(!xs.length) return null;
  const n=Math.round(xs.reduce((a,b)=>a+b,0)/xs.length);
  const b=(typeof pilotBand==='function')?pilotBand(n):{hex:'#e6c27a',id:''};
  const hs=(hypes||[]).filter(x=>x!=null&&Number.isFinite(Number(x))).map(Number);
  const h=hs.length?Math.round(hs.reduce((a,c)=>a+c,0)/hs.length):null;
  return {
    v2:true, total:n, total_min:-50, total_max:250, scale:250,
    display:n+' / 250', hex:b.hex, band:b.id, n_moy:xs.length,
    points:{hype:h}, attention:h==null?null:{valeur:null,H:h,n:hs.length},
    ok:true
  };
}
function sectionApexAvg(tabId){
  if(tabId==='actions'&&typeof PILOT!=='undefined'&&PILOT&&PILOT.pilotes){
    const recs=[],hyp=[];
    const kids=[];
    if(typeof SEC!=='undefined') (SEC.sectors||[]).forEach(s=>{
      const p=(typeof pilotOf==='function')?pilotOf(s.sym):null;
      if(p&&p.etf&&p.etf.total!=null){recs.push(p.etf.total);hyp.push(p.etf.points&&p.etf.points.hype);kids.push(p.etf);}
    });
    const apex=apexV2FromAvg(recs,hyp);
    if(apex&&typeof attachAvgFondMm40==='function') attachAvgFondMm40(apex,kids);
    if(apex&&typeof attachAvgSent==='function') attachAvgSent(apex,kids);
    const items=sectionApexItems(tabId);
    const av=meanNum(items.map(x=>x.av));
    const se=meanNum(items.map(x=>x.sent));
    if(apex) return {
      apexV2:apex, apex10:apex,
      av:av==null?null:{score:av,label:labAv(av)},
      sent:se==null?null:{value:se,label:labS(se)},
      n:apex.n_moy
    };
  }
  const items=sectionApexItems(tabId);
  const notes=items.map(x=>x.note).filter(n=>n!=null&&Number.isFinite(n));
  const av=meanNum(items.map(x=>x.av));
  const se=meanNum(items.map(x=>x.sent));
  /* APE-25 : toute section dont les notes sont sur −50..250 affiche une moyenne /250 */
  const all250=items.length>0&&items.every(x=>x.scale===250);
  if((tabId==='metaux'||tabId==='crypto'||all250)&&notes.length){
    const n=Math.round(notes.reduce((a,b)=>a+b,0)/notes.length);
    const metaSc={scale:250,total_max:250,total_min:-50};
    const b=(typeof pilotBand==='function')?pilotBand(n, metaSc):{hex:'#e6c27a',id:''};
    const apex={v2:true, total:n, total_min:-50, total_max:250, scale:250, display:String(n)+' / 250', hex:b.hex, band:b.id, n_moy:notes.length, ok:true, note:n};
    if(tabId==='metaux'&&typeof MT!=='undefined'){
      const atts=[],hyps=[];
      (MT.rows||[]).forEach(r=>{
        const ml=r&&r.mlist||{};
        const items=[ml.head].concat(ml.items||[]).filter(Boolean);
        const spot=items.find(i=>i.kind==='spot')||items.find(i=>((i.apex10||{}).decomp||{}).points&&((i.apex10.decomp.points.attention!=null)||(i.apex10.decomp.points.hype!=null)));
        const P=spot&&spot.apex10&&spot.apex10.decomp&&spot.apex10.decomp.points;
        if(!P) return;
        if(P.attention!=null&&Number.isFinite(Number(P.attention))) atts.push(Number(P.attention));
        if(P.hype!=null&&Number.isFinite(Number(P.hype))) hyps.push(Number(P.hype));
      });
      if(hyps.length||atts.length){
        const h=hyps.length?Math.round(hyps.reduce((a,c)=>a+c,0)/hyps.length):null;
        const att=atts.length?atts.reduce((a,c)=>a+c,0)/atts.length:null;
        apex.points={hype:h};
        apex.attention=att==null?null:{valeur:att,H:h,n:atts.length};
      }
    }
    if(apex&&typeof attachAvgFondMm40==='function') attachAvgFondMm40(apex,items.map(x=>x.apex10||x.src).filter(Boolean));
    if(apex&&typeof attachAvgSent==='function') attachAvgSent(apex,items.map(x=>x.apex10||x.src).filter(Boolean));
    return {
      apexV2:apex, apex10:apex,
      av:av==null?null:{score:av,label:labAv(av)},
      sent:se==null?null:{value:se,label:labS(se)},
      n:notes.length
    };
  }
  const baked=bakedSectionApex(tabId);
  const b250=baked&&(baked.v2||baked.scale===250||baked.total_max===250)?baked:null;
  /* t506u : seules les notes sur 250 comptent ; une moyenne cuite sur 250 (immobilier, placements…) devient la note pilote. */
  const n250=items.filter(x=>x.scale===250).map(x=>x.note).filter(n=>n!=null&&Number.isFinite(n));
  const apex=b250?Object.assign({v2:true,scale:250,total_min:-50,total_max:250,ok:true},b250,{total:b250.total!=null?b250.total:b250.note}):apex10FromAvg(n250);
  if(!apex) return null;
  if(typeof attachAvgFondMm40==='function'){
    const kids=items.map(x=>x.apex10||x.src).filter(Boolean);
    if(kids.length){attachAvgFondMm40(apex,kids);if(typeof attachAvgSent==='function') attachAvgSent(apex,kids);}
    else if(!apex.fond&&!apex.decomp){/* baké : fondOf lira decomp si présent */}
  }
  return {
    apexV2:apex,
    apex10:apex,
    av:av==null?null:{score:av,label:labAv(av)},
    sent:se==null?null:{value:se,label:labS(se)},
    n:b250&&b250.n_moy!=null?b250.n_moy:(b250?1:n250.length)
  };
}
function countryApexAvg(C){
  if(!C) return null;
  const recs=[],hyp=[];
  const kids=[];
  (C.rows||[]).filter(s=>s&&s.covered).forEach(s=>{
    const p=(typeof pSecOf==='function')?pSecOf(C,s):((typeof pilotOf==='function')?pilotOf((C.cc+'_'+(s.key||''))):null);
    if(p&&p.etf&&p.etf.total!=null){recs.push(p.etf.total);hyp.push(p.etf.points&&p.etf.points.hype);kids.push(p.etf);}
  });
  const apex=apexV2FromAvg(recs,hyp);
  if(apex&&typeof attachAvgFondMm40==='function') attachAvgFondMm40(apex,kids);
    if(apex&&typeof attachAvgSent==='function') attachAvgSent(apex,kids);
  const S=(C.rows||[]).filter(s=>s&&s.covered);
  const av=meanNum(S.map(s=>s.av&&s.av.score));
  const se=meanNum(S.map(s=>s.sent&&s.sent.value));
  if(apex) return {
    apexV2:apex, apex10:apex,
    av:av==null?null:{score:av,label:labAv(av)},
    sent:se==null?null:{value:se,label:labS(se)},
    n:apex.n_moy
  };
  const S0=S.filter(s=>s.apex10&&s.apex10.note!=null&&s.apex10.display!=='–');
  const notes=S0.map(s=>Number(s.apex10.note)).filter(Number.isFinite);
  if(!notes.length) return null;
  return {
    apex10:apex10FromAvg(notes),
    av:av==null?null:{score:av,label:labAv(av)},
    sent:se==null?null:{value:se,label:labS(se)},
    n:notes.length
  };
}

/* Tri durable d'une liste d'actifs : note APEX décroissante, à égalité AV décroissant, sans note en bas, ordre actuel sinon. */
function apexNoteOf(o){
  if(!o) return null;
  const a=o.apex10;
  if(a&&a.note!=null&&a.display!=='–') return Number(a.note);
  if(typeof APEX_BARS!=='undefined'&&APEX_BARS.bars){
    const key=o.tv||o.yahoo||o.ticker||o.sym;
    const b=key&&APEX_BARS.bars[key];
    if(b&&b.apex10&&b.apex10.note!=null&&b.apex10.display!=='–') return Number(b.apex10.note);
  }
  if(o.av&&o.av.score!=null&&o.av.apex10&&o.av.apex10.note!=null) return Number(o.av.apex10.note);
  if(false&&o.av&&o.av.score!=null){ /* t320u : la note vient du JSON, pas d'un recalcul JS */
    const r=null;
    if(r&&r.note!=null) return Number(r.note);
  }
  return null;
}
function apexAvOf(o){
  if(!o) return null;
  if(o.av&&o.av.score!=null&&o.av.score!=='') return Number(o.av.score);
  if(typeof APEX_BARS!=='undefined'&&APEX_BARS.bars){
    const key=o.tv||o.yahoo||o.ticker||o.sym;
    const b=key&&APEX_BARS.bars[key];
    if(b&&b.av&&b.av.score!=null) return Number(b.av.score);
  }
  return null;
}
function apexSortByNote(arr){
  const src=arr||[];
  return src.map((item,i)=>({item,i,note:apexNoteOf(item),av:apexAvOf(item)}))
    .sort((a,b)=>{
      const an=a.note!=null&&Number.isFinite(a.note), bn=b.note!=null&&Number.isFinite(b.note);
      if(an!==bn) return an?-1:1;
      if(an&&bn&&a.note!==b.note) return b.note-a.note;
      const aa=a.av!=null&&Number.isFinite(a.av), ba=b.av!=null&&Number.isFinite(b.av);
      if(aa!==ba) return aa?-1:1;
      if(aa&&ba&&a.av!==b.av) return b.av-a.av;
      return a.i-b.i;
    })
    .map(x=>x.item);
}


/* ===== Pilote APEX ACHAT (accumulation de points) : toutes les sections Actions (USA + pays APEX) ===== */
var PILOT=(function(){
  const el=document.getElementById('dataPilot');
  if(!el||!el.textContent||el.textContent.trim()==='null') return null;
  try{const d=JSON.parse(el.textContent);return (d&&(d.pilot||d.by_tv))?d:null;}catch(e){return null;}
})();
function isApexV2Tv(tv){
  if(!tv) return false;
  if(PILOT&&PILOT.by_tv&&PILOT.by_tv[tv]) return true;
  if(typeof FOND!=='undefined'&&FOND&&FOND.sectors){
    for(const k of Object.keys(FOND.sectors)){
      const s=FOND.sectors[k]||{};
      if((s.etf&&s.etf.tv)===tv) return true;
      if((s.top||[]).some(r=>r&&r.tv===tv)) return true;
    }
  }
  if(typeof PAYS!=='undefined'&&PAYS&&PAYS.countries){
    for(const C of PAYS.countries){
      for(const s of (C.rows||[])){
        if(s&&s.tv===tv) return true;
        const top=((s.fond||{}).top)||[];
        if(top.some(r=>r&&r.tv===tv)) return true;
      }
    }
  }
  return false;
}
function isActionSector(sym){
  if(!sym) return false;
  if(typeof isPilotSector==='function'&&isPilotSector(sym)) return true;
  if(typeof FOND!=='undefined'&&FOND&&FOND.sectors&&FOND.sectors[sym]) return true;
  return false;
}
function v2Placeholder(){
  return `<div class="apex-block apex-block-pilot apex-block-line"><div class="apex10 apex10-pilot apex10-na"><b>–</b><small>/ 250</small></div></div>`;
}
function isPilotSector(sym){
  if(!PILOT||!sym) return false;
  if(PILOT.secteur_sym===sym) return true;
  if(PILOT.pilotes&&PILOT.pilotes[sym]) return true;
  const list=PILOT.secteurs_pilotes;
  return !!(list&&list.indexOf&&list.indexOf(sym)>=0);
}
function pilotOf(sym){
  if(!PILOT||!sym) return null;
  if(PILOT.pilotes&&PILOT.pilotes[sym]) return PILOT.pilotes[sym];
  if(PILOT.secteur_sym===sym) return PILOT;
  return null;
}
function pilotRec(tv){
  if(!tv||!PILOT) return null;
  if(PILOT.by_tv&&PILOT.by_tv[tv]) return PILOT.by_tv[tv];
  const map=PILOT.pilotes||{};
  for(const k of Object.keys(map)){
    const p=map[k];
    if(p&&p.by_tv&&p.by_tv[tv]) return p.by_tv[tv];
  }
  return null;
}
function pilotScale(){
  const mn=(PILOT&&PILOT.scale&&PILOT.scale.min!=null)?PILOT.scale.min:-50;
  const mx=(PILOT&&PILOT.scale&&PILOT.scale.max!=null)?PILOT.scale.max:250;
  return {min:mn,max:mx};
}
/* APE-25 : échelle unique −50..250 : violet <10, rouge 10–69, orange 70–129, vert 130–189, cyan ≥190 */
const PILOT_BANDS=[
  {id:'violet',de:-50,a:10,hex:'#9d54ff'},
  {id:'rouge',de:10,a:70,hex:'#ff2d2d'},
  {id:'orange',de:70,a:130,hex:'#ff8c1a'},
  {id:'vert',de:130,a:190,hex:'#22c55e'},
  {id:'cyan',de:190,a:251,hex:'#00e5ff'}
];
/* Même échelle −50 à 250 pour toutes les classes (APE-25). */
const PILOT_BANDS_250=[
  {id:'violet',de:-50,a:10,hex:'#9d54ff'},
  {id:'rouge',de:10,a:70,hex:'#ff2d2d'},
  {id:'orange',de:70,a:130,hex:'#ff8c1a'},
  {id:'vert',de:130,a:190,hex:'#22c55e'},
  {id:'cyan',de:190,a:251,hex:'#00e5ff'}
];
function recIsScale250(rec){
  if(!rec||typeof rec!=='object') return false;
  const mx=rec.total_max!=null?Number(rec.total_max):(rec.scale!=null?Number(rec.scale):null);
  return mx===250;
}
function recScale(rec){
  if(recIsScale250(rec)) return {min:-50,max:250,bands:PILOT_BANDS_250,ticks:[-50,10,70,130,190,250]};
  const {min:mn,max:mx}=pilotScale();
  return {min:mn,max:mx,bands:PILOT_BANDS,ticks:[-50,10,70,130,190,250]};
}
function pilotBand(total, rec){
  const t=Number(total);
  if(!Number.isFinite(t)) return {id:'',hex:'#8a8a8a'};
  const sc=recScale(rec);
  const bands=sc.bands;
  const last=bands[bands.length-1];
  if(t>=last.de && (last.id==='cyan')) return last;
  if(t<bands[0].de) return bands[0];
  return bands.find(b=>t>=b.de&&t<b.a)||last;
}
function pilotPos(total, rec){
  const {min:mn,max:mx}=rec?recScale(rec):pilotScale();
  const t=Number(total);
  if(!Number.isFinite(t)) return 50;
  return Math.max(0,Math.min(100,(t-mn)/(mx-mn)*100));
}
function pilotHex(rec){return pilotBand(rec&&rec.total, rec).hex;}
function pilotNoteHTML(rec){
  if(!rec||rec.total==null) return '';
  const mx=rec.total_max!=null?rec.total_max:pilotScale().max;
  return `<div class="apex10 apex10-pilot" style="color:${pilotHex(rec)}"><b>${rec.total}</b><small>/ ${mx}</small></div>`;
}
function pilotBrk(rec){
  if(!rec||!rec.ligne) return '';
  return `<div class="pilot-brk">${rec.ligne}</div>`;
}
function pilotLegJoin(parts){
  const xs=(parts||[]).filter(Boolean);
  return xs.map((html,i)=>{
    if(!i) return html;
    // le séparateur · reste collé à l'élément suivant (pas de point orphelin au retour à la ligne)
    return html.replace(/^<span /,'<span data-psep="1" ');
  }).join('');
}
function dualBarPilot(rec, compact){
  /* Sentiment maison du secteur ou de la classe ; pas de repli CNN */
  const rs=houseSentOf(rec);
  const fg=rs?{value:rs.valeur,label:rs.zone||sentZone(rs.valeur)}:{};
  const sNom=rs?('Sentiment '+(rs.nom||'secteur')):'Sentiment';
  const total=rec&&rec.total!=null?rec.total:null;
  const sc=recScale(rec);
  const mn=sc.min, mx=sc.max, ticks=sc.ticks;
  const ap=pilotPos(total, rec);
  const sv=Number(fg.value);
  const sp=Number.isFinite(sv)?Math.max(0,Math.min(100,sv)):null;
  const pos=v=>((v-mn)/(mx-mn))*100;
  const hex=pilotHex(rec);
  const sl=rs?(fg.label||sentZone(rs.valeur)):'';
  const scol=sp!=null?gmir(sp):'#888';
  const tickHTML=ticks.map((v,i)=>{
    const edge=i===0?' db-e0':(i===ticks.length-1?' db-e1':'');
    const left=i===ticks.length-1?'':` style="left:${pos(v)}%"`;
    const lab=v<0?('−'+Math.abs(v)):String(v);
    return `<i class="${edge.trim()}"${left}>${lab}</i>`;
  }).join('');
  /* Même dégradé et traits de repère que les sections non pilotes ; une seule barre, deux curseurs. */
  const bandTicks=[20,40,60,80].map(p=>`<i class="av-tick" style="left:${p}%"></i>`).join('');
  /* H = attention / hype (échelle du bas, à contre-courant) : apport round((50 − attention) × 0,54), de −27 à +27 */
  const att=(rec&&rec.attention)||null;
  const hv=(rec&&rec.points&&rec.points.hype!=null&&Number.isFinite(Number(rec.points.hype)))?Number(rec.points.hype):null;
  const av_=(att&&att.valeur!=null&&Number.isFinite(Number(att.valeur)))?Number(att.valeur):null;
  const hp=av_!=null?Math.max(0,Math.min(100,av_)):(hv!=null?Math.max(0,Math.min(100,50-hv/0.54)):null);
  const hcol=hp!=null?gmir(hp):'#888';
  const hTxt=hv==null?'–':((hv>0?'+':'')+hv);
  const hAtt=av_!=null?'attention '+fmt(av_,0):(hv!=null&&att&&att.n?'moy. '+att.n+(att.moyenne_de?' actions':' sections'):'');
  const hTip=hv==null?'H = attention / hype : donnée absente (H compté 0)':('H = hype, attention '+(av_!=null?fmt(av_,1):'(moyenne des actions affichées)')+' → apport '+hTxt+' (à contre-courant)');
  const totTxt=total==null?'–':String(total);
  const fgTxt=Number.isFinite(sv)?fmt(sv,1):'–';
  const sPts=(rs&&rs.points!=null&&Number.isFinite(Number(rs.points)))?Number(rs.points):null;
  const sPtsTxt=sPts==null?'':(' '+((sPts>0?'+':'')+String(sPts)).replace('-','−'));
  const fd=(typeof fondOf==='function')?fondOf(rec):(rec&&rec.fond)||null;
  const fcol='#e8c36a';
  const fTxt=fd?(fd.points==null?'–':(String(Math.round(fd.points))+'/'+(fd.max!=null?fd.max:'90'))):'';
  const fp=(fd&&fd.points!=null&&fd.max)?Math.max(0,Math.min(100,(Number(fd.points)/Number(fd.max))*100)):null;
  const fTip=fd?('F = fondamental '+(fd.points==null?'non calculé':(fTxt+(fd.moyenne?' · moyenne des titres du bloc':'')))):'';
  const fPart=fd?`<span class="pilot-f" title="${fTip}"><i class="db-dot db-f" style="color:${fcol}">F</i>Fondamental <b class="sc-t" style="color:${fcol}">${fTxt}</b></span>`:'';
  const mm=(typeof mm40Of==='function')?mm40Of(rec):(rec&&rec.mm40)||null;
  const mmTxt=mm?(mm.points==null?'–':((mm.points>0?'+':'')+String(mm.points))):'';
  const mmTip=mm?('MM40 hebdo '+(mm.points==null?'donnée absente':(mmTxt+(mm.ecart_pct!=null?(' · écart '+((mm.ecart_pct>0?'+': '')+fmt(mm.ecart_pct,1)+' %')):'')))):'';
  const mmPart=mm?`<span class="pilot-mm" title="${mmTip}">MM40 hebdo <b class="sc-t">${mmTxt}</b></span>`:'';
  const tx=(typeof tauxOf==='function')?tauxOf(rec):((rec&&rec.decomp&&rec.decomp.taux)||null);
  const tTxt=tx?(tx.points==null?'–':(String(tx.points)+'/'+(tx.max!=null?tx.max:75)+(tx.etat==='neutre'?' neutre':''))):'';
  const tTip=tx?((typeof tauxTip==='function'?tauxTip(tx):('Taux '+tTxt))):'';
  const tPart=tx?`<span class="pilot-tx" title="${String(tTip).replace(/"/g,'&quot;')}"><i class="db-dot db-t">T</i>Taux <b class="sc-t">${tTxt}</b></span>`:'';
  const avPart=`<span class="pilot-av"><i class="db-dot db-a" style="color:${hex}">AV</i>Total <b class="sc-t" style="color:${hex}">${totTxt}/${mx}</b></span>`;
  const sPart=rs?`<span class="pilot-s"><i class="db-dot db-s" style="color:${scol}">S</i>${sNom} <b class="sc-t" style="color:${scol}">${fgTxt} ${sl}${sPtsTxt}</b></span>`:`<span class="pilot-s"><i class="db-dot db-s" style="color:#888">S</i>Sentiment <b class="sc-t" style="color:#888">–</b></span>`;
  const hPart=`<span class="pilot-h" title="${hTip}"><i class="db-dot db-h" style="color:${hcol}">H</i>Hype <b class="sc-t" style="color:${hcol}">${hTxt}${hAtt?` <small>(${hAtt})</small>`:''}</b></span>`;
  const brkPart=(rec&&rec.ligne)?`<span class="pilot-brk">${rec.ligne}</span>`:'';
  const legParts=[avPart,tPart,fPart,sPart,hPart,mmPart,fusionPartHTML(rec),atrPartHTML(rec,compact),brkPart];
  const bar=`<div class="db db-pilot ${compact?'db-sm':''}" role="img" aria-label="Score APEX ${totTxt} sur ${mn} à ${mx} ; ${rs?('Sentiment '+(rs.nom||'')):'Sentiment'} ${fgTxt} (${sl})${sPtsTxt} sur 0 à 100 ; H hype ${hTxt}${fd?' ; F fondamental '+fTxt:''}${mm?' ; MM40 hebdo '+mmTxt:''}">
   <div class="db-tk db-tk1">${tickHTML}</div>
   <div class="db-g"><div class="ind-bar"></div>${bandTicks}
    ${sp!=null?`<div class="db-cur db-s" style="left:${sp}%;color:${scol}" data-p="${sp}" title="S = ${rs?('Sentiment '+(rs.nom||'')):'Sentiment'} ${fgTxt} · ${sl}">S</div>`:''}
    ${total!=null?`<div class="db-cur db-a" style="left:${ap}%;color:${hex}" data-p="${ap.toFixed(1)}" title="AV = score APEX ${totTxt} / ${mx}">AV</div>`:''}
    ${hp!=null?`<div class="db-cur db-h" style="left:${hp}%;color:${hcol}" data-p="${hp.toFixed(1)}" title="${hTip}">H</div>`:''}
    ${fp!=null?`<div class="db-cur db-f" style="left:${fp}%;color:${fcol}" data-p="${fp.toFixed(1)}" title="${fTip}">F</div>`:''}
   </div>
   <div class="db-leg pilot-leg">${pilotLegJoin(legParts)}</div>
  </div>`;
  return `<div class="apex-block apex-block-pilot apex-block-line${compact?' is-compact':''}">${pilotNoteHTML(rec)}<div class="apex-rest">${bar}</div></div>`;
}
/* t506u : l'ancienne barre /100 n'existe plus. Une note sur 250 passe par la barre pilote ; sinon « – / 250 ». */
function apex100NoteHTML(rec){
  const r=(rec&&(rec.scale===250||rec.total_max===250||rec.v2)&&typeof apex250Rec==='function')?apex250Rec(rec):null;
  if(r) return pilotNoteHTML(r);
  return `<div class="apex10 apex10-pilot apex10-na"><b>–</b><small>/ 250</small></div>`;
}
function dualBarApex100(rec,sent,av,compact){
  const r=(rec&&(rec.scale===250||rec.total_max===250||rec.v2)&&typeof apex250Rec==='function')?apex250Rec(rec):null;
  if(r&&typeof dualBarPilot==='function') return dualBarPilot(r, compact);
  return v2Placeholder();
}

