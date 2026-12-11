"""Note APEX de la carte Patrimoine : moyenne pondérée des notes déjà publiées."""
from __future__ import annotations
import pytest

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACC = (ROOT / "src" / "accueil.js").read_text(encoding="utf-8")
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
POS_JS = (ROOT / "src" / "positions.js").read_text(encoding="utf-8")
POS = json.loads((ROOT / "data" / "positions.json").read_text(encoding="utf-8"))
SITE = json.loads((ROOT / "data" / "apex_achat_v2_site.json").read_text(encoding="utf-8"))
SHORT = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
METAUX = json.loads((ROOT / "data" / "metaux.json").read_text(encoding="utf-8"))
OB = json.loads((ROOT / "data" / "obligations.json").read_text(encoding="utf-8"))
BARS = json.loads((ROOT / "data" / "apex_bars.json").read_text(encoding="utf-8"))

MET = {"XAU": "OANDA:XAUUSD", "XAG": "OANDA:XAGUSD", "XPT": "OANDA:XPTUSD", "XPD": "OANDA:XPDUSD"}


def test_methode_dans_le_js():
    assert "Moyenne simple des notes de secteurs" not in ACC
    assert "function homeGlobalNote" in ACC
    assert "function homePosWeight" in ACC
    assert "function homePosPublishedRec" in ACC
    assert "prorata du solde officiel du compte CFD" in ACC
    assert "Moyenne pondérée des notes APEX déjà publiées des positions détenues" in ACC
    assert ACC[ACC.find("function homeGlobalNote"):ACC.find("function homeLatentOf")] in HTML
    assert "Onglets d'abord" in POS_JS
    assert "Onglets d'abord" in HTML
    assert "function apexParseGen" in TPL and "function apexParseGen" in HTML
    assert "obligations " in TPL


def _keys(p):
    raw = [p.get("fiche_tv"), p.get("tv_note"), p.get("tv"), p.get("sous_jacent"), p.get("ticker")]
    out = []
    for k in raw:
        if not k or k == "pas de note":
            continue
        s = str(k)
        for x in (s, s.replace("-CFD", "")):
            if x not in out:
                out.append(x)
            bare = x.split(":")[-1]
            if bare not in out:
                out.append(bare)
            met = MET.get(bare.upper())
            if met and met not in out:
                out.append(met)
    return out


def _tab_notes():
    tab = {}

    def add(tv, tot, band, src):
        if tv and tot is not None and tv not in tab:
            tab[tv] = (src, float(tot), band)

    for r in METAUX.get("rows") or []:
        ml = r.get("mlist") or {}
        for i in [ml.get("head")] + (ml.get("items") or []) + (ml.get("etc_detenus_masques") or []):
            if not i:
                continue
            a = i.get("apex10") or {}
            tot = a.get("total") if a.get("total") is not None else a.get("note")
            add(i.get("tv") or i.get("ticker"), tot, a.get("band"), "metaux")

    def walk(o):
        if isinstance(o, dict):
            a = o.get("apex10") or {}
            tot = a.get("total") if a.get("total") is not None else a.get("note")
            if o.get("tv") and tot is not None and a.get("cap") != "moyenne":
                add(o["tv"], tot, a.get("band"), "oblig")
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(OB)
    return tab


def _note_of(p, tab):
    ks = _keys(p)
    if p.get("type") == "cfd" and p.get("sens") == "short":
        by = SHORT.get("by_tv") or {}
        for k in ks:
            rec = by.get(k)
            if rec and rec.get("note") is not None:
                return float(rec["note"]), "short"
        return None, None
    for k in ks:
        if k in (SITE.get("by_tv") or {}) and SITE["by_tv"][k].get("total") is not None:
            return float(SITE["by_tv"][k]["total"]), "site"
    for k in ks:
        if k in tab:
            return tab[k][1], tab[k][0]
    if p.get("apex_score") is not None:
        return float(p["apex_score"]), "ligne"
    bars = BARS.get("bars") or {}
    for k in ks:
        a = (bars.get(k) or {}).get("apex10") or {}
        tot = a.get("total") if a.get("total") is not None else a.get("note")
        if tot is not None:
            return float(tot), "bars"
    return None, None


def _rows():
    tab = _tab_notes()
    act = [p for p in POS["positions"] if p.get("statut") in ("active", "en_attente")]
    cfds = [p for p in act if p.get("type") == "cfd"]
    expo = sum(float(p.get("exposition_usd") or p.get("valeur_usd") or 0) for p in cfds)
    acct = float(POS["totaux"]["officiels"]["revolut"]["cfd_compte_usd"])
    rows = []
    for p in act:
        if p.get("type") == "cash" or p.get("tab") == "liquidites":
            continue
        note, src = _note_of(p, tab)
        if note is None:
            continue
        val = float(p.get("valeur_usd") or 0)
        w = val / expo * acct if p.get("type") == "cfd" else val
        rows.append({"id": p["id"], "note": note, "w": w, "src": src, "tv": p.get("fiche_tv")})
    return rows


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_note_portefeuille_128_orange_etat_du_jour():
    rows = _rows()
    den = sum(r["w"] for r in rows)
    avg = sum(r["w"] * r["note"] for r in rows) / den
    assert len(rows) == 42  # + short CFD MDLZ 09/12, − long CFD SPCX clôturé le 10/12, − quatre métaux au comptant vendus le 10/12, − short CFD BDX clôturé le 11/12
    assert round(avg) == 123  # − quatre métaux au comptant vendus le 10/12/2026 (129 avant), shorts BDX, GEHC et EG clôturés le 11/12
    by = {r["id"]: r for r in rows}
    assert by["PAAS"]["note"] == 229
    assert by["EH1Y"]["note"] == 160
    assert by["ENPH"]["note"] == 100
    assert by["CFD-SMR"]["note"] == 100
    assert by["ER7"]["note"] == 100
    assert by["CFD-MSTR"]["note"] == 100
    assert "CFD-SPCX" not in by
    assert by["CFD-MDLZ"]["note"] == 122
    for pid in ("CFD-WMT", "CFD-CRL", "CFD-VLTO", "CFD-BBY", "CFD-RVTY", "CFD-DGX",
                "CFD-BRK.B", "CFD-PG", "CFD-GILD", "CFD-CHD", "NVDA", "BKNG"):
        assert pid in by
    assert by["NVDA"]["note"] == 180
    assert by["BKNG"]["note"] == 136
    ids = {p["id"] for p in POS["positions"] if p.get("statut") == "active"}
    assert POS["n_actives"] == 45
    assert "CASH-REV" in ids and "CASH-REV" not in by
    impacts = []
    for r in rows:
        others = [x for x in rows if x is not r]
        wo = sum(x["w"] * x["note"] for x in others) / sum(x["w"] for x in others)
        impacts.append((wo - avg, r["id"], r["note"]))
    impacts.sort(reverse=True)
    top3 = [x[1] for x in impacts[:3]]
    assert top3 == ["TSLA-RSU", "ENPH", "CFD-SMR"]
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert POS["totaux"]["officiels"]["revolut"]["cfd_compte_usd"] == 4996.26


def test_en_tete_dates_reelles():
    assert "PILOT.generated" in TPL and "OB.apex250.genere" in TPL
    # L’en-tête ne doit plus prendre la seule date obligations comme date de toutes les notes.
    assert not re.search(
        r"notesIso=String\(OB\.apex250\.genere\)",
        TPL,
    )
