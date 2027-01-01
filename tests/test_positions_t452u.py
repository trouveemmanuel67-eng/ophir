"""t452u / t549u : captures 25/11 09 h 50 + CFD 10 h 14 (exposition, pas la marge)."""
from __future__ import annotations
import pytest
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POS = json.loads((ROOT / "data" / "positions.json").read_text())
RV = json.loads((ROOT / "data" / "positions_revolut.json").read_text())
RX = json.loads((ROOT / "data" / "positions_revolutx.json").read_text())
JS = (ROOT / "src" / "positions.js").read_text()
ACC = (ROOT / "src" / "accueil.js").read_text()
CSS = (ROOT / "src" / "template.html").read_text()


def tickers(rows, courtier=None):
    return {(p["ticker"], p.get("statut")) for p in rows if courtier is None or p.get("courtier") == courtier}


def test_anciennes_lignes_retirees():
    gone = {
        "NKE", "STLA", "AGNC", "NLY", "PDSE", "MBG", "PAH3", "P911",
        "PKX", "US912810TR95", "US912810SA79", "US91086QAV05",
        "US260543BJ10", "US105756BB58",
    }
    have = {p["ticker"] for p in POS["positions"]} | {p["ticker"] for p in RV["positions"]} | {p["ticker"] for p in RX["positions"]}
    assert gone.isdisjoint(have)
    assert all(p.get("courtier") != "xtb" or p["ticker"] in {"MAU", "PEA", "CASH-XTB"} for p in POS["positions"])


def test_lignes_du_releve_et_ordres():
    by = {(p["ticker"], p["statut"]): p for p in POS["positions"]}
    assert by[("NFLX", "active")]["valeur"] == 1072.71
    assert by[("CAT", "active")]["valeur"] == 754.66
    assert by[("AVGO", "active")]["valeur"] == 544.06
    assert by[("RDDT", "active")]["valeur"] == 1073.72
    assert by[("MU", "active")]["valeur"] == 533.89
    assert by[("HWM", "active")]["valeur"] == 539.31
    assert by[("GOOGL", "active")]["valeur"] == 545.6
    assert by[("ENPH", "active")]["valeur"] == 534.05
    assert by[("LRCX", "active")]["valeur"] == 524.08
    assert by[("CASH", "active")]["valeur"] == 5.5
    assert by[("CASH", "active")]["tab"] == "liquidites"
    assert by[("XAU", "active")]["tab"] == "metaux"
    assert by[("XAU", "active")].get("date_achat") == "2026-11-24"
    assert by[("MAU", "active")]["fiche_tv"] == "EURONEXT:MAU"
    assert by[("MAU", "active")]["valeur"] == 519.21
    assert by[("PEA", "active")]["nom"] == "ligne PEA non identifiée"
    assert POS["n_en_attente"] == 0
    assert POS["n_actives"] == 42
    assert {p["ticker"] for p in RX["positions"]} == {"BTC", "ETH"}
    eth=next(p for p in RX["positions"] if p["ticker"]=="ETH")
    btc=next(p for p in RX["positions"] if p["ticker"]=="BTC")
    assert eth["quantite"] == 0.5911166
    assert eth["valeur"] == 959.73
    assert eth["prix_moyen"] == 1702.02
    assert eth["investi"] == 1006.09
    assert eth.get("date_renfort") == "2026-11-29T12:22:00+01:00"
    assert btc["valeur"] == 1086.14
    assert btc["quantite"] == 0.018
    assert "09 h 50" in RX["releve_libelle"]
    # CFD : montant = exposition (quantité × cours), levier lu par ligne
    cfds = {p["ticker"]: p for p in POS["positions"] if p.get("type") == "cfd"}
    assert set(cfds) == {"XPD-CFD", "COST-CFD", "MSTR-CFD", "SMR-CFD", "MPC-CFD", "AMD-CFD", "BDX-CFD", "EG-CFD", "ABBV-CFD", "SPCX-CFD", "TGT-CFD", "MCK-CFD", "DLTR-CFD", "ED-CFD", "WAT-CFD", "LH-CFD", "CAH-CFD", "KR-CFD", "KO-CFD", "BKNG-CFD", "MTD-CFD"}
    assert cfds["MSTR-CFD"]["cfd_badge"] == "CFD L x6"
    assert cfds["MSTR-CFD"]["levier"] == 6
    # 13/12/2026 : précision reçue, les métaux précieux en CFD sur Revolut (XAU, XAG, XPT, XPD)
    # sont en levier ×10 ; l'ancien badge « CFD L x5 » de CFD-XPD était erroné (marge 855,09 $ = exposition ÷ 10).
    assert cfds["XPD-CFD"]["cfd_badge"] == "CFD L x10"
    assert cfds["XPD-CFD"]["levier"] == 10
    assert cfds["SMR-CFD"]["cfd_badge"] == "CFD L x7"
    assert cfds["MPC-CFD"]["cfd_badge"] == "CFD S x2"
    assert cfds["AMD-CFD"]["cfd_badge"] == "CFD S x3"
    assert cfds["COST-CFD"]["cfd_badge"] == "CFD S x5"
    assert cfds["MSTR-CFD"]["valeur"] == 5108.08
    assert cfds["MSTR-CFD"]["pnl_pct"] == -8.96
    assert cfds["XPD-CFD"]["valeur"] == 6362.19
    assert cfds["XPD-CFD"]["pnl_pct"] == -24.3
    assert cfds["SMR-CFD"]["valeur"] == 1897.67
    assert cfds["SMR-CFD"]["pnl_pct"] == -37.74
    assert cfds["MPC-CFD"]["valeur"] == 1066.44
    assert cfds["MPC-CFD"]["pnl_pct"] == -30.28
    assert cfds["AMD-CFD"]["valeur"] == 1039.54
    assert cfds["AMD-CFD"]["pnl_pct"] == -38.54
    assert cfds["COST-CFD"].get("a_confirmer") is False
    assert cfds["COST-CFD"]["valeur"] == 603.63
    assert cfds["COST-CFD"]["pnl_pct"] == -0.6
    assert cfds["COST-CFD"]["pnl_valeur"] == -3.58
    assert cfds["COST-CFD"]["quantite"] == 0.55
    assert cfds["COST-CFD"]["cours"] == 1097.51
    assert cfds["COST-CFD"]["marge_usd"] == 120.62
    assert cfds["COST-CFD"].get("pnl_relu") is True
    assert cfds["BDX-CFD"]["cfd_badge"] == "CFD S x5"
    assert cfds["BDX-CFD"]["valeur"] == 778.96
    assert cfds["BDX-CFD"]["quantite"] == 3.5
    assert cfds["BDX-CFD"]["cours"] == 222.56
    assert cfds["BDX-CFD"]["marge_usd"] == 155.79
    assert cfds["BDX-CFD"]["sens"] == "short"
    assert cfds["BDX-CFD"]["tab"] == "actions"
    assert cfds["EG-CFD"]["cfd_badge"] == "CFD S x5"
    assert cfds["EG-CFD"]["valeur"] == 495.07
    assert cfds["EG-CFD"]["quantite"] == 1.14
    assert cfds["EG-CFD"]["cours"] == 434.27
    assert cfds["EG-CFD"]["marge_usd"] == 99.01
    assert cfds["EG-CFD"]["sens"] == "short"
    assert cfds["EG-CFD"]["tab"] == "actions"
    assert "frais_ouverture_usd" not in cfds["EG-CFD"]
    assert cfds["ABBV-CFD"]["cfd_badge"] == "CFD S x5"
    assert cfds["ABBV-CFD"]["valeur"] == 742.10
    assert cfds["ABBV-CFD"]["quantite"] == 2.5
    assert cfds["ABBV-CFD"]["cours"] == 296.84
    assert cfds["ABBV-CFD"]["marge_usd"] == 148.42
    assert cfds["ABBV-CFD"]["sens"] == "short"
    assert cfds["ABBV-CFD"]["tab"] == "actions"
    assert cfds["ABBV-CFD"]["frais_ouverture_usd"] == 1.86
    assert cfds["SPCX-CFD"]["cfd_badge"] == "CFD L x4"
    assert cfds["SPCX-CFD"]["valeur"] == 1076.95
    assert cfds["SPCX-CFD"]["investi"] == 1076.95
    assert cfds["SPCX-CFD"]["quantite"] == 8.5
    assert cfds["SPCX-CFD"]["cours"] == 126.70
    assert cfds["SPCX-CFD"]["prix_moyen"] == 126.70
    assert cfds["SPCX-CFD"]["marge_usd"] == 269.25
    assert cfds["SPCX-CFD"]["sens"] == "long"
    assert cfds["SPCX-CFD"]["tab"] == "actions"
    assert cfds["SPCX-CFD"]["levier"] == 4
    assert cfds["SPCX-CFD"]["pnl_valeur"] == 0.0
    assert cfds["SPCX-CFD"]["pnl_pct"] == 0.0
    assert cfds["SPCX-CFD"]["fiche_tv"] == "NASDAQ:SPCX"
    assert cfds["SPCX-CFD"]["apex_score"] is None
    assert cfds["SPCX-CFD"]["frais_ouverture_usd"] == 0.48
    assert cfds["TGT-CFD"]["cfd_badge"] == "CFD S x5"
    assert cfds["TGT-CFD"]["valeur"] == 498.80
    assert cfds["TGT-CFD"]["quantite"] == 2.9
    assert cfds["TGT-CFD"]["cours"] == 172.0
    assert cfds["TGT-CFD"]["marge_usd"] == 99.76
    assert cfds["TGT-CFD"]["sens"] == "short"
    assert cfds["TGT-CFD"]["tab"] == "actions"
    assert cfds["TGT-CFD"]["frais_ouverture_usd"] == 1.25
    assert cfds["TGT-CFD"]["date_execution"] == "2026-11-27T07:22:00+01:00"
    assert cfds["TGT-CFD"].get("prix_estime") is not True
    assert cfds["MCK-CFD"]["cfd_badge"] == "CFD S x5"
    assert cfds["MCK-CFD"]["valeur"] == 499.94
    assert cfds["MCK-CFD"]["quantite"] == 0.47
    assert cfds["MCK-CFD"]["cours"] == 1063.7
    assert cfds["MCK-CFD"]["marge_usd"] == 100.39
    assert cfds["MCK-CFD"]["sens"] == "short"
    assert cfds["MCK-CFD"]["tab"] == "actions"
    assert cfds["MCK-CFD"]["frais_ouverture_usd"] == 1.25
    assert cfds["MCK-CFD"]["date_execution"] == "2026-11-27T07:07:00+01:00"
    assert cfds["MCK-CFD"].get("prix_estime") is True
    al = POS["cfd_alerte"]
    assert al["afficher_encadre"] is True
    assert al["valeur_usd"] == 2614.02
    assert al["exposition_usd"] == 20169.37
    assert al["n"] == 12
    assert "COST" in al["tickers"] and "BDX" in al["tickers"] and "EG" in al["tickers"] and "ABBV" in al["tickers"] and "SPCX" in al["tickers"] and "TGT" in al["tickers"] and "MCK" in al["tickers"] and "DLTR" in al["tickers"] and "ED" in al["tickers"] and "WAT" in al["tickers"] and "LH" in al["tickers"] and "CAH" in al["tickers"] and "KR" in al["tickers"] and "KO" in al["tickers"]
    assert al.get("a_confirmer") in (None, [], ())
    assert al["marge_maintenance_pct"] == 98
    assert al["seuil_fermeture_usd"] == 1336.40
    assert "2 614,02" in al["libelle"]
    assert "20 169,37" in al["libelle"]
    assert POS["totaux"]["courtiers"]["revolut"]["valeur_usd"] == 35478.22
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20169.37
    assert POS["totaux"]["total_usd"] == 51082.47
    assert POS["totaux"]["liquide_usd"] == 37618.67
    tes=next(x for x in POS["positions"] if x["ticker"]=="TSLA-RSU")
    assert tes["valeur"] == 12302.45
    assert tes["valeur_usd"] == 13463.8
    assert tes["non_liquide"] is True
    assert tes["rsu_badge"] == "RSU"
    assert tes.get("tab") in (None, "")
    assert tes.get("pnl_pct") is None
    assert "entete_detail" in POS["totaux"]
    assert "13 463,80" in POS["totaux"]["entete_detail"]
    fr = POS["frais_cfd"]
    assert fr["dernier_usd"] == 2.34
    assert fr["projection_usd"] == 70.2
    assert fr["projection_eur"] == 64.14
    assert fr["objectif_eur_mois"] == 20
    assert fr["depasse_objectif"] is True
    assert POS["totaux"]["tesla_plan"]["avantage_potentiel_eur"] == 12302.45
    assert POS["totaux"]["tesla_plan"]["non_liquide"] is True
    assert ("MC", "active") not in by
    assert ("BKNG", "active") not in by
    assert ("PPX", "active") not in by
    assert ("HMI", "active") not in by
    assert ("DASH", "active") not in by
    assert ("XUTL", "active") not in by
    assert by[("NFLX", "active")]["pnl_pct"] == 0.75
    assert by[("URNU", "active")]["quantite"] == 92.34519963
    assert by[("URNU", "active")]["prix_moyen"] == 14.69
    assert by[("URNU", "active")]["valeur"] == 1272.52
    assert by[("URNU", "active")]["pnl_valeur"] == -83.63
    assert by[("CASH-EUR-REG", "active")]["valeur"] == 2569.08
    assert by[("CASH-USD-REG", "active")]["valeur"] == 1112.72
    ventes = POS["ventes_2026_11_25"]
    assert ventes["totaux"]["pnl_realise_usd"] == -19.29
    assert ventes["totaux"]["pnl_realise_eur"] == -17.62
    assert ventes["totaux"]["n"] == 6


