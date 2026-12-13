"""Lignes Crypto compactes, univers BTC / ETH / SOL / MSTR / IB1T."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_titre_et_sources_sans_mention_retiree():
    js = (ROOT / "src" / "tabs.js").read_text(encoding="utf-8")
    assert "BTC, ETH, SOL, MSTR et IB1T · notes APEX" in js
    assert "Bitcoin, Ether, Solana, Strategy (action NASDAQ, proxy bitcoin) et iShares Bitcoin ETP (IB1T, Xetra)" in js
    fiche = js.split("function cxFichesHTML")[1].split("function renderCrypto")[0]
    assert "function cxApexAssets" not in js


def test_ligne_compacte_sans_liq_visible_ni_peur_euphorie():
    js = (ROOT / "src" / "tabs.js").read_text(encoding="utf-8")
    tile = js.split("function cxTile")[1].split("function cxCharts")[0]
    assert "listApexBar" in tile and "forceApex250" in tile
    assert "srCells" not in tile
    assert "cxLiqLine(s)" not in tile
    assert "cxLiqTitle" in tile and "cxLiqBox" in tile
    assert "dualBar(" not in tile
    css = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
    assert "#cxFiches .cx-liq-line{display:none}" in css
    assert "srHead('Actif',100)" not in js and 'srHead("Actif",100)' not in js
    assert "srHead('Actif')" in js or 'srHead("Actif")' in js


def test_gi_recherche_accueil_moyenne_sans_filtre_legacy():
    for rel in ("src/good_invest.js", "src/recherche.js", "src/accueil.js", "src/achatvente.js"):
        txt = (ROOT / rel).read_text(encoding="utf-8")
        assert "cxApexAssets" not in txt


def test_data_cx_reste_index_dans_la_liste_complete():
    js = (ROOT / "src" / "tabs.js").read_text(encoding="utf-8")
    fiche = js.split("function cxFichesHTML")[1].split("function renderCrypto")[0]
    assert "all.indexOf(s)" in fiche
    charts = js.split("function cxCharts")[1].split("function cxFichesHTML")[0]
    assert "F.assets[+det.dataset.cx]" in charts


def test_fiches_et_panier_univers_courant():
    data = json.loads((ROOT / "data" / "crypto_fiches.json").read_text(encoding="utf-8"))
    keys = [a.get("key") for a in data.get("assets") or []]
    assert keys == ["btc", "eth", "sol", "mstr", "ib1t"]
    # Cohérence (au lieu d'un n_moy figé) : la moyenne du panier porte sur toutes les fiches notées.
    noted = [a for a in data.get("assets") or [] if (a.get("apex10") or {}).get("note") is not None]
    panier = data.get("apex10") or {}
    assert panier.get("n_moy") == len(noted)
    assert abs(float(panier["note"]) - sum(float(a["apex10"]["note"]) for a in noted) / len(noted)) <= 1
    tabs = json.loads((ROOT / "data" / "tabs_data.json").read_text(encoding="utf-8"))
    tkeys = [a.get("key") for a in ((tabs.get("crypto") or {}).get("fiches") or {}).get("assets") or []]
    assert tkeys == ["btc", "eth", "sol", "mstr", "ib1t"]
    top = ((tabs.get("crypto") or {}).get("global") or {}).get("top") or []
    known = {"btc", "eth", "usdt", "bnb", "usdc", "sol", "trx", "ada", "doge", "ton", "avax"}
    assert all(str(row[0]).lower() in known for row in top)
