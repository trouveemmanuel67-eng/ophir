"""Signaux d'entrée Meilleures entrées (actions et ETF, obligations comprises).

Un titre n'entre que s'il a au moins un vrai signal : RSI hebdo < 40,
CCI D < 20, retracement de Fibonacci du dernier mouvement ≥ 38,2 %,
ou écart MM40 hebdo ≤ −5 %. Il est exclu s'il est en surachat
(RSI hebdo > 60 ou CCI D > 80). Il doit aussi montrer un premier
signe de retournement (voir evaluate_retournement), pour éviter les
couteaux qui tombent. Les cryptos ne sont pas filtrées.
Les notes ne sont pas recalculées.

Le Fibonacci de la note publiée est un retracement historique
(base → ATH de tout l'historique). Ce n'est pas un signal d'entrée :
il a laissé passer XDGU (r historique 89 % depuis le plus haut 2020,
alors que le dernier mouvement 52 semaines n'est retracé qu'à 30,9 %).
"""
from __future__ import annotations

import sys
from functools import lru_cache

from . import paths
from .weekly_closes import find_weekly_path, yahoo_cands

ROOT = paths.root()
if str(ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src'))

MM40_SEUIL = -5.0
RSI_ENTREE = 40.0
RSI_SURACHAT = 60.0
CCI_ENTREE = 20.0
CCI_SURACHAT = 80.0
FIB_SEUIL = 0.382
# Retournement : CCI 20 classique (échelle ±100, corps hebdo, identique au CCI_S
# de la vue APEX). Les seuils 0 et −100 n'ont pas de sens sur la ligne
# stochastique « CCI D » 0–100 déjà utilisée pour l'entrée et le surachat.
CCI_RETOUR_FENETRE = 8

# Chemins hebdo supplémentaires (ETF obligataires, FX, max Yahoo).
_EXTRA_PATS = [
    str(ROOT / 'data/obligations/w_{enc}.json'),
    str(ROOT / 'data/obligations/yahoo_1wk_{enc}.json'),
    str(ROOT / 'data/fx/yahoo_1wk_{enc}.json'),
    str(ROOT / 'data/liquidites/yahoo_1wk_{enc}.json'),
    str(ROOT / 'data/crypto/yahoo_1wk_{enc}.json'),
    str(ROOT / 'data/fibo_max/{enc}.json'),
]


def is_crypto(tv=None, classe=None, section=None, tab=None, note_rec=None) -> bool:
    sec = str(section or '')
    tab = str(tab or '')
    classe = str(classe or '')
    tvu = str(tv or '').upper()
    cap = str((note_rec or {}).get('cap') or '')
    if classe == 'crypto' or tab == 'crypto' or sec.startswith('Crypto'):
        return True
    if tvu in {'BTC', 'ETH', 'SOL', 'MSTR', 'CRYPTO:SOLUSD', 'CRYPTO:BTCUSD', 'CRYPTO:ETHUSD'}:
        return True
    if 'hype_attente' in cap and tvu in {'BTC', 'ETH', 'SOL', 'MSTR'}:
        return True
    return False


def _fmt(v, nd=1) -> str:
    return f'{float(v):.{nd}f}'.replace('.', ',')


def _as_float(v):
    if v is None or v == '':
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _find_weekly(tv=None, yahoo=None, ticker=None):
    path, sym = find_weekly_path(tv=tv, yahoo=yahoo, ticker=ticker)
    if path:
        return path, sym
    import os
    import urllib.parse
    for s in yahoo_cands(tv, yahoo, ticker):
        enc = urllib.parse.quote(s, safe='')
        for pat in _EXTRA_PATS:
            p = pat.format(sym=s, enc=enc)
            if os.path.exists(p):
                return p, s
    return None, None


@lru_cache(maxsize=512)
def _closed_weekly(path: str):
    from build_apex_achat_v2_pilot import load_closed_weekly
    closed, meta, _bars = load_closed_weekly(path)
    return closed, meta


@lru_cache(maxsize=512)
def fib_dernier_mouvement(path: str):
    """Retracement du dernier mouvement (52 semaines, corps hebdo clôturés)."""
    from fibo import analyse_dernier
    closed, _meta = _closed_weekly(path)
    if not closed or len(closed) < 26:
        return {'ok': False}
    opens = [b.get('open') if (b.get('open') and b['open'] > 0) else None for b in closed]
    closes = [b['close'] for b in closed]
    dates = [b.get('date') for b in closed]
    rec = analyse_dernier(opens, closes, dates)
    rec['path'] = path
    rec['close_date'] = dates[-1] if dates else None
    return rec


def _rsi_cci_mm40_from_weekly(path: str):
    import ind_core as K
    closed, _meta = _closed_weekly(path)
    if not closed or len(closed) < 15:
        return None, None, None
    closes = [b['close'] for b in closed]
    rsi = cci = mm = None
    try:
        series = K.rsi(closes)
        if series and series[-1] is not None:
            rsi = round(float(series[-1]), 1)
    except Exception:
        pass
    try:
        _k, d_s, _raw = K.cci_stochastic_kd(closes)
        if d_s and d_s[-1] is not None:
            cci = round(float(d_s[-1]), 2)
    except Exception:
        pass
    if len(closes) >= 40:
        sma = sum(closes[-40:]) / 40.0
        if sma:
            mm = round((closes[-1] / sma - 1.0) * 100.0, 2)
    return rsi, cci, mm


def _extract_published(note_rec):
    """RSI, CCI D et MM40 déjà publiés dans la note (non recalculés pour la note)."""
    rec = note_rec or {}
    d = rec.get('decomp') if isinstance(rec.get('decomp'), dict) else {}
    tech = d.get('technique') if isinstance(d.get('technique'), dict) else {}
    det = tech.get('detail') if isinstance(tech.get('detail'), dict) else {}
    rsi = None
    if isinstance(det.get('rsi'), dict):
        rsi = _as_float(det['rsi'].get('valeur'))
    cci = None
    if isinstance(det.get('cci'), dict):
        cci = _as_float(det['cci'].get('valeur') if det['cci'].get('valeur') is not None else det['cci'].get('d'))
    if cci is None and isinstance(rec.get('cci'), dict):
        cci = _as_float(rec['cci'].get('valeur') if rec['cci'].get('valeur') is not None else rec['cci'].get('d'))
    mm = d.get('mm40') if isinstance(d.get('mm40'), dict) else {}
    if not mm and isinstance(rec.get('mm40'), dict):
        mm = rec['mm40']
    ep = _as_float(mm.get('ecart_pct'))
    if ep is None and mm.get('ecart') is not None:
        ev = _as_float(mm.get('ecart'))
        if ev is not None:
            ep = ev * 100.0 if abs(ev) <= 2 else ev
    fib = det.get('fibonacci') if isinstance(det.get('fibonacci'), dict) else {}
    hist = _as_float(fib.get('r'))
    if hist is None and fib.get('r_pct') is not None:
        hist = _as_float(fib.get('r_pct'))
        if hist is not None and hist > 1.5:
            hist = hist / 100.0
    return rsi, cci, ep, hist, fib


@lru_cache(maxsize=512)
def _macd_cci20_from_weekly(path: str):
    """MACD 12/26/9 et CCI 20 classique, mêmes bougies hebdo clôturées."""
    import ind_core as K
    closed, _meta = _closed_weekly(path)
    if not closed or len(closed) < 2:
        return None
    closes = [b['close'] for b in closed]
    opens = [b.get('open') if (b.get('open') and b['open'] > 0) else None for b in closed]
    dates = [b.get('date') for b in closed]
    m, sg, h = K.macd_series(closes)
    cci = K.cci20(opens, closes)
    return {'dates': dates, 'macd': m, 'signal': sg, 'hist': h, 'cci20': cci}


def evaluate_retournement(path=None, hook=None) -> dict:
    """Premier signe de retournement, bougies hebdomadaires clôturées.

    Formulation retenue :
    - histogramme MACD 12/26/9 de la dernière semaine clôturée strictement
      supérieur à celui de la semaine précédente ; ou
    - ligne MACD qui repasse au-dessus de sa ligne de signal sur la dernière
      semaine clôturée (semaine précédente : MACD ≤ signal, cette semaine :
      MACD > signal) ; ou
    - CCI 20 hebdo sur les corps (échelle classique ±100, même formule que le
      CCI_S APEX) strictement au-dessus de 0, après être passé ≤ 0 ou ≤ −100
      au cours des 8 dernières semaines clôturées.

    Donnée manquante = pas de signe. Un hook de test (dict ok/signaux ou
    histo_up / macd_x_signal / cci_retour) permet les cas synthétiques.
    """
    out = {
        'ok': False,
        'signaux': [],
        'histo_up': None,
        'macd_x_signal': None,
        'cci20': None,
        'cci20_sous_zero_recent': None,
    }
    if isinstance(hook, dict):
        if hook.get('ok') is True or hook.get('signaux'):
            out['ok'] = True
            out['signaux'] = list(hook.get('signaux') or ['retournement (hook de test)'])
            out['histo_up'] = hook.get('histo_up')
            out['macd_x_signal'] = hook.get('macd_x_signal')
            return out
        # hooks booléens partiels
        if any(k in hook for k in ('histo_up', 'macd_x_signal', 'cci_retour')):
            signaux = []
            if hook.get('histo_up'):
                signaux.append('Histogramme MACD hebdo en hausse')
                out['histo_up'] = True
            if hook.get('macd_x_signal'):
                signaux.append('MACD a repassé au-dessus de sa ligne de signal')
                out['macd_x_signal'] = True
            if hook.get('cci_retour'):
                signaux.append('CCI 20 hebdo revenu au-dessus de 0')
            out['signaux'] = signaux
            out['ok'] = bool(signaux)
            return out

    if not path:
        return out
    series = _macd_cci20_from_weekly(path)
    if not series:
        return out
    h = series['hist']
    m = series['macd']
    sg = series['signal']
    cci = series['cci20']
    signaux = []
    if len(h) >= 2 and h[-1] is not None and h[-2] is not None:
        out['histo_up'] = bool(h[-1] > h[-2])
        if out['histo_up']:
            signaux.append('Histogramme MACD hebdo en hausse')
    if (len(m) >= 2 and m[-1] is not None and m[-2] is not None
            and sg[-1] is not None and sg[-2] is not None):
        out['macd_x_signal'] = bool(m[-2] <= sg[-2] and m[-1] > sg[-1])
        if out['macd_x_signal']:
            signaux.append('MACD a repassé au-dessus de sa ligne de signal')
    if cci and cci[-1] is not None:
        cur = float(cci[-1])
        out['cci20'] = round(cur, 1)
        window = cci[-CCI_RETOUR_FENETRE:]
        sous = any(v is not None and v <= 0 for v in window)
        out['cci20_sous_zero_recent'] = bool(sous)
        if cur > 0 and sous:
            signaux.append('CCI 20 hebdo revenu au-dessus de 0')
    out['signaux'] = signaux
    out['ok'] = bool(signaux)
    return out


def evaluate(note_rec=None, tv=None, yahoo=None, ticker=None, classe=None, section=None, tab=None) -> dict:
    """Évalue les signaux d'entrée. Ne modifie pas la note."""
    out = {
        'ok': False,
        'surachat': False,
        'signaux': [],
        'signaux_retournement': [],
        'retournement_ok': False,
        'rsi': None,
        'cci': None,
        'mm40_pct': None,
        'fib_mvt': None,
        'fib_mvt_pct': None,
        'fib_hist': None,
        'fib_kind': None,
    }
    if is_crypto(tv=tv, classe=classe, section=section, tab=tab, note_rec=note_rec):
        out['ok'] = True
        out['crypto'] = True
        out['retournement_ok'] = True
        return out

    rsi, cci, ep, hist, fib = _extract_published(note_rec)
    # Hook de test : un Fibonacci explicitement typé « dernier mouvement ».
    hook = None
    if isinstance(fib, dict) and fib.get('kind') == 'dernier_mouvement':
        hook = _as_float(fib.get('r'))
        if hook is None and fib.get('r_pct') is not None:
            hook = _as_float(fib['r_pct'])
            if hook is not None and hook > 1.5:
                hook = hook / 100.0

    path, _sym = _find_weekly(tv=tv, yahoo=yahoo, ticker=ticker)
    mvt = fib_dernier_mouvement(path) if path else {'ok': False}
    r_mvt = _as_float(mvt.get('r')) if mvt.get('ok') else hook

    # Si la note n'a pas RSI / CCI / MM40, on les lit sur les mêmes bougies
    # hebdomadaires clôturées (sans changer la note).
    if path and (rsi is None or cci is None or ep is None):
        wrsi, wcci, wmm = _rsi_cci_mm40_from_weekly(path)
        if rsi is None:
            rsi = wrsi
        if cci is None:
            cci = wcci
        if ep is None:
            ep = wmm

    out['rsi'] = rsi
    out['cci'] = cci
    out['mm40_pct'] = ep
    out['fib_hist'] = hist
    out['fib_mvt'] = r_mvt
    if r_mvt is not None:
        out['fib_mvt_pct'] = round(r_mvt * 100.0, 1)
        out['fib_kind'] = 'dernier_mouvement'

    surachat = (rsi is not None and rsi > RSI_SURACHAT) or (cci is not None and cci > CCI_SURACHAT)
    out['surachat'] = bool(surachat)
    if surachat:
        return out

    signaux = []
    if rsi is not None and rsi < RSI_ENTREE:
        signaux.append(f'RSI hebdo {_fmt(rsi)}')
    if cci is not None and cci < CCI_ENTREE:
        signaux.append(f'CCI D {_fmt(cci, 2) if abs(cci) < 10 else _fmt(cci)}')
    if r_mvt is not None and r_mvt >= FIB_SEUIL:
        signaux.append(f'Fibonacci {_fmt(r_mvt * 100.0)} % (dernier mouvement)')
    if ep is not None and ep <= MM40_SEUIL:
        signaux.append(f'MM40 {_fmt(ep)} %')
    out['signaux'] = signaux
    rev_hook = (note_rec or {}).get('retournement') if isinstance(note_rec, dict) else None
    rev = evaluate_retournement(path, hook=rev_hook)
    out['retournement_ok'] = bool(rev.get('ok'))
    out['signaux_retournement'] = list(rev.get('signaux') or [])
    out['histo_up'] = rev.get('histo_up')
    out['macd_x_signal'] = rev.get('macd_x_signal')
    out['cci20'] = rev.get('cci20')
    # Tests synthétiques sans ticker ni fichier hebdo : on n'exige pas le
    # retournement. En production (ticker fourni), donnée manquante = non.
    exiger = bool(path or tv or yahoo or ticker or rev_hook)
    out['ok'] = bool(signaux) and (out['retournement_ok'] if exiger else True)
    return out


def timing_entree_ok(note_rec=None, tv=None, yahoo=None, ticker=None, classe=None, section=None, tab=None) -> bool:
    return bool(evaluate(note_rec, tv, yahoo, ticker, classe, section, tab).get('ok'))
