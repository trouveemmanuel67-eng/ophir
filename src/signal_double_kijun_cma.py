#!/usr/bin/env python3
"""Signal « double cyan / double violet » APEX Kijun + APEX CMA, en hebdomadaire (01/01/2027).

Reproduit en Python les deux indices de couleur 0-100 affichés sur TradingView :
- APEX Kijun (/workspace/apex-kijun-degrade/apex_kijun_inverse.pine) : Kijun 26 = (plus haut 26 + plus bas 26) / 2,
  lissée EMA 5 ; indice = 50 + 50 × (clôture − Kijun) / Kijun × 100 / 15 %, borné 0-100, lissé EMA 5.
  Lecture à contre-courant : cyan = cours sous la ligne (zone d'achat), violet = cours loin au-dessus (zone de vente).
- APEX CMA (/workspace/invest/pine/apex_consensus_ma_dwm.pine), mode par défaut « Sentiment Actif (Contrarien) » :
  courbe = moyenne pondérée EMA20 D, SMA50 D, SMA200 D, SMA20 W, SMA40 W, SMA200 W, SMA10 M, SMA20 M
  (poids 1 ; 1,5 ; 2 ; 1 ; 2 ; 1 ; 2 ; 1), lissée EMA 5 ; données D/W/M lues sans repainting comme
  request.security(..., lookahead_off) : en historique la valeur de la barre précédente du graphique,
  sur la dernière barre la barre D/W/M précédente confirmée.
  Sentiment = moyenne pondérée RSI 14 (30 %), CCI 20 (25 %), écart cours/CMA normalisé 52 sem. (30 %),
  histogramme MACD normalisé 52 sem. (15 %) ; contraste 50 + (s − 50) × 1,35 ; lissé EMA 5.
Palette commune : 0 cyan, 25 vert, 50 jaune, 75 rouge, 100 violet.
Cyan : indice ≤ 12,5 ; violet : indice ≥ 87,5.
Double cyan = les deux lignes cyan → « Double cyan – ACHAT » ; double violet → « Double violet – VENTE ».
Ce signal ne modifie ni la note APEX ni ses pondérations.

Données : bougies quotidiennes Yahoo Finance (même source que le site), regroupées en semaines
(lundi → dimanche) et en mois. Cache : data/yahoo_cache/signal_daily/ (non versionné).
Sortie : data/signal_double_kijun_cma.json (embarqué dans le site par src/build.py).

Usage : python3 src/signal_double_kijun_cma.py [--sans-fetch]
"""
from __future__ import annotations

import argparse
import datetime as D
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(os.environ.get('APEX_ROOT') or Path(__file__).resolve().parents[1]).resolve()
CACHE = ROOT / 'data' / 'yahoo_cache' / 'signal_daily'
OUT = ROOT / 'data' / 'signal_double_kijun_cma.json'
PARIS = ZoneInfo('Europe/Paris')

CYAN_MAX = 12.5
PURPLE_MIN = 87.5
MIN_WEEKS = 60

ETAT_ACHAT = 'Double cyan – ACHAT'
ETAT_VENTE = 'Double violet – VENTE'
ETAT_NEUTRE = 'Neutre'
ETAT_ND = 'Données insuffisantes'


