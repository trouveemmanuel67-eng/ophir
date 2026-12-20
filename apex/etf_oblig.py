"""Note APEX des ETF obligataires (20/12/2026, demande du titulaire : « ce type d'actif ne se note pas comme une action »).

Grille sur 250, sans aucun critère propre aux actions (pas de résultats, PER, croissance, valorisation, RSI, CCI,
sentiment F&G, MM40) :

  1. FONDAMENTAL 100 pts
       Rendement  35 : rendement à maturité (rendement effectif de l'indice de référence du segment), percentile de sa
                       propre histoire ; haut = favorable (même coupon payé moins cher).
       Spread     35 : spread de crédit (OAS) du segment, percentile de sa propre histoire ; large = favorable.
                       Segments d'État (sans risque de crédit) : prime de terme (pente 10 ans − 2 ans) à la place.
       Taux       30 : tendance des taux sur 13 semaines (référence 10 ans, ou 2 ans pour un ETF court) :
                       baisse de 0,50 pt ou plus = 30, hausse de 0,50 pt ou plus = 0, linéaire entre les deux.
  2. FIBONACCI 100 pts : position du cours sur le retracement base → plus haut des corps hebdomadaires (moteur fibo.py,
       identique au site), note −100…+100 ramenée linéairement à 0…100 (0 % = −55 → 22 pts ; 38,2 % → 50 ; 78,6 % → 100).
  3. MACD HEBDO 50 pts (CM_Ult_MacD_MTF, histogramme de MACD 12/26/9) — règle du titulaire :
       entrée à partir de 3 à 4 barres rouges (histogramme < 0), sortie après 3 barres bleues (histogramme > 0).
       ≥ 4 rouges = 50 ; 3 = 42 ; 2 = 20 ; 1 = 10 ; ≥ 3 bleues = 0 (zone de sortie, pas d'entrée) ; 1-2 bleues ou nul = 5.

Donnée de rendement ou de spread introuvable = critère neutre (moitié du maximum), signalé (n.c.), jamais inventé.
Aucun stop, aucune ligne STP. Aucune promesse de rendement : la note mesure une situation, pas un gain futur.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from . import long250 as L
from .score import metaux_band, fmt10

ROOT = Path(__file__).resolve().parents[1]
GRILLE = 'etf_oblig'
GRILLE_DATE = '2026-12-20'
MAX_REND, MAX_SPREAD, MAX_TAUX = 35, 35, 30
MAX_FOND = MAX_REND + MAX_SPREAD + MAX_TAUX  # 100
MAX_FIBO = 100
MAX_MACD = 50
TAUX_BAISSE_FULL = -0.50   # pt sur 13 semaines : en dessous = 30 pts
TAUX_HAUSSE_ZERO = 0.50    # pt sur 13 semaines : au-dessus = 0 pt
FENETRE_TAUX_JOURS = 91
DEPUIS_LONG = '2000-01-01'
MACD_ENTREE_ROUGES = 3
MACD_SORTIE_BLEUES = 3

_F = ROOT / 'data' / 'fond250'
_FRESH = None
_FONDS = None


def _fresh():
    """Dernières observations FRED lues sur les pages publiques (fredgraph.csv étant bloqué en 403 pour les séries ICE)."""
    global _FRESH
    if _FRESH is None:
        p = _F / 'fred_fraiches_20261220.json'
        _FRESH = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    return _FRESH


def _fonds():
    global _FONDS
    if _FONDS is None:
        p = _F / 'etf_oblig_fonds.json'
        _FONDS = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    return _FONDS


def serie(sid):
    """Série FRED stockée + observations plus récentes relevées sur les pages FRED (sans doublon)."""
    base = list(L.fred(sid))
    last = base[-1][0] if base else ''
    extra = []
    for d, v in ((_fresh().get('series') or {}).get(sid) or []):
        try:
            if d > last:
                extra.append((d, float(v)))
        except ValueError:
            pass
    return sorted(base + extra)


def _pct(vals, v):
    if v is None or len(vals) < 20:
        return None
    return round(100 * (sum(1 for x in vals if x < v) + 0.5 * sum(1 for x in vals if x == v)) / len(vals), 1)


def _fmt(x, nd=2):
    return f'{x:.{nd}f}'.replace('.', ',')


def _pts(max_pts, pct):
    return int(round(max_pts * pct / 100.0))


def _join(sa, sb, op):
    """Série dérivée a (op) b : jointure sur la date exacte, sinon sur le mois (une série mensuelle)."""
    da = dict(sa)
    db = dict(sb)
    if len(set(da) & set(db)) > 20:
        keys = sorted(set(da) & set(db))
        return [(k, op(da[k], db[k])) for k in keys]
    mb = {}
    for d, v in sb:
        mb[d[:7]] = v
    out = []
    for d, v in sa:
        if d[:7] in mb:
            out.append((d, op(v, mb[d[:7]])))
    return out


def _avg_series(sids):
    ss = [serie(s) for s in sids]
    m = [{d[:7]: v for d, v in s} for s in ss]
    keys = sorted(set.intersection(*[set(x) for x in m])) if m else []
    return [(k + '-01', round(sum(x[k] for x in m) / len(m), 4)) for k in keys]


def _window(s, depuis=None):
    if not s:
        return [], None
    start = depuis or s[0][0]
    w = [x for x in s if x[0] >= start]
    return w, start


def _src(*sids):
    return L.fred_src(*sids)


def _elem(cid, label, valeur, pct, max_pts, source, date, detail=None, depuis=None, nc_raison=None):
    nc = pct is None
    pts = _pts(max_pts, 50) if nc else _pts(max_pts, pct)
    e = {'id': cid, 'label': label, 'valeur': valeur, 'percentile': pct, 'ok': None if nc else pct >= 50,
         'points': pts, 'max': max_pts, 'nc': nc, 'source': source, 'date': date, 'depuis': depuis}
    if detail:
        e['detail'] = detail
    if nc:
        e['neutre'] = True
        e['raison'] = nc_raison or 'donnée introuvable : critère neutre (moitié du maximum)'
    return e


def critere_rendement(spec, nom):
    """Rendement à maturité de l'indice du segment (rendement effectif ; taux réel pour les indexées inflation)."""
    label = 'Rendement à maturité (indice du segment), percentile de son historique'
    if spec.get('reel'):
        sid = spec['reel']
        s = serie(sid)
        lab = 'rendement réel'
    elif isinstance(spec.get('rdt'), tuple):
        sids = list(spec['rdt'])
        s = _avg_series(sids)
        sid = ' / '.join(sids)
        lab = 'moyenne des rendements longs'
    elif spec.get('rdt'):
        sid = spec['rdt']
        s = serie(sid)
        lab = 'rendement'
    else:
        return _elem('rendement', label, None, None, MAX_REND,
                     "FRED ne publie plus le rendement de l'indice ICE BofA Euro Corporate", None, nc_raison="rendement de l'indice introuvable dans les sources gratuites : neutre")
    if not s:
        return _elem('rendement', label, None, None, MAX_REND, 'série absente', None)
    depuis = s[0][0] if str(sid).startswith('BAML') else DEPUIS_LONG
    w, start = _window(s, depuis)
    d, v = s[-1]
    pct = _pct([x[1] for x in w], v)
    return _elem('rendement', label, f'{_fmt(v)} % ({lab})', pct, MAX_REND,
                 _src(*sid.split(' / ')) if not str(sid).startswith('BAML') else _src(sid) + ' ; dernières valeurs lues sur la page FRED',
                 d, depuis=start)


