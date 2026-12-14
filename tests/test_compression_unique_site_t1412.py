"""14/12/2026 : la compression ×0,9 des blocs techniques et du fondamental ne s'applique qu'une fois.

Cause corrigée : compact_rec (build_apex_achat_v2_world.py) ne conservait pas points_brut dans
apex_achat_v2_pilot.json ; apply_attention.py reprenait alors les points déjà compressés comme base
et compressait une seconde fois (GOOGL 108 → 98, plafond fonda appliqué à tort à DVN, MAU, SOI).
La note publiée (apex_achat_v2_site.json, bloc dataPilot du site) doit être celle de scores_full.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

FULL = json.loads((ROOT / "data" / "apex_achat_v2_scores_full.json").read_text(encoding="utf-8"))["by_tv"]
SITE = json.loads((ROOT / "data" / "apex_achat_v2_site.json").read_text(encoding="utf-8"))["by_tv"]
PILOT = json.loads((ROOT / "data" / "apex_achat_v2_pilot.json").read_text(encoding="utf-8"))
COMP = ("rsi", "macd", "fibonacci", "cci", "fondamental")


def _html_pilot():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    i = html.index('id="dataPilot"')
    start = html.index(">", i) + 1
    end = html.index("</script>", start)
    return json.loads(html[start:end].replace("<\\/", "</"))["by_tv"]


def test_compact_rec_conserve_points_brut():
    from build_apex_achat_v2_world import compact_rec
    rec = {
        "tv": "NASDAQ:TEST", "ok": True, "total": 108,
        "points": {"rsi": 9, "macd": 27, "fibonacci": 0, "cci": 0, "fondamental": 63},
        "points_brut": {"rsi": 10, "macd": 30, "fibonacci": 0, "cci": 0, "fondamental": 70},
        "detail": {"fondamental": {"points": 63, "max": 81, "elements": [
            {"id": "roe", "points": 9, "points_brut": 10}]}},
    }
    out = compact_rec(copy.deepcopy(rec))
    assert out.get("points_brut") == rec["points_brut"]
    assert out["fond"]["elements"][0].get("points_brut") == 10


def test_compression_idempotente_apres_compact():
    import apply_attention as AA
    from build_apex_achat_v2_world import compact_rec
    rec = {
        "tv": "NASDAQ:TEST", "ok": True, "kind": "action",
        "points": {"rsi": 9, "macd": 27, "fibonacci": 0, "cci": 0, "fondamental": 63,
                   "fear_greed": 0, "mm40": 15, "hype": -6, "total": 108},
        "points_brut": {"rsi": 10, "macd": 30, "fibonacci": 0, "cci": 0, "fondamental": 70},
        "total": 108,
    }
    out = compact_rec(copy.deepcopy(rec))
    AA.rescale_rec(out)
    assert {k: out["points"][k] for k in COMP} == {k: rec["points"][k] for k in COMP}


def test_note_publiee_egale_scores_full():
    ecarts = []
    for tv, s in SITE.items():
        f = FULL.get(tv)
        if not f or s.get("total") is None or f.get("total") is None:
            continue
        if s["total"] != f["total"]:
            ecarts.append((tv, s["total"], f["total"]))
    assert not ecarts, f"notes publiées différentes de scores_full : {ecarts[:20]}"


def test_points_brut_pilote_egaux_scores_full():
    ecarts = []
    for tv, p in (PILOT.get("by_tv") or {}).items():
        f = FULL.get(tv) or {}
        if not isinstance(f.get("points_brut"), dict) or not isinstance(p.get("points_brut"), dict):
            continue
        if any(p["points_brut"].get(k) != f["points_brut"].get(k) for k in COMP):
            ecarts.append((tv, p["points_brut"], f["points_brut"]))
    assert not ecarts, f"points_brut du pilote déjà compressés : {ecarts[:10]}"


def test_index_datapilot_egal_scores_full():
    H = _html_pilot()
    ecarts = [(tv, h.get("total"), FULL[tv].get("total")) for tv, h in H.items()
              if tv in FULL and h.get("total") is not None and FULL[tv].get("total") is not None
              and h.get("total") != FULL[tv].get("total")]
    assert not ecarts, f"dataPilot de index.html différent de scores_full : {ecarts[:20]}"