def test_ordres_traites_comme_positions_actives_dans_le_js():
    assert "function posBlocOf" in JS
    assert "data-pos-bloc" in JS
    assert "function posVentesHTML" in JS
    assert "function posIsHeld" in JS
    assert "p.statut==='active'||p.statut==='en_attente'" in JS
    assert "p.statut==='active'||p.statut==='en_attente'" in ACC
    assert "pos-mark-ordre" in JS and "pos-mark-ordre" in CSS
    assert "function posCfdAlertHTML" in JS
    assert "pos-cfd-alert" not in CSS
    assert "function posFraisCfdHTML" in JS
    assert "${posCfdAlertHTML()}${posFraisCfdHTML()}" not in JS
    assert "FRAIS CFD" not in JS
    assert "pos-frais-bar" not in JS
    assert "dont Tesla non liquide" not in JS
    assert "pos-mark-rsu" in JS
    assert "rsu_badge" in JS and "pos-mark-rsu" in CSS
    assert "homeIsHorsSecteur" in ACC
    assert "pos-total-strip" not in JS
    assert "posAmt(T.total_eur" not in JS

    BDG = (ROOT / "src" / "budget.js").read_text()
    assert "function bdgInit" in BDG
    assert "à relever" in BDG
    assert "bdg-table" in BDG and "bdg-table" in CSS
    assert "Observé ce mois" in BDG
    assert "Projection mensuelle" in BDG
    assert "Objectif" in BDG
    assert "bdg-ovn-line" not in BDG and "bdg-ovn-line" not in CSS
    assert "max-width:1720px" in CSS
    assert "pos-frais-bar" not in BDG
    assert "FRAIS CFD" not in BDG
    assert "Frais trading" in BDG
    assert "Abonnement TradingView" in BDG
    assert "id:'bdg-tv'" in BDG or "id:\"bdg-tv\"" in BDG or "bdg-tv" in BDG
    assert "bdg-cat-courses" in BDG
    assert "Objectif atteint" in BDG
    assert 'id="bdg-wrap"' in CSS
    assert "function bdgSetOpen" in BDG
    bud = POS["budget"]
    assert bud["mois"] == "2026-11"
    assert bud["ovn"]["total_mois_usd"] == 2.34
    # Projection fondée sur la moyenne calendaire des frais overnight réels connus.
    fenetre_ovn = bud["ovn"]["projection"]["fenetre"]
    frais_ovn = -sum(float(j["montant_usd"]) for j in bud["ovn"]["jours"] if fenetre_ovn["debut"] <= j["date"] <= fenetre_ovn["fin"])
    assert fenetre_ovn["jours_couverts"] == 9
    assert round(frais_ovn, 2) == 17.81
    assert bud["ovn"]["projection_usd"] == round(frais_ovn / fenetre_ovn["jours_couverts"] * bud["ovn"]["projection_jours"], 2)
    assert POS["frais_cfd"]["projection_usd"] == bud["ovn"]["projection_usd"]
    assert any(abs(float(j["montant_usd"])) == 2.34 for j in bud["ovn"]["lignes_mois"])
    assert bud["trading"]["a_relever"] is False
    assert len(bud["trading"]["ordres"]) == 11
    assert bud["trading"]["total_mois_usd"] == 13.35
    assert bud["trading"]["total_mois_eur"] == 12.2
    tv = bud["tradingview"]
    assert tv["poste"] == "Abonnement TradingView"
    assert tv["montant_eur_mois"] == 15.54
    assert tv["montant_eur_an"] == 186.48
    assert tv["projection_eur"] == 15.54
    assert tv["projection_usd"] == 17.01
    assert tv["total_mois_usd"] is None
    assert tv["objectif"]["atteint"] is True
    assert tv["objectif"]["libelle"] == "Passer à Essential annuel"
    assert tv["objectif"]["date_atteint"] == "2026-11-25"
    assert tv["objectif"]["economie_eur_mois"] == 68.4
    assert tv["objectif"]["economie_eur_an"] == 820.8
    assert "Essential annuel Black Friday, 186,48 €/an prélevé le 6/12/2026 (Premium 83,94 €/mois résilié)" in tv["detail"]
    assert bud["total_observe_usd"] == 15.69
    assert bud["projection_usd"] == round(bud["ovn"]["projection_usd"] + tv["projection_usd"] + bud["trading"]["projection_usd"], 2)
    assert bud["projection_eur"] == round(bud["ovn"]["projection_eur"] + tv["projection_eur"] + bud["trading"]["projection_eur"], 2)
    cj = bud["compte_joint"]
    assert cj["titre"] == "Compte joint famille, octobre 2026"
    assert cj["periode"]["mois"] == "2026-10"
    assert cj["totaux"]["depenses_eur"] == 4909.86
    assert "revenus_eur" not in cj["totaux"]  # revenus du foyer non publiés
    assert "reste_eur" not in cj["totaux"]
    assert cj["totaux"]["virements_internes_sortants_eur"] == 3773.46
    assert cj["totaux"]["air_glow_pub_eur"] == 607.75
    glow = next(c for c in cj["categories"] if c["id"] == "air_glow")
    assert glow["poste"] == "Air Glow, frais de fonctionnement"
    assert glow["n_operations"] == 30
    assert glow["observe_eur"] == 607.75
    assert glow["compte_dans_total_depenses"] is False
    autres = next(c for c in cj["categories"] if c["id"] == "autres")
    assert autres["observe_eur"] == 16.68
    assert autres["n_operations"] == 1
    assert all(o["libelle"] != "Facebook" for o in autres["operations"])
    deblock = [o for c in cj["categories"] if c["id"]=="virements_internes" for o in c["operations"] if o["libelle"]=="Deblock"]
    assert len(deblock) == 2
    assert round(sum(o["montant_eur"] for o in deblock), 2) == 150.0
    assert not any("Facebook" in (a.get("sujet") or "") or "Deblock" in (a.get("sujet") or "") for a in (cj.get("operations_ambigues") or []))
    assert not any("114,99" in (a.get("sujet") or "") or "Dr Eric Koch" in (a.get("sujet") or "") for a in (cj.get("operations_ambigues") or []))
    abo = next(c for c in cj["categories"] if c["id"] == "abonnements")
    assert abo["observe_eur"] == 289.99
    assert abo["observe_usd"] == 317.37
    grok = [o for o in abo["operations"] if o["libelle"] == "Grok (via Apple)"]
    assert len(grok) == 1 and grok[0]["montant_eur"] == 114.99
    san = next(c for c in cj["categories"] if c["id"] == "sante")
    assert san["observe_eur"] == 852.15
    assert san["observe_usd"] == 932.59
    koch = [o for o in san["operations"] if o["libelle"] == "Dentiste (Dr Koch)"]
    assert len(koch) == 1 and koch[0]["montant_eur"] == 822.99
    assert koch[0]["sous_categorie"] == "dentaire"
    assert "mutuelle Aon" in (koch[0].get("note_classification") or "")
    assert "Air Glow, frais de fonctionnement" in BDG
    assert "bdg-joint-airglow" in BDG
    courses = next(c for c in cj["categories"] if c["id"] == "courses")
    assert courses["observe_eur"] == 984.83
    assert courses["sous_categories"][0]["id"] == "tickets_caisse"
    assert courses["sous_categories"][0]["statut"] == "complet"
    assert "mois" in courses["sous_categories"][0]
    assert cj["tradingview_sur_le_releve"]["present_sur_le_releve"] is True
    assert cj["tradingview_sur_le_releve"]["total_eur"] == 83.94
    assert "Compte joint famille" in BDG
    assert "Tickets de caisse" in BDG
    assert "bdg-courses-sous" in BDG
    assert "bdg-hero" in BDG and "bdg-hero" in CSS
    # Bloc fusionné « Comptes » (joint + perso), sans doublon des virements
    comptes = bud["comptes"]
    assert comptes["titre"] == "Comptes"
    assert comptes["periode"]["debut"] == "2026-10-01"
    assert comptes["periode"]["fin"] == "2026-10-31"
    for _k in ("salaire_eur", "france_travail_eur", "revenus_eur", "reste_eur"):
        assert _k not in comptes["totaux"]  # revenus du foyer non publiés
    assert comptes["totaux"]["depenses_eur"] == 5736.05
    assert comptes["totaux"]["investissement_eur"] == 2589.34
    assert comptes["totaux"]["investissement_xtb_apple_pay_eur"] == 0.0
    assert comptes["totaux"]["octobre"]["depenses_eur"] == 5736.05
    assert comptes["totaux"]["novembre_1_25"]["depenses_eur"] == 6892.53
    assert comptes["totaux"]["remboursements_eur"] == 126.86
    assert comptes["totaux"]["air_glow_pub_eur"] == 607.75
    assert comptes["totaux"]["n_transferts_dedoublonnes"] == 36
    assert comptes["totaux"]["charges_fixes_credit_mensuel_eur"] == 655.92
    assert comptes["totaux"]["credit_revolut"]["capital_eur"] == 23500.0
    assert comptes["totaux"]["credit_revolut"]["mensualite_eur"] == 169.6
    abo_c = next(c for c in comptes["categories"] if c["id"] == "abonnements")
    assert any(o["libelle"] == "Grok (via Apple)" and o["montant_eur"] == 114.99 for o in abo_c["operations"])
    assert all(o["libelle"] != "Grok Heavy (via Apple)" for o in abo_c["operations"])
    tr_c = next(c for c in comptes["categories"] if c["id"] == "transport")
    assert all(o["libelle"] != "Cofica Bail" for o in tr_c["operations"])
    assert sum(o["montant_eur"] for o in tr_c["operations"] if o["libelle"] == "LOA Tesla (Cofica Bail)") == 486.32
    cred = next(c for c in comptes["categories"] if c["id"] == "credit_revolut")
    assert cred["poste"] == "Crédit Revolut (remboursement)"
    assert cred["observe_eur"] == 169.6
    assert cred["compte_dans_total_depenses"] is True
    lois = next(c for c in comptes["categories"] if c["id"] == "loisirs")
    assert any(o["libelle"] == "Cadeau / pot de naissance (travail)" and o["montant_eur"] == 20.93 for o in lois["operations"])
    assert all(o["libelle"] != "Fritz Schmitt" for o in lois["operations"])
    courses_ops = next(c for c in comptes["categories"] if c["id"] == "courses")["operations"]
    assert all(o["libelle"] != "Vin, confiture, tire-bouchon (Fritz Schmitt)" for o in courses_ops)
    enf = next(c for c in comptes["categories"] if c["id"] == "enfant")
    assert any(o["libelle"] == "Photo de classe (Collège Foch)" and o["montant_eur"] == 36.35 and o["sens"] == "credit" for o in enf["operations"])
    remb_ops = comptes.get("remboursements_operations") or []
    assert all(o["libelle"] != "Remboursement Red Bull (Francky Vetsch)" for o in remb_ops)
    vin_ops = comptes.get("virements_internes_entrants") or []
    assert all("Apple Pay" not in (o["libelle"] or "") for o in vin_ops)
    assert sum(o["montant_eur"] for o in vin_ops if "Apple Pay" in (o["libelle"] or "")) == 0
    assert not (comptes.get("credits_a_confirmer") or [])
    glow_c = next(c for c in comptes["categories"] if c["id"] in ("air_glow", "air_glow_pub"))
    assert all(o["libelle"] != "MailPoet" for o in glow_c["operations"])
    assert all(o["libelle"] != "Dualhook" for o in glow_c["operations"])
    amb = " ".join((a.get("sujet") or "") for a in (comptes.get("operations_ambigues") or []))
    assert "Cofica" not in amb and "repayment" not in amb and "Bastos" not in amb
    assert "219,99" not in amb and "MailPoet" not in amb and "Dualhook" not in amb and "Personal loan" not in amb
    assert "Fritz Schmitt" not in amb and "DGFIP" not in amb and "FRANCKY" not in amb and "Francky" not in amb
    assert "Apple Pay" not in amb and "*3356" not in amb and "*0225" not in amb and "Collège Foch" not in amb and "College Foch" not in amb
    assert "credit_revolut" in BDG
    assert (comptes.get("totaux") or {}).get("credit_revolut") or any((c.get("libelle") or "").startswith("Crédit Revolut") for c in comptes["categories"])
    assert "bdg-cat-fixe" in BDG and "bdg-cat-fixe" in CSS
    assert "bdg-fold-btn" in BDG and "data-bdg-fold" in BDG
    assert "apex-bdg-fold" in BDG and "localStorage" in BDG
    assert "bdg-fold-body" in BDG and "bdg-fold-banner" in BDG
    assert "is-folded" in CSS and ".bdg-fold-btn" in CSS
    san_c = next(c for c in comptes["categories"] if c["id"] == "sante")
    koch_c = [o for o in san_c["operations"] if o["libelle"] == "Dentiste (Dr Koch)"]
    assert len(koch_c) == 1
    assert all(o.get("sous_categorie") == "dentaire" for o in koch_c)
    deblock_c = [o for c in comptes["categories"] if c["id"]=="virements_internes" for o in c["operations"] if o["libelle"]=="Deblock"]
    assert round(sum(o["montant_eur"] for o in deblock_c), 2) == 150.0
    courses_c = next(c for c in comptes["categories"] if c["id"] == "courses")
    assert courses_c["sous_categories"][0]["id"] == "tickets_caisse"
    assert courses_c["sous_categories"][0]["statut"] == "complet"
    assert "mois" in courses_c["sous_categories"][0]
    assert "2026-11" not in (courses_c["sous_categories"][0].get("mois") or {})
    assert "2026-10" in (courses_c["sous_categories"][0].get("mois") or {})
    assert "function bdgComptesHtml" in BDG
    assert "Il te manque" not in BDG and "function bdgAmtEuro" in BDG
    assert "Grok Heavy est conservé" not in BDG
    assert "bdgMensuelHtml(b)+bdgComptesHtml(b)" in BDG
    assert "bdgMensuelHtml(b)+bdgCourtHtml(b)+bdgComptesHtml(b)" not in BDG
    assert "bdg-comptes" in BDG
    assert "bdg-op-src" in BDG and "bdg-op-src" in CSS
    assert "home-hero" in CSS
    assert (ROOT / "data" / "revolut" / "frais_trading_ordres.json").exists()
    assert "19/11/2026 à 21 h" not in JS
    assert "XTB 23/11/2026 à 13 h 48" not in JS
    assert "st!=='active'&&st!=='en_attente'" in ACC
    # moyenne ETF / âge : les dates d'ordre d'achat comptent
    assert "date_achat||p.date_ouverture" in ACC

    fo = bud["frais_octobre"]
    tot = fo["totaux"]
    assert tot["frais_usd"] == 108.79 and tot["frais_eur"] == 99.41
    assert tot["entree_usd"] == 28.63 and tot["entree_eur"] == 26.16
    assert tot["sortie_usd"] == 16.82 and tot["sortie_eur"] == 15.37
    assert tot["change_usd"] is None and tot["change_eur"] is None
    assert tot["ovn_usd"] == 63.31 and tot["ovn_eur"] == 57.85
    assert tot["autres_usd"] == 0.03 and tot["autres_eur"] == 0.03
    assert tot["ovn_depasse_objectif"] is True
    inc = fo["dividendes_et_coupons"]
    assert inc["net_usd"] == 30.63 and inc["net_eur"] == 27.99
    assert inc["dividendes_usd"] == 20.12 and inc["coupons_usd"] == 10.51
    assert inc["retenue_a_la_source_usd"] is None
    assert "Entrée" in BDG and "Sortie" in BDG and "OVN octobre" in BDG
    assert "Total frais octobre" in BDG
    assert "function bdgOctOf" in BDG
    assert bud["projection_usd"] == 89.73 and bud["projection_eur"] == 81.99