def critere_spread(spec, nom):
    label = 'Spread de crédit (OAS), percentile de son historique'
    pr = spec['prime']
    kind = pr[0]
    if kind in ('oas', 'oas_long') and pr[1]:
        sid = pr[1]
        s = serie(sid)
        if not s:
            return _elem('spread', label, None, None, MAX_SPREAD, 'série absente', None)
        depuis = s[0][0] if sid.startswith('BAML') else s[0][0]
        w, start = _window(s, depuis)
        d, v = s[-1]
        pct = _pct([x[1] for x in w], v)
        lib = 'spread OAS' if kind == 'oas' else 'spread Baa − Treasury 10 ans'
        return _elem('spread', label.replace('(OAS)', f'({lib})') if kind == 'oas_long' else label,
                     f'{_fmt(v)} pt ({lib})', pct, MAX_SPREAD, _src(sid) + (' ; historique ICE BofA limité à 3 ans sur FRED' if sid.startswith('BAML') else ''), d, depuis=start)
    if kind == 'oas':
        return _elem('spread', label, None, None, MAX_SPREAD,
                     "spread de l'indice euro investment grade introuvable (FRED ne publie plus ICE BofA Euro Corporate)", None,
                     nc_raison='spread introuvable dans les sources gratuites : neutre')
    # États : pas de risque de crédit, prime de terme à la place
    lab2 = 'Prime de terme (pente des taux), percentile de son historique (État sans risque de crédit)'
    if kind == 'pente_us':
        s = _join(serie('DGS10'), serie('DGS2'), lambda a, b: round(a - b, 4))
        src = _src('DGS10', 'DGS2')
        lib = 'pente 10 ans − 2 ans US'
    else:
        ref = pr[1]
        s = _join(serie(ref), serie('ECBDFR'), lambda a, b: round(a - b, 4))
        src = _src(ref, 'ECBDFR')
        lib = '10 ans − taux de dépôt BCE'
    w, start = _window(s, DEPUIS_LONG)
    if not s:
        return _elem('spread', lab2, None, None, MAX_SPREAD, src, None)
    d, v = s[-1]
    pct = _pct([x[1] for x in w], v)
    return _elem('spread', lab2, f'{_fmt(v)} pt ({lib})', pct, MAX_SPREAD, src, d, depuis=start)


