/* ===== Onglet Chartiste : vagues d'Elliott et psychologie des investisseurs (13/12/2026) ===== */
function chSchema(){
  /* points : départ, 1, 2, 3, 4, 5, A, B, C */
  const P=[[40,300],[130,225],[200,270],[330,95],[400,165],[500,40],[570,150],[640,105],[730,265]];
  const L=['1','2','3','4','5','A','B','C'];
  const S=['quelques acheteurs','la peur revient','la tendance a changé','prises de bénéfices','euphorie','simple pause','piège','capitulation'];
  const gold='#e6c27a', cyan='#00e5ff';
  const seg=(a,b)=>P.slice(a,b).map((p,i)=>(i?'L':'M')+p[0]+' '+p[1]).join(' ');
  const dots=P.slice(1).map((p,i)=>{
    const creux=(i===1||i===3||i===5||i===7); /* 2, 4, B : creux ; C : fin de baisse -> étiquette dessous */
    const ly=creux?p[1]+30:p[1]-36;
    const sy=creux?p[1]+51:p[1]-17;
    const col=i<5?gold:cyan;
    const anchor=i===7?'end':'middle';
    const lx=i===7?p[0]+8:p[0];
    return '<circle cx="'+p[0]+'" cy="'+p[1]+'" r="6" fill="#141414" stroke="'+col+'" stroke-width="2.5"/>'
      +'<text x="'+lx+'" y="'+ly+'" text-anchor="'+anchor+'" class="ch-wl" fill="'+col+'">'+L[i]+'</text>'
      +'<text x="'+lx+'" y="'+sy+'" text-anchor="'+anchor+'" class="ch-ws">'+S[i]+'</text>';
  }).join('');
  return '<svg class="ch-svg" viewBox="0 -24 760 394" role="img" aria-label="Schéma des vagues d\'Elliott : cinq vagues d\'impulsion 1 à 5, puis une correction A-B-C, avec le sentiment de chaque vague">'
    +'<line x1="40" y1="300" x2="740" y2="300" stroke="rgba(255,255,255,.08)"/>'
    +'<path d="'+seg(0,6)+'" fill="none" stroke="'+gold+'" stroke-width="3" stroke-linejoin="round"/>'
    +'<path d="'+seg(5,9)+'" fill="none" stroke="'+cyan+'" stroke-width="3" stroke-linejoin="round" stroke-dasharray="8 5"/>'
    +'<circle cx="40" cy="300" r="4" fill="#bababa"/>'
    +'<text x="40" y="326" text-anchor="middle" class="ch-ws">départ</text>'
    +dots
    +'<text x="270" y="356" text-anchor="middle" class="ch-lg" fill="'+gold+'">Impulsion : vagues 1 à 5</text>'
    +'<text x="630" y="356" text-anchor="middle" class="ch-lg" fill="'+cyan+'">Correction : A-B-C</text>'
    +'</svg>';
}
function renderChartiste(el){
  el.innerHTML='<div class="card ch-wrap no-acc">'
    +'<h2>Chartiste</h2>'
    +'<h3 class="ch-titre">Vagues d\'Elliott et psychologie des investisseurs</h3>'
    +'<p class="ch-p">Ralph Elliott partait du principe que les marchés suivent la psychologie de la foule, qui alterne entre optimisme et pessimisme selon des schémas répétitifs. Chaque vague correspond à une étape de ce sentiment :</p>'
    +'<div class="ch-fig">'+chSchema()+'</div>'
    +'<ul class="ch-list">'
    +'<li><b>Vague 1 :</b> quelques acheteurs y croient, mais la majorité reste pessimiste, et la plupart y voient un simple rebond.</li>'
    +'<li><b>Vague 2 :</b> la peur revient et beaucoup pensent que la baisse reprend, mais le prix ne repasse pas sous le départ.</li>'
    +'<li><b>Vague 3 :</b> la foule comprend que la tendance a changé. C\'est souvent la vague la plus longue et la plus puissante, portée par les bonnes nouvelles et les gros volumes.</li>'
    +'<li><b>Vague 4 :</b> prises de bénéfices et doute, mais sans panique.</li>'
    +'<li><b>Vague 5 :</b> l\'euphorie. Le grand public et les retardataires achètent, souvent sur moins de volume et avec des divergences baissières sur le RSI ou le MACD.</li>'
    +'<li><b>A, B, C :</b> en A, les gens pensent à une simple pause. B est un piège, un rebond qui fait croire que la hausse repart. C est la capitulation, avec la peur et la vente.</li>'
    +'</ul>'
    +'<p class="ch-p">C\'est pour ça que, chez APEX, on croise Elliott avec des indicateurs de sentiment comme le RSI, les divergences et le Fear &amp; Greed : une vague 5 sans euphorie ni divergence est suspecte. À l\'inverse, un C qui finit sur une forte survente et en pleine peur est un bon signal d\'entrée.</p>'
    +'<h3 class="ch-sous">Les deux indicateurs Elliott d\'APEX</h3>'
    +'<ul class="ch-list ch-ind">'
    +'<li><b>« APEX EW » :</b> comptage automatique 5-3-5-3 (ne compte plus dans les notes ni dans les listes depuis le 01/01/2027) ;</li>'
    +'<li><b>« APEX EW Manuel » :</b> 9 points posés à la main, avec vérification des règles d\'Elliott.</li>'
    +'</ul>'
    +'<p class="ch-avert">Outil d\'analyse, pas un conseil d\'investissement.</p>'
    +'</div>';
}
