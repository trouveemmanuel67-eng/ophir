"""t744u / APE-90 : critère « niveau des taux » (75 pts, 30 %) dans la note Obligations."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apex.long250 import (
    OBLIG_FOND_MAX, OBLIG_FG_MAX, OBLIG_NEUTRE, OBLIG_TAUX_MAX,
    taux_niveau_points, ref_taux_key, oblig_taux, scale_oblig_int,
    scale_tech_oblig, scale_oblig_fond,
)

RG = json.loads((ROOT / "config" / "regles.json").read_text(encoding="utf-8"))
OB = json.loads((ROOT / "data" / "obligations.json").read_text(encoding="utf-8"))
JS_AV = (ROOT / "src" / "achatvente.js").read_text(encoding="utf-8")
JS_OB = (ROOT / "src" / "obligations.js").read_text(encoding="utf-8")
JS_RG = (ROOT / "src" / "regles.js").read_text(encoding="utf-8")


def test_points_lineaires_0_75():
    assert taux_niveau_points(1.0, 1.0, 5.0) == 0
    assert taux_niveau_points(5.0, 1.0, 5.0) == 75
    assert taux_niveau_points(3.0, 1.0, 5.0) == 38  # milieu
    assert taux_niveau_points(3.0, 1.0, 5.0, 75) == OBLIG_NEUTRE
    assert taux_niveau_points(None, 1.0, 5.0) is None
    assert taux_niveau_points(3.0, 2.0, 2.0) is None


def test_reference_par_segment_et_maturite():
    k, ad, r = ref_taux_key("eurgov", "Amundi Prime Euro Government Bond UCITS ETF")
    assert k == "DE10" and r is None and ad is None
    k, ad, r = ref_taux_key("tcourt", "iShares $ Treasury Bond 1-3yr UCITS ETF")
    assert k == "US2" and ad and "2 ans" in ad
    k, ad, r = ref_taux_key("tlong", "Amundi US Treasury Bond Long Dated UCITS ETF")
    assert k == "US10" and ad is None
    k, ad, r = ref_taux_key("de", "iShares eb.rexx Government Germany 2.5-5.5yr UCITS ETF (DE)")
    assert k == "DE2" and ad and "Bund 2 ans" in ad
    k, ad, r = ref_taux_key("hy", "Xtrackers II EUR High Yield Corporate Bond UCITS ETF")
    assert k == "DE10"
    k, ad, r = ref_taux_key("hy", "iShares Broad $ High Yield Corp Bond UCITS ETF EUR Hedged")
    assert k == "US10"
    k, ad, r = ref_taux_key("infl", "iShares $ TIPS UCITS ETF EUR Hedged (Acc)")
    assert k == "US10"
    k, ad, r = ref_taux_key("em", "PIMCO Advantage Emerging Markets Local Bond UCITS ETF")
    assert k is None and r and "local" in r.lower()
    k, ad, r = ref_taux_key("em", "BNP Paribas Easy JPM ESG EMBI Global Diversified UCITS ETF EUR Hedged")
    assert k == "US10" and r is None
    k, ad, r = ref_taux_key("france", "OAT 2,75 % oct. 2027", resid_ans=1.0)
    assert k == "FR10" and ad and "2 ans" in ad  # OAT 2 ans indisponible, repli 10 ans
    k, ad, r = ref_taux_key("france", "OAT 4,00 % avr. 2060", resid_ans=33.0)
    assert k == "FR10" and ad is None


def test_echelle_autres_criteres():
    assert scale_oblig_int(30) == 21
    assert scale_oblig_int(20) == 14
    assert scale_oblig_int(10) == 7
    assert scale_oblig_int(50) == 35
    assert scale_oblig_int(0) == 0
    t = scale_tech_oblig({"rsi": 30, "macd": 10, "fibonacci": 20, "cci": 20})
    assert t == {"rsi": 21, "macd": 7, "fibonacci": 14, "cci": 14}
    fel = scale_oblig_fond([{"id": "x", "ok": True, "nc": False, "max": 10, "points": 10, "label": "x"}])
    assert fel[0]["max"] == 7 and fel[0]["points"] == 7
    pts = RG["apex_obligations"]["points"]
    assert pts["taux"] == 75
    assert pts["rsi"] + pts["macd"] + pts["fibonacci"] + pts["cci"] == 77
    assert pts["fondamental"] == OBLIG_FOND_MAX == 63
    assert pts["fear_greed"] == OBLIG_FG_MAX == 35
    assert pts["taux"] + 77 + 63 + 35 == 250
    assert pts["mm40"] == 30
    # Les autres classes ne sont pas touchées.
    en = RG["apex_energie"]["points"]
    assert en["rsi"] == 30 and en["fondamental"] == 90 and en["fear_greed"] == 50
    assert "taux" not in en


def test_notes_recalculees_prar_et_references():
    prar = None
    for s in OB["segments"]:
        for e in s.get("list") or []:
            if e.get("tv") == "XETR:PRAR":
                prar = e
    assert prar and prar.get("apex10")
    a = prar["apex10"]
    tx = (a.get("decomp") or {}).get("taux") or a.get("taux")
    assert tx, "détail du critère taux manquant sur PRAR"
    assert tx["nom"] == "Bund 10 ans"
    assert tx["etat"] == "ok"
    assert tx["points"] == a["decomp"]["points"]["Taux"]
    assert 0 <= tx["points"] <= 75
    assert tx["min_10y"] < tx["max_10y"]
    assert a["decomp"]["fondamental"]["max"] == 63
    # Technique plafonnée au nouveau barème
    pts = a["decomp"]["points"]
    assert pts["MACD"] <= 21 and pts["Fibo"] <= 21 and pts["RSI"] <= 21 and pts["CCI"] <= 14
    # PEML : neutre (devises locales)
    peml = next(e for s in OB["segments"] if s["key"] == "em" for e in (s.get("list") or []) if e.get("tv") == "XETR:PEML")
    t2 = (peml["apex10"].get("decomp") or {}).get("taux") or peml["apex10"].get("taux")
    assert t2["etat"] == "neutre" and t2["points"] == OBLIG_NEUTRE
    # Court US : Treasury 2 ans
    iusu = next(s for s in OB["segments"] if s["key"] == "tcourt")
    t3 = (iusu["apex10_panier"].get("decomp") or {}).get("taux") or iusu["apex10_panier"].get("taux")
    assert t3["nom"] == "Treasury 2 ans US"
    assert t3.get("adaptation")


def test_affichage_compact_et_regles():
    assert "function tauxOf(" in JS_AV
    assert "function tauxTip(" in JS_AV
    assert "pilot-tx" in JS_AV
    assert "function obTauxTag(" in JS_OB
    assert "obTauxTag(r)" in JS_OB
    assert "data-group=\"taux\"" in JS_RG
    assert "Niveau des taux" in JS_RG
