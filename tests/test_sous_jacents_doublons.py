"""Anti-doublon Meilleures entrées / Meilleurs SHORT : même sous-jacent, toutes formes."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apex import sous_jacents as SJ
from apex.good_invest import _held, _is_held

GI = json.loads((ROOT / "data" / "good_invest.json").read_text(encoding="utf-8"))
JS = (ROOT / "src" / "good_invest.js").read_text(encoding="utf-8")
SHORT = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
CFG = json.loads((ROOT / "config" / "sous_jacents.json").read_text(encoding="utf-8"))

ETC_EXCLUS = {
    "LSE:ISLN": "XAG",
    "LSE:IGLN": "XAU",
    "LSE:IPLT": "XPT",
    "LSE:IPDM": "XPD",
}


def test_table_et_js_alignes():
    assert (ROOT / "config" / "sous_jacents.json").exists()
    ids = [g["id"] for g in CFG["groupes"]]
    assert ids == ["or", "argent", "platine", "palladium", "btc", "eth", "sol", "brookfield_infrastructure", "hy_eur"]
    for g in CFG["groupes"]:
        # le premier ticker du groupe est présent dans le JS (sauf le groupe des ETF obligataires euro high yield,
        # appliqué côté Python dans Meilleures entrées : 20/12/2026)
        if g["id"] == "hy_eur":
            continue
        assert f"'{g['tickers'][0]}'" in JS
    assert "RGLD" in CFG["non_doublons"]
    assert "MSTR" in CFG["non_doublons"]


def test_or_spot_exclut_etc_pas_rgld():
    held = set()
    SJ.add_position_keys(held, {"ticker": "XAU", "fiche_tv": "XAU", "statut": "active"})
    assert SJ.is_held(("LSE:IGLN", "IGLN"), held)
    assert SJ.is_held(("XETR:GLDA", "GLDA.DE"), held)
    assert SJ.is_held(("OANDA:XAUUSD",), held)
    assert not SJ.is_held(("NASDAQ:RGLD", "RGLD"), held)
    assert not SJ.is_held(("NYSE:AG", "AG"), held)
    assert not SJ.is_held(("NASDAQ:NVDA",), held)


def test_cfd_short_exclut_meme_action_en_long():
    held = set()
    SJ.add_position_keys(held, {
        "ticker": "COST-CFD", "sous_jacent": "COST",
        "fiche_tv": "NASDAQ:COST", "type": "cfd", "sens": "short", "statut": "active",
    })
    assert SJ.is_held(("NASDAQ:COST", "COST"), held)
    assert not SJ.is_held(("NASDAQ:NVDA",), held)


def test_etc_metaux_sortis_minieres_et_cryptos_restent():
    tvs = {x["tv"] for x in GI["liste"]}
    for tv in ETC_EXCLUS:
        assert tv not in tvs, tv
    # Minières / redevances : pas des doublons d'ETC (le filtre de
    # retournement peut les exclure pour une autre raison).
    held = _held()
    assert not _is_held("NASDAQ:RGLD", "RGLD", held)
    assert not _is_held("NYSE:AG", "AG", held)
    assert not _is_held("NYSE:SBSW", "SBSW", held)
    # ETH et SOL restent (non détenus). BTC est détenu (Revolut X + IB1T) : sorti de la liste.
    assert "ETH" in tvs
    assert "BTC" not in tvs
    assert "CRYPTO:SOLUSD" in tvs
    assert GI["n"] == 23
    assert GI["n"] == len(GI["liste"])


def test_crypto_detenue_exclue_et_sol_non_detenue():
    held = _held()
    # BTC spot Revolut X et ETP IB1T (courtage) : même sous-jacent, tous deux détenus
    assert _is_held("BTC", "BTC-USD", held)
    assert _is_held("XETR:IB1T", "IB1T.DE", held)
    assert SJ.underlying_id("IB1T") == "btc"
    # 15/12/2026 : ETH spot acheté (4 h 11) ; l'ancien constat « ETH non détenu » ne vaut plus.
    assert _is_held("ETH", "ETH-USD", held)
    gi = {x["tv"] for x in GI["liste"]}
    short = set(SHORT.get("liste") or [])
    eth_formes = ("ETH", "ETH-USD", "CRYPTO:ETHUSD", "BITSTAMP:ETHUSD", "NASDAQ:ETHA", "AMEX:ETHE", "XETR:CETH")
    for tv in eth_formes:
        assert tv not in gi, tv
        assert tv not in short, tv
    # BTC et actifs liés au bitcoin (IB1T détenu) exclus des deux listes
    for tv in ("BTC", "BTC-USD", "CRYPTO:BTCUSD", "XETR:IB1T", "NASDAQ:IBIT"):
        assert tv not in gi, tv
        assert tv not in short, tv
    # 16/12/2026 : SOL spot acheté sur Revolut X (6 h 58) ; il doit être vu comme détenu et exclu des deux listes.
    assert _is_held("CRYPTO:SOLUSD", "SOL-USD", held)
    for tv in ("SOL", "SOL-USD", "CRYPTO:SOLUSD"):
        assert tv not in gi, tv
        assert tv not in short, tv


def test_shorts_deja_detenus_toujours_exclus_liste_inchangee():
    liste = SHORT.get("liste") or []
    assert liste[:10] == [
        "NYSE:BDX", "NYSE:SJM", "NYSE:MDT", "NASDAQ:GEHC", "NYSE:EG",
        "NASDAQ:REGN", "NYSE:CL", "NYSE:TMO", "NYSE:MA", "NYSE:MRSH",
    ]
    by = SHORT.get("by_tv") or {}
    assert by["NASDAQ:COST"]["held_position"] is True
    assert "NASDAQ:COST" not in liste
    # Un long SMR / BKNG n'est pas dans cette liste (univers différent),
    # mais le marqueur anti-doublon s'applique : un titre du même sous-jacent
    # déjà détenu serait held_position.
    from src.score_held_shorts import mark_held
    doc = json.loads(json.dumps(SHORT))
    mark_held(doc)
    assert doc["liste"] == liste


def test_mstr_detenue_pas_comptee_comme_btc():
    """MSTR est détenu (CFD long) mais reste un proxy, pas un ETP Bitcoin."""
    held = _held()
    assert _is_held("NASDAQ:MSTR", "MSTR", "MSTR-CFD", held)
    assert SJ.underlying_id("MSTR") != "btc"
    assert "MSTR" in CFG["non_doublons"]