# ───────────────────────── Univers suivi par le site ─────────────────────────
def universe() -> dict:
    A = json.load(open(ROOT / 'config' / 'actifs.json', encoding='utf-8'))['actifs']
    by_tv = {a['tv']: a for a in A}
    out: dict = {}

    def add(tv, yahoo, nom, typ, src):
        if not tv or not yahoo:
            return
        if tv in out:
            if src not in out[tv]['sources']:
                out[tv]['sources'].append(src)
            return
        out[tv] = dict(tv=tv, yahoo=yahoo, nom=nom or tv, type=typ or '', sources=[src])

    for a in A:
        if a.get('visible') or a.get('univers') == 'positions_seulement':
            add(a['tv'], a.get('yahoo'), a.get('nom'), a.get('type'), 'univers du site')
    add('OANDA:XAUUSD', 'GC=F', 'Or au comptant', 'metal', 'métaux')
    try:
        E = json.load(open(ROOT / 'data' / 'energie.json', encoding='utf-8'))
        for e in E.get('assets') or []:
            add(e.get('tv'), e.get('yahoo') or e.get('sym'), e.get('nom'), 'energie', 'énergie')
    except Exception:
        pass
    try:
        P = json.load(open(ROOT / 'data' / 'positions.json', encoding='utf-8'))
        for p in P.get('positions') or []:
            if p.get('type') == 'cash':
                continue
            tv = p.get('fiche_tv') or p.get('tv_note')
            if not tv or tv == 'pas de note':
                continue
            y = (by_tv.get(tv) or {}).get('yahoo') or tv.split(':')[-1]
            add(tv, y, p.get('fiche_nom') or p.get('nom'), p.get('type'), 'positions')
    except Exception:
        pass
    try:
        X = json.load(open(ROOT / 'data' / 'etf_indices.json', encoding='utf-8'))
        for e in X.get('etfs') or []:
            tv = e.get('tv')
            if tv:
                add(tv, (by_tv.get(tv) or {}).get('yahoo') or tv.split(':')[-1] + '.DE', e.get('nom'), 'etf', 'ETF indices')
    except Exception:
        pass
    try:
        O = json.load(open(ROOT / 'data' / 'obligations.json', encoding='utf-8'))
        for s in O.get('segments') or []:
            tv = s.get('tv')
            if tv:
                add(tv, (by_tv.get(tv) or {}).get('yahoo') or s.get('sym'), s.get('pname') or s.get('nom'), 'etf obligataire', 'obligations')
    except Exception:
        pass
    return out


# ───────────────────────── Données ─────────────────────────
def cache_path(sym: str) -> Path:
    return CACHE / (urllib.parse.quote(sym, safe='') + '_1d.json')


def fetch_daily(sym: str) -> bool:
    url = ('https://query2.finance.yahoo.com/v8/finance/chart/' + urllib.parse.quote(sym, safe='')
           + '?period1=0&period2=' + str(int(time.time()) + 86400) + '&interval=1d&events=div%2Csplits')
    err = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            raw = urllib.request.urlopen(req, timeout=30).read()
            d = json.loads(raw)
            if (d.get('chart') or {}).get('result'):
                CACHE.mkdir(parents=True, exist_ok=True)
                tmp = cache_path(sym).with_suffix('.tmp')
                tmp.write_bytes(raw)
                tmp.replace(cache_path(sym))
                return True
        except Exception as e:  # réseau, 404…
            err = e
        time.sleep(2 + 3 * attempt)
    print('échec Yahoo', sym, repr(err) if err else '', '(cache conservé)' if cache_path(sym).exists() else '')
    return False


def load_daily(sym: str):
    p = cache_path(sym)
    d = json.load(open(p, encoding='utf-8'))
    r = d['chart']['result'][0]
    q = r['indicators']['quote'][0]
    tz = ZoneInfo(r['meta'].get('exchangeTimezoneName') or 'UTC')
    bars = []
    for i, t in enumerate(r['timestamp']):
        o, h, l, c = (q[k][i] for k in ('open', 'high', 'low', 'close'))
        if None in (h, l, c) or h <= 0 or l <= 0:
            continue  # tick Yahoo vide (ex. Brent, barre à 0)
        if h < l:
            h, l = l, h
        h = max(h, c)
        l = min(l, c)
        dt = D.datetime.fromtimestamp(t, tz)
        bars.append(dict(date=dt.date(), o=o if o is not None else c, h=h, l=l, c=c))
    return bars, r['meta'], D.datetime.fromtimestamp(p.stat().st_mtime, PARIS)


def monday(d: D.date) -> D.date:
    return d - D.timedelta(days=d.weekday())


def weekly_from_daily(Dd):
    weeks, order = {}, []
    for b in Dd:
        k = monday(b['date'])
        if k not in weeks:
            weeks[k] = dict(start=k, h=b['h'], l=b['l'], c=b['c'], last=b['date'])
            order.append(k)
        else:
            w = weeks[k]
            w['h'] = max(w['h'], b['h'])
            w['l'] = min(w['l'], b['l'])
            w['c'] = b['c']
            w['last'] = b['date']
    return [weeks[k] for k in order]


def monthly_from_daily(Dd):
    ms, order = {}, []
    for b in Dd:
        k = (b['date'].year, b['date'].month)
        if k not in ms:
            ms[k] = dict(key=k, c=b['c'])
            order.append(k)
        else:
            ms[k]['c'] = b['c']
    return [ms[k] for k in order]