def critere_taux(spec, nom):
    usd = spec['ccy'] == 'USD'
    dur = L.court_ou_long(nom)
    if dur == 'longue':
        sid = 'DGS10' if usd else 'IRLTLT01DEM156N'
        lib = 'taux 10 ans ' + ('US' if usd else 'allemand')
    else:
        sid = 'DGS2' if usd else 'ECBDFR'
        lib = 'taux 2 ans US' if usd else 'taux de dépôt BCE'
    s = serie(sid)
    label = f'Tendance des taux sur 13 semaines ({lib}) : baisse = favorable au prix'
    if len(s) < 5:
        return _elem('tendance_taux', label, None, None, MAX_TAUX, _src(sid), None)
    d1, v1 = s[-1]
    cible = (dt.date.fromisoformat(d1) - dt.timedelta(days=FENETRE_TAUX_JOURS)).isoformat()
    ant = [x for x in s if x[0] <= cible]
    if not ant:
        return _elem('tendance_taux', label, None, None, MAX_TAUX, _src(sid), d1)
    d0, v0 = ant[-1]
    delta = round(v1 - v0, 2)
    f = max(0.0, min(1.0, (TAUX_HAUSSE_ZERO - delta) / (TAUX_HAUSSE_ZERO - TAUX_BAISSE_FULL)))
    var = ('+' if delta > 0 else ('−' if delta < 0 else '')) + _fmt(abs(delta))
    e = _elem('tendance_taux', label, f'{_fmt(v0)} % ({d0}) → {_fmt(v1)} % ({d1}), variation {var} pt',
              round(100 * f, 1), MAX_TAUX, _src(sid) + f' ; duration {dur} déduite du nom du fonds ou du segment', d1)
    e['variation_pt'] = delta
    e['ok'] = delta < 0
    return e


def _fibo_pts(r_note):
    return int(round((float(r_note) + 100.0) / 2.0))  # −100…+100 → 0…100 (MAX_FIBO = 100)


def bloc_fibo(o, c, ds, used, tv):
    fib = L.FB.analyse(o, c, ds, adjust_splits=True, sym=used, syms=[used, tv], combine=False)
    if not fib.get('ok'):
        return {'points': 0, 'max': MAX_FIBO, 'nc': True, 'raison': 'retracement impossible à calculer (historique insuffisant)'}, ['Fibonacci']
    pts = _fibo_pts(fib['note'])
    pts = max(0, min(MAX_FIBO, pts))
    return {'points': pts, 'max': MAX_FIBO, 'nc': False, 'r': fib['r'], 'r_pct': round(fib['r'] * 100, 1), 'zone': fib.get('zone'),
            'plus_haut': fib.get('ath'), 'base': fib.get('base'), 'niveaux': fib.get('niveaux'), 'cours': round(c[-1], 4),
            'note_fibo': fib.get('note'), 'cassure': bool(fib.get('broken')),
            'regle': 'base → plus haut des corps hebdo ; 0 % (plus haut) = −55 → 22 pts ; 38,2 % → 50 ; 61,8 % → 90 ; 78,6 % → 100'}, []


def _streak(h, pred):
    n = 0
    for x in reversed(h):
        if x is not None and pred(x):
            n += 1
        else:
            break
    return n


def bloc_macd(h):
    rouges = _streak(h, lambda v: v < 0)
    bleues = _streak(h, lambda v: v > 0)
    pente = None
    if len(h) >= 2 and h[-1] is not None and h[-2] is not None:
        pente = 'remonte' if h[-1] > h[-2] else ('baisse' if h[-1] < h[-2] else 'stable')
    if rouges >= 4:
        pts, zone = 50, 'entrée : 4 barres rouges ou plus'
    elif rouges == 3:
        pts, zone = 42, 'entrée : 3 barres rouges'
    elif rouges == 2:
        pts, zone = 20, 'trop tôt : 2 barres rouges'
    elif rouges == 1:
        pts, zone = 10, 'trop tôt : 1 barre rouge'
    elif bleues >= MACD_SORTIE_BLEUES:
        pts, zone = 0, 'zone de sortie : 3 barres bleues ou plus (pas d’entrée)'
    else:
        pts, zone = 5, 'histogramme positif depuis moins de 3 barres'
    return {'points': pts, 'max': MAX_MACD, 'nc': False, 'barres_rouges': rouges, 'barres_bleues': bleues, 'pente': pente, 'zone': zone,
            'histogramme': None if h[-1] is None else round(float(h[-1]), 4),
            'entree_ok': rouges >= MACD_ENTREE_ROUGES,
            'regle': 'Règle du titulaire : entrée à partir de 3 à 4 barres rouges, sortie après 3 barres bleues (histogramme MACD hebdo CM_Ult_MacD_MTF)'}