def test_source_dashboard_presente():
    src = ROOT / "data" / "revolut" / "releve_courtiers_2026-11-25.json"
    assert src.exists()
    rel = json.loads(src.read_text())
    assert rel["date"] == "2026-11-25"
    assert (ROOT / "src" / "update_positions_releve.py").exists()

@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_shorts_dltr_ed_wat_27_11():
    """Nouveaux shorts du 27/11 (capture transactions) : DLTR, ED, WAT. TGT déjà présent, non doublé."""
    cfds = {p["ticker"]: p for p in POS["positions"] if p.get("type") == "cfd"}
    # TGT : short ouvert le 27/11, clôturé le 01/12 à 18 h 18 (voir test_cloture_tgt_01_12)
    assert "TGT-CFD" not in cfds
    assert POS["n_actives"] == 45
    assert POS["cfd_alerte"]["n"] == 21
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    # DLTR : short ouvert le 27/11, clôturé le 01/12 à 18 h 06 (voir test_cloture_dltr_01_12)
    assert "DLTR-CFD" not in cfds
    # ED : short ouvert le 27/11, clôturé le 01/12 à 17 h 26 (voir test_cloture_ed_01_12)
    assert "ED-CFD" not in cfds
    # WAT
    w = cfds["WAT-CFD"]
    assert w["cfd_badge"] == "CFD S x5"
    assert w["sens"] == "short" and w["levier"] == 5 and w["tab"] == "actions"
    assert w["quantite"] == 1.5 and w["prix_moyen"] == 468.2667
    assert w["investi"] == 702.4 and w["marge_usd"] == 140.55
    assert w["date_execution"] == "2026-11-27T17:05:00+01:00"
    assert w["date_entree"] == "2026-11-27"
    assert w["date_renfort"] == "2026-12-01T16:22:00+01:00"
    assert w["frais_ouverture_usd"] == 1.18  # seuls frais du renfort, relu
    # WAT sort des Meilleurs short (short détenu)
    short = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
    assert short["by_tv"]["NYSE:WAT"].get("held_position") is True
    assert short["by_tv"]["NYSE:WAT"].get("liste") is False
    assert "NYSE:WAT" not in short["liste"]
    assert short["by_tv"]["NYSE:ED"].get("held_position") is not True
    assert short["by_tv"]["NASDAQ:DLTR"].get("held_position") is not True  # clôturé le 01/12 à 18 h 06
    # projection OVN : 2,34 $ observé le 24/11 + tickets BKNG 0,17 $/j − WAT 0,01 $/j crédit
    assert POS["frais_cfd"]["projection_eur"] == 68.52
    assert POS["frais_cfd"]["projection_usd"] == 75.0


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_shorts_lh_cah_30_11():
    """Nouveaux shorts du 30/11 (captures Revolut) : LH et CAH. Pas de doublon."""
    cfds = {p["ticker"]: p for p in POS["positions"] if p.get("type") == "cfd"}
    assert sum(1 for p in POS["positions"] if p["ticker"] == "LH-CFD") == 1
    assert sum(1 for p in POS["positions"] if p["ticker"] == "CAH-CFD") == 1
    assert POS["n_actives"] == 45
    assert POS["cfd_alerte"]["n"] == 21
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    # LH
    lh = cfds["LH-CFD"]
    assert lh["cfd_badge"] == "CFD S x5"
    assert lh["sens"] == "short" and lh["levier"] == 5 and lh["tab"] == "actions"
    assert lh["quantite"] == 1.2 and lh["prix_moyen"] == 366.2
    assert lh["cours"] == 375.85
    assert lh["investi"] == 439.44 and lh["valeur"] == 451.02
    assert lh["pnl_valeur"] == -11.58 and lh["pnl_pct"] == -2.64
    assert lh["marge_usd"] == 89.02
    assert lh["date_execution"] == "2026-11-30T23:55:00+01:00"
    assert lh["date_entree"] == "2026-11-30"
    assert lh["fiche_tv"] == "NYSE:LH"
    assert lh.get("frais_ouverture_usd") in (None, "")  # non communiqué, non inventé
    # CAH
    c = cfds["CAH-CFD"]
    assert c["cfd_badge"] == "CFD S x5"
    assert c["sens"] == "short" and c["levier"] == 5 and c["tab"] == "actions"
    assert c["quantite"] == 1.76 and c["prix_moyen"] == 280.97
    assert c["cours"] == 267.3375
    assert c["investi"] == 494.51 and c["valeur"] == 470.51
    assert c["pnl_valeur"] == 24.0 and c["pnl_pct"] == 4.85
    assert c["marge_usd"] == 98.90
    assert c["frais_ouverture_usd"] == 1.24
    assert c["date_execution"] == "2026-11-30T23:58:00+01:00"
    assert c["date_entree"] == "2026-11-30"
    assert c["fiche_tv"] == "NYSE:CAH"
    # sortent des Meilleurs short
    short = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
    assert short["by_tv"]["NYSE:LH"].get("held_position") is True
    assert short["by_tv"]["NYSE:LH"].get("liste") is False
    assert "NYSE:LH" not in short["liste"]
    assert short["by_tv"]["NYSE:CAH"].get("held_position") is True
    assert short["by_tv"]["NYSE:CAH"].get("liste") is False
    assert "NYSE:CAH" not in short["liste"]
    assert short["n_liste"] == 10
    # projection OVN inchangée
    assert POS["frais_cfd"]["projection_eur"] == 68.52
    assert POS["frais_cfd"]["projection_usd"] == 75.0


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_short_kr_01_12():
    """Nouveau short du 01/12 (capture Revolut) : KR. Pas de doublon."""
    cfds = {p["ticker"]: p for p in POS["positions"] if p.get("type") == "cfd"}
    assert sum(1 for p in POS["positions"] if p["ticker"] == "KR-CFD") == 1
    assert POS["n_actives"] == 45
    assert POS["cfd_alerte"]["n"] == 21
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    k = cfds["KR-CFD"]
    assert k["cfd_badge"] == "CFD S x5"
    assert k["sens"] == "short" and k["levier"] == 5 and k["tab"] == "actions"
    assert k["quantite"] == 8 and k["prix_moyen"] == 67.08
    assert k["cours"] == 67.97
    assert k["investi"] == 536.64 and k["valeur"] == 543.76
    assert k["pnl_valeur"] == -7.12 and k["pnl_pct"] == -1.33
    assert k["marge_usd"] == 107.33
    assert k["frais_ouverture_usd"] == 1.34
    assert k["date_execution"] == "2026-12-01T00:01:00+01:00"
    assert k["date_entree"] == "2026-12-01"
    assert k["fiche_tv"] == "NYSE:KR"
    short = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
    assert short["by_tv"]["NYSE:KR"].get("held_position") is True
    assert short["by_tv"]["NYSE:KR"].get("liste") is False
    assert "NYSE:KR" not in short["liste"]
    assert short["n_liste"] == 10
    assert POS["frais_cfd"]["projection_eur"] == 68.52
    assert POS["frais_cfd"]["projection_usd"] == 75.0


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_short_ko_01_12():
    """Nouveau short du 01/12 (capture Revolut 13 h 39) : KO. Pas de doublon."""
    cfds = {p["ticker"]: p for p in POS["positions"] if p.get("type") == "cfd"}
    assert sum(1 for p in POS["positions"] if p["ticker"] == "KO-CFD") == 1
    assert POS["n_actives"] == 45
    assert POS["cfd_alerte"]["n"] == 21
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    k = cfds["KO-CFD"]
    assert k["cfd_badge"] == "CFD S x5"
    assert k["sens"] == "short" and k["levier"] == 5 and k["tab"] == "actions"
    assert k["quantite"] == 5.3 and k["prix_moyen"] == 94.76
    assert k["cours"] == 94.45
    assert k["investi"] == 502.23 and k["valeur"] == 500.58
    assert k["pnl_valeur"] == 1.65 and k["pnl_pct"] == 0.33
    assert k["marge_usd"] == 100.48
    assert k.get("frais_ouverture_usd") in (None, "")  # non communiqué, non inventé
    assert k["date_execution"] == "2026-12-01T13:39:00+01:00"
    assert k["date_entree"] == "2026-12-01"
    assert k["fiche_tv"] == "NYSE:KO"
    assert k["nom"] == "Coca-Cola CFD"
    short = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
    assert short["by_tv"]["NYSE:KO"].get("held_position") is True
    assert short["by_tv"]["NYSE:KO"].get("liste") is False
    assert "NYSE:KO" not in short["liste"]
    assert short["n_liste"] == 10
    assert POS["frais_cfd"]["projection_eur"] == 68.52
    assert POS["frais_cfd"]["projection_usd"] == 75.0


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_long_bkng_01_12_cloture_03_12():
    """Long CFD BKNG ouvert le 01/12 à 16 h 16, clôturé le 03/12 à 6 h 22. L'achat spot du 03/12 reste."""
    assert sum(1 for p in POS["positions"] if p["id"] == "CFD-BKNG") == 0
    assert sum(1 for p in RV["positions"] if p["id"] == "CFD-BKNG") == 0
    assert "BKNG" not in POS["cfd_alerte"]["tickers"]
    assert sum(1 for p in POS["positions"] if p["ticker"] == "BKNG") == 1  # spot 03/12, distinct du CFD clos
    cl = POS["clotures_cfd_bkng_2026_12_03"]
    assert cl["date"] == "2026-12-03" and cl["heure"] == "06:22"
    assert cl["quantite"] == 6.0 and cl["prix_sortie"] == 150.78
    assert cl["pru"] == 147.81 and cl["investi_usd"] == 886.86
    assert cl["marge_usd"] == 177.29
    assert cl["produit_sortie_usd"] == 904.68
    assert cl["pnl_realise_usd"] == 0.0 and cl["pnl_realise_eur"] == 0.0
    assert cl["frais_usd"] == 2.26
    assert cl["marge_liberee_usd"] == 181.79
    assert cl["ecart_cloture_usd"] == 0.71
    assert cl["montant_usd"] == 179.53
    assert cl.get("ligne_absente_du_livre") is False
    assert POS["n_actives"] == 45
    assert POS["cfd_alerte"]["n"] == 21
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_entree_usd"] == 21958.41
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_pl_usd"] == -2754.58
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_marge_lignes_usd"] == 2103.99
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_compte_usd"] == 4996.26
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    # Projection overnight inchangée : pas de nouvel overnight relu
    assert POS["frais_cfd"]["projection_jour_usd"] == 2.5
    assert POS["frais_cfd"]["projection_eur"] == 68.52
    assert POS["frais_cfd"]["projection_usd"] == 75.0


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_renfort_short_wat_01_12():
    """Renfort short du 01/12 (capture Revolut 16 h 22) : +1 WAT, pas de nouvelle ligne."""
    cfds = {p["ticker"]: p for p in POS["positions"] if p.get("type") == "cfd"}
    assert sum(1 for p in POS["positions"] if p["ticker"] == "WAT-CFD") == 1
    w = cfds["WAT-CFD"]
    assert w["sens"] == "short" and w["levier"] == 5
    assert w["quantite"] == 1.5 and w["prix_moyen"] == 468.2667
    assert w["cours"] == 481.425
    assert w["investi"] == 702.4 and w["valeur"] == 722.14
    assert w["pnl_valeur"] == -19.74
    assert w["marge_usd"] == 140.55
    assert w["frais_ouverture_usd"] == 1.18
    assert w["ovn_usd_jour"] == -0.01
    assert w["date_entree"] == "2026-11-27"
    assert w["date_execution"] == "2026-11-27T17:05:00+01:00"
    assert w["date_renfort"] == "2026-12-01T16:22:00+01:00"
    short = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
    assert short["by_tv"]["NYSE:WAT"].get("held_position") is True
    assert "NYSE:WAT" not in short["liste"]


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_short_mtd_01_12():
    """Nouveau short du 01/12 (capture Revolut 17 h 01) : MTD (Mettler-Toledo). Pas de doublon, pas de confusion avec MDT."""
    cfds = {p["ticker"]: p for p in POS["positions"] if p.get("type") == "cfd"}
    assert sum(1 for p in POS["positions"] if p["ticker"] == "MTD-CFD") == 1
    assert sum(1 for p in POS["positions"] if p["ticker"] == "MDT-CFD") == 0
    assert POS["n_actives"] == 45
    assert POS["cfd_alerte"]["n"] == 21
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    k = cfds["MTD-CFD"]
    assert k["cfd_badge"] == "CFD S x5"
    assert k["sens"] == "short" and k["levier"] == 5 and k["tab"] == "actions"
    assert k["quantite"] == 0.4 and k["prix_moyen"] == 1699.35
    assert k["cours"] == 1692.21
    assert k["investi"] == 679.74 and k["valeur"] == 676.88
    assert k["pnl_valeur"] == 2.86 and k["pnl_pct"] == 0.42
    assert k["marge_usd"] == 135.95
    assert k["frais_ouverture_usd"] == 1.7
    assert k.get("ovn_usd_jour") in (None, "")  # non indiqué, non inventé
    assert k["date_execution"] == "2026-12-01T17:01:00+01:00"
    assert k["date_entree"] == "2026-12-01"
    assert k["fiche_tv"] == "NYSE:MTD"
    assert k["nom"] == "Mettler-Toledo CFD"
    short = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
    assert short["by_tv"]["NYSE:MTD"].get("held_position") is True
    assert short["by_tv"]["NYSE:MTD"].get("liste") is False
    assert "NYSE:MTD" not in short["liste"]
    assert "NYSE:MDT" in short["liste"]  # Medtronic reste
    assert "NASDAQ:GEHC" in short["liste"]  # short CFD GEHC clôturé le 11/12
    assert short["n_liste"] == 10
    assert POS["frais_cfd"]["projection_eur"] == 68.52
    assert POS["frais_cfd"]["projection_usd"] == 75.0

