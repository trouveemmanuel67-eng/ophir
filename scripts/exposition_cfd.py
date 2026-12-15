#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ligne quotidienne d'exposition CFD (MODULE-APEX-RISQUE-v2026-12-04-a).

Calcule le nominal long/short, le net, le % du patrimoine, la plus grosse ligne
et la marge utilisée à partir des lignes CFD actives de data/positions.json.
N'invente aucune marge manquante (XPD, SMR). L'ordre en attente n'est pas inclus.

    python3 scripts/exposition_cfd.py --date 2026-12-04
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
POS_PATH = ROOT / "data" / "positions.json"
OUT_PATH = ROOT / "data" / "exposition_cfd.json"
ZONE = "Europe/Paris"
TZ = ZoneInfo(ZONE)
SEUIL_LIGNE_PCT = 25.0
SEUIL_NET_PP = 10.0
# Niveau de marge Revolut (15/12/2026, demande du titulaire) = valeur nette du compte CFD / marge réservée × 100.
# 100 % = marge libre à 0 $. Alertes tous les 10 points quand le niveau baisse : 90, 80, 70 %, puis en dessous.
PALIERS_MARGE_PCT = (90, 80, 70, 60, 50)
PAS_ALERTE_MARGE_PP = 10
# Repères distincts (ne pas les confondre) :
#  - aide Revolut : 1er appel de marge sous 80 %, 2e sous 60 %, liquidation forcée quand la valeur atteint 50 % de la
#    marge réservée, et la liquidation s'arrête quand le ratio est revenu à 70 % ;
#  - Le titulaire dit que « la liquidation de position commence à 70 % ».
REPERES_REVOLUT = {"appel_1_sous_pct": 80, "appel_2_sous_pct": 60, "liquidation_forcee_pct": 50, "fin_liquidation_pct": 70}
REPERE_TITULAIRE_LIQUIDATION_PCT = 70

MODE_EMPLOI = (
    "Une ligne par jour de marché, calculée sur les CFD actifs du livre "
    "(statut active ; les ordres en attente sont exclus). "
    "Nominal = quantité × cours (exposition_usd). "
    "Net = nominal long − nominal short. "
    "Le pourcentage du patrimoine porte sur le nominal total, avec le patrimoine "
    "officiel affiché (non inventé). "
    "Alerte si une ligne dépasse 25 % du nominal CFD, ou si le net "
    "(en points de pourcentage du patrimoine) varie de plus de 10 points "
    "par rapport à la veille. "
    "La marge utilisée est la somme des marges déjà saisies ; les lignes sans "
    "marge relue restent hors total, sans invention. "
    "Depuis le 15/12/2026, la marge se suit par le NIVEAU DE MARGE (et non par la marge libre en dollars) : "
    "niveau = valeur nette du compte CFD ÷ marge réservée × 100 ; marge libre à 0 $ = 100 %, "
    "le niveau baisse quand la valeur du compte baisse par rapport à la marge réservée. "
    "Alertes tous les 10 points quand le niveau baisse : 90 %, 80 %, 70 % et en dessous. "
    "Repères Revolut (aide Revolut) : 1er appel de marge sous 80 %, 2e sous 60 %, fermeture forcée quand la valeur "
    "atteint 50 % de la marge réservée, la liquidation s'arrête quand le ratio est revenu à 70 %. "
    "Le titulaire retient 70 % comme niveau où la liquidation commence : c'est son repère, pas celui de l'aide Revolut. "
    "La marge réservée n'est pas toujours relue sur Revolut : sinon elle est calculée (somme exposition ÷ levier "
    "des lignes actives) et le niveau est marqué estimé ; il n'est jamais présenté comme un pourcentage affiché par Revolut. "
    "Quand la marge réservée est relue (marge_reservee_source = relevé), le niveau est celui que Revolut affiche (« Maintenance margin »)."
)


def _expo(p):
    if p.get("exposition_usd") is not None:
        return float(p["exposition_usd"])
    if p.get("valeur_usd") is not None:
        return float(p["valeur_usd"])
    q, c = p.get("quantite"), p.get("cours")
    if q is None or c is None:
        return 0.0
    return float(q) * float(c)


