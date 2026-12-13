"""t917u : chaque note affichée dans les récits (narratif) et les scénarios correspond aux données publiées,
et « en position » correspond aux positions actuelles."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
os.environ.setdefault("APEX_ROOT", str(ROOT))

import sync_notes_recits as S  # noqa: E402


def _chips():
    N = json.loads((ROOT / "data" / "narratif.json").read_text(encoding="utf-8"))
    out = []

    def walk(o):
        if isinstance(o, dict):
            if "ticker" in o and ("raison" in o or "note" in o):
                out.append(o)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(N)
    return out


def _expected(tk, tv=None):
    sens = S.held_sens(tk, tv)
    if sens == "short":
        n = S.short_note(tk, tv)
        if n is not None:
            return n, sens
    return S.long_note(tk, tv), sens


def test_pastilles_narratif_notes_a_jour():
    chips = _chips()
    assert chips
    bad = []
    for c in chips:
        exp, sens = _expected(c["ticker"], c.get("tv"))
        if exp is not None and c.get("note") != exp:
            bad.append((c["ticker"], c.get("note"), exp))
    assert not bad, bad


def test_pastilles_narratif_positions_a_jour():
    bad = []
    for c in _chips():
        _, sens = _expected(c["ticker"], c.get("tv"))
        if bool(c.get("en_position")) != (sens is not None) or (c.get("sens") or None) != sens:
            bad.append((c["ticker"], c.get("en_position"), c.get("sens"), sens))
        if not c.get("en_position") and "en position" in str(c.get("raison") or "").lower():
            bad.append((c["ticker"], "texte « en position » alors que non détenu"))
    assert not bad, bad


def test_scenarios_notes_a_jour():
    Sc = json.loads((ROOT / "data" / "scenarios.json").read_text(encoding="utf-8"))
    bad = []
    for t in Sc.get("themes") or []:
        for x in (t.get("actifs") or {}).get("gagnants") or []:
            tks = S.SC_TICKERS.get(x.get("n"))
            if not tks or x.get("note") is None:
                continue
            exp = S._note_ticker(tks[0])
            if exp is not None and x["note"] != exp:
                bad.append((x["n"], x["note"], exp))
    assert not bad, bad


def test_sync_dans_la_chaine():
    sh = (ROOT / "src" / "recalcul_complet.sh").read_text(encoding="utf-8")
    assert "step sync_notes_recits.py" in sh
    assert sh.index("step sync_notes_recits.py") > sh.index("step build_good_invest.py")
    assert sh.index("step sync_notes_recits.py") < sh.index("step build.py")
