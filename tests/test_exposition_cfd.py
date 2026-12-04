"""APE-127 : exposition CFD quotidienne et module risque."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts")]

from exposition_cfd import alertes, calculer  # noqa: E402

EXPO = json.loads((ROOT / "data" / "exposition_cfd.json").read_text(encoding="utf-8"))
POSJS = (ROOT / "src" / "positions.js").read_text(encoding="utf-8")
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
BUILD = (ROOT / "src" / "build.py").read_text(encoding="utf-8")
DOC = (ROOT / "JOURNAL.md").read_text(encoding="utf-8")


def test_ligne_04_12_cours_actuels():
    ligne = next(x for x in EXPO["lignes"] if x["date"] == "2026-12-04")
    assert ligne["n_lignes"] == 23
    assert ligne["n_long"] == 3 and ligne["n_short"] == 20
    assert ligne["nominal_long_usd"] == 10633.53
    assert ligne["nominal_short_usd"] == 10658.53
    assert ligne["nominal_total_usd"] == 21292.06
    assert ligne["net_usd"] == -25.0
    assert ligne["patrimoine_usd"] == 34465.01
    assert ligne["nominal_pct_patrimoine"] == 61.78
    assert ligne["plus_grosse_ligne"]["ticker"] == "XPD"
    assert ligne["plus_grosse_ligne"]["nominal_usd"] == 7275.91
    assert ligne["plus_grosse_ligne"]["pct_nominal"] == 34.17
    assert ligne["marge_utilisee_usd"] == 2358.65
    assert "CFD-XPD" in ligne["marge_sans_relecture"] and "CFD-SMR" in ligne["marge_sans_relecture"]
    assert "CFD-CHD" in ligne["ordres_en_attente_exclus"]
    assert any("25 %" in a and "XPD" in a for a in ligne["alertes"])
    # Pas de ligne de la veille : pas d'alerte de variation du net
    assert all("points de pourcentage" not in a for a in ligne["alertes"])
    rec = calculer()
    assert rec["nominal_total_usd"] == ligne["nominal_total_usd"]
    assert rec["plus_grosse_ligne"]["pct_nominal"] == 34.17


def test_alerte_variation_net():
    veille = {"date": "2026-12-03", "net_pct_patrimoine": 12.0}
    auj = {"date": "2026-12-04", "net_pct_patrimoine": 1.0, "plus_grosse_ligne": {"ticker": "XPD", "pct_nominal": 10}}
    w = alertes(auj, veille)
    assert any("10 points" in x or "points de pourcentage" in x for x in w)


def test_affichage_et_doc():
    assert "function posExpoCfdHTML" in POSJS
    assert "dataExpoCfd" in TPL and "__EXPO_CFD__" in TPL
    assert "__EXPO_CFD__" in BUILD
    assert "30" in DOC and "25 %" in DOC and "journal_ajouter.py" in DOC
    assert "--stop" in DOC and "--objectif" in DOC
