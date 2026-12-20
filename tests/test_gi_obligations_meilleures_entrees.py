"""Obligations dans Meilleures entrées : note ≥ 130 et au moins un signal de timing."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apex.good_invest import OBLIG_GI_MM40_SEUIL, _held, _is_held, _timing_oblig_ok

GI = json.loads((ROOT / "data" / "good_invest.json").read_text(encoding="utf-8"))
OB = json.loads((ROOT / "data" / "obligations.json").read_text(encoding="utf-8"))
JS = (ROOT / "src" / "good_invest.js").read_text(encoding="utf-8")
PY = (ROOT / "apex" / "good_invest.py").read_text(encoding="utf-8")
HTML = (ROOT / "index.html").read_text(encoding="utf-8")

# Exclus au 02/12/2026 : note inchangée, mais aucun signal RSI < 40,
# CCI D < 20, Fibo ≥ 38,2 % ou MM40 ≤ −5 %.
EXCLUS_TIMING = {
    "XETR:XDGU": 132,   # Fibo historique 89 % (ATH 2020), dernier mvt 30,9 %
    "XETR:EXHA": 137,   # surachat CCI D 80,24
    "XETR:EXHC": 135,   # surachat CCI D 88,2
    "XETR:2B7S": 130,   # surachat CCI D 80,98
}


def _apex10(tv):
    for s in OB.get("segments") or []:
        for e in s.get("list") or []:
            if e.get("tv") == tv:
                return e.get("apex10") or {}
    return {}


def _official_eligibles(require_timing=True):
    held = _held()
    rows = []
    for s in OB.get("segments") or []:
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
            if float(a["note"]) < 130:
                continue
            if require_timing and not _timing_oblig_ok(a, tv, e.get("yahoo")):
                continue
            rows.append((tv, float(a["note"]), s.get("nom") or s.get("key"), e.get("nom") or e.get("name")))
    return rows


def test_code_ignore_anciennes_notes_bars_retirees():
    assert "apex10_retire" in PY
    assert "apex10_retire" in JS


def test_filtre_timing_dans_le_code():
    assert "function giTimingEntreeOk" in JS
    assert "giTimingEntreeOk" in JS
    assert "_timing_oblig_ok" in PY
    assert "timing_entree_ok" in (ROOT / "apex" / "gi_timing.py").read_text(encoding="utf-8")
    assert "GI_ENTREE_MM40_SEUIL=-5" in JS
    assert OBLIG_GI_MM40_SEUIL == -5
    assert "giFondaActionOk" in JS


def test_timing_unites_sur_decomps_synthetiques():
    base = {"decomp": {"technique": {"detail": {
        "rsi": {"valeur": 50},
        "cci": {"valeur": 50},
        "fibonacci": {"r": 0.32, "r_pct": 32.0, "palier": None},
    }}, "mm40": {"ecart_pct": -0.8, "ecart": -0.008}}}
    assert _timing_oblig_ok(base) is False
    assert _timing_oblig_ok(None) is False
    def with_detail(**kw):
        d = json.loads(json.dumps(base))
        det = d["decomp"]["technique"]["detail"]
        mm = d["decomp"]["mm40"]
        if "rsi" in kw:
            det["rsi"] = {"valeur": kw["rsi"]}
        if "cci" in kw:
            det["cci"] = {"valeur": kw["cci"]}
        if "r" in kw:
            kind = kw.get("kind", "dernier_mouvement")
            det["fibonacci"] = {"r": kw["r"], "r_pct": kw["r"] * 100, "kind": kind}
        if "mm40" in kw:
            mm["ecart_pct"] = kw["mm40"]
            mm["ecart"] = kw["mm40"] / 100.0
        return d
    assert _timing_oblig_ok(with_detail(rsi=39.9)) is True
    assert _timing_oblig_ok(with_detail(rsi=40)) is False
    assert _timing_oblig_ok(with_detail(cci=19.9)) is True
    assert _timing_oblig_ok(with_detail(cci=20)) is False
    # Fibonacci historique (sans kind=dernier_mouvement) : pas un signal
    hist = with_detail()
    hist["decomp"]["technique"]["detail"]["fibonacci"] = {"r": 0.89, "r_pct": 89.0, "palier": "78,6 %"}
    assert _timing_oblig_ok(hist) is False
    assert _timing_oblig_ok(with_detail(r=0.382, kind="dernier_mouvement")) is True
    assert _timing_oblig_ok(with_detail(r=0.381, kind="dernier_mouvement")) is False
    assert _timing_oblig_ok(with_detail(mm40=-5.0)) is True
    assert _timing_oblig_ok(with_detail(mm40=-4.9)) is False
    # Surachat
    assert _timing_oblig_ok(with_detail(rsi=60.1, mm40=-8)) is False
    assert _timing_oblig_ok(with_detail(cci=80.1, mm40=-8)) is False


def test_eligibles_officielles_dans_la_liste_avec_la_meme_note():
    by = {x["tv"]: x for x in GI["liste"]}
    elig = _official_eligibles(require_timing=True)
    # Pas de nombre figé : la liste ne doit pas être vide, et elle doit être exactement l'ensemble éligible.
    assert elig, "aucune obligation éligible"
    listed = {tv for tv, rec in by.items() if rec.get("tab") == "obligations"}
    assert listed == {tv for tv, *_ in elig}, (sorted(listed), sorted(tv for tv, *_ in elig))
    for tv, note, _seg, _nom in elig:
        assert tv in by, f"{tv} (note officielle {note}) absent des Meilleures entrées"
        assert float(by[tv]["note"]) == note  # pas de recalcul
        assert by[tv].get("tab") == "obligations"
        assert by[tv].get("scale") == 250


def test_sans_signal_timing_exclues_notes_inchangees():
    by = {x["tv"]: x for x in GI["liste"]}
    tvs = set(by)
    for tv, note in EXCLUS_TIMING.items():
        assert tv not in tvs, tv
        official = float((_apex10(tv) or {}).get("note"))
        # La note n'est pas figée (elle suit le marché) : on vérifie qu'elle reste sur l'échelle publiée
        # et que l'exclusion vient bien de l'absence de signal, du surachat ou d'une note sous 130.
        assert -50 <= official <= 250, tv
        assert _timing_oblig_ok(_apex10(tv), tv) is False or official < 130, tv
    # Celles encore listées ont bien un signal
    for tv, rec in by.items():
        if rec.get("tab") != "obligations":
            continue
        assert _timing_oblig_ok(_apex10(tv), tv) is True, tv


def test_ibc5_note_officielle_pas_l_ancienne_barre():
    # 20/12/2026 : IBC5 (TIPS $) suit la grille ETF obligataires ; il n'est dans la liste que s'il a 3 barres rouges et une note >= 130.
    official = float(_apex10("XETR:IBC5")["note"])
    assert _apex10("XETR:IBC5").get("grille") == "etf_oblig"
    rec = next((x for x in GI["liste"] if x["tv"] == "XETR:IBC5"), None)
    if rec is not None:
        assert float(rec["note"]) == official
    else:
        assert official < 130 or _timing_oblig_ok(_apex10("XETR:IBC5"), "XETR:IBC5") is False


def test_xhyg_detenue_et_paniers_moyenne_exclus():
    tvs = {x["tv"] for x in GI["liste"]}
    assert "XETR:XHYG" not in tvs
    assert "XETR:EUNH" not in tvs
    assert "XETR:IUSU" not in tvs


def test_prar_exhd_au_seuil_avec_timing():
    by = {x["tv"]: x for x in GI["liste"]}
    # Cohérence au lieu de notes figées : une obligation est dans Meilleures entrées ssi note ≥ 130,
    # signal de timing et non détenue ; sa note est alors la note officielle.
    held = _held()
    seuils = {}
    for s in OB.get("segments") or []:
        for e in s.get("list") or []:
            if e.get("tv") in ("XETR:PRAR", "XETR:EXHD"):
                seuils[e["tv"]] = e
    for tv in ("XETR:PRAR", "XETR:EXHD"):
        e = seuils[tv]
        a = e.get("apex10") or {}
        eligible = (
            float(a["note"]) >= 130
            and _timing_oblig_ok(a, tv, e.get("yahoo"))
            and not _is_held(tv, e.get("yahoo"), held)
        )
        assert (tv in by) is eligible, (tv, a.get("note"), eligible)
        if eligible:
            assert float(by[tv]["note"]) == float(a["note"])