@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_cloture_abbv_01_12():
    """Clôture complète du short ABBV:CFD le 01/12 vers 17 h 10 : plus en positions actives."""
    assert sum(1 for p in POS["positions"] if p["ticker"] == "ABBV-CFD") == 0
    assert sum(1 for p in RV["positions"] if p["ticker"] == "ABBV-CFD") == 0
    assert POS["n_actives"] == 45
    assert POS["cfd_alerte"]["n"] == 21
    assert "ABBV" not in POS["cfd_alerte"]["tickers"]
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_entree_usd"] == 21958.41
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_pl_usd"] == -2754.58
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert POS["totaux"]["patrimoine_eur"] == 32229.44
    # Overnight ABBV n'était pas dans la base : projection inchangée
    assert POS["frais_cfd"]["projection_usd"] == 75.0
    assert POS["frais_cfd"]["projection_eur"] == 68.52
    assert POS["frais_cfd"]["projection_jour_usd"] == 2.5
    assert not any(str(a.get("ticker") or "").upper() == "ABBV" for a in (POS["frais_cfd"].get("ajouts_journaliers") or []))
    short = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
    rec = short["by_tv"]["NYSE:ABBV"]
    assert rec.get("held_position") is not True
    assert rec.get("liste") is False  # note 91, sous le seuil de la 10e ligne
    assert rec["note"] == 91
    assert "NYSE:ABBV" not in short["liste"]
    assert "NASDAQ:GEHC" in short["liste"]  # short CFD GEHC clôturé le 11/12
    assert short["n_liste"] == 10
    assert short["n"] == 67
    # MTD / WAT restent détenus, MDT (Medtronic) reste dans la liste
    assert short["by_tv"]["NYSE:MTD"].get("held_position") is True
    assert short["by_tv"]["NYSE:WAT"].get("held_position") is True
    assert "NYSE:MDT" in short["liste"]

