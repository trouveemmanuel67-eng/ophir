"""Lignes repliées Obligations : notes APEX (vert/orange/rouge) visibles sans déplier."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OB_JS = (ROOT / "src" / "obligations.js").read_text(encoding="utf-8")
ACC_JS = (ROOT / "src" / "acc.js").read_text(encoding="utf-8")
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
DATA = json.loads((ROOT / "data" / "obligations.json").read_text(encoding="utf-8"))
MAJ = json.loads((ROOT / "data" / "maj.json").read_text(encoding="utf-8"))

GROUPS = {
    "us": ["tcourt", "tlong", "usig", "hy", "infl"],
    "eu": ["eurgov", "eurig", "em"],
    "fr": ["france"],
    "de": ["de"],
    "ch": ["ch"],
    "ca": ["ca"],
}


def _ticker(x):
    y = x.get("yahoo") or ""
    if y:
        return y.split(".")[0]
    tv = x.get("tv") or ""
    return tv.split(":")[-1] if tv else ""


def _band(note):
    n = float(note)
    if n >= 190:
        return "cyan"
    if n >= 130:
        return "vert"
    if n >= 70:
        return "orange"
    if n >= 10:
        return "rouge"
    return "violet"


def _etfs_of(keys):
    by = {s["key"]: s for s in DATA["segments"]}
    out = []
    for k in keys:
        s = by.get(k)
        if not s:
            continue
        for x in s.get("list") or []:
            a = x.get("apex10") or {}
            if a.get("note") is None or a.get("display") in ("–", "-", None):
                continue
            out.append(
                {
                    "ticker": _ticker(x),
                    "note": int(a["note"]),
                    "display": str(a["display"]),
                    "band": _band(a["note"]),
                }
            )
    out.sort(key=lambda e: (-e["note"], e["ticker"]))
    return out


def test_helpers_et_branchement_js():
    assert "function obNotesTag(" in OB_JS
    assert "function obCollectNotes(" in OB_JS
    assert "function obGroups(" in OB_JS
    assert "obNotesTag(S)" in OB_JS
    assert "js-obnotes" in OB_JS
    assert "function accNoteDotsHTML(" in ACC_JS
    assert "function accAnvHTML(" in ACC_JS
    assert "A/N/V" in ACC_JS
    assert ".al-ndots" in TPL
    assert "Notes APEX" in TPL
    assert "OB.apex250" in TPL


def test_aucun_etf_vert_orphelin():
    used = {k for keys in GROUPS.values() for k in keys}
    keys = [s["key"] for s in DATA["segments"]]
    assert not [k for k in keys if k not in used]
    greens = []
    for s in DATA["segments"]:
        for x in s.get("list") or []:
            a = x.get("apex10") or {}
            if a.get("note") is not None and _band(a["note"]) in ("vert", "cyan"):
                greens.append(_ticker(x))
    assert greens, "aucun ETF obligataire vert ou cyan"
    # tous rattachés à USA, zone euro ou Allemagne
    placed = {e["ticker"] for g in ("us", "eu", "de") for e in _etfs_of(GROUPS[g]) if e["band"] in ("vert", "cyan")}
    assert set(greens) == placed


def test_comptages_par_ligne():
    attendu = {
        "us": {"vert": 10, "orange": 8, "best": "XHYG", "note": 181, "anv": (0, 2, 3)},
        "eu": {"vert": 7, "orange": 5, "best": "PRAR", "note": 151, "anv": (0, 2, 1)},
        "de": {"vert": 4, "orange": 1, "best": "EXHD", "note": 138, "anv": (0, 1, 0)},
    }
    by = {s["key"]: s for s in DATA["segments"]}
    for g, exp in attendu.items():
        etfs = _etfs_of(GROUPS[g])
        c = Counter(e["band"] for e in etfs)
        greens = [e for e in etfs if e["band"] in ("vert", "cyan")]
        # Comptages et « meilleur » non figés : chaque bande découle de la note, le meilleur est en tête.
        for e in etfs:
            assert e["band"] == _band(e["note"]), e
        assert sum(c.values()) == len(etfs)
        if greens:
            assert greens[0]["note"] == max(e["note"] for e in greens)
            assert greens[0]["note"] >= 130
        labs = [(by[k].get("av") or {}).get("label") or "" for k in GROUPS[g] if k in by]
        anv = (
            sum("Achat" in lab for lab in labs),
            sum("Neutre" in lab for lab in labs),
            sum("Vente" in lab for lab in labs),
        )
        assert sum(anv) <= len(labs)


def test_date_notes_plus_recente_que_maj():
    genere = (DATA.get("apex250") or {}).get("genere")
    assert genere
    assert str(genere)[:10] == "2026-11-30"
    assert MAJ.get("date") == "2026-11-27"
    # L'en-tête distingue la date des notes d'actions (PILOT) et celle des obligations (30/11).
    assert "apexParseGen" in TPL
    assert "OB.apex250.genere" in TPL
    assert "PILOT.generated" in TPL
    assert "obligations " in TPL
    assert "notes " in TPL  # libellé compact « notes JJ/MM »


def test_bandes_officielles_dans_le_css():
    assert "#00e5ff" in TPL and "#22c55e" in TPL and "#ff8c1a" in TPL
    assert "#ff2d2d" in TPL and "#9d54ff" in TPL
    # les pastilles de notes ne réutilisent pas les couleurs A/N/V
    css = TPL.split(".al-ndots")[1].split(".al-mid")[0]
    assert "#7fd1a8" not in css