# ───────────────────────── Fonctions Pine ─────────────────────────
def sma(x, n):
    out = [None] * len(x)
    for i in range(n - 1, len(x)):
        win = x[i - n + 1:i + 1]
        if all(v is not None for v in win):
            out[i] = sum(win) / n
    return out


def _recursive(x, n, a):
    out = [None] * len(x)
    prev, buf = None, []
    for i, v in enumerate(x):
        if v is None:
            out[i] = prev
            continue
        if prev is None:
            buf.append(v)
            if len(buf) == n:
                prev = sum(buf) / n
            out[i] = prev
        else:
            prev = a * v + (1 - a) * prev
            out[i] = prev
    return out


def ema(x, n):
    return _recursive(x, n, 2 / (n + 1))


def rma(x, n):
    return _recursive(x, n, 1 / n)


def rsi(c, n=14):
    up = [None] + [max(c[i] - c[i - 1], 0.0) for i in range(1, len(c))]
    dn = [None] + [max(c[i - 1] - c[i], 0.0) for i in range(1, len(c))]
    ru, rd = rma(up, n), rma(dn, n)
    out = []
    for u, d in zip(ru, rd):
        if u is None or d is None:
            out.append(None)
        elif d == 0:
            out.append(100.0)
        elif u == 0:
            out.append(0.0)
        else:
            out.append(100 - 100 / (1 + u / d))
    return out


def cci(src, n=20):
    m = sma(src, n)
    out = [None] * len(src)
    for i in range(n - 1, len(src)):
        if m[i] is None:
            continue
        win = src[i - n + 1:i + 1]
        dev = sum(abs(v - m[i]) for v in win) / n
        out[i] = None if dev == 0 else (src[i] - m[i]) / (0.015 * dev)
    return out


def macd_hist(c, f=12, s=26, g=9):
    ef, es = ema(c, f), ema(c, s)
    m = [None if a is None or b is None else a - b for a, b in zip(ef, es)]
    sig = ema(m, g)
    return [None if a is None or b is None else a - b for a, b in zip(m, sig)]


def clamp(x):
    return None if x is None else max(0.0, min(100.0, x))


def _roll(x, n, f):
    out = [None] * len(x)
    for i in range(n - 1, len(x)):
        win = x[i - n + 1:i + 1]
        if all(v is not None for v in win):
            out[i] = f(win)
    return out


def lowest(x, n):
    return _roll(x, n, min)


def highest(x, n):
    return _roll(x, n, max)


# ───────────────────────── Indices ─────────────────────────
def kijun_series(W, klen=26, smooth=5, crange=15.0, csmooth=5):
    hh = highest([b['h'] for b in W], klen)
    ll = lowest([b['l'] for b in W], klen)
    raw = [None if a is None or b is None else (a + b) / 2 for a, b in zip(hh, ll)]
    kij = ema(raw, smooth) if smooth > 1 else raw
    c = [b['c'] for b in W]
    dist = [None if k is None or k == 0 else (c[i] - k) / k * 100 for i, k in enumerate(kij)]
    tgt = [None if d is None else clamp(50 + 50 * d / crange) for d in dist]
    idx = ema(tgt, csmooth) if csmooth > 1 else tgt
    return kij, idx


def _pack(bars, l1, e1, l2, l3):
    c = [b['c'] for b in bars]
    return dict(m1=ema(c, l1) if e1 else sma(c, l1), m2=sma(c, l2), m3=sma(c, l3) if l3 > 0 else [None] * len(c))


