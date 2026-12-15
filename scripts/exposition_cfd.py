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
SEUIL_MARGE_LIBRE_PCT = 10.0  # alerte MARGE : marge libre < 10 % de la valeur nette du compte CFD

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
    "Depuis le 15/12/2026, alerte MARGE (distincte de l'alerte 25 %, qui reste une information) : "
    "marge libre = valeur nette du compte CFD − marge réservée (cfd_alerte) ; l'alerte part "
    "quand elle passe sous 10 % de la valeur nette du compte."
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
    marge_off = ca.get("marge_reservee_usd")
    libre = None
    libre_pct = None
    if val_cpt is not None and marge_off is not None:
        libre = round(float(val_cpt) - float(marge_off), 2)
        libre_pct = round(100.0 * libre / float(val_cpt), 2) if float(val_cpt) else None
    return {
        "marge_reservee_compte_usd": marge_off,
        "marge_libre_usd": libre,
        "marge_libre_pct_compte": libre_pct,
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
    lp = ligne.get("marge_libre_pct_compte")
    if lp is not None and lp < SEUIL_MARGE_LIBRE_PCT:
        out.append(
            f"MARGE : marge libre ≈ {_fr(ligne.get('marge_libre_usd'))} $ "
            f"({_fr(lp, 1)} % de la valeur nette du compte CFD, seuil {SEUIL_MARGE_LIBRE_PCT:.0f} %) : "
            "risque d'appel de marge ou de fermeture forcée si les cours bougent."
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
    if ligne.get("marge_utilisee_usd") is not None:
        bits.append(f"marge {_fr(ligne['marge_utilisee_usd'])} $")
        if ligne.get("marge_sans_relecture"):
            bits[-1] += " (hors " + ", ".join(_court(x) for x in ligne["marge_sans_relecture"]) + ", non relue)"
    if ligne.get("marge_libre_usd") is not None:
        bits.append(f"marge libre ≈ {_fr(ligne['marge_libre_usd'])} $")
    if ligne.get("alertes"):
        bits.append("alerte : " + " ".join(ligne["alertes"]))
    return " · ".join(bits)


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
                                                  "variation_net_pp": SEUIL_NET_PP, "marge_libre_pct_compte": SEUIL_MARGE_LIBRE_PCT},
           "lignes": []}
    if path.exists():
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc.setdefault("lignes", [])
        doc["mode_emploi"] = MODE_EMPLOI
        doc["seuils"] = {"ligne_pct_nominal": SEUIL_LIGNE_PCT, "variation_net_pp": SEUIL_NET_PP, "marge_libre_pct_compte": SEUIL_MARGE_LIBRE_PCT}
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
