"""Garde-fou Meilleures entrées : une action sans bonne fonda est exclue."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apex.good_invest import _fonda_action_ok, _fonda_lookup, _fonda_pts

GI = json.loads((ROOT / "data" / "good_invest.json").read_text(encoding="utf-8"))
JS = (ROOT / "src" / "good_invest.js").read_text(encoding="utf-8")
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


def test_seuil_moitie_du_maximum_sans_flag():
    # Pas de flag unique « fonda bonne » : moitié du max (81/2 = 40,5).
    assert "giFondaActionOk" in JS
    assert "giFondaActionOk" in HTML
    assert "_fonda_action_ok" in (ROOT / "apex" / "good_invest.py").read_text(encoding="utf-8")
    rec = {"kind": "action", "points": {"fondamental": 36}, "fond": {"points": 36, "max": 81}}
    assert _fonda_action_ok("NYSE:CCJ", rec, None, "Canada – Énergie", {"type": "action"}, {"NYSE:CCJ": rec}) is False
    rec45 = {"kind": "action", "fond": {"points": 45, "max": 81}}
    assert _fonda_action_ok("NASDAQ:KLAC", rec45, None, "USA – XLK", {"type": "action"}, {"NASDAQ:KLAC": rec45}) is True
    rec_miss = {"kind": "action"}
    assert _fonda_action_ok("NASDAQ:ZZZ", rec_miss, None, "USA – XLK", {"type": "action"}, {"NASDAQ:ZZZ": rec_miss}) is False


def test_titres_fonda_faible_sortis_et_non_concernes_intacts():
    tvs = {x["tv"] for x in GI["liste"]}
    for tv in ("AMEX:DNN", "NYSE:CCJ", "XETR:WAF", "NASDAQ:MSTR", "NASDAQ:ENPH", "NYSE:SMR", "EURONEXT:ERA"):
        assert tv not in tvs, tv
    # Obligations / métaux / crypto non filtrés par le garde-fou fonda
    assert "XETR:IBC5" in tvs
    assert GI["n"] == 23
    assert GI["n"] == len(GI["liste"])


def test_tri_toujours_par_note():
    notes = [x["note"] for x in GI["liste"]]
    assert notes == sorted(notes, reverse=True)
