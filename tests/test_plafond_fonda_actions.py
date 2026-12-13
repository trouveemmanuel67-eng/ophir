"""Plafond fonda APEX : note actions plafonnée à 100/250 si fonda < 40,5/81."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

from apply_attention import (  # noqa: E402
    FONDA_SEUIL,
    PLAFOND_FONDA,
    apply_plafond_fonda,
    fonda_faible,
)

FULL = json.loads((ROOT / "data" / "apex_achat_v2_scores_full.json").read_text(encoding="utf-8"))
SITE = json.loads((ROOT / "data" / "apex_achat_v2_site.json").read_text(encoding="utf-8"))
REG = json.loads((ROOT / "config" / "regles.json").read_text(encoding="utf-8"))
JS = (ROOT / "src" / "regles.js").read_text(encoding="utf-8")
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
ATT = (ROOT / "src" / "apply_attention.py").read_text(encoding="utf-8")
SENT = (ROOT / "src" / "apply_sentiment.py").read_text(encoding="utf-8")
MM = (ROOT / "src" / "apply_mm40.py").read_text(encoding="utf-8")

ATTENDU = {
    "NASDAQ:ENPH": 176,
    "NYSE:SMR": 164,
    "AMEX:DNN": 158,
    "NYSE:CCJ": 149,
    "XETR:WAF": 145,
    "NASDAQ:MSTR": 139,
    "EURONEXT:ERA": 134,
    "NASDAQ:HUT": 129,
    "NASDAQ:REAX": 129,
    "SIX:BAER": 124,
    "NYSE:TFII": 123,
    "SIX:SQN": 120,
    "XETR:WCH": 119,
    "XETR:UN0": 116,
    "EURONEXT:ETL": 114,
    "NYSE:GIL": 109,
    "NYSE:IRM": 106,
    "EURONEXT:VLTSA": 101,
}


def _by_tv():
    return FULL.get("by_tv") or {}


def test_constantes_et_hooks():
    assert FONDA_SEUIL == 40.5
    assert PLAFOND_FONDA == 100
    assert "apply_plafond_fonda" in ATT
    assert "apply_plafond_fonda" in SENT
    assert "apply_plafond_fonda" in MM


def test_apply_plafond_actions_seulement():
    rec = {
        "kind": "action",
        "total": 176,
        "total_max": 250,
        "band": "vert",
        "hex": "#22c55e",
        "flag": "vert",
        "av_label": "Favorable",
        "display": "176 / 250",
        "ligne": "RSI +27 · Fond +18 →  176 / 250",
        "fond": {"points": 18, "max": 81},
        "points": {"fondamental": 18, "total": 176},
    }
    apply_plafond_fonda(rec)
    assert rec["total"] == 100
    assert rec["total_avant_plafond"] == 176
    assert rec["plafon_fonda"] is True
    assert rec["band"] == "orange"
    assert "plafonnée fonda" in rec["ligne"]
    assert rec["points"]["fondamental"] == 18
    assert rec["points"]["total"] == 100

    etf = {
        "kind": "etf",
        "total": 176,
        "ligne": "→  176 / 250",
        "fond": {"points": 18, "max": 81},
    }
    apply_plafond_fonda(etf)
    assert etf["total"] == 176
    assert not etf.get("plafon_fonda")

    miss = {
        "kind": "action",
        "total": 150,
        "ligne": "→  150 / 250",
        "band": "vert",
    }
    assert fonda_faible(miss) is True
    apply_plafond_fonda(miss)
    assert miss["total"] == 100

    sous = {
        "kind": "action",
        "total": 90,
        "ligne": "→  90 / 250",
        "fond": {"points": 18, "max": 81},
    }
    apply_plafond_fonda(sous)
    assert sous["total"] == 90
    assert not sous.get("plafon_fonda")


def test_notes_publiees_plafonnees():
    by = _by_tv()
    for tv, avant in ATTENDU.items():
        rec = by.get(tv)
        if rec is None and tv == "NASDAQ:ENPH":
            continue  # ENPH vendu le 11/12/2026 : plus dans les notes publiées
        assert rec is not None, tv
        # Règle : fonda faible => note <= 100. Le plafond n'est marqué que s'il a effectivement ramené la note à 100.
        assert rec["total"] <= 100, (tv, rec["total"])
        if rec.get("plafon_fonda"):
            assert rec["total"] == 100, tv
            avant_pub = rec.get("total_avant_plafond")
            assert avant_pub is not None and avant_pub > 100, (tv, avant_pub)
            assert rec["band"] == "orange"
            assert "plafonnée fonda" in (rec.get("ligne") or ""), tv
        fond = rec.get("fond") or {}
        pts = fond.get("points", (rec.get("points") or {}).get("fondamental"))
        mx = fond.get("max", 81)
        assert pts is None or pts < 40.5
        assert mx in (81, 81.0, None) or mx == 81


def test_site_et_tableau_des_regles():
    for tv in ("NASDAQ:ENPH", "NASDAQ:MSTR", "NYSE:SMR", "EURONEXT:ERA"):
        rec = SITE["by_tv"][tv]
        assert rec["total"] == 100
        assert rec["band"] == "orange"
        assert "plafonnée fonda" in rec["ligne"]
    pf = REG["apex_achat_v2"]["plafond_fonda"]
    assert pf["max"] == 100
    assert pf["seuil_fonda"] == 40.5
    assert "plafond-fonda" in JS
    assert "plafond-fonda" in HTML
    assert "${pfBlock}" in JS and "${pfBlock}" in HTML
    assert "plafonnée à 100" in REG["apex_achat_v2"]["couleurs_echelle"]["regle"]
    import re
    m = re.search(r'<script[^>]*id="dataRegles"[^>]*>', HTML)
    embed = json.loads(HTML[m.end(): HTML.find("</script>", m.end())])
    assert embed["apex_achat_v2"]["plafond_fonda"]["max"] == 100


def test_slim_pilot_conserve_plafond_et_tickers_publies():
    """_slim_pilot doit reproduire le fichier site publié (plafonds + SPCX, sans retirer ces champs)."""
    import json as _json
    from pathlib import Path as _P
    code = (ROOT / "src" / "build.py").read_text(encoding="utf-8")
    start = code.index("def _slim_pilot(raw):")
    end = code.index("\n_pp=", start)
    ns = {"_P": _P, "B": str(ROOT) + "/"}
    exec(code[start:end], ns)  # noqa: S102 — isole la fonction sans lancer le build
    origin = (ROOT / "data" / "apex_achat_v2_site.json").read_text(encoding="utf-8")
    slim = ns["_slim_pilot"]((ROOT / "data" / "apex_achat_v2_pilot.json").read_text(encoding="utf-8"))
    slim_file = slim if slim.endswith("\n") else slim + "\n"
    assert slim_file == origin
    site = _json.loads(origin)
    by = site["by_tv"]
    assert "NASDAQ:SPCX" in by
    for tv in ("NASDAQ:ENPH", "NASDAQ:MSTR", "NYSE:SMR", "EURONEXT:ERA"):
        rec = by[tv]
        assert rec.get("plafon_fonda") is True
        assert "total_avant_plafond" in rec and "av_label" in rec
