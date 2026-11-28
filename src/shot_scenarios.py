"""Onglet SCÉNARIOS : contrôle (390 / 1366 px), erreurs console, débordement, captures."""
import os, sys
from playwright.sync_api import sync_playwright
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))+'/'
URL=sys.argv[1] if len(sys.argv)>1 else 'file://'+ROOT+'index.html'
OUT=sys.argv[2] if len(sys.argv)>2 else ROOT+'captures-mobile/'
ok=True
def chk(c,m):
    global ok; print(('  ✔ ' if c else '  ✘ ')+m); ok&=bool(c)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for w,h,mob,sfx in [(390,844,True,'mobile'),(1366,768,False,'1366')]:
        ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=mob,has_touch=mob,device_scale_factor=2 if mob else 1);pg=ctx.new_page();logs=[]
        pg.on('console',lambda m: logs.append(m.type+': '+m.text) if m.type=='error' else None);pg.on('pageerror',lambda e:logs.append(str(e)))
        pg.goto(URL+'#scenarios',wait_until='networkidle');pg.wait_for_timeout(1200)
        st=pg.evaluate("""()=>{const s=document.querySelector('#pscenarios');return {on:s.classList.contains('on'),kp:s.querySelectorAll('.sc-k').length,blk:s.querySelectorAll('.sc-blk').length,
          chips:[...s.querySelectorAll('.sc-chip')].map(c=>c.textContent.trim()),pos:[...s.querySelectorAll('.sc-pos')].map(e=>e.textContent),
          srcs:s.querySelectorAll('.sc-s').length,over:document.documentElement.scrollWidth>window.innerWidth+1,tab:[...document.querySelectorAll('#nav a')].map(a=>a.textContent.trim()),
          acc:s.querySelector('.sc-wrap').classList.contains('acc')}}""")
        print(w,st)
        chk(st['on'] and st['kp']==10 and st['blk']==5,'onglet rendu : 10 chiffres clés, 5 blocs')
        chk(not st['over'],'pas de débordement horizontal'); chk(not st['acc'],'carte hors accordéon automatique')
        chk(any('$' in x for x in st['pos']),'positions lues (valeurs en $)')
        pg.screenshot(path=f'{OUT}scenarios-{sfx}.png',full_page=False)
        pg.click('.sc-k >> nth=0');pg.wait_for_timeout(200)
        chk(pg.evaluate("!document.querySelector('.sc-kdet').hidden"),'détail du chiffre clé affiché au clic')
        pg.evaluate("document.querySelectorAll('#pscenarios details').forEach(d=>d.open=true)");pg.wait_for_timeout(300)
        chk(not pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"),'pas de débordement (tout ouvert)')
        pg.screenshot(path=f'{OUT}scenarios-deplie-{sfx}.png',full_page=True)
        chk(not logs,'console sans erreur '+str(logs[:3]))
        ctx.close()
    b.close()
print('OK' if ok else 'ECHEC'); sys.exit(0 if ok else 1)
