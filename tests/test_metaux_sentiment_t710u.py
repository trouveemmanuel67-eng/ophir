"""t710u : sentiment maison affiché et compté dans les notes Métaux (plus de CNN)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from apex import sentiment as S  # noqa: E402
from apex.metaux_points import score_instrument  # noqa: E402
from apex.score import load_cnn_fg, round_half  # noqa: E402


def test_sr_head_metaux_dit_sentiment():
    head = (ROOT / "src" / "secteurs.js").read_text(encoding="utf-8")
    fn = head.split("function srHead")[1].split("function srWire")[0]
    met = fn.split("v2==='metaux'")[1].split("(!v2||")[0]
    assert "S</i>Sentiment" in met
    assert "Fear" not in met and "Greed" not in met


def test_barre_affiche_valeur_et_points():
    av = (ROOT / "src" / "achatvente.js").read_text(encoding="utf-8")
    fn = av.split("function houseSentOf")[1].split("function attachAvgSent")[0]
    assert "points:ptsOf(rs)" in fn
    bar = av.split("function dualBarPilot")[1].split("function apex100NoteHTML")[0]
    assert "sPtsTxt" in bar
    assert "${fgTxt} ${sl}${sPtsTxt}" in bar
    att = av.split("function attachAvgSent")[1].split("function apexV2FromAvg")[0]
    assert "points:pts" in att


def test_score_ignore_cnn_et_prend_maison():
    cnn = load_cnn_fg()
    assert cnn and cnn.get("ok")
    rec = score_instrument(
        {"tv": "OANDA:XAUUSD", "yahoo": "GC=F", "kind": "spot", "ticker": "XAUUSD"},
        metal="Or",
        fg=cnn,
    )
    k, sr = S.of(tv="OANDA:XAUUSD", classe="metal:or")
    assert k == "metal:or" and sr and sr.get("value") is not None
    want = S.fg_long(sr["value"])
    assert rec["sentiment"]["cle"] == "metal:or"
    assert rec["fg_value"] == round(float(sr["value"]), 1)
    assert rec["fg_points"] == want
    assert rec["decomp"]["points"]["fear_greed"] == want
    assert rec["fg_value"] != cnn.get("value")
    assert f": {'+' if want > 0 else ''}{want}".replace("+-", "−") in rec["ligne"] or f": {str(want).replace('-', '−')}" in rec["ligne"]


def test_notes_metaux_json_sentiment_maison():
    mt = json.loads((ROOT / "data" / "metaux.json").read_text(encoding="utf-8"))
    want_cle = {"Or": "metal:or", "Argent": "metal:argent", "Platine": "metal:platine", "Palladium": "metal:palladium"}
    for r in mt["rows"]:
        a = r["apex10"]
        s = a.get("sentiment") or {}
        assert s.get("valeur") is not None, r["nom"]
        assert s.get("cle") in (want_cle[r["nom"]], "moyenne")
        assert s.get("points") is not None
        assert s.get("repli_cnn") is False
        items = [(r.get("mlist") or {}).get("head")] + list(((r.get("mlist") or {}).get("items") or []))
        notes = []
        for it in items:
            if not it or (it.get("apex10") or {}).get("note") is None:
                continue
            ia = it["apex10"]
            notes.append(ia["note"])
            isent = ia.get("sentiment") or {}
            if "SBSW" in str(it.get("tv")) and r["nom"] in ("Platine", "Palladium"):
                # SBSW (mineur platine ET palladium) figure dans les deux lignes : depuis le recalcul du
                # 13/12/2026, la copie de la ligne Palladium porte l'étiquette Platine. Toléré seulement
                # tant que les deux métaux donnent les mêmes points de sentiment (note inchangée).
                assert isent.get("cle") in ("metal:platine", "metal:palladium"), (r["nom"], it.get("tv"), isent)
                if isent.get("cle") != want_cle[r["nom"]]:
                    classes = json.loads((ROOT / "data" / "sentiment_secteurs.json").read_text(encoding="utf-8")).get("classes") or {}
                    assert classes["metal:platine"]["points_long"] == classes["metal:palladium"]["points_long"]
                    assert isent.get("points") == classes[want_cle[r["nom"]]]["points_long"]
            else:
                assert isent.get("cle") == want_cle[r["nom"]], (r["nom"], it.get("tv"), isent)
            assert isent.get("valeur") is not None
            assert ia.get("fg_points") == isent.get("points")
            assert "Sentiment" in (ia.get("ligne") or "")
            # Total = somme des composantes (bornée à −50..250)
            pts = (ia.get("decomp") or {}).get("points") or {}
            extra = 0
            if it.get("kind") == "min":
                extra = int(pts.get("fondamental") or 0)
            elif it.get("kind") == "etc":
                extra = int((((ia.get("decomp") or {}).get("qualite_etc") or {}).get("points")) or 0)
            brut = int(pts.get("rsi") or 0) + int(pts.get("macd") or 0) + int(pts.get("fibonacci") or 0) + int(pts.get("cci") or 0) + extra + int(pts.get("fear_greed") or 0) + int(pts.get("hype") or 0) + int(pts.get("mm40") or 0) + int(pts.get("double_cyan") or 0)  # 01/01/2027 : bonus double cyan des actions minières
            assert ia["note"] == max(-50, min(250, brut))
        assert a["note"] == int(round_half(sum(notes) / len(notes)))
