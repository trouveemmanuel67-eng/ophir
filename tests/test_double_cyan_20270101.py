"""01/01/2027 : bonus double cyan +5 sur les actions, idempotent, sans condition de vague."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'src')]
import apply_double_cyan as DC  # noqa: E402


def note(total=129, ligne_fin=''):
    return {'ok': True, 'kind': 'action', 'scale': 250, 'total': total, 'note': total,
            'display': f'{total} / 250', 'band': 'orange',
            'points': {'rsi': 27, 'macd': 27, 'fibonacci': 27, 'cci': 18, 'fondamental': 63, 'total': total},
            'ligne': f'RSI +27 · Fond +63  →  {total} / 250' + ligne_fin}


def setup(monkeypatch):
    monkeypatch.setattr(DC, 'SIG', {'T:AAA': {'type': 'action'}, 'T:ETF': {'type': 'etf'}})
    monkeypatch.setattr(DC, 'ACTIONS', {'T:AAA'})
    monkeypatch.setattr(DC, 'DOUBLE', {'T:AAA', 'T:ETF'})


def test_bonus_idempotent_et_retrait(monkeypatch):
    setup(monkeypatch)
    r = note()
    DC.patch_rec(r, {'tv': 'T:AAA'})
    assert r['total'] == 134 and r['band'] == 'vert'
    assert r['points']['double_cyan'] == 5
    DC.patch_rec(r, {'tv': 'T:AAA'})
    assert r['total'] == 134
    assert r['ligne'].count('Double cyan') == 1
    monkeypatch.setattr(DC, 'DOUBLE', set())
    DC.patch_rec(r, {'tv': 'T:AAA'})
    assert r['total'] == 129
    assert 'Double cyan' not in r['ligne']


def test_etf_sans_bonus(monkeypatch):
    setup(monkeypatch)
    r = note(113)
    DC.patch_rec(r, {'tv': 'T:ETF'})
    assert r['total'] == 113


def test_plafond_fonda(monkeypatch):
    setup(monkeypatch)
    r = note(100, ' · plafonnée fonda')
    DC.patch_rec(r, {'tv': 'T:AAA'})
    DC.patch_rec(r, {'tv': 'T:AAA'})
    assert r['total'] == 100
    assert r['double_cyan']['applique'] == 0
