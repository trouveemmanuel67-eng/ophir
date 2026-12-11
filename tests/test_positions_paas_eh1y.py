"""Spot PAAS exécuté et EH1Y passé en position spot (01/12/2026), patrimoine officiel inchangé."""
from __future__ import annotations
import pytest

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POS = json.loads((ROOT / "data" / "positions.json").read_text(encoding="utf-8"))
REV = json.loads((ROOT / "data" / "positions_revolut.json").read_text(encoding="utf-8"))
GI = json.loads((ROOT / "data" / "good_invest.json").read_text(encoding="utf-8"))
HTML = (ROOT / "index.html").read_text(encoding="utf-8")

FX = 1.094571
LAYOUT = "https://www.tradingview.com/chart/lGi0h59c/?symbol="


def _by_id(book):
    return {p["id"]: p for p in book["positions"]}


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_paas_pru_hors_frais_et_classement_miniere():
    p = _by_id(POS)["PAAS"]
    r = _by_id(REV)["PAAS"]
    assert p["statut"] == "active"
    assert p["courtier"] == "revolut"
    assert p["ticker"] == "PAAS"
    assert p["fiche_tv"] == "NYSE:PAAS"
    assert p["fiche_proxy"] is False
    assert p["tab"] == "metaux"
    assert p["section"] == "Canada – Matériaux"
    assert "argent" in (p.get("sous_section") or "").lower()
    assert p["pays"] == "Canada"
    assert p["quantite"] == 15.33578913
    assert p["prix_moyen"] == 35.18
    assert p["cours"] == 35.86
    assert p["devise"] == "USD"
    assert p["investi"] == 539.51
    assert p["valeur"] == 549.94
    assert p["investi_usd"] == 539.51
    assert p["valeur_eur"] == 502.43
    assert p["pnl_valeur"] == 10.43
    assert p["pnl_pct"] == 1.93
    assert p["frais_achat_usd"] == 1.10
    assert p["cout_total_eur"] == 500.0
    assert p["pru_convention"] == "hors_frais"
    assert "1,10" not in str(p["prix_moyen"])
    assert p["date_execution"] == "2026-12-01T20:18:00+01:00"
    assert p["date_entree"] == "2026-12-01"
    assert p["apex_score"] == 229
    assert p["apex_label"] == "cyan"
    assert r["quantite"] == p["quantite"]
    assert r["prix_moyen"] == p["prix_moyen"]
    assert r["investi"] == p["investi"]
    assert r["date_execution"] == p["date_execution"]
    assert r["tab"] == "metaux"


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_eh1y_position_spot_active_pru_hors_frais():
    p = _by_id(POS)["EH1Y"]
    r = _by_id(REV)["EH1Y"]
    assert p["statut"] == "active"
    assert p["courtier"] == "revolut"
    assert p["fiche_tv"] == "XETR:EH1Y"
    assert p["tab"] == "obligations"
    assert p["quantite"] == 106.85224839
    assert p["prix_moyen"] == 4.67
    assert p["cours"] == 4.6861
    assert p["devise"] == "EUR"
    assert p["investi"] == 499.00
    assert p["valeur"] == 500.72
    assert p["valeur_usd"] == 548.07
    assert p["pnl_valeur"] == 1.72
    assert p["pnl_pct"] == 0.34
    assert p["frais_achat_eur"] == 1.00
    assert p["cout_total_eur"] == 500.0
    assert p["debit_usd"] == 544.39
    assert p["debit_eur"] == 500.0
    assert p["pru_convention"] == "hors_frais"
    assert p["date_ordre"] == "2026-12-01T20:29:00+01:00"
    assert p["date_execution"] == "2026-12-01"  # heure exacte non relue, non inventée
    assert p["date_entree"] == "2026-12-01"
    assert p["date_achat"] == "2026-12-01"
    assert "T" not in str(p["date_execution"])
    assert "expiration" not in p or p.get("expiration") in (None, "")
    assert r["statut"] == "active"
    assert r["date_ordre"] == p["date_ordre"]
    assert r["date_execution"] == "2026-12-01"
    assert r["date_entree"] == "2026-12-01"
    assert POS["n_en_attente"] == 1
    assert REV["n_en_attente"] == 1
    assert POS["n_actives"] == 45
    assert REV["n_actives"] == 42


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_patrimoine_officiel_inchange():
    R = POS["totaux"]["courtiers"]["revolut"]
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert POS["totaux"]["patrimoine_eur"] == 32229.44
    assert R["compte_courtage_usd"] == 10128.42
    assert R["cfd_compte_usd"] == 4996.26
    assert R["matieres_usd"] == 2175.19
    cash = _by_id(POS)["CASH-REV"]
    assert cash["valeur_usd"] == 2678.11
    assert "à relire" in POS["totaux"]["entete_detail"]
    # Les débits 500 € / 544,39 $ ne sont pas déduits du reliquat de calage.
    assert "n'est réduit ni de 500 € ni de 544,39 $" in POS["totaux"]["entete_detail"]


def test_eh1y_et_paas_sortis_des_meilleures_entrees():
    tvs = {x["tv"] for x in GI["liste"]}
    assert "NYSE:PAAS" not in tvs
    assert "XETR:EH1Y" not in tvs
    assert GI["n"] == 23
    assert GI["n"] == len(GI["liste"])
    start = HTML.find('id="dataGi">') + len('id="dataGi">')
    end = HTML.find("</script>", start)
    embed = json.loads(HTML[start:end])
    embed_tv = {x["tv"] for x in embed["liste"]}
    assert "NYSE:PAAS" not in embed_tv
    assert "XETR:EH1Y" not in embed_tv
    assert embed["n"] == 23