def _marge(p):
    for k in ("marge_usd", "cfd_marge_usd", "marge"):
        if p.get(k) is not None:
            return float(p[k])
    return None


def _marge_reservee(ca, actifs):
    """(marge réservée du compte CFD, source). Relue sur Revolut seulement si cfd_alerte le dit
    (marge_reservee_source == "relevé") ; sinon calcul : somme exposition ÷ levier des lignes actives."""
    if ca.get("marge_reservee_source") == "relevé" and ca.get("marge_reservee_usd") is not None:
        return float(ca["marge_reservee_usd"]), "relevé"
    tot = 0.0
    for p in actifs:
        lev = p.get("levier")
        if lev:
            tot += _expo(p) / float(lev)
        elif _marge(p) is not None:
            tot += _marge(p)
    return (round(tot, 2) if tot else None), "calcul"


def _palier_franchi(niveau):
    """Palier d'alerte (90, 80, 70…) le plus bas franchi par le niveau ; None tant que le niveau est > 90 %."""
    if niveau is None:
        return None
    bas = [t for t in PALIERS_MARGE_PCT if niveau <= t]
    return min(bas) if bas else None


def _prochain_palier(niveau):
    if niveau is None:
        return None
    haut = [t for t in PALIERS_MARGE_PCT if niveau > t]
    return max(haut) if haut else None


def calculer(pos=None):
    if pos is None:
        pos = json.loads(POS_PATH.read_text(encoding="utf-8"))
    actifs = [
        p for p in (pos.get("positions") or [])
        if p.get("type") == "cfd" and p.get("statut") == "active"
    ]
    longs = [p for p in actifs if (p.get("sens") or "").lower() == "long"]
    shorts = [p for p in actifs if (p.get("sens") or "").lower() == "short"]
    nom_l = round(sum(_expo(p) for p in longs), 2)
    nom_s = round(sum(_expo(p) for p in shorts), 2)
    tot = round(nom_l + nom_s, 2)
    net = round(nom_l - nom_s, 2)
    pat = (pos.get("totaux") or {}).get("patrimoine_usd")
    pat = float(pat) if pat is not None else None
    pct_pat = round(100.0 * tot / pat, 2) if pat else None
    net_pct = round(100.0 * net / pat, 2) if pat else None
    plus = None
    if actifs and tot:
        g = max(actifs, key=_expo)
        e = _expo(g)
        plus = {
            "id": g.get("id"),
            "ticker": (g.get("ticker") or g.get("id") or "").replace("CFD-", "").replace("-CFD", ""),
            "sens": g.get("sens"),
            "nominal_usd": round(e, 2),
            "pct_nominal": round(100.0 * e / tot, 2),
        }
    marges, sans_marge = [], []
    for p in actifs:
        m = _marge(p)
        if m is None:
            sans_marge.append(p.get("id") or p.get("ticker"))
        else:
            marges.append(m)
    attente = [
        p.get("id") or p.get("ticker")
        for p in (pos.get("positions") or [])
        if p.get("type") == "cfd" and p.get("statut") == "en_attente"
    ]
    cours = ((pos.get("totaux") or {}).get("officiels") or {}).get("cours_maj") or {}
    rv = ((pos.get("totaux") or {}).get("courtiers") or {}).get("revolut") or {}
    ca = pos.get("cfd_alerte") or {}
    val_cpt = ca.get("valeur_usd")
    if ca.get("marge_reservee_source") == "relevé" and ca.get("valeur_marge_usd") is not None:
        val_cpt = ca["valeur_marge_usd"]  # valeur du compte lue en même temps que la marge réservée
    marge_off, marge_src = _marge_reservee(ca, actifs)
    niveau = None
    if val_cpt is not None and marge_off:
        niveau = round(100.0 * float(val_cpt) / float(marge_off), 1)
    franchi = _palier_franchi(niveau)
    return {
        "marge_reservee_compte_usd": marge_off,
        "marge_reservee_source": marge_src,
        "valeur_compte_marge_usd": val_cpt,
        "niveau_marge_pct": niveau,
        "niveau_marge_affiche_pct": ca.get("marge_maintenance_pct") if marge_src == "relevé" else None,
        "marge_releve_le": ca.get("marge_reservee_releve_le") if marge_src == "relevé" else None,
        "seuil_fermeture_usd": ca.get("seuil_fermeture_usd") if marge_src == "relevé" else None,
        "niveau_marge_estime": marge_src != "relevé",
        "palier_marge_franchi_pct": franchi,
        "prochain_palier_marge_pct": _prochain_palier(niveau),
        "cfd_cash_usd": ca.get("liquidites_usd"),
        "n_lignes": len(actifs),
        "n_long": len(longs),
        "n_short": len(shorts),
        "nominal_long_usd": nom_l,
        "nominal_short_usd": nom_s,
        "nominal_total_usd": tot,
        "net_usd": net,
        "patrimoine_usd": pat,
        "nominal_pct_patrimoine": pct_pat,
        "net_pct_patrimoine": net_pct,
        "plus_grosse_ligne": plus,
        "marge_utilisee_usd": round(sum(marges), 2) if marges else None,
        "marge_n_lignes": len(marges),
        "marge_sans_relecture": sans_marge,
        "ordres_en_attente_exclus": attente,
        "cours_maj": cours or None,
        "cfd_compte_usd": rv.get("cfd_compte_usd"),
    }


