"""Obligations notées (échelle −50..250) dans Meilleures entrées, mêmes critères que les autres classes."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apex.good_invest import _held, _is_held

GI = json.loads((ROOT / "data" / "good_invest.json").read_text(encoding="utf-8"))
OB = json.loads((ROOT / "data" / "obligations.json").read_text(encoding="utf-8"))
JS = (ROOT / "src" / "good_invest.js").read_text(encoding="utf-8")
PY = (ROOT / "apex" / "good_invest.py").read_text(encoding="utf-8")


def _official_eligibles():
    held = _held()
    rows = []
    for s in OB.get("segments") or []:
        # Les paniers (cap=moyenne) restent hors liste, comme les autres moyennes.
        for e in s.get("list") or []:
            a = e.get("apex10") or {}
            if a.get("note") is None or a.get("cap") == "moyenne":
                continue
            if a.get("scale") != 250 and a.get("total_max") != 250:
                continue
            tv = e.get("tv")
            if not tv:
                continue
            if _is_held(tv, e.get("yahoo"), held):
                continue
            if float(a["note"]) >= 130:
                rows.append((tv, float(a["note"]), s.get("nom") or s.get("key"), e.get("nom") or e.get("name")))
    return rows


def test_code_ignore_anciennes_notes_bars_retirees():
    assert "apex10_retire" in PY
    assert "apex10_retire" in JS


def test_eligibles_officielles_dans_la_liste_avec_la_meme_note():
    by = {x["tv"]: x for x in GI["liste"]}
    elig = _official_eligibles()
    assert len(elig) >= 15
    for tv, note, _seg, _nom in elig:
        assert tv in by, f"{tv} (note officielle {note}) absent des Meilleures entrées"
        assert float(by[tv]["note"]) == note
        assert by[tv].get("tab") == "obligations"
        assert by[tv].get("scale") == 250


def test_ibc5_note_officielle_pas_l_ancienne_barre():
    rec = next(x for x in GI["liste"] if x["tv"] == "XETR:IBC5")
    official = None
    for s in OB["segments"]:
        for e in s.get("list") or []:
            if e.get("tv") == "XETR:IBC5":
                official = float(e["apex10"]["note"])
    assert official == 161
    assert float(rec["note"]) == official


def test_xhyg_detenue_et_paniers_moyenne_exclus():
    tvs = {x["tv"] for x in GI["liste"]}
    assert "XETR:XHYG" not in tvs
    # Paniers de segment (cap=moyenne)
    assert "XETR:EUNH" not in tvs
    assert "XETR:IUSU" not in tvs


def test_prar_exhd_au_seuil():
    by = {x["tv"]: x for x in GI["liste"]}
    assert float(by["XETR:PRAR"]["note"]) == 151
    assert float(by["XETR:EXHD"]["note"]) == 138
