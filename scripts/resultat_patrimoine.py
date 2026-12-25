#!/usr/bin/env python3
"""Résultat du mois et de l'année pour la ligne d'accueil APEX.

Définition retenue : résultat = valeur du patrimoine à la fin − valeur au début
− dépôts extérieurs + retraits extérieurs.

Le script :
  1. ajoute un instantané du patrimoine (data/positions.json, totaux) à
     data/resultat_patrimoine.json, daté du relevé, seulement si ce relevé est
     postérieur au dernier instantané et suit la convention « valeur nette CFD » ;
  2. calcule le résultat du mois (depuis le dernier instantané du mois précédent)
     et de l'année (depuis le dernier instantané de l'année précédente) ;
  3. écrit le résultat dans data/positions.json → totaux.resultat, lu par
     homeHeroHTML (src/accueil.js).

Un résultat n'est écrit que si le point de départ existe, si le point d'arrivée
est un relevé complet, et si les flux extérieurs de la période sont déclarés
complets (flux_complets). Sinon la valeur reste vide et le site affiche « — ».
Aucun chiffre n'est inventé. Le script ne publie rien et ne passe aucun ordre.

Usage : python3 scripts/resultat_patrimoine.py [--dry-run]
À lancer chaque jour après le relevé du soir, avant la reconstruction du site.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
ROOT = Path(__file__).resolve().parents[1]
POSITIONS = ROOT / "data" / "positions.json"
HISTO = ROOT / "data" / "resultat_patrimoine.json"
CONVENTION_DEPUIS = datetime(2026, 12, 1, 17, 59, tzinfo=PARIS)


def parse_dt(s):
    if not s:
        return None
    try:
        d = datetime.fromisoformat(str(s))
    except ValueError:
        try:
            d = datetime.fromisoformat(str(s)[:10])
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=PARIS)
    return d.astimezone(PARIS)


def num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f else None


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def ajouter_instantane(histo, pos):
    """Ajoute le total courant s'il vient d'un relevé nouveau et comparable."""
    t = pos.get("totaux") or {}
    quand = parse_dt(pos.get("releve"))
    usd, eur = num(t.get("total_usd")), num(t.get("total_eur"))
    if quand is None or usd is None or eur is None:
        return "aucun relevé daté ou total absent : instantané non ajouté"
    if quand < CONVENTION_DEPUIS:
        return "relevé antérieur à la convention valeur nette CFD : instantané non ajouté"
    dates = [parse_dt(i.get("date")) for i in histo.get("instantanes", [])]
    dates = [d for d in dates if d is not None]
    if dates and quand <= max(dates):
        return "relevé du %s déjà enregistré ou plus ancien : instantané non ajouté" % quand.strftime("%d/%m/%Y %H:%M")
    histo.setdefault("instantanes", []).append({
        "date": quand.isoformat(timespec="minutes"),
        "patrimoine_usd": round(usd, 2),
        "patrimoine_eur": round(eur, 2),
        "convention": "valeur_nette_cfd",
        "complet": True,
        "source": "data/positions.json, relevé " + quand.strftime("%d/%m/%Y %H:%M") + " (Europe/Paris)",
    })
    return "instantané ajouté : %s, %.2f €" % (quand.strftime("%d/%m/%Y %H:%M"), eur)


def flux_couverts(histo, debut, fin):
    for p in histo.get("flux_complets") or []:
        du, au = parse_dt(p.get("du")), parse_dt(p.get("au"))
        if du and au and du.date() <= debut.date() and au.date() >= fin.date():
            return True
    return False


def somme_flux(histo, debut, fin):
    depots = retraits = 0.0
    for f in histo.get("flux_externes") or []:
        d = parse_dt(f.get("date"))
        m = num(f.get("montant_eur"))
        if d is None or m is None or not (debut < d <= fin):
            continue
        if f.get("sens") == "depot":
            depots += abs(m)
        elif f.get("sens") == "retrait":
            retraits += abs(m)
    return depots, retraits


def calculer(histo, debut_periode, libelle):
    snaps = []
    for i in histo.get("instantanes") or []:
        d = parse_dt(i.get("date"))
        if d and i.get("convention") == "valeur_nette_cfd" and num(i.get("patrimoine_eur")) is not None:
            snaps.append((d, i))
    snaps.sort(key=lambda x: x[0])
    vide = {"eur": None, "usd": None, "depuis": None, "jusqu": None, "statut": "indisponible"}
    if not snaps:
        vide["raison"] = "Aucun instantané du patrimoine."
        return vide
    fin_d, fin = snaps[-1]
    avant = [s for s in snaps if s[0] < debut_periode]
    if not avant:
        vide["jusqu"] = fin_d.isoformat(timespec="minutes")
        vide["raison"] = "Pas de valeur du patrimoine enregistrée avant le %s." % libelle
        return vide
    deb_d, deb = avant[-1]
    res = {
        "depuis": deb_d.isoformat(timespec="minutes"),
        "jusqu": fin_d.isoformat(timespec="minutes"),
        "patrimoine_debut_eur": num(deb.get("patrimoine_eur")),
        "patrimoine_fin_eur": num(fin.get("patrimoine_eur")),
    }
    if fin_d <= deb_d:
        res.update({"eur": None, "usd": None, "statut": "indisponible",
                    "raison": "Aucun relevé du patrimoine depuis le %s." % libelle})
        return res
    if not flux_couverts(histo, deb_d, fin_d):
        res.update({"eur": None, "usd": None, "statut": "indisponible",
                    "raison": "Dépôts et retraits extérieurs non relevés sur la période : un dépôt serait compté comme un gain."})
        return res
    depots, retraits = somme_flux(histo, deb_d, fin_d)
    eur = num(fin.get("patrimoine_eur")) - num(deb.get("patrimoine_eur")) - depots + retraits
    usd = None
    if num(fin.get("patrimoine_usd")) is not None and num(deb.get("patrimoine_usd")) is not None:
        usd = round(num(fin.get("patrimoine_usd")) - num(deb.get("patrimoine_usd")), 2)
    res.update({"eur": round(eur, 2), "usd": usd, "depots_eur": round(depots, 2),
                "retraits_eur": round(retraits, 2), "statut": "calcule",
                "raison": "Variation du patrimoine corrigée des dépôts et retraits extérieurs."})
    if usd is not None:
        res["usd_note"] = "Variation en dollars, non corrigée des flux (flux suivis en euros)."
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    pos = load(POSITIONS)
    histo = load(HISTO)
    msg = ajouter_instantane(histo, pos)
    snaps = [parse_dt(i.get("date")) for i in histo.get("instantanes") or []]
    snaps = [d for d in snaps if d]
    ref = max(snaps) if snaps else datetime.now(PARIS)
    debut_mois = ref.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    debut_annee = ref.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    noms = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
    mois = calculer(histo, debut_mois, "1er " + noms[debut_mois.month - 1] + " " + debut_mois.strftime("%Y"))
    annee = calculer(histo, debut_annee, "1er janvier " + debut_annee.strftime("%Y"))
    resultat = {
        "definition": histo.get("definition"),
        "calcule_le": datetime.now(PARIS).isoformat(timespec="minutes"),
        "mois": mois,
        "annee": annee,
    }
    histo["dernier_calcul"] = resultat
    print(msg)
    for nom, r in (("mois", mois), ("année", annee)):
        print("résultat %s : %s (%s)" % (nom, "—" if r.get("eur") is None else "%+.2f €" % r["eur"], r.get("raison")))
    if a.dry_run:
        print("dry-run : aucun fichier écrit")
        return 0
    HISTO.write_text(json.dumps(histo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    raw = POSITIONS.read_text(encoding="utf-8")
    pos.setdefault("totaux", {})["resultat"] = resultat
    # data/positions.json est compact, sans retour à la ligne final.
    newline = "\n" if raw.endswith("\n") else ""
    POSITIONS.write_text(json.dumps(pos, ensure_ascii=False, separators=(",", ":")) + newline, encoding="utf-8")
    print("écrit : data/resultat_patrimoine.json et data/positions.json (totaux.resultat)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