def note_etf(seg_key, tv, yahoo, isin, nom):
    """Retourne (rec, nc) : rec au format des notes 250 du site, nc = liste des données manquantes."""
    spec = L.oblig_spec(seg_key, nom)
    E = [critere_rendement(spec, nom), critere_spread(spec, nom), critere_taux(spec, nom)]
    nc = [e['label'] for e in E if e['nc']]
    fond = sum(e['points'] for e in E)
    path, used = L.weekly_path(tv, yahoo)
    fibo, macd, tech, ncf = None, None, None, []
    if path:
        closed, _m, _a = L.load_closed_weekly(path)
        if len(closed) >= 52:
            c = [b['close'] for b in closed]
            o = [b.get('open') if b.get('open') and b['open'] > 0 else None for b in closed]
            ds = [b['date'] for b in closed]
            fibo, ncf = bloc_fibo(o, c, ds, used, tv)
            _m_, _s_, h = L.K.macd_series(c)
            macd = bloc_macd(h)
            tech = {'symbole': used, 'date_cloture': ds[-1], 'close': round(c[-1], 4), 'n': len(c),
                    'detail': {'fibonacci': {'r': fibo.get('r'), 'r_pct': fibo.get('r_pct'), 'palier': None, 'source': 'base → plus haut (corps hebdo)'},
                               'macd': {'barres_rouges': macd['barres_rouges'], 'barres_bleues': macd['barres_bleues']}}}
    if fibo is None:
        fibo = {'points': 0, 'max': MAX_FIBO, 'nc': True, 'raison': 'série hebdomadaire introuvable ou trop courte (< 52 semaines)'}
        ncf = ['Fibonacci (série hebdomadaire introuvable)']
    if macd is None:
        macd = {'points': 0, 'max': MAX_MACD, 'nc': True, 'raison': 'série hebdomadaire introuvable ou trop courte (< 52 semaines)', 'barres_rouges': None, 'barres_bleues': None, 'entree_ok': False}
        ncf.append('MACD hebdo (série hebdomadaire introuvable)')
    nc += ncf
    total = max(0, min(250, int(fond + fibo['points'] + macd['points'])))
    band = metaux_band(total)
    pts = {'Rendement': E[0]['points'], 'Spread': E[1]['points'], 'Tendance taux': E[2]['points'], 'Fibo': fibo['points'], 'MACD': macd['points']}
    texte = (f"Rendement {pts['Rendement']}/{MAX_REND} · Spread {pts['Spread']}/{MAX_SPREAD} · Tendance des taux {pts['Tendance taux']}/{MAX_TAUX} · "
             f"Fibonacci {pts['Fibo']}/{MAX_FIBO} · MACD hebdo {pts['MACD']}/{MAX_MACD}  →  {total} / 250")
    info = (_fonds().get(tv) or {})
    rec = {'note': total, 'display': fmt10(total), 'hex': band['hex'], 'flag': band['flag'], 'band': band['id'], 'pos': total,
           'scale': 250, 'total_max': 250, 'total_min': -50, 'total': total, 'v2': True, 'cap': '', 'grille': GRILLE,
           'grille_date': GRILLE_DATE,
           'decomp': {'texte': texte, 'points': dict(pts, fondamental=fond), 'echelle': 250,
                      'fondamental': {'points': fond, 'max': MAX_FOND, 'elements': E, 'nc': [e['label'] for e in E if e['nc']]},
                      'fibonacci': fibo, 'macd': macd,
                      'technique': tech or {'erreur': 'série hebdomadaire introuvable'},
                      'fonds': info or None,
                      'grille_txt': f'ETF obligataire : fondamental {MAX_FOND} (rendement {MAX_REND} + spread {MAX_SPREAD} + tendance des taux {MAX_TAUX}) + Fibonacci {MAX_FIBO} + MACD hebdo {MAX_MACD} = 250'},
           'fond': fond, 'ligne': texte}
    return rec, nc


def est_note_etf_oblig(rec):
    return isinstance(rec, dict) and rec.get('grille') == GRILLE
