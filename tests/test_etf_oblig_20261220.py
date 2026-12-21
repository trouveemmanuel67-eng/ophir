"""Grille des ETF obligataires (20/12/2026) : fondamental 100 + Fibonacci 100 + MACD hebdo 50, sans critère d'action."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'data'


def _obl():
    return json.loads((D / 'obligations.json').read_text(encoding='utf-8'))


def _etfs():
    out = {}
    for s in _obl()['segments']:
        for e in s.get('list') or []:
            out[e['tv']] = e['apex10']
    return out


def test_tous_les_etf_obligataires_ont_la_grille_etf_oblig():
    etfs = _etfs()
    assert 'XETR:CBU1' in etfs and 'XETR:XHYG' in etfs
    for tv, a in etfs.items():
        assert a.get('grille') == 'etf_oblig', tv
        p = a['decomp']['points']
        assert set(['Rendement', 'Spread', 'Tendance taux', 'Fibo', 'MACD']).issubset(p), tv
        assert p['Rendement'] <= 35 and p['Spread'] <= 35 and p['Tendance taux'] <= 30
        assert p['Fibo'] <= 100 and p['MACD'] <= 50
        assert a['note'] == p['Rendement'] + p['Spread'] + p['Tendance taux'] + p['Fibo'] + p['MACD'], tv
        assert 0 <= a['note'] <= 250


def test_aucun_critere_d_action_dans_la_note_des_etf_obligataires():
    for tv, a in _etfs().items():
        t = a['decomp']['texte']
        for mot in ('RSI', 'CCI', 'MM40', 'F&G', 'Sentiment', 'PER', 'résultats', 'Elliott', 'STP', 'stop'):
            assert mot not in t, (tv, mot)
        assert 'mm40' not in a['decomp']['points'] and 'MM40 hebdo' not in a['decomp']['points']


def test_cbu1_fibonacci_niveaux_utilisateur():
    a = _etfs()['XETR:CBU1']
    f = a['decomp']['fibonacci']
    assert f['plus_haut'] == pytest.approx(6.2956, abs=1e-4)
    assert f['base'] == pytest.approx(4.9702, abs=1e-4)
    n = f['niveaux']
    assert n['38,2 %'] == pytest.approx(5.7892, abs=2e-3)
    assert n['61,8 %'] == pytest.approx(5.4766, abs=2e-3)
    assert n['78,6 %'] == pytest.approx(5.2538, abs=2e-3)
    assert f['cours'] > 0  # cours du jour : ne plus figer le prix de la séance du 18/12


def test_macd_regle_utilisateur_3_rouges_entree_3_bleues_sortie():
    from apex import etf_oblig as EO
    assert EO.bloc_macd([-1, -2, -3, -4])['points'] == 50
    assert EO.bloc_macd([1, -1, -2, -3])['points'] == 42
    assert EO.bloc_macd([1, 1, -1, -2])['points'] == 20
    assert EO.bloc_macd([1, 1, 1, -1])['points'] == 10
    assert EO.bloc_macd([-1, 1, 2, 3])['points'] == 0
    assert EO.bloc_macd([-1, -1, 1, 2])['points'] == 5
    assert EO.bloc_macd([-1, -2, -3])['entree_ok'] is True
    assert EO.bloc_macd([-1, -2, 1])['entree_ok'] is False


def test_etf_obligataire_sans_3_barres_rouges_n_entre_pas_dans_meilleures_entrees():
    g = json.loads((D / 'good_invest.json').read_text(encoding='utf-8'))
    etfs = _etfs()
    for x in g['liste']:
        a = etfs.get(x['tv'])
        if a is None:
            continue
        assert a['decomp']['macd']['barres_rouges'] >= 3, x['tv']
        assert x['note'] == a['note']
        assert x['note'] >= 130


def test_vacd_reste_une_action_vallourec():
    """VACD est le ticker Revolut de Vallourec (action), pas un ETF obligataire."""
    P = json.loads((D / 'positions_revolut.json').read_text(encoding='utf-8'))
    ls = [p for p in P['positions'] if p.get('id') == 'VACD']
    assert ls and ls[0]['type'] == 'equity' and ls[0]['fiche_tv'] == 'EURONEXT:VK'
    assert 'VACD' not in json.dumps(_obl())


def test_euro_hy_deja_detenu_exclut_les_doublons_xhyg_aehy():
    from apex import sous_jacents as SJ
    held = set()
    SJ.add_position_keys(held, {'statut': 'active', 'tv_note': 'XETR:XHYG', 'ticker': 'XHYG'})
    assert SJ.is_held(('XETR:AEHY', 'AEHY.DE', 'AEHY.DE'), held)
    assert SJ.is_held(('XETR:EH1Y', 'EH1Y.DE', None), held)
    assert not SJ.is_held(('XETR:CBU1', 'CBU1.DE', None), held)


def test_regles_page_decrit_la_grille_etf_obligataire():
    R = json.loads((ROOT / 'config' / 'regles.json').read_text(encoding='utf-8'))
    e = R['apex_etf_oblig']
    assert sum(b['points'] for b in e['blocs']) == 250
    assert [b['id'] for b in e['blocs']] == ['fondamental', 'fibonacci', 'macd']
