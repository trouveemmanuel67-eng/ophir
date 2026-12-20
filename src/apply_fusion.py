#!/usr/bin/env python3
"""Fusion V2 (bonus +5 par confirmation, max +10, jamais bloquant) et ATR (information) sur les notes existantes.

Décidé par le titulaire le 20/12/2026, après le backtest du laboratoire d'indicateurs :
* bonus pour les ACTIONS et les ETF/ETC NON obligataires seulement (les ETF obligataires gardent leur grille propre ;
  paniers, moyennes, cryptos, métaux au comptant / contrats à terme, devises, épargne et immobilier : non concernés) ;
* l'ATR (taille de position relative, paliers d'achat à cours limité 0 / −1 ATR / −2 ATR) n'est qu'une information : jamais dans la note, jamais de stop ;
* MACD quotidien et force relative : information seulement, hors note (non utilisés ici).

Idempotent : le bonus déjà appliqué est retiré avant d'ajouter le nouveau (rec['fusion']['applique']).
Un titre au plafond fonda (100 / 250) garde son plafond : le bonus est affiché mais compte 0.
À lancer après apply_mm40.py (recalcul_complet.sh), avant le second apply_sentiment.py.
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(os.environ.get('APEX_ROOT') or Path(__file__).resolve().parent.parent)
sys.path[:0] = [str(ROOT), str(ROOT / 'src')]

import apply_mm40 as M  # noqa: E402  (is_note, is_moyenne, is_epargne_or_immo, FILES, LABEL_AV, TOTAL)
from apply_attention import apply_plafond_fonda  # noqa: E402
from apex import fusion as FU  # noqa: E402
from apex.score import metaux_band, fmt10  # noqa: E402
from apex.weekly_closes import find_weekly_path, load_closed  # noqa: E402

D = ROOT / 'data'
MIN, MAX = -50, 250
STATS = Counter()
CHANGES = []
SANS_SERIE = {}
_CACHE = {}

KIND_OK = {'action', 'etf', 'etc', 'min'}
KIND_NON = {'panier', 'basket', 'crypto', 'etp', 'spot', 'fut', 'futures', 'obligation', 'devise', 'fx'}
TV_NON = ('FX:', 'APEX:', 'OANDA:', 'NYMEX:', 'COMEX:', 'CBOT:', 'TVC:', 'CRYPTO', 'BINANCE', 'BITSTAMP', 'COINBASE', 'CME')
BIT = re.compile(r'\s*· Fusion \+\d+ \([^)]*\)')
TAIL = re.compile(r'\s*→\s+(-?−?\d+)\s*/\s*250')
TOTAL = M.TOTAL
EXTRA_PATS = [str(ROOT / 'data/crypto/yahoo_1wk_{enc}.json')]


def _tv(rec, ctx):
    return rec.get('tv') or ctx.get('tv') or ''


def bonus_eligible(rec, ctx):
    """True si la note reçoit le bonus Fusion : action ou ETF/ETC non obligataire."""
    if rec.get('grille') == 'etf_oblig' or ctx.get('skip_classe') in ('epargne', 'immobilier'):
        return False
    tv = _tv(rec, ctx)
    if not tv or tv.startswith(TV_NON):
        return False
    own = rec.get('kind')
    if own in KIND_NON:
        return False
    if own in KIND_OK:
        return True
    if own is None:
        if ctx.get('classe') in ('crypto', 'devises', 'metaux') or ctx.get('kind') in ('panier', 'basket'):
            return False
        return True
    return False


def info_eligible(rec, ctx):
    """L'ATR (information) s'affiche aussi pour crypto, métaux au comptant et contrats à terme ; pas pour obligations, paniers, devises."""
    if rec.get('grille') == 'etf_oblig' or ctx.get('skip_classe') in ('epargne', 'immobilier'):
        return False
    tv = _tv(rec, ctx)
    if tv and tv.startswith(('FX:', 'APEX:')):
        return False
    own = rec.get('kind')
    if own in ('panier', 'basket', 'obligation', 'devise', 'fx'):
        return False
    if own is None and (ctx.get('classe') == 'devises' or ctx.get('kind') in ('panier', 'basket')):
        return False
    return bool(tv) or bool(rec.get('yahoo') or rec.get('ticker'))


def serie(rec, ctx):
    """Barres hebdo clôturées (même source que le MM40)."""
    dec = rec.get('decomp') if isinstance(rec.get('decomp'), dict) else {}
    tech = dec.get('technique') if isinstance(dec.get('technique'), dict) else {}
    path = rec.get('weekly_path') or tech.get('source')
    if path == 'panier-reconstruit':
        path = None
    tv = rec.get('tv') or ctx.get('tv')
    yahoo = rec.get('yahoo') or rec.get('sym') or ctx.get('yahoo')
    ticker = rec.get('ticker') or rec.get('sym') or ctx.get('ticker')
    cle = (tv, yahoo, ticker, path)
    if cle in _CACHE:
        return _CACHE[cle]
    res = None
    p, _ = find_weekly_path(tv, yahoo, ticker, path)
    if not p:
        from apex.weekly_closes import yahoo_cands, _quote
        for s in yahoo_cands(tv, yahoo, ticker):
            for pat in EXTRA_PATS:
                q = pat.format(enc=_quote(s))
                if os.path.exists(q):
                    p = q
                    break
            if p:
                break
    if p:
        try:
            closed, _meta = load_closed(p)
            res = FU.analyser(closed)
        except Exception as e:  # série illisible : pas de bonus, pas d'info
            SANS_SERIE[tv or yahoo or ticker] = 'illisible : %s' % e
    else:
        SANS_SERIE[tv or yahoo or ticker or '?'] = 'série hebdomadaire introuvable'
    _CACHE[cle] = res
    return res


def _set_total(rec, new_total, before):
    p = rec.get('points')
    if isinstance(p, dict):
        p['total'] = new_total
    dec = rec.get('decomp')
    if isinstance(dec, dict) and isinstance(dec.get('points'), dict) and isinstance(dec['points'].get('total'), (int, float)):
        dec['points']['total'] = new_total
    for f in ('total', 'note', 'pos', 'brut'):
        if isinstance(rec.get(f), (int, float)) and not isinstance(rec.get(f), bool):
            rec[f] = new_total
    disp = rec.get('display')
    if isinstance(disp, str):
        rec['display'] = f'{new_total} / 250' if '/' in disp else fmt10(new_total)
    b = metaux_band(new_total)
    if 'band' in rec:
        rec['band'] = b['id']
    if 'hex' in rec:
        rec['hex'] = b['hex']
    if 'flag' in rec:
        rec['flag'] = b['flag']
    if 'av_label' in rec:
        rec['av_label'] = M.LABEL_AV[b['id']]


def _texte(txt, bit, total):
    """Remplace l'éventuel ancien morceau Fusion, insère le nouveau avant « → N / 250 », met à jour le total.
    Texte inchangé si ni ancien ni nouveau morceau (idempotent, pas de bruit dans les diffs)."""
    if not isinstance(txt, str) or not txt:
        return txt
    if not bit and not BIT.search(txt):
        return txt
    txt = BIT.sub('', txt)
    if TAIL.search(txt):
        txt = TAIL.sub(lambda m: (' · ' + bit if bit else '') + '  →  ' + str(total) + ' / 250', txt, count=1)
    elif bit:
        txt = txt + ' · ' + bit
    return txt


def patch_rec(rec, ctx):
    if not M.is_note(rec) or M.is_moyenne(rec) or M.is_epargne_or_immo(rec, ctx):
        return False
    if rec.get('grille') == 'etf_oblig':
        STATS['etf_oblig_saute'] += 1
        return False
    bonus_ok = bonus_eligible(rec, ctx)
    info_ok = info_eligible(rec, ctx)
    if not (bonus_ok or info_ok):
        STATS['hors_perimetre'] += 1
        return False
    res = serie(rec, ctx)
    if res is None:
        STATS['sans_serie'] += 1
        # on retire un éventuel ancien bonus pour rester cohérent
        if bonus_ok and isinstance(rec.get('fusion'), dict) and rec['fusion'].get('applique'):
            _retire(rec)
        return False
    if res.get('atr') is not None and info_ok:
        rec['atr'] = res['atr']
        if isinstance(rec.get('decomp'), dict):
            rec['decomp']['atr'] = res['atr']
        STATS['atr'] += 1
    if not bonus_ok:
        return False
    f = dict(res['fusion'])
    old = int((rec.get('fusion') or {}).get('applique') or 0)
    before = int(round(float(rec.get('total', rec.get('note')))))
    plafonne = bool(rec.get('plafon_fonda'))
    new = 0 if plafonne else f['bonus']
    f['applique'] = new
    if plafonne and f['bonus']:
        f['resume'] += ' · non compté : note plafonnée à 100 / 250 (plafond fonda)'
    rec['fusion'] = f
    new_total = max(MIN, min(MAX, before - old + new))
    p = rec.get('points')
    if isinstance(p, dict):
        p['fusion'] = new
    dec = rec.get('decomp')
    if not isinstance(dec, dict):
        rec['decomp'] = dec = {}
    if not isinstance(dec.get('points'), dict):
        dec['points'] = {}
    dec['points']['fusion'] = new
    dec['fusion'] = f
    if isinstance(rec.get('atr'), dict):
        dec['atr'] = rec['atr']
    bit = FU.texte_fusion({'bonus': new, 'resume': f['resume']}) if new else ''
    for holder, fld in ((rec, 'ligne'), (dec, 'texte')):
        t = holder.get(fld)
        if isinstance(t, str) and t:
            holder[fld] = _texte(t, bit, new_total)
    if new_total != before or old != new:
        _set_total(rec, new_total, before)
        STATS['modifiees'] += 1
        CHANGES.append({'tv': _tv(rec, ctx), 'nom': rec.get('nom') or rec.get('name') or rec.get('ticker') or _tv(rec, ctx),
                        'fichier': ctx.get('file'), 'avant': before, 'apres': new_total, 'bonus': new, 'plafonne': plafonne,
                        'barres_rouges': f['barres_rouges'], 'volume_rel': f['volume_rel'], 'baisse_atr': f['baisse_atr']})
    if new_total != before - old + new:
        pass
    STATS['bonus_calcule'] += 1
    if new:
        STATS['bonus_positif'] += 1
    return new_total != before


def _retire(rec):
    old = int((rec.get('fusion') or {}).get('applique') or 0)
    if not old:
        rec.pop('fusion', None)
        return
    before = int(round(float(rec.get('total', rec.get('note')))))
    new_total = max(MIN, min(MAX, before - old))
    if isinstance(rec.get('points'), dict):
        rec['points'].pop('fusion', None)
    dec = rec.get('decomp') if isinstance(rec.get('decomp'), dict) else {}
    if isinstance(dec.get('points'), dict):
        dec['points'].pop('fusion', None)
    dec.pop('fusion', None)
    for holder, fld in ((rec, 'ligne'), (dec, 'texte')):
        t = holder.get(fld)
        if isinstance(t, str) and t:
            holder[fld] = _texte(t, '', new_total)
    rec.pop('fusion', None)
    _set_total(rec, new_total, before)


def walk(obj, ctx):
    """Même parcours que apply_mm40.walk, avec le patch Fusion/ATR."""
    if isinstance(obj, dict):
        c = dict(ctx)
        for k in ('tv', 'yahoo', 'ticker', 'kind'):
            if obj.get(k):
                c[k] = obj[k]
        if obj.get('code') and (c.get('classe') == 'devises' or obj.get('quote_for')):
            c['ccy'] = obj.get('code') or obj.get('quote_for')
        for key in ('apex10', 'apex10_panier', 'apex10_instrument'):
            rec = obj.get(key)
            if M.is_note(rec):
                patch_rec(rec, c)
        if M.is_note(obj) and (isinstance(obj.get('points'), dict) or obj.get('ligne') or obj.get('ok') is True):
            if not any(k in obj for k in ('apex10', 'apex10_panier')):
                patch_rec(obj, c)
        for k, v in obj.items():
            cc = dict(c)
            if ctx.get('file') == 'tabs_data.json':
                if k == 'crypto':
                    cc['classe'] = 'crypto'
                    cc['skip_classe'] = 'crypto'
                elif k == 'apex_epargne':
                    cc['skip_classe'] = 'epargne'
                elif k == 'fx':
                    cc['classe'] = 'devises'
            if ctx.get('file') == 'placements.json':
                cc['skip_classe'] = 'epargne'
            if ctx.get('file') == 'achatvente.json' and k == 'immobilier':
                cc['skip_classe'] = 'immobilier'
            if ctx.get('file') == 'metaux.json':
                cc['classe'] = 'metaux'
            if k == 'etf_local':
                cc['classe'] = 'etf_devise'
            if isinstance(k, str) and ':' in k and k.split(':', 1)[0].isupper() and not (isinstance(v, dict) and v.get('tv')):
                cc['tv'] = k
            walk(v, cc)
    elif isinstance(obj, list):
        for v in obj:
            walk(v, ctx)


def main():
    for name in M.FILES:
        p = D / name
        if not p.exists():
            continue
        doc = json.loads(p.read_text(encoding='utf-8'))
        walk(doc, {'file': name})
        p.write_text(json.dumps(doc, ensure_ascii=False) + '\n', encoding='utf-8')
        print('fusion', name, 'ok')
    (D / 'fond250').mkdir(exist_ok=True)
    uniq = {}
    for ch in CHANGES:
        uniq.setdefault(ch['tv'] or ch['nom'], ch)
    journal = {'stats': dict(STATS), 'titres_modifies': len(uniq), 'changes': CHANGES, 'sans_serie': SANS_SERIE}
    (D / 'fond250' / 'journal_fusion.json').write_text(json.dumps(journal, ensure_ascii=False, indent=1), encoding='utf-8')
    print('fusion : bonus calculés', STATS['bonus_calcule'], '· positifs', STATS['bonus_positif'], '· notes modifiées', STATS['modifiees'],
          '· ATR posés', STATS['atr'], '· sans série', STATS['sans_serie'], '· hors périmètre', STATS['hors_perimetre'])
    top = sorted(uniq.values(), key=lambda x: (-x['bonus'], -x['apres']))[:10]
    for ch in top:
        print(' ', ch['tv'], ch['avant'], '->', ch['apres'], 'bonus', ch['bonus'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
