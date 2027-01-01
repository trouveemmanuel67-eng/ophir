#!/usr/bin/env python3
"""Bonus double cyan (APEX Kijun + APEX CMA, hebdo) sur la note APEX des ACTIONS : +5.

Décidé par le titulaire le 01/01/2027 : quand la ligne APEX Kijun et la moyenne mobile APEX CMA sont
toutes les deux cyan, c'est un bon creux pour acheter. Le bonus s'applique sans condition de vague
d'Elliott (la lecture automatique des vagues ne compte plus).

Source du signal : data/signal_double_kijun_cma.json (état « Double cyan – ACHAT »), recalculé juste avant.
Périmètre : actions seulement (type « action » ou « cfd » = action négociée en CFD dans le fichier signal).
ETF, ETC, crypto, métaux, devises, obligations, paniers et moyennes : pas de bonus.
Un titre au plafond fonda (100 / 250) garde son plafond : le bonus est affiché mais compte 0.

Idempotent : le bonus déjà appliqué (rec['double_cyan']['applique']) est retiré avant d'ajouter le nouveau.
À lancer après apply_fusion.py et le second apply_sentiment.py, avant Meilleurs SHORT et Meilleures entrées.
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

import apply_mm40 as M  # noqa: E402
from apply_attention import fonda_faible  # noqa: E402
from apex.score import metaux_band, fmt10  # noqa: E402

D = ROOT / 'data'
MIN, MAX = -50, 250
BONUS = 5
BIT = re.compile(r'\s*· Double cyan \+\d+( \([^)]*\))?')
TAIL = re.compile(r'\s*→\s+(-?−?\d+)\s*/\s*250')
STATS = Counter()
CHANGES = []

SIG = json.loads((D / 'signal_double_kijun_cma.json').read_text(encoding='utf-8')).get('actifs') or {}
ALIAS = json.loads((D / 'signal_double_kijun_cma.json').read_text(encoding='utf-8')).get('alias') or {}
ACTIONS = {tv for tv, v in SIG.items() if isinstance(v, dict) and v.get('type') in ('action', 'cfd')}
DOUBLE = {tv for tv, v in SIG.items() if isinstance(v, dict) and str(v.get('etat') or '').startswith('Double cyan')}

FILES = list(M.FILES)  # pas apex_short.json : la note SHORT ne reçoit pas ce bonus


def _sig_tv(tv):
    if tv in SIG:
        return tv
    a = ALIAS.get(tv) if isinstance(ALIAS, dict) else None
    if isinstance(a, str) and a in SIG:
        return a
    return None


def _tv(rec, ctx):
    return rec.get('tv') or ctx.get('tv') or ''


def eligible(rec, ctx):
    if M.is_moyenne(rec) or M.is_epargne_or_immo(rec, ctx):
        return False
    tv = _sig_tv(_tv(rec, ctx))
    if not tv or tv not in ACTIONS:
        return False
    kind = rec.get('kind')
    if kind in ('etf', 'panier', 'basket', 'etc', 'crypto', 'obligation', 'devise', 'fx'):
        return False
    return True


def _set_total(rec, new_total):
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
    if 'bande' in rec:
        rec['bande'] = b['id']
    if 'hex' in rec:
        rec['hex'] = b['hex']
    if 'flag' in rec:
        rec['flag'] = b['flag']
    if 'av_label' in rec:
        rec['av_label'] = M.LABEL_AV[b['id']]


def _texte(txt, bit, total):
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


def _est_plafonne(rec):
    if rec.get('plafon_fonda'):
        return True
    dec = rec.get('decomp') if isinstance(rec.get('decomp'), dict) else {}
    for t in (rec.get('ligne'), dec.get('texte')):
        if isinstance(t, str) and 'plafonnée fonda' in t:
            return True
    return False


def patch_rec(rec, ctx):
    if not M.is_note(rec):
        return False
    prev = rec.get('double_cyan') if isinstance(rec.get('double_cyan'), dict) else {}
    compact = False
    if not prev:
        # build.py allège les notes publiées du site et retire le détail double_cyan :
        # relire le bonus déjà inclus dans les points ou dans la ligne.
        pts = rec.get('points') if isinstance(rec.get('points'), dict) else {}
        dec0 = rec.get('decomp') if isinstance(rec.get('decomp'), dict) else {}
        dpts = dec0.get('points') if isinstance(dec0.get('points'), dict) else {}
        m = re.search(r'Double cyan \+(\d+)', str(rec.get('ligne') or dec0.get('texte') or ''))
        if pts.get('double_cyan') or dpts.get('double_cyan') or m:
            v = int(pts.get('double_cyan') or dpts.get('double_cyan') or (int(m.group(1)) if m else 0))
            prev = {'actif': True, 'bonus': BONUS, 'applique': v}
            compact = True
    old = int(prev.get('applique') or 0)
    if not eligible(rec, ctx):
        if old or prev:
            _apply(rec, ctx, old, 0, False)
        return False
    tv = _sig_tv(_tv(rec, ctx))
    actif = tv in DOUBLE
    if not actif and not prev:
        return False
    plafonne = _est_plafonne(rec)
    before = int(round(float(rec.get('total', rec.get('note')))))
    if actif and not plafonne and fonda_faible(rec) and before - old + BONUS > 100:
        plafonne = True
    new = BONUS if (actif and not plafonne) else 0
    if compact and actif and old == new:
        return False
    _apply(rec, ctx, old, new, actif, plafonne)
    return True


def _apply(rec, ctx, old, new, actif, plafonne=False):
    before = int(round(float(rec.get('total', rec.get('note')))))
    new_total = max(MIN, min(MAX, before - old + new))
    if plafonne and actif:
        new_total = min(new_total, 100)
    if actif:
        rec['double_cyan'] = {
            'regle': 'Double cyan (APEX Kijun + APEX CMA, hebdo) : +5 sur la note Actions, sans condition de vague (01/01/2027)',
            'actif': True, 'bonus': BONUS, 'applique': new,
            'resume': ('+%d' % new) if new else '+5 non compté : note plafonnée à 100 / 250 (plafond fonda)',
        }
    else:
        rec.pop('double_cyan', None)
    p = rec.get('points')
    if isinstance(p, dict):
        if new:
            p['double_cyan'] = new
        else:
            p.pop('double_cyan', None)
    dec = rec.get('decomp')
    if not isinstance(dec, dict):
        if not actif:
            dec = {}
        else:
            rec['decomp'] = dec = {}
    if actif:
        if not isinstance(dec.get('points'), dict):
            dec['points'] = {}
        dec['points']['double_cyan'] = new
    elif isinstance(dec.get('points'), dict):
        dec['points'].pop('double_cyan', None)
    bit = ''
    if new:
        bit = 'Double cyan +%d' % new
    elif actif and plafonne:
        bit = 'Double cyan +0 (plafond fonda)'
    for holder, fld in ((rec, 'ligne'), (dec, 'texte')):
        t = holder.get(fld)
        if isinstance(t, str) and t:
            holder[fld] = _texte(t, bit, new_total)
    if new_total != before:
        _set_total(rec, new_total)
        STATS['modifiees'] += 1
        CHANGES.append({'tv': _tv(rec, ctx), 'fichier': ctx.get('file'), 'avant': before, 'apres': new_total, 'bonus': new})
    if new:
        STATS['bonus'] += 1


def walk(obj, ctx):
    if isinstance(obj, dict):
        c = dict(ctx)
        for k in ('tv', 'yahoo', 'ticker', 'kind'):
            if obj.get(k):
                c[k] = obj[k]
        for key in ('apex10', 'apex10_panier', 'apex10_instrument'):
            rec = obj.get(key)
            if M.is_note(rec):
                patch_rec(rec, c)
        if M.is_note(obj) and (isinstance(obj.get('points'), dict) or obj.get('ligne') or obj.get('ok') is True):
            if not any(k in obj for k in ('apex10', 'apex10_panier')):
                patch_rec(obj, c)
        for k, v in obj.items():
            cc = dict(c)
            if ctx.get('file') == 'tabs_data.json' and k in ('crypto', 'fx'):
                cc['classe'] = k
            if ctx.get('file') == 'tabs_data.json' and k == 'apex_epargne':
                cc['skip_classe'] = 'epargne'
            if ctx.get('file') == 'placements.json':
                cc['skip_classe'] = 'epargne'
            if ctx.get('file') == 'achatvente.json' and k == 'immobilier':
                cc['skip_classe'] = 'immobilier'
            if isinstance(k, str) and ':' in k and k.split(':', 1)[0].isupper() and not (isinstance(v, dict) and v.get('tv')):
                cc['tv'] = k
            walk(v, cc)
    elif isinstance(obj, list):
        for v in obj:
            walk(v, ctx)


def main():
    for name in FILES:
        p = D / name
        if not p.exists():
            continue
        doc = json.loads(p.read_text(encoding='utf-8'))
        walk(doc, {'file': name})
        p.write_text(json.dumps(doc, ensure_ascii=False) + '\n', encoding='utf-8')
    print('double cyan : actions suivies', len(ACTIONS), '· double cyan', len(DOUBLE & ACTIONS),
          '· bonus posés', STATS['bonus'], '· notes modifiées', STATS['modifiees'])
    for ch in CHANGES:
        if ch['fichier'] == 'apex_bars.json':
            print('  ', ch['tv'], ch['avant'], '->', ch['apres'])


if __name__ == '__main__':
    main()