def alertes(ligne, veille=None):
    out = []
    g = ligne.get("plus_grosse_ligne") or {}
    pct = g.get("pct_nominal")
    if pct is not None and pct > SEUIL_LIGNE_PCT:
        tick = g.get("ticker") or g.get("id")
        out.append(
            f"{tick} : {str(pct).replace('.', ',')} % du nominal CFD, "
            f"au-dessus du seuil de {SEUIL_LIGNE_PCT:.0f} %."
        )
    niv = ligne.get("niveau_marge_pct")
    pal = ligne.get("palier_marge_franchi_pct")
    if niv is not None and pal is not None:
        etat = "estimé" if ligne.get("niveau_marge_estime") else "relevé"
        out.append(
            f"MARGE : niveau de marge {_niv_txt(ligne)} ({etat}), palier d'alerte {pal} % franchi "
            f"(alertes tous les {PAS_ALERTE_MARGE_PP} points ; repères Revolut : appel de marge sous 80 %, "
            "fermeture forcée à 50 %) : risque d'appel de marge ou de fermeture forcée si les cours bougent."
        )
    if veille and ligne.get("net_pct_patrimoine") is not None and veille.get("net_pct_patrimoine") is not None:
        delta = round(float(ligne["net_pct_patrimoine"]) - float(veille["net_pct_patrimoine"]), 2)
        if abs(delta) > SEUIL_NET_PP:
            signe = "+" if delta > 0 else ""
            out.append(
                f"Net : variation de {signe}{str(delta).replace('.', ',')} points de pourcentage "
                f"du patrimoine par rapport à la veille "
                f"({veille.get('date')}), au-dessus du seuil de {SEUIL_NET_PP:.0f} points."
            )
    return out


def _court(ident):
    return str(ident or "").replace("CFD-", "").replace("-CFD", "")


