"""Filtre d'entrée Meilleures entrées : vrais signaux, pas le Fibonacci historique."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apex.gi_timing import evaluate, timing_entree_ok, is_crypto
from apex.good_invest import _timing_oblig_ok

GI = json.loads((ROOT / "data" / "good_invest.json").read_text(encoding="utf-8"))
OB = json.loads((ROOT / "data" / "obligations.json").read_text(encoding="utf-8"))
JS = (ROOT / "src" / "good_invest.js").read_text(encoding="utf-8")
PY_GI = (ROOT / "apex" / "good_invest.py").read_text(encoding="utf-8")
PY_T = (ROOT / "apex" / "gi_timing.py").read_text(encoding="utf-8")


def _apex10(tv):
    for s in OB.get("segments") or []:
        for e in s.get("list") or []:
            if e.get("tv") == tv:
                return e.get("apex10") or {}, e.get("yahoo")
    return {}, None


def test_code_dans_le_build():
    assert "from .gi_timing import" in PY_GI
    assert "_timing_evaluate" in PY_GI
    assert "timing_entree_ok" in PY_T
    assert "dernier_mouvement" in PY_T
    assert "function giTimingEntreeOk" in JS
    assert "GI_ENTREE_MM40_SEUIL=-5" in JS
    # Le r historique de la note n'est plus un signal, ni en Python ni en JS
    assert "jamais le r historique" in JS or "pas un signal" in PY_T


def test_xdgu_exclu_car_fibo_historique_pas_un_signal():
    """XDGU : RSI 59,2, CCI D 73,31, MM40 +1,6 %, Fibo historique 89 %.

    Le 89 % est le retracement base → ATH depuis le plus haut de 2020
    (15,42 $ le 17/05/2020), pas le dernier mouvement 52 semaines
    (sommet 11,26 $ fin 2025, retracement 30,9 % < 38,2 %).
    """
    a, yahoo = _apex10("XETR:XDGU")
    # Note, RSI et Fibo historique suivent le marché : pas de valeur figée, seulement la cohérence.
    assert -50 <= float(a.get("note")) <= 250
    det = ((a.get("decomp") or {}).get("technique") or {}).get("detail") or {}
    fib_hist = float((det.get("fibonacci") or {}).get("r"))
    assert fib_hist >= 0.382  # le Fibo historique de XDGU reste élevé…
    ev = evaluate(a, tv="XETR:XDGU", yahoo=yahoo, classe="obligations")
    assert ev["fib_hist"] == fib_hist
    assert ev["fib_mvt"] is not None
    assert ev["fib_mvt"] < 0.382
    assert ev["signaux"] == []
    assert ev["ok"] is False
    assert "XETR:XDGU" not in {x["tv"] for x in GI["liste"]}


def test_fibo_historique_seul_ne_passe_pas():
    rec = {"decomp": {"technique": {"detail": {
        "rsi": {"valeur": 59.2},
        "cci": {"valeur": 73.31},
        "fibonacci": {"r": 0.89, "r_pct": 89.0, "palier": "78,6 %"},
    }}, "mm40": {"ecart_pct": 1.62}}}
    assert timing_entree_ok(rec) is False
    rec["decomp"]["technique"]["detail"]["fibonacci"]["kind"] = "dernier_mouvement"
    assert timing_entree_ok(rec) is True


def test_surachat_exclut_meme_avec_signal():
    rec = {"decomp": {"technique": {"detail": {
        "rsi": {"valeur": 61},
        "cci": {"valeur": 10},
    }}, "mm40": {"ecart_pct": -8}}}
    ev = evaluate(rec)
    assert ev["surachat"] is True
    assert ev["ok"] is False


def test_cryptos_non_filtrees():
    assert is_crypto(tv="ETH", tab="crypto") is True
    assert is_crypto(tv="BTC") is True
    assert timing_entree_ok({}, tv="ETH", tab="crypto") is True
    tvs = {x["tv"] for x in GI["liste"]}
    assert "ETH" in tvs
    assert "BTC" in tvs
    assert "CRYPTO:SOLUSD" in tvs


def test_liste_items_portent_les_signaux():
    for rec in GI["liste"]:
        if rec.get("tab") == "crypto":
            continue
        assert rec.get("signaux"), rec["tv"]
        ev = (GI.get("timing_by_tv") or {}).get(rec["tv"]) or {}
        assert ev.get("ok") is True


def test_retournement_dans_le_code():
    assert "evaluate_retournement" in PY_T
    assert "CCI_RETOUR_FENETRE" in PY_T
    assert "Histogramme MACD hebdo en hausse" in PY_T
    assert "function giTimingEntreeOk" in JS
    assert "premier signe de retournement" in JS.lower() or "anti-couteau" in JS


def test_couteaux_mm40_exclus_sauf_signe_macd():
    tvs = {x["tv"] for x in GI["liste"]}
    for tv in ("NASDAQ:KLAC", "NYSE:AG", "NYSE:SBSW", "NYSE:CLS", "XETR:AIXA", "NASDAQ:NVDA"):
        assert tv not in tvs, tv
        ev = evaluate({}, tv=tv)
        assert ev["retournement_ok"] is False
        assert ev["ok"] is False
    assert "XETR:ELG" in tvs
    elg = evaluate({}, tv="XETR:ELG", yahoo="ELG.DE")
    assert elg["histo_up"] is True
    assert "Histogramme MACD hebdo en hausse" in elg["signaux_retournement"]


def test_retournement_hook_synthetique():
    rec = {
        "decomp": {"technique": {"detail": {"rsi": {"valeur": 30}}}, "mm40": {"ecart_pct": -8}},
        "retournement": {"histo_up": True},
    }
    ev = evaluate(rec)  # pas de ticker : hook seul suffit à exiger et à valider
    # sans ticker le hook est lu ; ici pas de hook utilisé si on n'exige pas...
    # on passe un ticker fictif sans hebdo pour exiger le hook
    ev = evaluate(rec, tv="TEST:HOOK")
    # pas de fichier hebdo, hook présent
    assert ev["retournement_ok"] is True
    assert ev["ok"] is True


def test_liste_items_portent_le_retournement():
    for rec in GI["liste"]:
        if rec.get("tab") == "crypto":
            continue
        assert rec.get("signaux_retournement"), rec["tv"]
        ev = (GI.get("timing_by_tv") or {}).get(rec["tv"]) or {}
        assert ev.get("retournement_ok") is True
        assert ev.get("ok") is True
