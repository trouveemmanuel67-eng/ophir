"""Fusion V2 (bonus de poids faible) et ATR (aide à la taille et aux paliers d'achat), 20/12/2026.

Origine : laboratoire /workspace/invest/lab-indicateurs-20261220 (backtest 2000-2026, 145 actifs, ~6 150 signaux « 3e barre rouge »).

* Fusion V2 : le pilier reste le MACD hebdo 12/26/9 (règle du titulaire, inchangée : entrée à partir de 3-4 barres rouges,
  sortie jamais avant 3 barres bleues). Deux confirmations, chacune +5 points sur 250, jamais bloquantes :
    1. volume des 3 dernières semaines >= 1,2 x sa moyenne des 26 semaines précédentes (baisse avec beaucoup d'échanges) ;
    2. baisse depuis le plus haut des 13 dernières semaines >= 3 ATR hebdo (baisse déjà bien étendue).
  Le bonus n'existe que si le pilier est rempli (>= 3 barres rouges). Maximum +10.
* ATR : information seulement (jamais dans la note) : ATR 14 hebdo en % du cours, taille relative proportionnelle à 1/ATR
  et trois paliers d'achat à cours limité : cours, cours - 1 ATR, cours - 2 ATR (un tiers chacun). Ce ne sont pas des stops.
* MACD quotidien et force relative : testés, aucun apport -> ni dans la note ni ici.
Aucune promesse de rendement : ce sont des moyennes passées, avec biais de survie et de sélection.
"""
from __future__ import annotations

BONUS_PAR_CONFIRMATION = 5
SEUIL_BARRES_ROUGES = 3
SEUIL_VOLUME = 1.2        # volume 3 sem. / moyenne des 26 sem. précédentes
SEUIL_ATR = 3.0           # baisse depuis le plus haut 13 sem., en ATR
ATR_LONGUEUR = 14
ATR_REFERENCE_PCT = 8.0   # ATR hebdo de référence (en % du cours) pour la taille relative 1.0
TAILLE_MIN, TAILLE_MAX = 0.25, 2.0
MIN_SEMAINES = 60


def _ema(vals, n):
    k = 2.0 / (n + 1)
    out, e = [], None
    for x in vals:
        e = x if e is None else x * k + e * (1 - k)
        out.append(e)
    return out


def macd_hist(closes, fast=12, slow=26, sig=9):
    """Histogramme MACD 12/26/9 (mêmes EMA que le reste du moteur : première valeur en graine)."""
    e1, e2 = _ema(closes, fast), _ema(closes, slow)
    m = [a - b for a, b in zip(e1, e2)]
    s = _ema(m, sig)
    return [a - b for a, b in zip(m, s)]


def serie_barres(hist):
    """(barres rouges consécutives, barres bleues consécutives) à la fin. Rouge = histogramme < 0, bleue = > 0 (comme la note APEX)."""
    rouges = bleues = 0
    for h in reversed(hist):
        if h < 0 and bleues == 0:
            rouges += 1
        elif h > 0 and rouges == 0:
            bleues += 1
        else:
            break
    return rouges, bleues


def atr_hebdo(bars, n=ATR_LONGUEUR):
    """ATR simple (moyenne des n dernières vraies amplitudes) ; None si pas assez de barres."""
    if len(bars) < n + 1:
        return None
    trs = []
    for i in range(len(bars) - n, len(bars)):
        h, l, pc = bars[i]['high'], bars[i]['low'], bars[i - 1]['close']
        if h is None or l is None or pc is None:
            return None
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    return sum(trs) / n


def volume_relatif(bars):
    """Moyenne du volume des 3 dernières semaines / moyenne des 26 semaines précédentes. None si volume absent ou insuffisant."""
    vols = [b.get('volume') for b in bars]
    last3 = vols[-3:]
    prev = [v for v in vols[-29:-3] if v]
    if len(last3) < 3 or any(not v for v in last3) or len(prev) < 20:
        return None
    return (sum(last3) / 3.0) / (sum(prev) / len(prev))


def analyser(bars):
    """bars : barres hebdo CLÔTURÉES (dicts open/high/low/close/volume/date), de la plus ancienne à la plus récente.
    Retourne {'fusion': {...}, 'atr': {...}} ou None si l'historique est insuffisant."""
    bars = [b for b in bars if b.get('close') and b['close'] > 0 and b.get('high') is not None and b.get('low') is not None]
    if len(bars) < MIN_SEMAINES:
        return None
    closes = [float(b['close']) for b in bars]
    hist = macd_hist(closes)
    rouges, bleues = serie_barres(hist)
    a = atr_hebdo(bars)
    c = closes[-1]
    out = {}
    pilier = rouges >= SEUIL_BARRES_ROUGES
    vrel = volume_relatif(bars)
    ext = None
    if a:
        plus_haut = max(float(b['high']) for b in bars[-13:])
        ext = (plus_haut - c) / a
    vol_ok = bool(pilier and vrel is not None and vrel >= SEUIL_VOLUME)
    atr_ok = bool(pilier and ext is not None and ext >= SEUIL_ATR)
    conf = int(vol_ok) + int(atr_ok)
    bonus = BONUS_PAR_CONFIRMATION * conf
    morceaux = []
    if vol_ok:
        morceaux.append('volume fort')
    if atr_ok:
        morceaux.append('baisse étendue')
    out['fusion'] = {
        'regle': 'Fusion V2 (20/12/2026)',
        'date': str(bars[-1].get('date') or ''),
        'barres_rouges': rouges, 'barres_bleues': bleues, 'pilier': pilier,
        'volume_rel': None if vrel is None else round(vrel, 2), 'volume_ok': vol_ok,
        'baisse_atr': None if ext is None else round(ext, 2), 'atr_ok': atr_ok,
        'confirmations': conf, 'bonus': bonus,
        'resume': ('+%d (%s)' % (bonus, ' + '.join(morceaux))) if bonus else ('0 (%s)' % ('pilier rempli, aucune confirmation' if pilier else 'moins de 3 barres rouges')),
    }
    if a:
        pct = 100.0 * a / c
        taille = max(TAILLE_MIN, min(TAILLE_MAX, ATR_REFERENCE_PCT / pct)) if pct > 0 else None
        def px(k):
            p = c - k * a
            return round(p, 4) if p > 0 else None
        out['atr'] = {
            'regle': 'ATR 14 hebdo (information, hors note)',
            'date': str(bars[-1].get('date') or ''),
            'cours': round(c, 4), 'atr': round(a, 4), 'atr_pct': round(pct, 2),
            'taille_rel': None if taille is None else round(taille, 2), 'reference_pct': ATR_REFERENCE_PCT,
            'paliers': [{'rang': 1, 'prix': round(c, 4), 'part': '1/3', 'ecart_atr': 0},
                        {'rang': 2, 'prix': px(1), 'part': '1/3', 'ecart_atr': -1},
                        {'rang': 3, 'prix': px(2), 'part': '1/3', 'ecart_atr': -2}],
        }
    return out


def texte_fusion(f):
    """Morceau de la ligne de note : « Fusion +5 (volume fort) » ; vide si 0."""
    if not f or not f.get('bonus'):
        return ''
    return 'Fusion ' + f['resume'].replace(' (', ' (', 1)