def cma_series(W, Dd, M, smooth=5, sent_smooth=5):
    n = len(W)
    wc = [b['c'] for b in W]
    PD = _pack(Dd, 20, True, 50, 200)
    PW = _pack(W, 20, False, 40, 200)
    PM = _pack(M, 10, False, 20, 0)
    dmap, j = [], -1
    dk = [monday(b['date']) for b in Dd]
    for w in W:
        while j + 1 < len(dk) and dk[j + 1] <= w['start']:
            j += 1
        dmap.append(j)
    mmap, j = [], -1
    mk = [m['key'] for m in M]
    for w in W:
        k = (w['start'].year, w['start'].month)
        while j + 1 < len(mk) and mk[j + 1] <= k:
            j += 1
        mmap.append(j)
    last = n - 1

    def src(mp, i):
        # request.security + lookahead_off : dernière barre = temps réel → barre D/W/M précédente ;
        # historique → valeur de la barre précédente du graphique.
        if i == last:
            return (mp[i] if mp is not None else i) - 1
        if i == 0:
            return -1
        return mp[i - 1] if mp is not None else i - 1

    weights = {'ema20D': 1.0, 'sma50D': 1.5, 'sma200D': 2.0, 'sma20W': 1.0, 'sma40W': 2.0, 'sma200W': 1.0, 'sma10M': 2.0, 'sma20M': 1.0}
    cols = {k: [] for k in weights}
    for i in range(n):
        kd, kw, km = src(dmap, i), src(None, i), src(mmap, i)
        g = lambda P, k, f: P[f][k] if 0 <= k < len(P[f]) else None
        cols['ema20D'].append(g(PD, kd, 'm1')); cols['sma50D'].append(g(PD, kd, 'm2')); cols['sma200D'].append(g(PD, kd, 'm3'))
        cols['sma20W'].append(g(PW, kw, 'm1')); cols['sma40W'].append(g(PW, kw, 'm2')); cols['sma200W'].append(g(PW, kw, 'm3'))
        cols['sma10M'].append(g(PM, km, 'm1')); cols['sma20M'].append(g(PM, km, 'm2'))
    raw = []
    for i in range(n):
        num = den = 0.0
        for k, wt in weights.items():
            v = cols[k][i]
            if v is None or wt <= 0:
                continue
            num += v * wt
            den += wt
        raw.append(num / den if den > 0 else None)
    cma = ema(raw, smooth) if smooth > 1 else raw

    rsi_ch = rsi(wc, 14)
    cci_ch = cci([(b['h'] + b['l'] + b['c']) / 3 for b in W], 20)
    hist = macd_hist(wc)
    dist = [None if cma[i] is None or cma[i] == 0 else (wc[i] - cma[i]) / cma[i] * 100 for i in range(n)]

    def norm(x, ln):
        lo, hi = lowest(x, ln), highest(x, ln)
        out = []
        for i in range(len(x)):
            if x[i] is None or lo[i] is None or hi[i] is None or hi[i] == lo[i]:
                out.append(None)
            else:
                out.append(clamp(100 * (x[i] - lo[i]) / (hi[i] - lo[i])))
        return out

    s_rsi = [None if v is None else clamp((v - 30) / 40 * 100) for v in rsi_ch]
    s_cci = [None if v is None else clamp((v + 150) / 300 * 100) for v in cci_ch]
    s_dist = norm(dist, 52)
    s_macd = norm(hist, 52)
    sent = []
    for i in range(n):
        num = den = 0.0
        for v, wt in ((s_rsi[i], .30), (s_cci[i], .25), (s_dist[i], .30), (s_macd[i], .15)):
            if v is None:
                continue
            num += wt * v
            den += wt
        sr = num / den if den > 0 else None
        sent.append(None if sr is None else clamp(50 + (sr - 50) * 1.35))
    idx = ema(sent, sent_smooth) if sent_smooth > 1 else sent
    return cma, idx


def zone(v):
    if v is None:
        return 'n/d'
    if v <= 12.5:
        return 'cyan'
    if v <= 25:
        return 'cyan-vert'
    if v <= 37.5:
        return 'vert'
    if v <= 50:
        return 'vert-jaune'
    if v <= 62.5:
        return 'jaune'
    if v <= 75:
        return 'orange'
    if v <= 87.5:
        return 'rouge'
    return 'violet'


def etat(k, c):
    if k is None or c is None:
        return ETAT_ND
    if k <= CYAN_MAX and c <= CYAN_MAX:
        return ETAT_ACHAT
    if k >= PURPLE_MIN and c >= PURPLE_MIN:
        return ETAT_VENTE
    return ETAT_NEUTRE