def _libelle(ligne):
    g = ligne.get("plus_grosse_ligne") or {}
    d = ligne.get("date") or ""
    jour = f"{d[8:10]}/{d[5:7]}" if len(d) >= 10 else d
    bits = [
        f"CFD {jour}",
        f"long {_fr(ligne['nominal_long_usd'])} $",
        f"short {_fr(ligne['nominal_short_usd'])} $",
        f"net {_fr(ligne['net_usd'], signe=True)} $",
    ]
    if ligne.get("nominal_pct_patrimoine") is not None:
        bits.append(f"{_fr(ligne['nominal_pct_patrimoine'], 1)} % du patrimoine")
    if g:
        bits.append(f"{g.get('ticker')} {_fr(g.get('pct_nominal'), 1)} % du nominal")
    if ligne.get("marge_utilisee_usd") is not None and ligne.get("niveau_marge_pct") is None:
        bits.append(f"marge {_fr(ligne['marge_utilisee_usd'])} $")
        if ligne.get("marge_sans_relecture"):
            bits[-1] += " (hors " + ", ".join(_court(x) for x in ligne["marge_sans_relecture"]) + ", non relue)"
    if ligne.get("niveau_marge_pct") is not None:
        txt = f"niveau de marge {'≈ ' if ligne.get('niveau_marge_estime') else ''}{_niv_txt(ligne)}"
        det = ["estimé" if ligne.get("niveau_marge_estime") else "relevé"]
        if not ligne.get("niveau_marge_estime") and ligne.get("marge_releve_le"):
            det[0] += f" {_heure_fr(ligne['marge_releve_le'])}"
        if ligne.get("valeur_compte_marge_usd") is not None and ligne.get("marge_reservee_compte_usd") is not None:
            det[0] += (f" : valeur {_fr(ligne['valeur_compte_marge_usd'])} $ ÷ marge réservée "
                       f"{'calculée ' if ligne.get('marge_reservee_source') != 'relevé' else ''}{_fr(ligne['marge_reservee_compte_usd'])} $")
        if ligne.get("palier_marge_franchi_pct") is None and ligne.get("prochain_palier_marge_pct") is not None:
            det.append(f"prochain palier d'alerte {ligne['prochain_palier_marge_pct']} %")
        bits.append(txt + " (" + ", ".join(det) + ")")
    if ligne.get("alertes"):
        bits.append("alerte : " + " ".join(ligne["alertes"]))
    return " · ".join(bits)


def _date_fr(iso):
    iso = str(iso or "")
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}" if len(iso) >= 10 else iso


def _niv_txt(ligne):
    """98 % si Revolut l'affiche (relevé) ; sinon 102,2 % (estimé)."""
    aff = ligne.get("niveau_marge_affiche_pct")
    if aff is not None and not ligne.get("niveau_marge_estime"):
        return f"{aff} %"
    return f"{_fr(ligne.get('niveau_marge_pct'), 1)} %"


def _heure_fr(iso):
    iso = str(iso or "")
    return f"{iso[11:13]} h {iso[14:16]}" if len(iso) >= 16 else ""


def _fr(n, d=2, signe=False):
    if n is None:
        return "—"
    n = float(n)
    sign = ""
    if n < 0:
        sign = "−"
        n = abs(n)
    elif signe and n > 0:
        sign = "+"
    s = f"{n:,.{d}f}".replace(",", " ").replace(".", ",")
    return sign + s