def test_symbole_tv_paas():
    assert LAYOUT + "NYSE:PAAS" == "https://www.tradingview.com/chart/lGi0h59c/?symbol=NYSE:PAAS"
    assert _by_id(POS)["PAAS"]["fiche_tv"] == "NYSE:PAAS"
    assert _by_id(POS)["EH1Y"]["fiche_tv"] == "XETR:EH1Y"

@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_eramet_vente_en_attente_ouverture_02_12():
    p = _by_id(POS)["ER7"]
    r = _by_id(REV)["ER7"]
    assert p["statut"] == "active"
    assert r["statut"] == "active"
    assert p.get("vente_en_attente") is True
    assert r.get("vente_en_attente") is True
    mark = p.get("vente_en_attente_libelle") or ""
    note = p.get("vente_en_attente_note") or ""
    assert "vente en attente (ouverture 02/12)" in mark.lower() or "vente en attente (ouverture 02/12)" in note.lower()
    assert p["vente_credit_estime"] == 494.41
    assert p["vente_valeur_estimee"] == 495.41
    assert p["vente_frais_eur"] == 1.00
    assert p["vente_prix_estime"] == 18.52
    assert p["vente_date_ouverture"] == "2026-12-02"
    assert p["vente_reglement"] == "2026-12-04"
    assert p["quantite"] == 26.74973089
    assert p["cours"] == 17.36
    assert p["prix_moyen"] == 18.58
    assert p["investi"] == 497.01
    assert "date_vente" not in p or not p.get("date_vente")
    assert p.get("prix_execution_vente") is None
    assert POS["n_actives"] == 45
    assert POS["n_en_attente"] == 1
    tvs = {x["tv"] for x in GI["liste"]}
    assert "EURONEXT:ERA" not in tvs
    js = (ROOT / "src" / "positions.js").read_text(encoding="utf-8")
    assert "function posVenteFold" in js
    assert "pos-fold" in js
    assert "function posVenteFold" in HTML
    assert "Crédit estimé" in (p.get("vente_en_attente_note") or "") or p["vente_credit_estime"] == 494.41

@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_enph_vente_en_attente_01_12():
    p = _by_id(POS)["ENPH"]
    r = _by_id(REV)["ENPH"]
    assert p["statut"] == "active"
    assert r["statut"] == "active"
    assert p.get("vente_en_attente") is True
    assert r.get("vente_en_attente") is True
    mark = (p.get("vente_en_attente_libelle") or "").lower()
    note = (p.get("vente_en_attente_note") or "").lower()
    assert "vente en attente" in mark or "vente en attente" in note
    assert p["vente_credit_estime"] == 589.33
    assert p["vente_valeur_estimee"] == 590.43
    assert p["vente_frais_usd"] == 1.10
    assert p["vente_prix_estime"] == 22.51
    assert p["vente_quantite"] == 26.22965816
    assert p["vente_date_ordre"] == "2026-12-01"
    assert p["vente_reglement"] == "2026-12-03"
    assert p["cours"] == 22.805  # cours TradingView du 03/12 ; PRU 20,77 $ inchangé
    assert p["prix_moyen"] == 20.77
    assert p["investi"] == 544.78
    assert p["valeur_usd"] == 598.17
    assert p.get("prix_execution_vente") is None
    assert POS["n_actives"] == 45
    assert POS["n_en_attente"] == 1
    tvs = {x["tv"] for x in GI["liste"]}
    assert "NASDAQ:ENPH" not in tvs
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert POS["totaux"]["courtiers"]["revolut"]["compte_courtage_usd"] == 10128.42
    cash = _by_id(POS)["CASH-REV"]
    assert cash["valeur_usd"] == 2678.11

@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_spcx_clos_et_enph_toujours_en_attente():
    assert sum(1 for p in POS["positions"] if p["id"] == "CFD-SPCX") == 0  # rouvert le 08/12, clôturé le 10/12
    assert POS["clotures_cfd_spcx_2026_12_01"]["pnl_realise_estime_usd"] == 82.08
    assert POS["n_actives"] == 45
    assert _by_id(POS)["ENPH"].get("vente_en_attente") is True
    tvs = {x["tv"] for x in GI["liste"]}
    assert "NASDAQ:ENPH" not in tvs
    assert "NASDAQ:SPCX" not in tvs


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_fuc_vente_en_attente_04_12():
    p = _by_id(POS)["FUC"]
    r = _by_id(REV)["FUC"]
    assert p["statut"] == "active"
    assert r["statut"] == "active"
    assert p.get("vente_en_attente") is True
    assert r.get("vente_en_attente") is True
    mark = (p.get("vente_en_attente_libelle") or "").lower()
    note = (p.get("vente_en_attente_note") or "").lower()
    assert "vente en attente" in mark or "vente en attente" in note
    assert "ouverture 04/12" in (p.get("vente_en_attente_libelle") or "")
    assert p["vente_credit_estime"] == 753.41
    assert p["vente_valeur_estimee"] == 754.41
    assert p["vente_frais_eur"] == 1.0
    assert p["vente_prix_estime"] == 33.4
    assert p["vente_quantite"] == 22.59053425
    assert p["vente_date_ordre"] == "2026-12-04"
    assert p["vente_heure_ordre"] == "7 h 02"
    assert p["vente_date_ouverture"] == "2026-12-04"
    assert p.get("vente_reglement") is None  # non relu sur la capture, non inventé
    assert p.get("prix_execution_vente") is None
    assert p["quantite"] == 22.59053425
    assert p["prix_moyen"] == 30.07
    assert POS["n_actives"] == 45
    assert POS["n_en_attente"] == 1  # CHD seulement ; FUC reste active