def compute(sym):
    Dd, meta, fetched = load_daily(sym)
    W = weekly_from_daily(Dd)
    M = monthly_from_daily(Dd)
    if len(W) < MIN_WEEKS:
        return dict(ok=False, raison=ETAT_ND, n_semaines=len(W))
    kij, kidx = kijun_series(W)
    cma, cidx = cma_series(W, Dd, M)
    sts = [etat(kidx[i], cidx[i]) for i in range(len(W))]
    i = len(W) - 1
    j = i
    while j > 0 and sts[j - 1] == sts[i] and sts[i] != ETAT_ND:
        j -= 1
    r = lambda v, n=2: None if v is None else round(v, n)
    return dict(
        ok=sts[i] != ETAT_ND,
        etat=sts[i],
        depuis=W[j]['start'].isoformat() if sts[i] != ETAT_ND else None,
        semaine=W[i]['start'].isoformat(),
        derniere_seance=W[i]['last'].isoformat(),
        cours=r(W[i]['c'], 4),
        devise=meta.get('currency'),
        kijun=r(kij[i], 4),
        kijun_indice=r(kidx[i], 1),
        kijun_zone=zone(kidx[i]),
        cma=r(cma[i], 4),
        cma_indice=r(cidx[i], 1),
        cma_zone=zone(cidx[i]),
        n_semaines=len(W),
        telecharge=fetched.strftime('%Y-%m-%d %H:%M'),
    )


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--sans-fetch', action='store_true', help='utilise le cache quotidien sans retélécharger')
    args = ap.parse_args(argv)
    U = universe()
    syms = sorted({v['yahoo'] for v in U.values()})
    if not args.sans_fetch:
        with ThreadPoolExecutor(6) as ex:
            list(ex.map(fetch_daily, syms))
    actifs = {}
    for tv, a in sorted(U.items()):
        rec = dict(tv=tv, yahoo=a['yahoo'], nom=a['nom'], type=a['type'])
        try:
            rec.update(compute(a['yahoo']))
        except Exception as e:
            rec.update(ok=False, etat=ETAT_ND, raison=ETAT_ND, erreur=repr(e)[:120])
        if not rec.get('ok') and 'etat' not in rec:
            rec['etat'] = ETAT_ND
        actifs[tv] = rec
    # alias : symbole nu → tv (seulement si unique), pour les lignes qui n'affichent pas la place
    bare = {}
    for tv in actifs:
        b = tv.split(':')[-1].upper()
        bare.setdefault(b, []).append(tv)
    alias = {b: v[0] for b, v in bare.items() if len(v) == 1}
    alias.update({'BTC': 'BITSTAMP:BTCUSD', 'ETH': 'BITSTAMP:ETHUSD', 'SOL': 'CRYPTO:SOLUSD', 'XAU': 'OANDA:XAUUSD',
                  'XAG': 'OANDA:XAGUSD', 'XPD': 'OANDA:XPDUSD', 'XPT': 'OANDA:XPTUSD'})
    alias = {k: v for k, v in alias.items() if v in actifs}
    # t509 : produits retirés du site (introuvables chez Revolut et XTB) absents du site publié
    try:
        retires = set(json.load(open(ROOT / 'config' / 'retraits_site.json', encoding='utf-8')).get('retires') or {})
    except Exception:
        retires = set()
    for tv in [tv for tv in actifs if tv in retires]:
        del actifs[tv]
    alias = {k: v for k, v in alias.items() if v in actifs}
    counts = {}
    for r in actifs.values():
        counts[r['etat']] = counts.get(r['etat'], 0) + 1
    out = dict(
        generated=D.datetime.now(PARIS).strftime('%Y-%m-%d %H:%M'),
        zone='Europe/Paris',
        unite='hebdomadaire',
        seuils=dict(cyan_max=CYAN_MAX, violet_min=PURPLE_MIN),
        legende=("Signal double cyan / double violet (hebdo) : quand la ligne APEX Kijun et la moyenne mobile APEX CMA sont "
                 "toutes les deux cyan (indice ≤ 12,5), c'est un creux, zone d'achat ; quand les deux sont violettes "
                 "(indice ≥ 87,5), c'est un sommet, zone de vente (souvent une correction plutôt qu'un sommet définitif). "
                 "Couleurs lues à contre-courant : cyan = cours bas, violet = cours haut. Information, pas un ordre."),
        n=len(actifs),
        comptes=counts,
        actifs=actifs,
        alias=alias,
    )
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print('signal double kijun/cma', len(actifs), counts, '→', OUT)


if __name__ == '__main__':
    main()