@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_cloture_ed_01_12():
    """Clôture complète du short ED:CFD le 01/12 à 17 h 26 : plus en positions actives."""
    assert sum(1 for p in POS["positions"] if p["ticker"] == "ED-CFD") == 0
    assert sum(1 for p in RV["positions"] if p["ticker"] == "ED-CFD") == 0
    assert POS["n_actives"] == 45
    assert POS["cfd_alerte"]["n"] == 21
    assert "ED" not in POS["cfd_alerte"]["tickers"]
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_entree_usd"] == 21958.41
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_pl_usd"] == -2754.58
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert POS["totaux"]["patrimoine_eur"] == 32229.44
    # Overnight ED n'était pas dans la base : projection inchangée
    assert POS["frais_cfd"]["projection_usd"] == 75.0
    assert POS["frais_cfd"]["projection_eur"] == 68.52
    assert POS["frais_cfd"]["projection_jour_usd"] == 2.5
    assert not any(str(a.get("ticker") or "").upper() == "ED" for a in (POS["frais_cfd"].get("ajouts_journaliers") or []))
    short = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
    rec = short["by_tv"]["NYSE:ED"]
    assert rec.get("held_position") is not True
    assert rec.get("liste") is False  # note 99, sous le seuil de la 10e ligne
    assert rec["note"] == 99
    assert "NYSE:ED" not in short["liste"]
    assert "NASDAQ:GEHC" in short["liste"]  # short CFD GEHC clôturé le 11/12
    assert short["n_liste"] == 10
    assert short["n"] == 67
    # ABBV reste éligible mais hors liste ; WAT / MTD toujours détenus
    assert short["by_tv"]["NYSE:ABBV"].get("held_position") is not True
    assert "NYSE:ABBV" not in short["liste"]
    assert short["by_tv"]["NYSE:WAT"].get("held_position") is True
    assert short["by_tv"]["NYSE:MTD"].get("held_position") is True

