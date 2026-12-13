#!/usr/bin/env python3
"""t917u : les pastilles d'actifs des récits (data/narratif.json) et des scénarios (data/scenarios.json)
reprennent les notes /250 fraîches et les positions actuelles, comme « Mes positions ».

- Note LONG : note Actions /250 publiée (apex_achat_v2_pilot by_tv), sinon note apex10 publiée
  (métaux au comptant, obligations, énergie, crypto), sinon apex_bars.
- Note SHORT : si l'actif est détenu en short, note SHORT /250 (apex_short by_tv), marquée sens « short ».
- « en position » : vrai seulement si une position active ou en attente porte ce sous-jacent.
Idempotent. À lancer après les notes et avant build.py.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get('APEX_ROOT') or Path(__file__).resolve().parent.parent)
D = ROOT / 'data'
MET = {'XAU': 'OANDA:XAUUSD', 'XAG': 'OANDA:XAGUSD', 'XPT': 'OANDA:XPTUSD', 'XPD': 'OANDA:XPDUSD',
       'GOLD': 'OANDA:XAUUSD'}


def load(name):
    p = D / name
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}


def bare(s):
    s = str(s or '')
    s = s.replace('-CFD', '')
    return s.split(':')[-1].split('.')[0].upper()


PILOT = (load('apex_achat_v2_site.json').get('by_tv') or {})  # notes Actions publiées (bloc dataPilot du site)
SHORT = (load('apex_short.json').get('by_tv') or {})
BARS = load('apex_bars.json')
BARS = BARS.get('bars', BARS) if isinstance(BARS, dict) else {}

APEX10 = {}  # tv -> apex10


def _add(tv, a):
    if tv and isinstance(a, dict) and a.get('note') is not None and a.get('display') not in ('–', '-'):
        APEX10.setdefault(tv, a)
        APEX10.setdefault(bare(tv), a)


def _scan_tabs():
    T = load('tabs_data.json')
    for a in (T.get('energie') or {}).get('assets') or []:
        _add(a.get('tv') or a.get('sym'), a.get('apex10'))
    F = ((T.get('crypto') or {}).get('fiches') or {})
    for a in F.get('assets') or []:
        for k in (a.get('tv'), a.get('sym'), a.get('key')):
            _add(k, a.get('apex10'))
    for a in load('crypto_fiches.json').get('assets') or []:
        for k in (a.get('tv'), a.get('sym'), a.get('key')):
            _add(k, a.get('apex10'))
    for a in (T.get('energie') or {}).get('assets') or []:
        _add(a.get('sym'), a.get('apex10'))
    for s in load('obligations.json').get('segments') or []:
        # ETF de référence du segment (IUSU, IS04, EUNH, IS0L…) : note = moyenne publiée du segment
        if isinstance(s.get('apex10'), dict) and s['apex10'].get('note') is not None:
            for k in (s.get('tv'), s.get('sym')):
                if k:
                    APEX10.setdefault(k, s['apex10'])
                    APEX10.setdefault(bare(k), s['apex10'])
        for x in s.get('list') or []:
            _add(x.get('tv'), x.get('apex10'))
            _add(x.get('yahoo'), x.get('apex10'))
    for r in load('metaux.json').get('rows') or []:
        ml = r.get('mlist') or {}
        for it in [ml.get('head')] + list(ml.get('items') or []) + list(ml.get('etc_detenus_masques') or []):
            if it:
                _add(it.get('tv'), it.get('apex10'))
                _add(it.get('ticker'), it.get('apex10'))
    for tv, b in (BARS or {}).items():
        if isinstance(b, dict):
            _add(tv, b.get('apex10'))


_scan_tabs()


def keys_of(ticker, tv=None):
    out = []
    for k in (tv, ticker):
        if not k:
            continue
        k = str(k)
        for c in (k, MET.get(bare(k)), bare(k)):
            if c and c not in out:
                out.append(c)
    b = bare(ticker or tv)
    if b in MET and MET[b] not in out:
        out.append(MET[b])
    return out


def long_note(ticker, tv=None):
    ks = keys_of(ticker, tv)
    for k in ks:
        r = PILOT.get(k)
        if isinstance(r, dict) and r.get('total') is not None and r.get('cap') != 'moyenne':
            return int(round(float(r['total'])))
    # actions : la note Actions /250 publiée (clé avec place de cotation) passe avant les apex10
    b0 = bare(ticker or tv)
    for k, r in PILOT.items():
        if ':' in k and bare(k) == b0 and isinstance(r, dict) and r.get('total') is not None and r.get('cap') != 'moyenne':
            return int(round(float(r['total'])))
    for k in ks:
        for kk in (k, MET.get(bare(k))):
            a = APEX10.get(kk) if kk else None
            if a is not None:
                return int(round(float(a['note'])))
    # actions cotées : clé sans place de cotation
    b = bare(ticker or tv)
    for k, r in PILOT.items():
        if bare(k) == b and isinstance(r, dict) and r.get('total') is not None and r.get('cap') != 'moyenne':
            return int(round(float(r['total'])))
    return None


def short_note(ticker, tv=None):
    b = bare(ticker or tv)
    for k in keys_of(ticker, tv):
        r = SHORT.get(k)
        if isinstance(r, dict) and r.get('note') is not None:
            return int(round(float(r['note'])))
    for k, r in SHORT.items():
        if bare(k) == b and isinstance(r, dict) and r.get('note') is not None:
            return int(round(float(r['note'])))
    return None


HELD = {}  # bare -> 'short' | 'long'


def _held():
    P = load('positions.json')
    for p in P.get('positions') or []:
        if p.get('type') in ('cash',) or str(p.get('ticker') or '').startswith('CASH'):
            continue
        sens = 'short' if p.get('sens') == 'short' else 'long'
        ids = [p.get('sous_jacent'), p.get('ticker'), p.get('fiche_tv'), p.get('tv_note'), p.get('id')]
        for i in ids:
            if not i:
                continue
            b = bare(i)
            if b.startswith('CFD-'):
                b = b[4:]
            if b in ('BTC',) or b == 'RX-BTC':
                pass
            if b not in HELD or sens == 'short':
                HELD[b] = sens
    # sous-jacents équivalents : IB1T = bitcoin
    if 'IB1T' in HELD:
        HELD.setdefault('BTC', HELD['IB1T'])


_held()
ALIAS = {'WTI': 'CL1!', 'GOLD': 'XAU'}


def held_sens(ticker, tv=None):
    for k in (ticker, tv):
        if not k:
            continue
        b = bare(k)
        b = ALIAS.get(b, b)
        if b in HELD:
            return HELD[b]
        if b in MET and bare(MET[b]) in HELD:
            return HELD[bare(MET[b])]
    return None


def sync_narratif():
    p = D / 'narratif.json'
    N = json.loads(p.read_text(encoding='utf-8'))
    changes = []

    def walk(o):
        if isinstance(o, dict):
            if 'ticker' in o and ('raison' in o or 'note' in o):
                tk = o.get('ticker')
                sens = held_sens(tk, o.get('tv'))
                if sens == 'short':
                    n = short_note(tk, o.get('tv'))
                    if n is None:
                        n = long_note(tk, o.get('tv'))
                else:
                    n = long_note(tk, o.get('tv'))
                old = (o.get('note'), o.get('en_position'), o.get('sens'))
                if n is not None:
                    o['note'] = n
                o['en_position'] = sens is not None
                o['sens'] = sens
                new = (o.get('note'), o.get('en_position'), o.get('sens'))
                if old != new:
                    changes.append((tk, old, new))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(N)
    p.write_text(json.dumps(N, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return changes



SC_TICKERS = {
    'Or': ['XAU'], 'Argent': ['XAG'], "Mineurs d'argent": ['PAAS', 'AG'], "Mineurs d'or": ['AGI', 'NEM'],
    'Bitcoin': ['BTC'], 'Ether': ['ETH'], 'Strategy (MSTR, CFD)': ['MSTR'], 'Cuivre · Freeport': ['FCX'],
    'Uranium · Pétrole (URNU, MAU)': ['URNU', 'MAU'],
}


def _note_ticker(tk):
    sens = held_sens(tk)
    if sens == 'short':
        n = short_note(tk)
        if n is not None:
            return n
    return long_note(tk)


def sync_scenarios():
    """Scénarios : notes figées des « gagnants » remplacées par les notes publiées (même source que Mes positions)."""
    p = D / 'scenarios.json'
    if not p.exists():
        return []
    raw = p.read_text(encoding='utf-8')
    S = json.loads(raw)
    changes = []
    for t in S.get('themes') or []:
        a = t.get('actifs') or {}
        for x in a.get('gagnants') or []:
            tks = SC_TICKERS.get(x.get('n'))
            if not tks or x.get('note') is None:
                continue
            notes = [(tk, _note_ticker(tk)) for tk in tks]
            notes = [(tk, n) for tk, n in notes if n is not None]
            if not notes:
                continue
            old = (x.get('note'), x.get('nl'))
            x['note'] = notes[0][1]
            nl = str(x.get('nl') or '')
            if '·' in nl or any(tk in nl for tk, _ in notes):
                x['nl'] = ' · '.join('%s %d' % (tk, n) for tk, n in notes)
            if old != (x.get('note'), x.get('nl')):
                changes.append((x.get('n'), old, (x.get('note'), x.get('nl'))))
        h = a.get('hors_these')
        if isinstance(h, dict) and isinstance(h.get('x'), str) and 'Notes APEX' in h['x']:
            pt, pd = _note_ticker('XPT'), _note_ticker('XPD')
            if pt is not None and pd is not None:
                import re
                nx = re.sub(r'Notes APEX \d+ et \d+', 'Notes APEX %d et %d' % (pt, pd), h['x'])
                if nx != h['x']:
                    changes.append(('hors thèse', h['x'], nx))
                    h['x'] = nx
    if changes:
        indent = 2 if raw.startswith('{\n  ') else (1 if raw.startswith('{\n ') else None)
        p.write_text(json.dumps(S, ensure_ascii=False, indent=indent) + ('\n' if raw.endswith('\n') else ''), encoding='utf-8')
    return changes


def main():
    ch = sync_narratif()
    print('narratif : %d pastilles mises à jour' % len(ch))
    for c in ch:
        print('  ', c)
    cs = sync_scenarios()
    print('scenarios : %d notes mises à jour' % len(cs))
    for c in cs:
        print('  ', c)


if __name__ == '__main__':
    main()