def upsert(date, pos=None, path=OUT_PATH):
    pos = pos or json.loads(POS_PATH.read_text(encoding="utf-8"))
    calc = calculer(pos)
    now = datetime.now(TZ)
    doc = {"version": 1, "zone": ZONE, "module": "MODULE-APEX-RISQUE-v2026-12-04-a",
           "mode_emploi": MODE_EMPLOI, "seuils": {"ligne_pct_nominal": SEUIL_LIGNE_PCT,
                                                  "variation_net_pp": SEUIL_NET_PP, "marge_paliers_pct": list(PALIERS_MARGE_PCT), "marge_pas_alerte_pp": PAS_ALERTE_MARGE_PP, "repere_titulaire_liquidation_pct": REPERE_TITULAIRE_LIQUIDATION_PCT, "reperes_revolut": REPERES_REVOLUT},
           "lignes": []}
    if path.exists():
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc.setdefault("lignes", [])
        doc["mode_emploi"] = MODE_EMPLOI
        doc["seuils"] = {"ligne_pct_nominal": SEUIL_LIGNE_PCT, "variation_net_pp": SEUIL_NET_PP, "marge_paliers_pct": list(PALIERS_MARGE_PCT), "marge_pas_alerte_pp": PAS_ALERTE_MARGE_PP, "repere_titulaire_liquidation_pct": REPERE_TITULAIRE_LIQUIDATION_PCT, "reperes_revolut": REPERES_REVOLUT}
    lignes = [x for x in doc["lignes"] if x.get("date") != date]
    prev = None
    older = [x for x in lignes if (x.get("date") or "") < date]
    if older:
        prev = max(older, key=lambda x: x.get("date") or "")
    ligne = {
        "date": date,
        "zone": ZONE,
        "genere_le": now.strftime("%Y-%m-%dT%H:%M:%S%z"),
        **calc,
    }
    # genere_le with colon in tz: Python %z is +0100, nicer with : 
    off = now.strftime("%z")
    ligne["genere_le"] = now.strftime("%Y-%m-%dT%H:%M:%S") + (off[:3] + ":" + off[3:] if off else "")
    ligne["alertes"] = alertes(ligne, prev)
    ligne["libelle"] = _libelle(ligne)
    cours = calc.get("cours_maj") or {}
    note = []
    if cours.get("label") or cours.get("at"):
        note.append(
            "Cours : derniers cours au livre "
            f"({cours.get('source') or 'TradingView'} {cours.get('label') or cours.get('at')})."
        )
    if ligne.get("cfd_compte_usd") is not None:
        note.append(
            f"Solde du compte CFD { _fr(ligne['cfd_compte_usd']) } $, à relire, non inventé. "
            "Le patrimoine retient ce solde, pas l'exposition."
        )
    if ligne.get("marge_reservee_compte_usd") is not None:
        src = ligne.get("marge_reservee_source")
        base = (
            "relevée sur Revolut" if src == "relevé"
            else "calcul APEX, somme exposition ÷ levier des lignes actives, non relue sur Revolut"
        )
        dl = (pos.get("cfd_alerte") or {}).get("marge_reservee_derniere_lecture") or {}
        fin = ""
        if src != "relevé" and dl.get("usd") is not None:
            fin = f" Dernière marge réservée réellement lue : {_fr(dl['usd'])} $ le {_date_fr(dl.get('le'))} (niveau {dl.get('niveau_pct')} % affiché alors)."
        note.append(
            f"Niveau de marge = valeur du compte CFD ({_fr(ligne.get('valeur_compte_marge_usd'))} $) ÷ marge réservée ({_fr(ligne['marge_reservee_compte_usd'])} $, {base}) × 100"
            + (f" = {_fr(ligne['niveau_marge_pct'], 2)} %, affiché {ligne['niveau_marge_affiche_pct']} % par Revolut (« Maintenance margin »)." if src == "relevé" and ligne.get("niveau_marge_affiche_pct") is not None else ".")
            + (f" Revolut ferme les positions sous {_fr(ligne['seuil_fermeture_usd'])} $ de valeur de compte (50 % de la marge réservée)." if ligne.get("seuil_fermeture_usd") else "") + f"{fin} "
            "Repères : Revolut 1er appel de marge sous 80 %, 2e sous 60 %, fermeture forcée à 50 %, fin de liquidation à 70 % ; "
            "le titulaire retient 70 % comme début de liquidation."
        )
    if ligne.get("ordres_en_attente_exclus"):
        note.append(
            "Ordres en attente exclus de l'exposition : "
            + ", ".join(ligne["ordres_en_attente_exclus"]) + "."
        )
    ligne["note"] = " ".join(note)
    lignes.append(ligne)
    lignes.sort(key=lambda x: x.get("date") or "")
    doc["lignes"] = lignes
    doc["zone"] = ZONE
    doc["module"] = "MODULE-APEX-RISQUE-v2026-12-04-a"
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ligne, doc


def main(argv=None):
    p = argparse.ArgumentParser(description="Mettre à jour la ligne quotidienne d'exposition CFD.")
    p.add_argument("--date", help="Date Paris (YYYY-MM-DD). Défaut : aujourd'hui.")
    args = p.parse_args(argv)
    date = args.date or datetime.now(TZ).strftime("%Y-%m-%d")
    ligne, _ = upsert(date)
    print(ligne["libelle"])
    for a in ligne.get("alertes") or []:
        print(f"Avertissement : {a}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