@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_cloture_mpc_amd_01_12():
    """Clôture complète des shorts MPC:CFD et AMD:CFD le 01/12 vers 17 h 32–17 h 35."""
    for tk in ("MPC-CFD", "AMD-CFD"):
        assert sum(1 for p in POS["positions"] if p["ticker"] == tk) == 0
        assert sum(1 for p in RV["positions"] if p["ticker"] == tk) == 0
    assert POS["n_actives"] == 45
    assert POS["cfd_alerte"]["n"] == 21
    assert "MPC" not in POS["cfd_alerte"]["tickers"]
    assert "AMD" not in POS["cfd_alerte"]["tickers"]
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_entree_usd"] == 21958.41
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_pl_usd"] == -2754.58
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert POS["totaux"]["patrimoine_eur"] == 32229.44
    # Overnight MPC/AMD compris dans le 2,34 $ du 24/11, pas de ligne unitaire : projection inchangée
    assert POS["frais_cfd"]["projection_usd"] == 75.0
    assert POS["frais_cfd"]["projection_eur"] == 68.52
    assert POS["frais_cfd"]["projection_jour_usd"] == 2.5
    assert not any(str(a.get("ticker") or "").upper() in {"MPC", "AMD"} for a in (POS["frais_cfd"].get("ajouts_journaliers") or []))
    short = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
    mpc = short["by_tv"]["NYSE:MPC"]
    amd = short["by_tv"]["NASDAQ:AMD"]
    assert mpc.get("held_position") is not True
    assert amd.get("held_position") is not True
    assert mpc.get("liste") is False  # note 70, sous la 10e ligne (GEHC 115)
    assert amd.get("liste") is False  # note 42, sous le seuil
    assert mpc["note"] == 70 and amd["note"] == 42
    assert "NYSE:MPC" not in short["liste"]
    assert "NASDAQ:AMD" not in short["liste"]
    assert "NASDAQ:GEHC" in short["liste"]  # short CFD GEHC clôturé le 11/12
    assert short["n_liste"] == 10
    assert short["n"] == 67
    assert short["by_tv"]["NYSE:WAT"].get("held_position") is True
    assert short["by_tv"]["NYSE:MTD"].get("held_position") is True
    assert short["by_tv"]["NYSE:ABBV"].get("held_position") is not True
    assert short["by_tv"]["NYSE:ED"].get("held_position") is not True


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_patrimoine_valeur_nette_01_12():
    """Soldes officiels 01/12 17 h 47–17 h 52 : patrimoine au solde CFD, pas à l'exposition."""
    T = POS["totaux"]
    R = T["courtiers"]["revolut"]
    assert POS["n_actives"] == 45
    assert T["patrimoine_usd"] == 35277.41
    assert T["patrimoine_eur"] == 32229.44
    assert T["liquide_usd"] == 19644.26
    assert T["liquide_eur"] == 17946.99
    assert T["officiels"]["patrimoine_usd"] == 35277.41
    assert T["officiels"]["liquide_usd"] == 19644.26
    assert T.get("perf_debut_pct") is None
    assert T["officiels"].get("perf_debut_pct") is None
    assert R["compte_courtage_usd"] == 10128.42
    assert R["matieres_usd"] == 2175.19
    assert R["cfd_compte_usd"] == 4996.26
    assert R["cfd_usd"] == 4996.26
    assert R["cfd_exposition_usd"] == 20083.40
    assert R["cfd_entree_usd"] == 21958.41
    assert R["cfd_pl_usd"] == -2754.58
    assert R["cfd_compte_pct"] == -29.98
    assert R["valeur_usd"] == 18052.91  # courtage + métaux + solde CFD + Personnel
    ids = {p["id"] for p in POS["positions"]}
    assert "CASH-REV-EUR-REG" not in ids and "CASH-REV-USD-REG" not in ids
    cash = next(p for p in POS["positions"] if p["id"] == "CASH-REV")
    assert cash["valeur_usd"] == 2678.11
    assert cash.get("a_confirmer") is True
    pers = next(p for p in POS["positions"] if p["id"] == "CASH-REV-PERS")
    assert pers["valeur_usd"] == 753.04
    assert pers.get("a_confirmer") is False
    tes = next(p for p in POS["positions"] if p["id"] == "TSLA-RSU")
    assert tes["valeur_usd"] == 14820.75
    assert tes["valeur_eur"] == 13540.24
    assert T["tesla_plan"]["avantage_potentiel_usd"] == 14820.75
    assert T["courtiers"]["xtb"]["valeur_eur"] == 549.15
    assert T["courtiers"]["xtb"]["valeur_usd"] == 601.09
    assert T["courtiers"]["xtb"]["n"] == 2
    assert not any(p.get("id") == "XTB-MAU" for p in POS["positions"])
    pea = next(p for p in POS["positions"] if p["id"] == "PEA-XTB")
    xtb_cash = next(p for p in POS["positions"] if p["id"] == "CASH-XTB")
    assert pea["valeur_eur"] == 11.05 and pea["pnl_valeur"] == -8.95
    assert pea["pnl_pct"] == -46.7
    assert xtb_cash["valeur_eur"] == 538.10  # 5,93 € officiels du 01/12 + produit MAU 532,17 €
    assert xtb_cash["valeur_usd"] == 588.99
    cl_mau = POS["clotures_xtb_mau_2026_12_07"]
    assert cl_mau["quantite"] == 81 and cl_mau["prix_fermeture"] == 6.570
    assert cl_mau["valeur_achat_eur"] == 524.07 and cl_mau["valeur_vente_eur"] == 532.17
    assert cl_mau["pnl_net_eur"] == 8.10 and cl_mau["pnl_usd"] == 8.87
    assert T["courtiers"]["revolutx"]["valeur_usd"] == 1381.18
    assert T["courtiers"]["revolutx"]["valeur_eur"] == 1261.84
    assert T["courtiers"]["revolutx"]["investi_usd"] == 0.0
    rx = {p["ticker"] for p in RX["positions"]}
    assert rx == {"DUST", "CASH-BTC"}
    assert RX["n_en_attente"] == 0
    assert RX["n_actives"] == 2
    assert not any(p.get("ticker") in {"BTC", "ETH"} and p.get("statut") == "active" for p in POS["positions"])
    assert not any(p.get("id") == "RX-BTC" for p in RX["positions"])
    assert not any(p.get("ticker") == "ETH" for p in RX["positions"])
    assert not any(p.get("statut") == "en_attente" for p in RX["positions"])
    cash_btc = next(p for p in RX["positions"] if p["id"] == "RX-CASH-BTC")
    assert cash_btc["statut"] == "active" and cash_btc["type"] == "cash"
    assert cash_btc["valeur_usd"] == 1381.10
    assert cash_btc["valeur_eur"] == 1261.77
    cl6 = POS["clotures_crypto_2026_12_06"]
    assert cl6["produit_usd"] == 1381.10
    assert cl6["cout_officiel_usd"] == 1479.12
    assert cl6["pnl_realise_position_usd"] == -98.02
    assert cl6["pnl_par_vente_formule_usd"] == [-48.34, -49.70]
    assert cl6["pnl_somme_formule_usd"] == -98.04
    assert cl6["ecart_arrondi_usd"] == 0.02
    assert cl6["lignes"][0]["prix"] == 46713 and cl6["lignes"][0]["montant"] == 881.05
    assert cl6["lignes"][1]["prix"] == 44821 and cl6["lignes"][1]["montant"] == 500.05
    btc = cl6["position_retiree"]
    assert btc["id"] == "RX-BTC" and btc["quantite"] == 0.03001716
    assert btc["prix_moyen"] == 49275.73
    lots = {lot["id_ordre"]: lot for lot in btc["lots"] if lot.get("id_ordre")}
    assert lots["82d0afbe-0e4a-43ea-a2e0-82575c7874ef"]["quantite"] == 0.00431034
    assert lots["1c3512ff-6480-497f-99d6-ab4b0ec3a4f1"]["prix"] == 57000
    assert len(btc["lots"]) == 4
    expo = POS["totaux"]["exposition_btc"]
    assert expo["valeur_usd"] == 524.21
    assert expo["pct_patrimoine"] == 1.48
    assert expo["lignes"] == [{"id": "IB1T", "libelle": "IB1T (iShares Bitcoin ETP)", "valeur_usd": 524.21}]
    assert expo["exclus"][0]["id"] == "CFD-MSTR"
    # IB1T inchangé
    ib1t = next(p for p in POS["positions"] if p["id"] == "IB1T")
    assert ib1t["valeur_usd"] == 524.21
    dust = next(p for p in RX["positions"] if p["id"] == "RX-DUST")
    assert dust["valeur_usd"] == 0.08
    assert dust.get("a_confirmer") is False
    # Official courtage / Personnel cash frozen at 01/12 capture
    assert next(p for p in POS["positions"] if p["id"] == "CASH-REV")["valeur_usd"] == 2678.11
    assert next(p for p in POS["positions"] if p["id"] == "CASH-REV-PERS")["valeur_usd"] == 753.04
    cl = POS["clotures_crypto_2026_12_01"]
    assert cl["source"].startswith("API Revolut X")
    assert cl["pnl_realise_usd"] == 13.80
    assert cl["pnl_realise_eur"] == 12.60
    assert "pnl_realise_estime_usd" not in cl
    eth = next(x for x in cl["lignes"] if x["ticker"] == "ETH")
    btc = next(x for x in cl["lignes"] if x["ticker"] == "BTC")
    assert eth["net"] == 1003.04 and eth["frais"] == 0.91 and eth["pnl_usd"] == -3.05
    assert btc["net"] == 1014.49 and btc["frais"] == 0.92 and btc["pnl_eur"] == 15.39
    assert cl["produit_btc_eur_net"] == 1014.49
    assert cl["produit_btc_a_localiser"] is True
    assert cl["produit_btc_dans_patrimoine"] is False
    assert "1 014 € de vente BTC à localiser" in T["entete_detail"]
    # Les 1 014,49 € ne sont pas entrés dans le patrimoine
    assert T["patrimoine_usd"] == 35277.41
    # Le compte Joint n'est pas une ligne du patrimoine
    assert not any("JOINT" in (p.get("id") or "").upper() or "Joint" in (p.get("nom") or "") for p in POS["positions"])
    assert "Joint" in T["entete_detail"] and "n'entre pas" in T["entete_detail"]
    # Miroir Revolut : cash déduit + Personnel, pas les règlements périmés
    rids = {p["id"] for p in RV["positions"]}
    assert "CASH-REV-PERS" in rids and "CASH-REV" in rids
    assert "CASH-REV-EUR-REG" not in rids and "CASH-REV-USD-REG" not in rids
    assert POS["cfd_alerte"]["valeur_usd"] == 4996.26
    assert POS["cfd_alerte"]["exposition_usd"] == 20083.40


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_cloture_dltr_01_12():
    """Clôture complète du short DLTR:CFD le 01/12 à 18 h 06 : 3,27 u @ 145,3 $."""
    assert sum(1 for p in POS["positions"] if p["ticker"] == "DLTR-CFD") == 0
    assert sum(1 for p in RV["positions"] if p["ticker"] == "DLTR-CFD") == 0
    assert POS["n_actives"] == 45
    assert POS["cfd_alerte"]["n"] == 21
    assert "DLTR" not in POS["cfd_alerte"]["tickers"]
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_entree_usd"] == 21958.41
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_pl_usd"] == -2754.58
    # Solde de compte non inventé
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_compte_usd"] == 4996.26
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert POS["totaux"]["patrimoine_eur"] == 32229.44
    # Overnight DLTR absent de la base : projection inchangée
    assert POS["frais_cfd"]["projection_usd"] == 75.0
    assert POS["frais_cfd"]["projection_eur"] == 68.52
    assert POS["frais_cfd"]["projection_jour_usd"] == 2.5
    assert not any(str(a.get("ticker") or "").upper() == "DLTR" for a in (POS["frais_cfd"].get("ajouts_journaliers") or []))
    cl = POS["clotures_cfd_dltr_2026_12_01"]
    assert cl["quantite"] == 3.27 and cl["prix"] == 145.3 and cl["pru"] == 151.58
    assert cl["frais_usd"] == 1.19
    assert cl["pnl_realise_estime_usd"] == 19.35
    assert cl["pnl_realise_estime_eur"] == 17.68
    assert cl["exposition_capturee_usd"] == 475.14
    assert cl["marge_capturee_usd"] == 95.03
    short = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
    rec = short["by_tv"]["NASDAQ:DLTR"]
    assert rec.get("held_position") is not True
    assert rec.get("liste") is False  # note 95, sous la 10e ligne (GEHC 115)
    assert rec["note"] == 95
    assert "NASDAQ:DLTR" not in short["liste"]
    assert "NASDAQ:GEHC" in short["liste"]  # short CFD GEHC clôturé le 11/12
    assert short["n_liste"] == 10
    assert short["n"] == 67
    assert short["by_tv"]["NYSE:WAT"].get("held_position") is True
    assert short["by_tv"]["NYSE:MTD"].get("held_position") is True


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_cloture_tgt_01_12():
    """Clôture complète du short TGT:CFD le 01/12 à 18 h 18 : 2,9 u @ 170,63 $."""
    assert sum(1 for p in POS["positions"] if p["ticker"] == "TGT-CFD") == 0
    assert sum(1 for p in RV["positions"] if p["ticker"] == "TGT-CFD") == 0
    assert POS["n_actives"] == 45
    assert POS["cfd_alerte"]["n"] == 21
    assert "TGT" not in POS["cfd_alerte"]["tickers"]
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_entree_usd"] == 21958.41
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_pl_usd"] == -2754.58
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_compte_usd"] == 4996.26
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert POS["totaux"]["patrimoine_eur"] == 32229.44
    assert POS["frais_cfd"]["projection_usd"] == 75.0
    assert POS["frais_cfd"]["projection_eur"] == 68.52
    assert POS["frais_cfd"]["projection_jour_usd"] == 2.5
    assert not any(str(a.get("ticker") or "").upper() == "TGT" for a in (POS["frais_cfd"].get("ajouts_journaliers") or []))
    cl = POS["clotures_cfd_tgt_2026_12_01"]
    assert cl["quantite"] == 2.9 and cl["prix"] == 170.63 and cl["pru"] == 172.0
    assert cl["frais_usd"] == 1.24 and cl["frais_ouverture_usd"] == 1.25
    assert cl["marge_liberee_usd"] == 98.92
    assert cl["ecart_usd"] == 0.08 and cl["ecart_deduit_du_pnl"] is False
    assert cl["pnl_affiche_fiable"] is False
    assert cl["pnl_realise_estime_usd"] == 1.48
    assert cl["pnl_realise_estime_eur"] == 1.35
    short = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
    rec = short["by_tv"]["NYSE:TGT"]
    assert rec.get("held_position") is not True
    assert rec.get("liste") is False  # note 103, sous la 10e ligne (GEHC 115)
    assert rec["note"] == 103
    assert "NYSE:TGT" not in short["liste"]
    assert "NASDAQ:GEHC" in short["liste"]  # short CFD GEHC clôturé le 11/12
    assert short["n_liste"] == 10
    assert short["n"] == 67
    assert short["by_tv"]["NYSE:WAT"].get("held_position") is True
    assert short["by_tv"]["NYSE:MTD"].get("held_position") is True


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_shorts_01_12_lot():
    """Sept nouveaux shorts CFD Revolut ouverts le 01/12/2026, levier ×5, frais 1,24 $."""
    specs = {
        "WMT": (3.9, 127.15, 495.89, 99.18, "NASDAQ:WMT"),
        "CRL": (1.41, 351.98, 496.29, 99.26, "NYSE:CRL"),
        "VLTO": (4.2, 118.07, 495.89, 99.18, "NYSE:VLTO"),
        "BBY": (4.8, 103.36, 496.13, 99.23, "NYSE:BBY"),
        "RVTY": (3.2, 154.75, 495.20, 99.04, "NYSE:RVTY"),
        "DGX": (1.86, 265.77, 494.33, 98.87, "NYSE:DGX"),
        "GEHC": (5.9, 84.30, 497.37, 99.47, "NASDAQ:GEHC"),
    }
    rows = {p["id"]: p for p in POS["positions"]}
    rrows = {p["id"]: p for p in RV["positions"]}
    short = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
    for tk, (qty, px, expo, marge, tv) in specs.items():
        pid = f"CFD-{tk}"
        if pid == "CFD-GEHC":
            # Short GEHC:CFD clôturé en totalité le 11/12/2026 à 19 h 04 : caractéristiques conservées dans la clôture.
            assert pid not in rows and pid not in rrows
            c = POS["clotures_cfd_gehc_2026_12_11"]
            p = c["position_retiree"]
            assert p["quantite"] == qty and p["prix_moyen"] == px
            assert p["investi_usd"] == expo and p["marge_usd"] == marge and p["levier"] == 5
            assert p["date_entree"] == "2026-12-01"
            assert c["quantite_restante"] == 0
            assert short["by_tv"][tv].get("held_position") is False
            assert tv in short["liste"]
            assert tk not in POS["cfd_alerte"]["tickers"]
            continue
        p = rows[pid]
        assert p["ticker"] == f"{tk}-CFD"
        assert p["sens"] == "short" and p["levier"] == 5 and p["cfd_badge"] == "CFD S x5"
        assert p["quantite"] == qty and p["prix_moyen"] == px
        assert p["investi_usd"] == expo  # notionnel d'entrée conservé ; cours / expo au marché
        assert p["marge_usd"] == marge
        assert p["frais_ouverture_usd"] == 1.24
        assert p["date_entree"] == "2026-12-01"
        assert not p.get("date_execution")  # heure non relue, non inventée
        assert p["fiche_tv"] == tv
        assert pid in rrows
        rec = short["by_tv"][tv]
        assert rec.get("held_position") is True
        assert rec.get("liste") is False
        assert tv not in short["liste"]
        assert tk in POS["cfd_alerte"]["tickers"]
    assert POS["n_actives"] == 45
    assert POS["cfd_alerte"]["n"] == 21
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_entree_usd"] == 21958.41
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_pl_usd"] == -2754.58
    # Solde de compte non inventé, à relire
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_compte_usd"] == 4996.26
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert POS["totaux"]["patrimoine_eur"] == 32229.44
    assert POS["frais_cfd"]["projection_usd"] == 75.0
    assert POS["frais_cfd"]["projection_eur"] == 68.52
    assert POS["frais_cfd"]["projection_jour_usd"] == 2.5
    for tk in specs:
        assert not any(str(a.get("ticker") or "").upper() == tk for a in (POS["frais_cfd"].get("ajouts_journaliers") or []))
    hyp = (POS["frais_cfd"].get("projection") or {}).get("hypothese") or ""
    assert "sous-estimée" in hyp or "sous-estimee" in hyp or "sept nouveaux shorts" in hyp
    assert short["n"] == 67
    assert short["n_liste"] == 10
    assert "NYSE:SJM" in short["liste"]
    assert "NASDAQ:MDLZ" not in short["liste"]  # short CFD MDLZ ouvert le 09/12
    assert "NYSE:BDX" in short["liste"]  # short CFD BDX clôturé le 11/12, MSI sort de la liste
    assert "NYSE:MDT" in short["liste"]
    assert "NYSE:BRK.B" not in short["liste"]



