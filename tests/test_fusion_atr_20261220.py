"""Fusion V2 (bonus +5 par confirmation, max +10) et ATR (information), 20/12/2026."""
import copy
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'data'
os.environ.setdefault('APEX_ROOT', str(ROOT))
sys.path[:0] = [str(ROOT), str(ROOT / 'src')]

from apex import fusion as FU  # noqa: E402
import apply_fusion as AF  # noqa: E402


def _bars(n=80, pente=-1.0, volume_fin=1000.0, volume_base=1000.0, amplitude=1.0, depart=200.0):
    """Série hebdo synthétique : hausse lente puis chute (pente < 0) sur les 15 dernières semaines."""
    bars, c = [], depart
    for i in range(n):
        c = c + (0.4 if i < n - 15 else pente)
        v = volume_fin if i >= n - 3 else volume_base
        bars.append({'date': '2026-%02d-%02d' % (1 + i // 31, 1 + i % 28), 'open': c, 'high': c + amplitude, 'low': c - amplitude, 'close': c, 'volume': v, 'closed': True})
    return bars


def test_serie_barres_rouges_et_bleues():
    assert FU.serie_barres([1, -1, -2, -3]) == (3, 0)
    assert FU.serie_barres([-1, -1, 2, 3]) == (0, 2)
    assert FU.serie_barres([]) == (0, 0)


def test_pas_assez_d_historique_pas_de_bonus():
    assert FU.analyser(_bars(n=40)) is None


def test_pilier_non_rempli_aucun_bonus_meme_avec_volume_fort():
    bars = _bars(pente=+1.0, volume_fin=5000.0)  # montée : histogramme > 0
    r = FU.analyser(bars)
    f = r['fusion']
    assert f['barres_rouges'] == 0 and not f['pilier']
    assert f['bonus'] == 0 and f['confirmations'] == 0


def test_deux_confirmations_donnent_dix_points_maximum():
    r = FU.analyser(_bars(pente=-3.0, volume_fin=3000.0, amplitude=0.5))
    f = r['fusion']
    assert f['pilier'] and f['barres_rouges'] >= 3
    assert f['volume_ok'] and f['atr_ok']
    assert f['confirmations'] == 2 and f['bonus'] == 10
    assert FU.BONUS_PAR_CONFIRMATION == 5


def test_une_seule_confirmation_cinq_points():
    r = FU.analyser(_bars(pente=-3.0, volume_fin=1000.0, amplitude=0.5))  # pas de volume fort
    f = r['fusion']
    assert f['pilier'] and not f['volume_ok'] and f['atr_ok']
    assert f['bonus'] == 5


def test_volume_absent_pas_de_confirmation_volume():
    bars = _bars(pente=-3.0, amplitude=0.5)
    for b in bars:
        b['volume'] = None
    f = FU.analyser(bars)['fusion']
    assert f['volume_rel'] is None and not f['volume_ok']


def test_atr_paliers_taille_et_aucun_stop():
    a = FU.analyser(_bars(pente=-3.0, amplitude=2.0))['atr']
    assert [p['ecart_atr'] for p in a['paliers']] == [0, -1, -2]
    px = [p['prix'] for p in a['paliers']]
    assert px[0] > px[1] > px[2] and px[0] == a['cours']
    assert abs((a['cours'] - a['atr']) - px[1]) < 1e-3
    assert all(p['part'] == '1/3' for p in a['paliers'])
    assert FU.TAILLE_MIN <= a['taille_rel'] <= FU.TAILLE_MAX
    txt = json.dumps(a, ensure_ascii=False).lower()
    assert 'stop' not in txt and 'stp' not in txt


def test_taille_relative_diminue_quand_l_atr_augmente():
    calme = FU.analyser(_bars(pente=-1.0, amplitude=0.5))['atr']
    nerveux = FU.analyser(_bars(pente=-1.0, amplitude=8.0))['atr']
    assert calme['atr_pct'] < nerveux['atr_pct']
    assert calme['taille_rel'] >= nerveux['taille_rel']


# --------- patch d'une note ---------
def _rec(total=150, **kw):
    r = {'tv': 'NASDAQ:TEST', 'kind': 'action', 'ok': True, 'total': total, 'total_max': 250, 'total_min': -50,
         'display': '%d / 250' % total, 'band': 'vert', 'hex': '#22c55e',
         'ligne': 'RSI +9 · MACD +27 · MM40 hebdo : écart −35,9 %%, +27 pts→  %d / 250' % total,
         'points': {'rsi': 9, 'macd': 27, 'mm40': 27, 'total': total}}
    r.update(kw)
    return r


@pytest.fixture()
def serie_fixe(monkeypatch):
    res = FU.analyser(_bars(pente=-3.0, volume_fin=3000.0, amplitude=0.5))
    monkeypatch.setattr(AF, 'serie', lambda rec, ctx: copy.deepcopy(res))
    return res


def test_patch_ajoute_le_bonus_une_seule_fois(serie_fixe):
    rec = _rec(150)
    assert AF.patch_rec(rec, {'file': 'x.json'}) is True
    assert rec['total'] == 160
    assert rec['points']['fusion'] == 10 and rec['points']['total'] == 160
    assert rec['display'] == '160 / 250'
    assert 'Fusion +10' in rec['ligne'] and rec['ligne'].rstrip().endswith('160 / 250')
    assert rec['atr']['paliers'][0]['part'] == '1/3'
    snap = copy.deepcopy(rec)
    AF.patch_rec(rec, {'file': 'x.json'})
    assert rec == snap  # idempotent


def test_patch_plafond_fonda_le_bonus_ne_compte_pas(serie_fixe):
    rec = _rec(100, plafon_fonda=True, total_avant_plafond=170)
    AF.patch_rec(rec, {'file': 'x.json'})
    assert rec['total'] == 100
    assert rec['fusion']['applique'] == 0 and rec['fusion']['bonus'] == 10


def test_patch_etf_obligataire_non_touche(serie_fixe):
    rec = _rec(154, kind='etf', grille='etf_oblig')
    snap = copy.deepcopy(rec)
    AF.patch_rec(rec, {'file': 'obligations.json'})
    assert rec == snap


@pytest.mark.parametrize('kind', ['panier', 'basket', 'crypto', 'etp', 'spot', 'fut', 'futures'])
def test_classes_hors_perimetre_sans_bonus(serie_fixe, kind):
    rec = _rec(150, kind=kind)
    AF.patch_rec(rec, {'file': 'x.json'})
    assert rec['total'] == 150 and 'fusion' not in rec


def test_devises_et_paniers_sans_tv_exclus():
    assert not AF.bonus_eligible({'tv': 'FX:EURUSD'}, {})
    assert not AF.bonus_eligible({'tv': 'APEX:PANIER-X'}, {})
    assert not AF.bonus_eligible({'kind': 'action'}, {})
    assert AF.bonus_eligible({'tv': 'XETR:ZPDK', 'kind': 'etf'}, {})
    assert AF.bonus_eligible({'tv': 'NASDAQ:MSTR', 'kind': 'action'}, {'classe': 'crypto'})


def test_apply_sentiment_et_attention_gardent_le_bonus():
    assert "p.get('fusion')" in (ROOT / 'src' / 'apply_sentiment.py').read_text(encoding='utf-8')
    assert "p.get('fusion')" in (ROOT / 'src' / 'apply_attention.py').read_text(encoding='utf-8')


def test_recalcul_complet_lance_apply_fusion_apres_mm40():
    sh = (ROOT / 'src' / 'recalcul_complet.sh').read_text(encoding='utf-8')
    i, j, k = sh.index('step apply_mm40.py'), sh.index('step apply_fusion.py'), sh.index('step apply_sentiment.py', sh.index('step apply_mm40.py'))
    assert i < j < k


def test_ui_et_page_regles_decrivent_fusion_et_atr():
    js = (ROOT / 'src' / 'achatvente.js').read_text(encoding='utf-8')
    assert 'fusionPartHTML' in js and 'atrPartHTML' in js
    rg = (ROOT / 'src' / 'regles.js').read_text(encoding='utf-8')
    assert 'fuBlock' in rg and 'atBlock' in rg
    cfg = json.loads((ROOT / 'config' / 'regles.json').read_text(encoding='utf-8'))
    for k in ('apex_achat_v2', 'apex_achat_v2_banque'):
        f = cfg[k]['fusion']
        assert f['max'] == 10 and [c['points_max'] for c in f['criteres']] == ['+5', '+5']
        assert cfg[k]['atr_info']['utilise_par_le_calcul'] is False
        assert 'stop' not in json.dumps(cfg[k]['atr_info'], ensure_ascii=False).lower().replace('sans aucun stop', '').replace('pas de stop', '')
    idx = (ROOT / 'index.html').read_text(encoding='utf-8')
    assert 'Fusion V2' in idx and 'pilot-atr' in idx


# --------- données recalculées ---------
def _walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from _walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v)


def _fichiers():
    for name in AF.M.FILES:
        p = D / name
        if p.exists():
            yield name, json.loads(p.read_text(encoding='utf-8'))


def test_donnees_bonus_borne_et_coherent():
    n = 0
    for name, doc in _fichiers():
        for o in _walk(doc):
            f = o.get('fusion')
            if not isinstance(f, dict) or 'applique' not in f or 'total' not in o:
                continue
            n += 1
            assert f['bonus'] in (0, 5, 10) and f['applique'] in (0, f['bonus']), (name, o.get('tv'))
            assert f['confirmations'] * 5 == f['bonus']
            if f['bonus']:
                assert f['pilier'] and f['barres_rouges'] >= 3
            assert o.get('grille') != 'etf_oblig', (name, o.get('tv'))
            assert -50 <= o['total'] <= 250
            if isinstance(o.get('points'), dict):
                assert o['points'].get('fusion') == f['applique'], (name, o.get('tv'))
    assert n > 100


def test_donnees_etf_obligataires_sans_fusion_ni_atr():
    for name, doc in _fichiers():
        for o in _walk(doc):
            if o.get('grille') == 'etf_oblig':
                assert 'fusion' not in o and 'atr' not in o, (name, o.get('tv'))


def test_donnees_atr_information_sans_stop():
    n = 0
    for name, doc in _fichiers():
        for o in _walk(doc):
            a = o.get('atr')
            if isinstance(a, dict) and 'paliers' in a:
                n += 1
                assert len(a['paliers']) == 3
                assert 'stop' not in json.dumps(a, ensure_ascii=False).lower()
                p = o.get('points')
                assert not (isinstance(p, dict) and 'atr' in p), 'l\'ATR ne doit jamais entrer dans la note'
    assert n > 100


def test_donnees_meme_titre_meme_note_dans_les_fichiers():
    """Un titre noté avec Fusion a la même note partout où il apparaît (hors plafonds propres à un fichier)."""
    par_tv = {}
    for name, doc in _fichiers():
        for o in _walk(doc):
            f = o.get('fusion')
            if isinstance(f, dict) and 'applique' in f and o.get('tv') and isinstance(o.get('total'), (int, float)):
                par_tv.setdefault(o['tv'], set()).add((o['total'], f['applique']))
    incoherents = {tv: v for tv, v in par_tv.items() if len({b for _, b in v}) > 1}
    assert not incoherents, incoherents


def test_mm40_et_fusion_regles_macd_inchangees():
    """La règle MACD hebdo du titulaire n'est pas touchée par ce chantier."""
    assert FU.SEUIL_BARRES_ROUGES == 3
    pilot = (ROOT / 'src' / 'build_apex_achat_v2_pilot.py').read_text(encoding='utf-8')
    assert 'histo_4_barres_rouges_sous_0' in pilot