@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_shorts_02_12_brk_pg_gild_chd():
    """Trois shorts CFD exécutés le 02/12 au soir, plus ordre limité CHD en attente."""
    fx = 1.094571
    rows = {p["id"]: p for p in POS["positions"]}
    rrows = {p["id"]: p for p in RV["positions"]}
    short = json.loads((ROOT / "data" / "apex_short.json").read_text(encoding="utf-8"))
    specs = {
        "BRK.B": (0.86, 576.39, 495.70, 99.17, 1.24, "22:24", 0.19, "NYSE:BRK.B"),
        "PG": (2.85, 173.69, 495.02, 99.19, 1.24, "22:26", 0.32, "NYSE:PG"),
        "GILD": (3, 174.23, 522.69, 104.84, 1.31, "22:27", 0.5, "NASDAQ:GILD"),
    }
    for tk, (qty, px, expo, marge, frais, hh, ecart, tv) in specs.items():
        pid = f"CFD-{tk}"
        p = rows[pid]
        assert p["ticker"] == f"{tk}-CFD"
        assert p["statut"] == "active"
        assert p["sens"] == "short" and p["levier"] == 5 and p["cfd_badge"] == "CFD S x5"
        assert p["quantite"] == qty and p["prix_moyen"] == px
        assert p["investi_usd"] == expo  # notionnel d'entrée conservé ; cours / expo au marché
        assert p["marge_usd"] == marge
        assert p["frais_ouverture_usd"] == frais
        assert p["financement_overnight_usd"] == 0.01
        assert p["ecart_ouverture_usd"] == ecart
        assert p["date_entree"] == "2026-12-02"
        assert p["date_execution"] == f"2026-12-02T{hh}:00+01:00"
        assert p["fiche_tv"] == tv and p["note_tv_ok"] is True
        assert "écart à l'ouverture" in (p.get("fiche_note") or "").lower() or "Ecart à l'ouverture" in (p.get("fiche_note") or "")
        note = (p.get("fiche_note") or "").lower()
        assert "écart à l'ouverture" in note
        assert pid in rrows
        rec = short["by_tv"][tv]
        assert rec.get("held_position") is True
        assert rec.get("liste") is False
        assert tv not in short["liste"]
        assert tk in POS["cfd_alerte"]["tickers"]
    chd = rows["CFD-CHD"]
    assert chd["statut"] == "en_attente"
    assert chd["sens"] == "short" and chd["levier"] == 5
    assert chd["quantite"] == 4.4 and chd["prix_limite"] == 112.99 and chd["prix_moyen"] == 112.99
    assert chd["exposition_usd"] == 497.16 and chd["marge_usd"] == 99.43
    assert chd["frais_ouverture_usd"] == 1.24
    assert chd["date_ordre"] == "2026-12-02T22:29:00+01:00"
    assert chd["date_execution"] is None
    assert chd["date_expiration"] == "2027-03-02"
    assert chd["pnl_valeur"] == 0.0
    assert "CFD-CHD" in rrows and rrows["CFD-CHD"]["statut"] == "en_attente"
    assert "CHD" not in POS["cfd_alerte"]["tickers"]
    assert short["by_tv"]["NYSE:CHD"].get("held_position") is True
    assert "NYSE:CHD" not in short["liste"]
    assert POS["n_actives"] == 45
    assert POS["n_en_attente"] == 1
    assert RV["n_actives"] == 42
    assert RV["n_en_attente"] == 1
    assert POS["cfd_alerte"]["n"] == 21
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_entree_usd"] == 21958.41
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_pl_usd"] == -2754.58
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_marge_lignes_usd"] == 2103.99
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_compte_usd"] == 4996.26
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert POS["totaux"]["patrimoine_eur"] == 32229.44
    assert POS["frais_cfd"]["projection_usd"] == 75.0
    assert POS["frais_cfd"]["projection_eur"] == 68.52
    assert POS["frais_cfd"]["projection_jour_usd"] == 2.5
    hyp = (POS["frais_cfd"].get("projection") or {}).get("hypothese") or ""
    assert "BRK.B, PG et GILD" in hyp
    assert short["n"] == 67
    assert short["n_liste"] == 10
    assert short["liste"] == [
        "NYSE:BDX", "NYSE:SJM", "NYSE:MDT", "NASDAQ:GEHC", "NYSE:EG",
        "NASDAQ:REGN", "NYSE:CL", "NYSE:TMO", "NYSE:MA", "NYSE:MRSH",
    ]



@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_cloture_nvda_cfd_03_12():
    """Clôture du long NVDA:CFD le 03/12 à 6 h 17 : P&L réel +4,26 $, ligne absente du livre."""
    assert sum(1 for p in POS["positions"] if p["id"] == "CFD-NVDA") == 0
    assert "NVDA" not in POS["cfd_alerte"]["tickers"]
    cl = POS["clotures_cfd_nvda_2026_12_03"]
    assert cl["date"] == "2026-12-03" and cl["heure"] == "06:17"
    assert cl["quantite"] == 1.4 and cl["prix_sortie"] == 152.5
    assert cl["produit_sortie_usd"] == 213.50
    assert cl["pnl_realise_usd"] == 4.26
    assert cl["pnl_realise_eur"] == 3.89
    assert cl["frais_usd"] == 0.53
    assert cl["marge_liberee_usd"] == 42.70
    assert cl["ecart_cloture_usd"] == 0.02
    assert cl["pru"] is None  # non relu, ligne absente du livre, non inventé
    assert cl.get("ligne_absente_du_livre") is True
    # Exposition et marge des lignes inchangées (la ligne n'était pas au livre)
    assert POS["cfd_alerte"]["n"] == 21
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_marge_lignes_usd"] == 2103.99
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_pl_usd"] == -2754.58
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_compte_usd"] == 4996.26
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert POS["totaux"]["patrimoine_eur"] == 32229.44


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_nvda_achat_courtage_03_12():
    """Achat NVDA au courtage le 03/12 à 6 h 19, prix overnight Revolut réel et définitif."""
    rows = {p["id"]: p for p in POS["positions"]}
    rrows = {p["id"]: p for p in RV["positions"]}
    p = rows["NVDA"]
    assert p["statut"] == "active"
    assert p["type"] == "equity" and p["courtier"] == "revolut" and p["tab"] == "actions"
    assert p["quantite"] == 3.57276106 and p["prix_moyen"] == 150.39 and p["cours"] == 151.965
    assert p.get("a_confirmer") not in (True, "true")
    assert p.get("estime") not in (True, "true")
    assert p["valeur_usd"] == 542.93 and p["investi_usd"] == 537.31
    assert p["valeur_eur"] == 496.02
    assert p["pnl_valeur"] == 5.62
    assert p["frais_achat_usd"] == 1.09
    assert p["cout_total_eur"] == 500.0 and p["debit_eur"] == 500.0
    assert p["pru_convention"] == "hors_frais"
    assert p["date_execution"] == "2026-12-03T06:19:00+01:00"
    assert p["date_entree"] == "2026-12-03"
    assert p["fiche_tv"] == "NASDAQ:NVDA" and p["note_tv_ok"] is True
    assert p["apex_score"] == 180
    note = (p.get("fiche_note") or "").lower()
    assert "estimé" not in note and "estime" not in note and "à confirmer" not in note
    assert "overnight" in note and "réels" in note
    assert p["id"] in rrows and rrows["NVDA"]["statut"] == "active"
    assert POS["n_actives"] == 45
    assert POS["n_en_attente"] == 1
    assert RV["n_actives"] == 42
    assert RV["n_en_attente"] == 1
    gi = json.loads((ROOT / "data" / "good_invest.json").read_text(encoding="utf-8"))
    assert "NASDAQ:NVDA" not in {x["tv"] for x in gi["liste"]}
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_compte_usd"] == 4996.26
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    cash = rows["CASH-REV"]
    assert cash["valeur_usd"] == 2678.11


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_bkng_achat_courtage_03_12():
    """Achat BKNG au courtage le 03/12 à 6 h 22, prix overnight Revolut réel et définitif."""
    rows = {p["id"]: p for p in POS["positions"]}
    rrows = {p["id"]: p for p in RV["positions"]}
    p = rows["BKNG"]
    assert p["statut"] == "active"
    assert p["type"] == "equity" and p["courtier"] == "revolut" and p["tab"] == "actions"
    assert p["quantite"] == 3.52960274 and p["prix_moyen"] == 152.26 and p["cours"] == 147.7
    assert p.get("a_confirmer") not in (True, "true")
    assert p.get("estime") not in (True, "true")
    assert p["valeur_usd"] == 521.32 and p["investi_usd"] == 537.42
    assert p["valeur_eur"] == 476.28
    assert p["pnl_valeur"] == -16.1
    assert p["frais_achat_usd"] == 1.09
    assert p["pru_convention"] == "hors_frais"
    assert p["date_entree"] == "2026-12-03" and p["date_achat"] == "2026-12-03"
    assert p["date_execution"] == "2026-12-03T06:22:00+01:00"
    assert p["fiche_tv"] == "NASDAQ:BKNG" and p["note_tv_ok"] is True
    assert p["apex_score"] == 136 and p["apex_label"] == "vert"
    assert p["section"] == "USA – Consommation discrétionnaire"
    note = (p.get("fiche_note") or "").lower()
    assert "estimé" not in note and "estime" not in note and "à confirmer" not in note
    assert "overnight" in note and "réels" in note
    assert "6 h 22" in (p.get("fiche_note") or "")
    assert "CFD-BKNG" not in rows
    assert p["id"] in rrows and rrows["BKNG"]["statut"] == "active"
    gi = json.loads((ROOT / "data" / "good_invest.json").read_text(encoding="utf-8"))
    assert "NASDAQ:BKNG" not in {x["tv"] for x in gi["liste"]}
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    cash = rows["CASH-REV"]
    assert cash["valeur_usd"] == 2678.11


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_cloture_mstr_01_12():
    """Clôture du long MSTR:CFD le 01/12 entre 18 h 30 et 18 h 31 : 67 u, PM 86,0331 $."""
    # La clôture du 01/12 reste au registre ; un nouveau long (15 u) est ouvert le 03/12.
    opened = [p for p in POS["positions"] if p["id"] == "CFD-MSTR"]
    assert len(opened) == 1 and opened[0]["quantite"] == 15 and opened[0]["prix_moyen"] == 71.12
    assert "MSTR" in POS["cfd_alerte"]["tickers"]
    cl = POS["clotures_cfd_mstr_2026_12_01"]
    assert cl.get("provisoire") is not True
    assert "provisoire" not in cl["libelle"].lower()
    assert cl["quantite"] == 67.0 and cl["pru"] == 83.7433
    assert cl["prix_sortie"] == 86.0331
    assert cl["produit_sortie_usd"] == 5764.22
    assert cl["pnl_realise_estime_usd"] == 153.42
    assert cl["pnl_realise_estime_eur"] == 140.16
    assert cl["frais_usd"] is None  # non relu, non inventé
    assert cl["heure"] == "18:30-18:31"
    lots = cl["lots"]
    assert [(x["quantite"], x["prix"]) for x in lots] == [
        (34, 86.10), (4, 86.04), (10, 85.98), (18, 85.94), (1, 85.94)
    ]
    assert "capture à venir" not in (cl.get("pnl_note") or "").lower()
    # Compte CFD inchangé, à relire (clôture postérieure au relu de 17 h 47)
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_compte_usd"] == 4996.26
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert "provisoire" not in POS["totaux"]["entete_detail"].lower()


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_eramet_er7_01_12():
    """Achat spot Eramet (ER7) le 01/12 à 18 h 46 : 26,74973089 u @ 18,58 €, PRU hors frais."""
    rows = {p["id"]: p for p in POS["positions"]}
    p = rows["ER7"]
    assert p["ticker"] == "ER7" and p["type"] == "equity" and p["courtier"] == "revolut"
    assert p["quantite"] == 26.74973089
    assert p["prix_moyen"] == 18.58 and p["cours"] == 17.36
    assert p["pru_convention"] == "hors_frais"
    assert p["investi"] == 497.01 and p["investi_eur"] == 497.01
    assert p["valeur"] == 464.38 and p["valeur_eur"] == 464.38
    assert p["valeur_usd"] == 508.3 and p["investi_usd"] == 544.01
    assert p["pnl_valeur"] == -32.63 and p["pnl_pct"] == -6.57
    assert p["frais_achat_eur"] == 2.99 and p["cout_total_eur"] == 500.0
    assert p["date_entree"] == "2026-12-01"
    assert p["date_execution"] == "2026-12-01T18:46:00+01:00"
    assert not p.get("date_ordre")  # heure d'ordre non relue, non inventée
    assert p["fiche_tv"] == "EURONEXT:ERA" and p["fiche_proxy"] is True
    assert p["isin"] == "FR0000131757"
    assert p["section"] == "France – Matériaux" and p["pays"] == "France"
    assert p["apex_score"] == 100 and p["apex_label"] == "orange"
    assert p["statut"] == "active"
    assert p.get("vente_en_attente") is True
    assert "ouverture 02/12" in (p.get("vente_en_attente_libelle") or p.get("vente_en_attente_note") or "")
    assert p["vente_credit_estime"] == 494.41
    assert p["vente_prix_estime"] == 18.52
    assert p["vente_valeur_estimee"] == 495.41
    assert p["vente_frais_eur"] == 1.00
    assert p["cours"] == 17.36  # cours TradingView du 03/12 ; PRU d'exécution 18,58 € inchangé
    assert any(x["id"] == "ER7" for x in RV["positions"])
    assert POS["n_actives"] == 45
    assert POS["n_en_attente"] == 1
    # Cash et soldes officiels non inventés : le site ne suit pas le cash de courtage en livret
    cash = rows["CASH-REV"]
    assert cash["valeur_usd"] == 2678.11
    assert POS["totaux"]["courtiers"]["revolut"]["compte_courtage_usd"] == 10128.42
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_compte_usd"] == 4996.26
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert POS["totaux"]["patrimoine_eur"] == 32229.44

@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_cloture_spcx_01_12():
    """Clôture du long SPCX:CFD le 01/12 vers 22 h 06 : 8,5 u (toute la ligne), PM 136,356 $."""
    # Clôture du 01/12 conservée ; rouvert le 08/12 à 07 h 29, puis clôturé le 10/12 à 13 h 12
    assert sum(1 for p in POS["positions"] if p["id"] == "CFD-SPCX") == 0
    assert sum(1 for p in RV["positions"] if p["id"] == "CFD-SPCX") == 0
    assert "SPCX" not in POS["cfd_alerte"]["tickers"]
    assert POS["cfd_alerte"]["n"] == 21
    cl = POS["clotures_cfd_spcx_2026_12_01"]
    assert cl["quantite"] == 8.5 and cl["pru"] == 126.70 and cl["levier"] == 4
    assert cl["prix_sortie"] == 136.356
    assert cl["produit_sortie_usd"] == 1159.03
    assert cl["pnl_realise_estime_usd"] == 82.08
    assert cl["pnl_realise_estime_eur"] == 74.99
    assert cl["frais_usd"] is None  # non relu, non inventé
    lots = cl["lots"]
    assert [(x["quantite"], x["prix"]) for x in lots] == [(4, 136.18), (1.5, 136.44), (3, 136.55)]
    assert POS["n_actives"] == 45
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_exposition_usd"] == 20083.40
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_entree_usd"] == 21958.41
    assert POS["totaux"]["courtiers"]["revolut"]["cfd_compte_usd"] == 4996.26
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert POS["frais_cfd"]["projection_usd"] == 75.0
    assert "SPCX" in (POS["frais_cfd"].get("projection") or {}).get("hypothese", "")


@pytest.mark.skip(reason="État antérieur au relevé Revolut complet du 11/12/2026 vers 22 h 00 (ventes FUC/ENPH/ER7, clôture MCK, ordre CHD retiré, quantités et cours relus) : instantané dépassé.")
def test_long_mstr_cfd_03_12():
    """Long MSTR:CFD, capture 03/12 à 12 h 33 : 15 u @ 71,12 $, expo 1 065,90 $, marge 213,18 $."""
    p = next(x for x in POS["positions"] if x["id"] == "CFD-MSTR")
    r = next(x for x in RV["positions"] if x["id"] == "CFD-MSTR")
    assert p["statut"] == "active" and p["sens"] == "long" and p["type"] == "cfd"
    assert p["courtier"] == "revolut" and p["levier"] == 5
    assert p["quantite"] == 15 and p["prix_moyen"] == 71.12 and p["cours"] == 72.235
    assert p["exposition_usd"] == 1083.53 and p["marge_usd"] == 213.18
    assert p["pnl_valeur"] == 16.73 and p["investi"] == 1066.80
    assert p["tv_note"] == "NASDAQ:MSTR" and p["fiche_tv"] == "NASDAQ:MSTR"
    assert p["sous_jacent"] == "MSTR"
    assert p["date_entree"] == "2026-12-03" and p["date_achat"] == "2026-12-03"
    assert p["date_execution"] == "2026-12-03"  # jour connu, heure non relue
    assert "T" not in str(p["date_execution"])
    assert p["frais_ouverture_usd"] is None
    assert r["quantite"] == 15 and r["exposition_usd"] == 1083.53
    assert POS["cfd_alerte"]["n"] == 21
    assert "MSTR" in POS["cfd_alerte"]["tickers"]
    R = POS["totaux"]["courtiers"]["revolut"]
    assert R["cfd_exposition_usd"] == 20083.40
    assert R["cfd_marge_lignes_usd"] == 2103.99
    assert R["cfd_entree_usd"] == 21958.41
    assert R["cfd_pl_lignes_usd"] == -1830.27
    assert R["cfd_compte_usd"] == 4996.26  # à relire, non inventé
    assert R["cfd_pl_usd"] == -2754.58
    assert POS["totaux"]["patrimoine_usd"] == 35277.41
    assert POS["totaux"]["patrimoine_eur"] == 32229.44
    assert "MSTR:CFD (proxy BTC) n'est pas inclus" in POS["totaux"]["entete_detail"]
    assert "à relire" in POS["cfd_alerte"]["libelle"]
