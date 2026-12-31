#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Journal de bord des trades APEX.

Source unique : data/journal_trades.json (à la racine du dépôt ophir-site).
Aucun champ n'est inventé : inconnu = null (affiché « non renseigné »).
Les P&L ne viennent que des captures ou des données déjà au site / dans les commits.

Ajouter un trade (ouverture, ajout, clôture, ordre en attente) :

    python3 scripts/journal_ajouter.py --id mon-id --date 2026-12-05 --heure 09:00 \\
        --actif NVIDIA --ticker NVDA --sens long --support action \\
        --compte "courtage Revolut" --quantite 3.57276106 --prix 150.39 \\
        --frais 1.09 --montant 537.31 --statut ouvert --levier 1 \\
        --stop 140 --objectif 172 --note-apex 180 --note-apex-date 2026-12-05 \\
        --signaux "RSI hebdo" --source "idée du titulaire"

Clôturer un trade déjà au journal :

    python3 scripts/journal_ajouter.py --cloturer cfd-bkng-2026-12-01 \\
        --sortie-date 2026-12-03 --sortie-heure 06:22 --sortie-prix 150.78 \\
        --pnl-usd 0 --pnl-qualite reel --frais-sortie 2.26

Synchroniser les lignes ouvertes du livre (n'ajoute que les ids encore absents,
ne calcule aucun P&L) :

    python3 scripts/journal_ajouter.py --sync

Rebuild complet depuis le livre + l'historique figé des clôtures (ce fichier) :

    python3 scripts/journal_trades.py --rebuild
"""
from __future__ import annotations

import argparse
import json
import sys
from copy import deepcopy
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JOURNAL_PATH = ROOT / "data" / "journal_trades.json"
POS_PATH = ROOT / "data" / "positions.json"
RX_PATH = ROOT / "data" / "positions_revolutx.json"
FX_SITE = 1.094571
ZONE = "Europe/Paris"
VIDE = "non renseigné"

MODE_EMPLOI = (
    "Source unique du journal de bord APEX. Une entrée = un trade "
    "(cycle ouverture → ajouts éventuels → clôture, ou un ordre encore en attente). "
    "Ajouter : python3 scripts/journal_ajouter.py (voir l'en-tête de scripts/journal_trades.py "
    "et JOURNAL.md). "
    "Champs inconnus : null, affichés « non renseigné ». "
    "Ne pas inventer de P&L, de frais, d'heure, de stop, d'objectif ou de note d'entrée. "
    "Depuis le 05/12/2026 (MODULE-APEX-RISQUE-v2026-12-04-a) : 7 champs attendus sur chaque "
    "nouvelle ligne (source, note APEX datée, signaux, stop, objectif, R prévu, levier) ; "
    "à la clôture, R réalisé et leçon de 25 mots au plus. Un champ manquant est signalé, "
    "jamais bloqué. Seuil statistique : 30 observations par catégorie."
)

SEUIL_ECHANTILLON = 30
DATE_REGLE_RISQUE = "2026-12-05"
GAIN_RISQUE_MIN = 2.0
RISQUE_PCT_MAX = 1.0
LECON_MOTS_MAX = 25

# Clôtures présentes dans les commits / le livre, mais sans bloc clotures_* dédié.
# Uniquement des faits relus (messages de commit, livre juste avant la clôture).
CLOTURES_HISTORIQUE = [
    {
        "id": "cfd-abbv-2026-11-25",
        "actif": "AbbVie",
        "ticker": "ABBV",
        "tv": "NYSE:ABBV",
        "sens": "short",
        "support": "CFD",
        "compte": "CFD Revolut",
        "quantite": 2.5,
        "prix": 296.84,
        "frais": 1.86,
        "montant": 742.10,
        "levier": 5,
        "date": "2026-11-25",
        "heure": "19:41",
        "statut": "cloture",
        "sortie": {
            "date": "2026-12-01",
            "heure": "17:10",
            "heure_libelle": "vers 17 h 10",
            "prix": 287.0,
            "pnl_usd": None,
            "pnl_qualite": None,
            "frais": None,
        },
        "sources_donnees": [
            "Commit dfa91d9 (clôture 2,5 @ 287 $).",
            "Livre juste avant clôture : ouverture 25/11 à 19 h 41, PRU 296,84 $, frais d'ouverture 1,86 $, levier ×5.",
            "P&L de clôture non relu, non inventé.",
        ],
    },
    {
        "id": "cfd-ed-2026-11-27",
        "actif": "Consolidated Edison",
        "ticker": "ED",
        "tv": "NYSE:ED",
        "sens": "short",
        "support": "CFD",
        "compte": "CFD Revolut",
        "quantite": 4.15,
        "prix": 119.67,
        "frais": None,
        "montant": 496.63,
        "levier": 5,
        "date": "2026-11-27",
        "heure": "15:31",
        "statut": "cloture",
        "sortie": {
            "date": "2026-12-01",
            "heure": "17:26",
            "prix": 117.94,
            "pnl_usd": None,
            "pnl_qualite": None,
            "frais": None,
        },
        "sources_donnees": [
            "Commit 6473e7f (clôture 4,15 @ 117,94 $).",
            "Livre juste avant clôture : ouverture 27/11 à 15 h 31, PRU 119,67 $, levier ×5. Frais d'ouverture et P&L de clôture non relus, non inventés.",
        ],
    },
    {
        "id": "cfd-mpc-2026-11-25",
        "actif": "Marathon Petroleum",
        "ticker": "MPC",
        "tv": "NYSE:MPC",
        "sens": "short",
        "support": "CFD",
        "compte": "CFD Revolut",
        "quantite": 3.0,
        "prix": 272.8567,
        "frais": None,
        "montant": 818.57,
        "levier": 2,
        "date": None,
        "heure": None,
        "statut": "cloture",
        "sortie": {
            "date": "2026-12-01",
            "heure": "17:32",
            "heure_libelle": "vers 17 h 32–17 h 35",
            "prix": 382.36,
            "pnl_usd": None,
            "pnl_qualite": None,
            "frais": None,
        },
        "sources_donnees": [
            "Commit 1397164 (clôture 3 @ 382,36 $), releve_libelle : vers 17 h 32–17 h 35.",
            "Livre juste avant clôture : PRU 272,8567 $, investi 818,57 $, levier ×2. Date d'ouverture antérieure au relevé du 25/11 10 h 14, non relue. P&L de clôture non relu, non inventé.",
        ],
    },
    {
        "id": "cfd-amd-2026-11-25",
        "actif": "AMD",
        "ticker": "AMD",
        "tv": "NASDAQ:AMD",
        "sens": "short",
        "support": "CFD",
        "compte": "CFD Revolut",
        "quantite": 2.65,
        "prix": 283.1547,
        "frais": None,
        "montant": 750.36,
        "levier": 3,
        "date": None,
        "heure": None,
        "statut": "cloture",
        "sortie": {
            "date": "2026-12-01",
            "heure": "17:35",
            "heure_libelle": "vers 17 h 32–17 h 35",
            "prix": None,
            "pnl_usd": None,
            "pnl_qualite": None,
            "frais": None,
        },
        "sources_donnees": [
            "Commit 1397164 (clôture 2,65 u ; prix de sortie non indiqué dans le message, non inventé).",
            "Livre juste avant clôture : PRU 283,1547 $, investi 750,36 $, levier ×3. Date d'ouverture antérieure au relevé du 25/11 10 h 14, non relue. P&L de clôture non relu, non inventé.",
        ],
    },
]


def _nr(v):
    return VIDE if v in (None, "") else v


def _parse_dt(d, h=None):
    if not d:
        return None
    d = str(d)
    if "T" in d:
        try:
            return datetime.fromisoformat(d.replace("Z", "+00:00"))
        except ValueError:
            d = d[:10]
    if h:
        hs = str(h).replace("h", ":").replace(" ", "")
        parts = hs.split(":")
        try:
            hh = int(parts[0])
            mm = int(parts[1]) if len(parts) > 1 else 0
            return datetime(int(d[:4]), int(d[5:7]), int(d[8:10]), hh, mm)
        except (ValueError, IndexError):
            pass
    try:
        return datetime(int(d[:4]), int(d[5:7]), int(d[8:10]))
    except ValueError:
        return None


def _duree(d0, h0, d1, h1):
    a, b = _parse_dt(d0, h0), _parse_dt(d1, h1)
    if not a or not b or b < a:
        return None
    sec = int((b - a).total_seconds())
    jours, r = divmod(sec, 86400)
    heures, r = divmod(r, 3600)
    minutes = r // 60
    if jours and not (h0 and h1):
        return f"{jours} j"
    bits = []
    if jours:
        bits.append(f"{jours} j")
    if heures:
        bits.append(f"{heures} h")
    if minutes and not jours:
        bits.append(f"{minutes} min")
    return " ".join(bits) or "0 min"


def _raison(note=None, signaux=None, source=None, note_apex_date=None):
    return {
        "note_apex": note,
        "note_apex_date": note_apex_date,
        "signaux": signaux,
        "source": source if source not in (None, "") else VIDE,
    }


def _n_mots(s):
    return len([w for w in str(s or "").split() if w])


def _depuis_regle(d):
    if not d:
        return False
    return str(d)[:10] >= DATE_REGLE_RISQUE


def _fx_vers_usd(devise):
    d = (devise or "USD").upper()
    if d == "USD":
        return 1.0
    if d == "EUR":
        return FX_SITE
    return None


def patrimoine_site_usd():
    try:
        pos = json.loads(POS_PATH.read_text(encoding="utf-8"))
        v = (pos.get("totaux") or {}).get("patrimoine_usd")
        return float(v) if v is not None else None
    except (OSError, ValueError, TypeError):
        return None


def calc_risque_usd(entree, stop, quantite, devise="USD"):
    if any(v is None for v in (entree, stop, quantite)):
        return None
    fx = _fx_vers_usd(devise)
    if fx is None:
        return None
    return round(abs(float(entree) - float(stop)) * abs(float(quantite)) * fx, 2)


def calc_r_prevu(entree, stop, objectif):
    if any(v is None for v in (entree, stop, objectif)):
        return None
    den = abs(float(entree) - float(stop))
    if den == 0:
        return None
    return round(abs(float(objectif) - float(entree)) / den, 2)


def calc_r_realise(pnl_usd, risque_usd):
    if pnl_usd is None or risque_usd in (None, 0, 0.0):
        return None
    return round(float(pnl_usd) / float(risque_usd), 2)


def apply_risque_calcs(t, patrimoine_usd=None):
    """Calcule risque, R prévu et R réalisé quand les entrées sont présentes. N'invente rien."""
    if not t:
        return t
    risque = calc_risque_usd(t.get("prix"), t.get("stop"), t.get("quantite"), t.get("devise") or "USD")
    if risque is not None:
        t["risque_usd"] = risque
        pat = patrimoine_usd if patrimoine_usd is not None else patrimoine_site_usd()
        if pat:
            t["risque_pct_patrimoine"] = round(100.0 * risque / pat, 4)
    r_prev = calc_r_prevu(t.get("prix"), t.get("stop"), t.get("objectif"))
    if r_prev is not None:
        t["r_prevu"] = r_prev
    so = t.get("sortie") or {}
    r_real = calc_r_realise(so.get("pnl_usd"), t.get("risque_usd"))
    if r_real is not None:
        t["r_realise"] = r_real
    return t


def avertissements_trade(t, a_la_cloture=False):
    """Avertissements (jamais un blocage). Les lignes antérieures au 05/12 ne sont pas signalées pour les 7 champs."""
    warn = []
    if not t:
        return warn
    d = t.get("date")
    so = t.get("sortie") or {}
    r = t.get("raison_entree") or {}
    if _depuis_regle(d):
        manquants = []
        src = r.get("source")
        if src in (None, "", VIDE):
            manquants.append("source")
        if r.get("note_apex") is None or r.get("note_apex_date") in (None, "", VIDE):
            manquants.append("note APEX datée")
        if r.get("signaux") in (None, "", VIDE, []):
            manquants.append("signaux")
        if t.get("stop") is None:
            manquants.append("stop")
        if t.get("objectif") is None:
            manquants.append("objectif")
        if t.get("r_prevu") is None:
            manquants.append("R prévu")
        if t.get("levier") is None:
            manquants.append("levier")
        if manquants:
            warn.append(
                "Champs manquants (règle du 05/12, non bloquant) : " + ", ".join(manquants) + "."
            )
    if t.get("r_prevu") is not None and float(t["r_prevu"]) < GAIN_RISQUE_MIN:
        warn.append(
            f"Gain/risque {t['r_prevu']}:1 inférieur au minimum de {GAIN_RISQUE_MIN:.0f}:1."
        )
    pct = t.get("risque_pct_patrimoine")
    if pct is not None and float(pct) > RISQUE_PCT_MAX:
        warn.append(
            f"Risque {str(pct).replace('.', ',')} % du patrimoine, au-dessus du seuil de {RISQUE_PCT_MAX:.0f} %."
        )
    d_close = so.get("date") or (d if a_la_cloture or t.get("statut") == "cloture" else None)
    if a_la_cloture or t.get("statut") == "cloture":
        if _depuis_regle(d_close or d):
            if t.get("r_realise") is None:
                warn.append("R réalisé manquant à la clôture (non bloquant).")
            lec = t.get("lecon")
            if lec in (None, "", VIDE):
                warn.append("Leçon manquante à la clôture (non bloquant).")
        lec = t.get("lecon")
        if lec not in (None, "", VIDE) and _n_mots(lec) > LECON_MOTS_MAX:
            warn.append(
                f"Leçon trop longue : {_n_mots(lec)} mots (maximum {LECON_MOTS_MAX})."
            )
    return warn


def ensure_risque_fields(t):
    if not t:
        return t
    for k in ("stop", "objectif", "r_prevu", "risque_usd", "risque_pct_patrimoine", "r_realise"):
        t.setdefault(k, None)
    r = t.get("raison_entree")
    if not isinstance(r, dict):
        t["raison_entree"] = _raison()
    else:
        r.setdefault("note_apex_date", None)
    return t


def _base(**kw):
    t = {
        "id": kw.get("id"),
        "date": kw.get("date"),
        "heure": kw.get("heure"),
        "heure_libelle": kw.get("heure_libelle"),
        "zone": ZONE,
        "actif": kw.get("actif"),
        "ticker": kw.get("ticker"),
        "tv": kw.get("tv"),
        "sens": kw.get("sens"),
        "support": kw.get("support"),
        "compte": kw.get("compte"),
        "quantite": kw.get("quantite"),
        "prix": kw.get("prix"),
        "frais": kw.get("frais"),
        "montant": kw.get("montant"),
        "levier": kw.get("levier"),
        "stop": kw.get("stop"),
        "objectif": kw.get("objectif"),
        "r_prevu": kw.get("r_prevu"),
        "risque_usd": kw.get("risque_usd"),
        "risque_pct_patrimoine": kw.get("risque_pct_patrimoine"),
        "r_realise": kw.get("r_realise"),
        "raison_entree": kw.get("raison_entree") or _raison(),
        "sortie": kw.get("sortie"),
        "duree": kw.get("duree"),
        "lecon": kw.get("lecon") if kw.get("lecon") not in (None, "") else VIDE,
        "statut": kw.get("statut"),
        "evenements": kw.get("evenements") or [],
        "sources_donnees": kw.get("sources_donnees") or [],
        "devise": kw.get("devise") or "USD",
    }
    if t["sortie"] and not t.get("duree"):
        so = t["sortie"]
        t["duree"] = _duree(t.get("date"), t.get("heure"), so.get("date"), so.get("heure"))
        if t["duree"] is None:
            t["duree"] = VIDE
    elif t["duree"] is None:
        t["duree"] = VIDE
    ensure_risque_fields(t)
    return t


def _compte_et_support(p):
    typ = (p.get("type") or "").lower()
    courtier = (p.get("courtier") or "").lower()
    tab = (p.get("tab") or "")
    if typ == "cfd" or courtier == "revolut" and typ == "cfd":
        compte = "CFD Revolut"
    elif courtier in ("revolutx", "revolut x"):
        compte = "Revolut X"
    elif courtier == "xtb":
        compte = "XTB"
    else:
        compte = "courtage Revolut"
    if typ == "cfd":
        support = "CFD"
    elif typ == "etf" or tab == "obligations" and typ != "equity":
        support = "obligation" if tab == "obligations" else "ETF"
    elif typ == "crypto":
        support = "crypto spot"
    elif typ in ("etp", "etc") and (tab == "crypto" or "bitcoin" in (p.get("nom") or "").lower()):
        support = "ETP crypto"
    elif typ == "etp":
        support = "ETP"
    elif typ == "metal":
        support = "métal"
    elif typ == "equity":
        support = "obligation" if tab == "obligations" else "action"
    else:
        support = typ or None
    if typ == "etf" and tab == "obligations":
        support = "obligation"
    return compte, support


def _sens(p):
    s = (p.get("sens") or "").lower()
    if s in ("long", "short", "buy"):
        return "long" if s == "buy" else s
    if p.get("type") == "cfd" and "S" in (p.get("cfd_badge") or ""):
        return "short"
    if p.get("type") == "cfd" and "L" in (p.get("cfd_badge") or ""):
        return "long"
    return "long"


def _split_iso(iso):
    if not iso:
        return None, None
    s = str(iso)
    if "T" in s:
        d, rest = s.split("T", 1)
        h = rest[:5]
        return d, h
    if len(s) >= 10:
        return s[:10], None
    return None, None


def _skip_position(p):
    typ = (p.get("type") or "").lower()
    if typ in ("cash", "rsu"):
        return True
    if p.get("id") in {"CASH-REV", "CASH-REV-PERS", "CASH-XTB", "PEA-XTB", "TSLA-RSU", "RX-DUST"}:
        return True
    if (p.get("ticker") or "").upper() == "DUST":
        return True
    return False



def trades_depuis_revolutx(rx=None):
    """Lignes Revolut X (hors poussières). Un trade par lot si la ligne en porte."""
    if rx is None:
        if not RX_PATH.exists():
            return []
        rx = json.loads(RX_PATH.read_text(encoding="utf-8"))
    out = []
    for p in rx.get("positions") or []:
        if _skip_position(p):
            continue
        raison = p.get("raison_entree") if isinstance(p.get("raison_entree"), dict) else None
        note = (raison or {}).get("note_apex")
        if note is None:
            fiche = (p.get("fiche_note") or "")
            if "Note APEX" in fiche and p.get("apex_score") is not None:
                note = p.get("apex_score")
        lots = p.get("lots") if isinstance(p.get("lots"), list) and p.get("lots") else [None]
        statut_ligne = "ordre_en_attente" if p.get("statut") == "en_attente" else "ouvert"
        for lot in lots:
            src = dict(p)
            ev = []
            if lot:
                src.update({k: lot[k] for k in lot if k not in {"evenements"}})
                ev = list(lot.get("evenements") or [])
            date_e, heure_e = _split_iso(src.get("date_execution") or src.get("date_ordre"))
            if not date_e:
                date_e = src.get("date_entree") or src.get("date_achat") or p.get("date_entree")
            heure_lib = src.get("heure_libelle") or src.get("heure_execution_libelle")
            if not heure_lib and src.get("date_execution"):
                _d, hhm = _split_iso(src.get("date_execution"))
                # conserver les secondes dans le libellé si elles sont dans l'ISO
                iso = str(src.get("date_execution"))
                sec = None
                if "T" in iso:
                    rest = iso.split("T", 1)[1]
                    if len(rest) >= 8 and rest[2] == ":" and rest[5] == ":":
                        sec = rest[6:8]
                        heure_lib = f"{int(rest[0:2])} h {rest[3:5]}:{sec}"
            statut = statut_ligne
            if (src.get("statut") or "").lower() in {"filled", "fill", "execute", "exécuté"}:
                statut = "ouvert"
            tid = src.get("id_ordre") or src.get("id") or p.get("id")
            prix = src.get("prix") or src.get("prix_limite") or (
                p.get("prix_limite") if statut == "ordre_en_attente" else p.get("prix_moyen")
            )
            montant = src.get("montant") if src.get("montant") is not None else src.get("montant_ordre_usd")
            if montant is None and not lot:
                montant = p.get("investi_usd")
            frais = src.get("frais") if src.get("frais") is not None else p.get("frais")
            t = _base(
                id=tid,
                date=date_e,
                heure=heure_e,
                heure_libelle=heure_lib,
                actif=p.get("nom") or p.get("ticker"),
                ticker=p.get("ticker"),
                tv=p.get("fiche_tv") or p.get("tv_note"),
                sens=p.get("sens") or "long",
                support="crypto spot",
                compte="Revolut X",
                quantite=src.get("quantite"),
                prix=prix,
                frais=frais,
                montant=montant,
                levier=p.get("levier"),
                raison_entree=raison or _raison(note=note),
                statut=statut,
                evenements=ev,
                sources_donnees=src.get("sources_donnees") or [
                    "data/positions_revolutx.json ; exécutions confirmées par la CLI revx (lecture seule) le 03/12/2026 vers 7 h 45 Europe/Paris."
                ],
                devise=p.get("devise") or "USD",
            )
            t["id_ordre"] = src.get("id_ordre") or p.get("id_ordre") or tid
            t["id_ligne"] = p.get("id")
            t["style"] = p.get("style")
            t["tp"] = p.get("tp") if "tp" in src or "tp" in p else p.get("tp")
            t["sl"] = p.get("sl")
            t["type_ordre"] = src.get("type_ordre") or p.get("type_ordre")
            out.append(t)
    return out


def trades_depuis_positions(pos):
    out = []
    for p in pos.get("positions") or []:
        if _skip_position(p):
            continue
        compte, support = _compte_et_support(p)
        date_e, heure_e = _split_iso(p.get("date_execution") or p.get("date_ordre"))
        if not date_e:
            date_e = p.get("date_entree") or p.get("date_achat")
        statut = "ordre_en_attente" if p.get("statut") == "en_attente" else "ouvert"
        note = p.get("apex_score")
        # La note portée au livre n'est la note au moment du trade que si la fiche le dit.
        fiche = (p.get("fiche_note") or "")
        note_ok = note if (
            "Note APEX déjà publiée" in fiche or "note APEX déjà publiée" in fiche
            or (p.get("id") in {"ER7", "PAAS", "EH1Y", "NVDA", "BKNG"} and note is not None)
            or (isinstance(p.get("raison_entree"), dict) and p["raison_entree"].get("note_apex") is not None)
        ) else None
        ev = []
        if p.get("date_renfort"):
            rd, rh = _split_iso(p.get("date_renfort"))
            ev.append({
                "type": "ajout",
                "date": rd,
                "heure": rh,
                "quantite": None,
                "prix": None,
                "note": "Renfort relu au livre (quantité et prix d'ajout non isolés, non inventés)."
                if p.get("id") != "CFD-WAT" else
                "Renfort du 01/12 à 16 h 22 : +1 u (livre). Prix d'ajout non relu isolément, non inventé.",
            })
            if p.get("id") == "CFD-WAT":
                ev[-1]["quantite"] = 1.0
        montant = p.get("investi_usd") if p.get("investi_usd") is not None else p.get("investi")
        frais = p.get("frais_achat_usd")
        if frais is None:
            frais = p.get("frais_achat_eur")
        slug = str(p.get("id") or p.get("ticker") or "").lower().replace(".", "-")
        tid = {
            "cfd-chd": "cfd-chd-2026-12-02-attente",
        }.get(slug, slug + (f"-{date_e}" if date_e else "-ouvert"))
        src = ["data/positions.json (livre courant)."]
        out.append(_base(
            id=tid,
            date=date_e,
            heure=heure_e if p.get("date_execution") or (p.get("statut")=="en_attente" and p.get("date_ordre")) else heure_e,
            actif=p.get("nom") or p.get("fiche_nom") or p.get("ticker"),
            ticker=(p.get("ticker") or "").replace("-CFD", "") or p.get("id"),
            tv=p.get("fiche_tv") or p.get("tv_note"),
            sens=_sens(p),
            support=support,
            compte=compte,
            quantite=p.get("quantite") or p.get("vente_quantite") if False else p.get("quantite"),
            prix=p.get("prix_moyen") if statut != "ordre_en_attente" else (p.get("prix_limite") or p.get("prix_moyen")),
            frais=frais if not (p.get("type")=="cfd" and frais is None) else p.get("frais_ouverture_usd"),
            montant=montant,
            levier=p.get("levier"),
            raison_entree=_raison(note=note_ok),
            statut=statut,
            evenements=ev,
            sources_donnees=src,
            devise=p.get("devise") or "USD",
        ))
        # Ordre de vente en attente : entrée distincte, P&L non inventé (prix estimé seulement).
        if p.get("vente_en_attente"):
            vd = p.get("vente_date_ordre") or p.get("vente_date_ouverture")
            vh = None
            hl = p.get("vente_heure_ordre")
            if hl:
                import re as _re
                m = _re.search(r"(\d{1,2})\s*h\s*(\d{2})", str(hl))
                if m:
                    vh = f"{int(m.group(1)):02d}:{m.group(2)}"
            out.append(_base(
                id=f"{str(p.get('ticker') or p['id']).lower()}-vente-attente-{vd or 'sans-date'}",
                date=vd,
                heure=vh,
                heure_libelle=hl,
                actif=p.get("nom") or p.get("ticker"),
                ticker=(p.get("ticker") or p["id"]),
                tv=p.get("fiche_tv"),
                sens="long",
                support=support,
                compte=compte,
                quantite=p.get("vente_quantite") or p.get("quantite"),
                prix=None,  # prix d'exécution non relu ; le prix estimé n'est pas un prix réel
                frais=p.get("vente_frais_usd") if p.get("vente_frais_usd") is not None else p.get("vente_frais_eur"),
                montant=None,
                levier=None,
                raison_entree=_raison(),
                statut="ordre_en_attente",
                sortie=None,
                evenements=[{
                    "type": "ordre_vente",
                    "date": vd,
                    "heure": vh,
                    "prix_estime": p.get("vente_prix_estime"),
                    "valeur_estimee": p.get("vente_valeur_estimee") or p.get("vente_valeur_estimee"),
                    "credit_estime": p.get("vente_credit_estime"),
                    "note": "Ordre de vente au marché non encore exécuté au livre. Prix, crédit et P&L d'exécution non relus, non inventés.",
                }],
                sources_donnees=["data/positions.json (vente_en_attente). Le P&L n'est pas l'estimation du ticket."],
                devise=p.get("devise") or "USD",
                lecon=VIDE,
            ))
    return out


def trades_ventes_25_11(pos):
    out = []
    bloc = pos.get("ventes_2026_11_25") or {}
    for op in bloc.get("operations") or []:
        out.append(_base(
            id=f"spot-{str(op['ticker']).lower()}-vente-2026-11-25",
            date=op.get("date") or "2026-11-25",
            heure=op.get("heure"),
            actif=op.get("nom") or op.get("ticker"),
            ticker=op.get("ticker"),
            tv=None,
            sens="long",
            support="obligation" if op.get("ticker") == "XUTL" else "action",
            compte="courtage Revolut",
            quantite=op.get("quantite"),
            prix=op.get("prix_achat"),
            frais=None,  # frais d'achat d'ouverture non isolés ici
            montant=op.get("investi_usd") if op.get("devise") == "USD" else op.get("investi_eur"),
            levier=None,
            raison_entree=_raison(),
            statut="cloture",
            sortie={
                "date": op.get("date") or "2026-11-25",
                "heure": op.get("heure"),
                "prix": op.get("prix_vente"),
                "pnl_usd": op.get("pnl_usd"),
                "pnl_eur": op.get("pnl_eur"),
                "pnl_qualite": "reel",
                "frais": op.get("frais_usd") if op.get("devise") == "USD" else op.get("frais_eur"),
                "frais_devise": op.get("devise"),
                "reglement": op.get("reglement"),
            },
            sources_donnees=["positions.json / ventes_2026_11_25 (captures du 25/11, ordres exécutés)."],
            devise=op.get("devise") or "EUR",
        ))
    return out


def trades_crypto(pos):
    out = []
    c = pos.get("clotures_crypto_2026_12_01") or {}
    for L in c.get("lignes") or []:
        if L.get("ticker") == "ETH":
            out.append(_base(
                id="crypto-eth-2026-12-01",
                date=None,
                heure=None,
                actif="Ether",
                ticker="ETH",
                tv="BITSTAMP:ETHUSD",
                sens="long",
                support="crypto spot",
                compte="Revolut X",
                quantite=L.get("quantite"),
                prix=None,
                frais=None,
                montant=L.get("cout"),
                levier=None,
                raison_entree=_raison(),
                statut="cloture",
                sortie={
                    "date": c.get("date") or "2026-12-01",
                    "heure": c.get("heure_api") or "08:54",
                    "prix": L.get("prix"),
                    "pnl_usd": L.get("pnl_usd"),
                    "pnl_eur": L.get("pnl_eur"),
                    "pnl_qualite": "reel",
                    "frais": L.get("frais"),
                    "montant": L.get("montant"),
                    "net": L.get("net"),
                },
                evenements=[{
                    "type": "ajout",
                    "date": "2026-11-29",
                    "heure": "12:22",
                    "quantite": 0.30,
                    "prix": 1624.89,
                    "montant": 500.0,
                    "note": "Renfort relu (source positions_revolutx / capture fiche Ether).",
                }],
                sources_donnees=[
                    "positions.json / clotures_crypto_2026_12_01 (API Revolut X, 01/12 à 08 h 54).",
                    "Date et prix d'ouverture du premier lot non relus, non inventés. Coût total relu 1 006,09 $.",
                ],
                devise="USD",
            ))
        elif L.get("ticker") == "BTC":
            ach = L.get("achat") or {}
            out.append(_base(
                id="crypto-btc-eur-2026-11-24",
                date=ach.get("date") or "2026-11-24",
                heure=ach.get("heure") or "20:00",
                actif="Bitcoin",
                ticker="BTC",
                tv="BITSTAMP:BTCUSD",
                sens="long",
                support="crypto spot",
                compte="Revolut X",
                quantite=ach.get("quantite"),
                prix=ach.get("prix"),
                frais=None,
                montant=ach.get("montant"),
                levier=None,
                raison_entree=_raison(),
                statut="cloture",
                sortie={
                    "date": c.get("date") or "2026-12-01",
                    "heure": c.get("heure_api") or "08:54",
                    "prix": L.get("prix"),
                    "pnl_usd": L.get("pnl_usd"),
                    "pnl_eur": L.get("pnl_eur"),
                    "pnl_qualite": "reel",
                    "frais": L.get("frais"),
                    "montant": L.get("montant"),
                    "net": L.get("net"),
                    "note": "Part vendue 0,01830409 BTC (achat 0,01832058). Produit 1 014,49 € non localisé au patrimoine.",
                },
                sources_donnees=["positions.json / clotures_crypto_2026_12_01. Achat 24/11 à 20 h 00 relu dans le bloc."],
                devise="EUR",
            ))
    ar = c.get("aller_retour_btc_usd_2026_11_24") or {}
    if ar:
        out.append(_base(
            id="crypto-btc-usd-aller-retour-2026-11-24",
            date="2026-11-24",
            heure=ar.get("heure") or "08:20",
            actif="Bitcoin",
            ticker="BTC",
            tv="BITSTAMP:BTCUSD",
            sens="long",
            support="crypto spot",
            compte="Revolut X",
            quantite=ar.get("quantite_vendue"),
            prix=None,
            frais=None,
            montant=ar.get("achats_usd"),
            levier=None,
            raison_entree=_raison(),
            statut="cloture",
            sortie={
                "date": "2026-11-24",
                "heure": ar.get("heure") or "08:20",
                "prix": None,
                "pnl_usd": 0.0,
                "pnl_qualite": "approx",
                "frais": None,
                "net": ar.get("net_usd"),
                "note": ar.get("note"),
            },
            sources_donnees=["positions.json / aller_retour_btc_usd_2026_11_24. P&L ≈ 0, non inventé au-delà."],
            devise="USD",
        ))
    return out


def trades_clotures_cfd(pos):
    """Blocs clotures_cfd_* déjà au livre, plus faits d'ouverture relus par ailleurs."""
    meta = {
        "clotures_cfd_dltr_2026_12_01": dict(
            id="cfd-dltr-2026-11-27", actif="Dollar Tree", tv="NASDAQ:DLTR",
            date="2026-11-27", heure="07:25", prix=151.58, montant=495.67, frais=None, levier=5,
            sources=["positions.json / clotures_cfd_dltr_2026_12_01.",
                     "Ouverture relu au livre avant clôture : 27/11 à 07 h 25, PRU 151,58 $."],
        ),
        "clotures_cfd_tgt_2026_12_01": dict(
            id="cfd-tgt-2026-11-27", actif="Target", tv="NYSE:TGT",
            date="2026-11-27", heure="07:22", prix=172.0, montant=498.8, frais=1.25, levier=5,
            sources=["positions.json / clotures_cfd_tgt_2026_12_01.",
                     "Ouverture relu au livre avant clôture : 27/11 à 07 h 22, PRU 172 $, frais d'ouverture 1,25 $."],
        ),
        "clotures_cfd_mstr_2026_12_01": dict(
            id="cfd-mstr-ouvert-avant-2026-11-25", actif="MicroStrategy", tv="NASDAQ:MSTR",
            date=None, heure=None, prix=83.7433, montant=5610.8, frais=None, levier=6,
            sources=["positions.json / clotures_cfd_mstr_2026_12_01.",
                     "Ouverture antérieure au relevé du 25/11 10 h 14, date non relue, non inventée."],
        ),
        "clotures_cfd_spcx_2026_12_01": dict(
            id="cfd-spcx-2026-11-25", actif="SPCX (SpaceX)", tv="NASDAQ:SPCX",
            date="2026-11-25", heure="20:04", heure_libelle="vers 20 h 04",
            prix=126.26, montant=1076.95, frais=None, levier=4,
            sources=["positions.json / clotures_cfd_spcx_2026_12_01.",
                     "Ouverture 25/11 vers 20 h 04 (4 @ 126,26 $). Frais de première exécution non visibles, non inventés.",
                     "Renforts relus : 20 h 08 (1,5 @ 126,97 $, frais 0,48 $) et 20 h 36 (3 @ 127,29 $)."],
            evenements=[
                {"type": "ajout", "date": "2026-11-25", "heure": "20:08", "quantite": 1.5, "prix": 126.97, "frais": 0.48},
                {"type": "ajout", "date": "2026-11-25", "heure": "20:36", "quantite": 3.0, "prix": 127.29, "frais": None},
            ],
        ),
        "clotures_cfd_nvda_2026_12_03": dict(
            id="cfd-nvda-2026-12-03", actif="NVIDIA", tv="NASDAQ:NVDA",
            date=None, heure=None, prix=None, montant=None, frais=None, levier=None,
            sources=["positions.json / clotures_cfd_nvda_2026_12_03 (capture 03/12 à 6 h 17).",
                     "Ligne absente du livre : date, PRU, levier d'ouverture non relus, non inventés."],
        ),
        "clotures_cfd_bkng_2026_12_03": dict(
            id="cfd-bkng-2026-12-01", actif="Booking Holdings", tv="NASDAQ:BKNG",
            date="2026-12-01", heure="16:16", prix=147.81, montant=886.86, frais=2.22, levier=5,
            sources=["positions.json / clotures_cfd_bkng_2026_12_03 et livre d'ouverture du 01/12 à 16 h 16."],
        ),
    }
    out = []
    for key, m in meta.items():
        cl = pos.get(key) or {}
        if not cl:
            continue
        sens_cl = cl.get("sens") or ""
        sens = "long" if "long" in sens_cl else "short" if "short" in sens_cl else None
        pnl = cl.get("pnl_realise_usd")
        qual = "reel" if pnl is not None else None
        if pnl is None and cl.get("pnl_realise_estime_usd") is not None:
            pnl = cl.get("pnl_realise_estime_usd")
            qual = "estime"
        # TGT : P&L affiché 0 non fiable ; le site retient l'estimé 1,48.
        sortie = {
            "date": cl.get("date"),
            "heure": (cl.get("heure") or "").split("-")[0] if cl.get("heure") else None,
            "heure_libelle": None,
            "prix": cl.get("prix_sortie") if cl.get("prix_sortie") is not None else cl.get("prix"),
            "pnl_usd": pnl,
            "pnl_eur": cl.get("pnl_realise_eur") if cl.get("pnl_realise_eur") is not None else cl.get("pnl_realise_estime_eur"),
            "pnl_qualite": qual,
            "frais": cl.get("frais_usd"),
            "montant": cl.get("produit_sortie_usd") or cl.get("montant_usd"),
        }
        if key.endswith("mstr_2026_12_01"):
            sortie["heure"] = "18:30"
            sortie["heure_libelle"] = "18 h 30–18 h 31"
        if key.endswith("spcx_2026_12_01"):
            sortie["heure"] = "22:06"
            sortie["heure_libelle"] = "vers 22 h 06"
        if key.endswith("tgt_2026_12_01"):
            sortie["pnl_affiche_usd"] = cl.get("pnl_affiche_usd")
            sortie["pnl_affiche_fiable"] = cl.get("pnl_affiche_fiable")
            sortie["note"] = "P&L affiché 0 $ non fiable ; le livre retient l'estimé +1,48 $."
        out.append(_base(
            id=m["id"],
            date=m.get("date"),
            heure=m.get("heure"),
            heure_libelle=m.get("heure_libelle"),
            actif=m["actif"],
            ticker=cl.get("ticker"),
            tv=m.get("tv") or cl.get("tv"),
            sens=sens,
            support="CFD",
            compte="CFD Revolut",
            quantite=cl.get("quantite"),
            prix=m.get("prix") if m.get("prix") is not None else cl.get("pru"),
            frais=m.get("frais"),
            montant=m.get("montant") if m.get("montant") is not None else cl.get("investi_usd"),
            levier=m.get("levier") if m.get("levier") is not None else cl.get("levier"),
            raison_entree=_raison(),
            statut="cloture",
            sortie=sortie,
            evenements=m.get("evenements") or [],
            sources_donnees=m.get("sources") or [f"positions.json / {key}"],
        ))
    return out


def _sort_key(t):
    so = t.get("sortie") or {}
    d = so.get("date") or t.get("date")
    h = so.get("heure") or t.get("heure")
    dt = _parse_dt(d, h)
    # Plus récent d'abord ; dates inconnues en bas.
    if not dt:
        return (0, datetime(1970, 1, 1), t.get("id") or "")
    return (1, dt, t.get("id") or "")


def compute_kpis(trades):
    clos = [t for t in trades if t.get("statut") == "cloture"]
    ouverts = [t for t in trades if t.get("statut") == "ouvert"]
    attente = [t for t in trades if t.get("statut") == "ordre_en_attente"]
    with_pnl = []
    for t in clos:
        so = t.get("sortie") or {}
        if so.get("pnl_usd") is None:
            continue
        with_pnl.append((float(so["pnl_usd"]), so.get("pnl_qualite"), t))
    reels = [x for x in with_pnl if x[1] in ("reel",)]
    estimes = [x for x in with_pnl if x[1] == "estime"]
    approx = [x for x in with_pnl if x[1] == "approx"]
    # Taux et moyennes : P&L déjà au site, hors ≈ 0 (aller-retour BTC, qualité approx)
    # et en isolant les nuls.
    utiles = [x for x in with_pnl if x[1] != "approx"]
    wins = [x for x in utiles if x[0] > 0]
    losses = [x for x in utiles if x[0] < 0]
    nuls = [x for x in utiles if x[0] == 0]
    n_wl = len(wins) + len(losses)
    taux = (len(wins) / n_wl) if n_wl else None
    gain_moy = (sum(x[0] for x in wins) / len(wins)) if wins else None
    perte_moy = (sum(x[0] for x in losses) / len(losses)) if losses else None
    pnl_reel = sum(x[0] for x in reels)
    pnl_estime = sum(x[0] for x in estimes)
    confirmes = [x for x in with_pnl if x[1] == 'calcule_apex' and (x[2].get('sortie') or {}).get('pnl_confirme_inclus')]
    pnl_confirme = sum(x[0] for x in confirmes)
    return {
        "n_trades": len(trades),
        "n_clos": len(clos),
        "n_ouverts": len(ouverts),
        "n_en_attente": len(attente),
        "n_avec_pnl": len(utiles),
        "n_pnl_reel": len(reels),
        "n_pnl_estime": len(estimes),
        "n_pnl_approx_exclus": len(approx),
        "n_gains": len(wins),
        "n_pertes": len(losses),
        "n_nuls": len(nuls),
        "taux_reussite": None if taux is None else round(taux, 4),
        "taux_reussite_pct": None if taux is None else round(taux * 100, 1),
        "pnl_realise_reel_usd": round(pnl_reel, 2),
        "pnl_realise_estime_usd": round(pnl_estime, 2),
        "pnl_realise_total_usd": round(pnl_reel + pnl_estime + pnl_confirme, 2),
        "gain_moyen_usd": None if gain_moy is None else round(gain_moy, 2),
        "perte_moyenne_usd": None if perte_moy is None else round(perte_moy, 2),
        "note_pnl": (
            "P&L réalisé total = somme des P&L déjà au site, en USD "
            f"({len(reels)} relus comme réels, {len(estimes)} estimés déjà au livre : MSTR, SPCX, DLTR, TGT). "
            "Les 4 clôtures CFD ABBV, ED, MPC et AMD n'ont pas de P&L relu : non inventé, exclues du total et du taux. "
            "L'aller-retour BTC/USD du 24/11 (P&L ≈ 0) est exclu du taux et du total. "
            "Les nuls (P&L exact 0) sont exclus du taux de réussite."
        ),
        "seuil_echantillon": SEUIL_ECHANTILLON,
        "avertissement_echantillon": (
            "L'échantillon est encore trop petit pour conclure tant qu'il y a moins de 30 trades par catégorie."
        ),
    }


def _mois_de(t):
    so = t.get("sortie") or {}
    d = so.get("date") or t.get("date")
    return d[:7] if d and len(d) >= 7 else "non renseigné"


def _source_de(t):
    return ((t.get("raison_entree") or {}).get("source")) or VIDE


def _support_de(t):
    return t.get("support") or VIDE


def bilans(trades):
    def pack(groups):
        rows = []
        for key, items in sorted(groups.items(), key=lambda kv: kv[0] or ""):
            clos = [t for t in items if t.get("statut") == "cloture"]
            utiles = []
            for t in clos:
                so = t.get("sortie") or {}
                if so.get("pnl_usd") is None or so.get("pnl_qualite") == "approx":
                    continue
                utiles.append(float(so["pnl_usd"]))
            wins = [x for x in utiles if x > 0]
            losses = [x for x in utiles if x < 0]
            n_wl = len(wins) + len(losses)
            rows.append({
                "cle": key,
                "n": len(items),
                "n_clos": len(clos),
                "n_avec_pnl": len(utiles),
                "taux_reussite_pct": None if not n_wl else round(100.0 * len(wins) / n_wl, 1),
                "pnl_usd": round(sum(utiles), 2) if utiles else None,
                "echantillon_suffisant": len(utiles) >= SEUIL_ECHANTILLON,
            })
        return rows
    by_mois, by_src, by_sup, by_sig = {}, {}, {}, {}
    for t in trades:
        by_mois.setdefault(_mois_de(t), []).append(t)
        by_src.setdefault(_source_de(t), []).append(t)
        by_sup.setdefault(_support_de(t), []).append(t)
        sig = (t.get("raison_entree") or {}).get("signaux")
        label = VIDE if not sig else (sig if isinstance(sig, str) else ", ".join(sig))
        by_sig.setdefault(label, []).append(t)
    return {
        "par_mois": pack(by_mois),
        "par_source": pack(by_src),
        "par_support": pack(by_sup),
        "par_signal": pack(by_sig),
        "avertissement": (
            "L'échantillon est encore trop petit pour conclure tant qu'il y a moins de 30 trades par catégorie."
        ),
    }


def build_journal(pos=None):
    if pos is None:
        pos = json.loads(POS_PATH.read_text(encoding="utf-8"))
    trades = []
    trades += trades_ventes_25_11(pos)
    trades += trades_crypto(pos)
    trades += trades_clotures_cfd(pos)
    for raw in CLOTURES_HISTORIQUE:
        r = dict(raw)
        so = r.get("sortie")
        trades.append(_base(
            raison_entree=_raison(),
            **{k: r.get(k) for k in r if k != "sortie"},
            sortie=so,
        ))
    trades += trades_depuis_positions(pos)
    trades += trades_depuis_revolutx()
    trades.sort(key=_sort_key, reverse=True)
    # Dates inconnues (sort key 0) already at bottom because reverse=True puts 1 first... 
    # (1, recent) first, (0, 1970) last. Good.
    kpis = compute_kpis(trades)
    return {
        "version": 1,
        "titre": "Journal de bord des trades",
        "zone": ZONE,
        "devise_pnl": "USD",
        "fx": {"paire": "EURUSD", "taux": FX_SITE, "source": "Yahoo EURUSD 27/11/2026 16:32 Europe/Paris (taux du site)."},
        "mode_emploi": MODE_EMPLOI,
        "genere_le": "2026-12-03",
        "trous": [
            "Cours de marché BTC au 03/12 non relu : la ligne Revolut X est portée au coût d'acquisition 500,00 $ (PRU 57 495,65 $), P&L latent non inventé.",
            "Solde officiel de l'app Revolut X non relu le 03/12 ; seuls les deux fills, le solde BTC 0,00869630 (available, reserved 0) et l'absence d'ordre ouvert sont confirmés par revx (lecture seule, vers 7 h 45). Les autres poussières restent celles du 01/12 (0,08 $), non réinventées. La source des 500 $ (liquidités déjà comptées ou apport) n'est pas relue : cash et Personnel inchangés.",
            "P&L de clôture non relus, donc absents : CFD ABBV, ED, MPC, AMD.",
            "Prix de sortie AMD:CFD non indiqué dans le commit de clôture, non inventé.",
            "Dates d'ouverture inconnues (antérieures au relevé du 25/11 ou ligne jamais saisie) : plusieurs spots (NFLX, VACD, XHYG, …), CFD-XPD, CFD-SMR, CFD-COST, MSTR, MPC, AMD, long NVDA:CFD, premier lot ETH, XTB-MAU.",
            "Notes APEX au moment du trade et source (Meilleures entrées / Meilleurs SHORT / idée du titulaire) : renseignées seulement quand la fiche ou le livre le disent (ER7, PAAS, EH1Y, NVDA, BKNG spot, ordres BTC Revolut X : 189). Sinon vides.",
            "Leçons : aucune n'est relue dans le dépôt, toutes à « non renseigné ».",
            "Ventes ENPH et ER7 encore « en attente » au livre : non traitées comme exécutées, P&L non inventé.",
        ],
        "kpis": kpis,
        "bilans": bilans(trades),
        "trades": trades,
    }


def load_journal(path=JOURNAL_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_journal(doc, path=JOURNAL_PATH):
    trades = doc.get("trades") or []
    trades.sort(key=_sort_key, reverse=True)
    doc["trades"] = trades
    doc["kpis"] = compute_kpis(trades)
    doc["bilans"] = bilans(trades)
    Path(path).write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return path


def add_trade(doc, trade):
    if not trade.get("id"):
        raise ValueError("id obligatoire")
    ids = [t.get("id") for t in doc.get("trades") or []]
    if trade["id"] in ids:
        raise ValueError(f"id déjà présent : {trade['id']}")
    t = _base(**trade)
    apply_risque_calcs(t)
    doc.setdefault("trades", []).append(t)
    return t


def cloturer_trade(doc, trade_id, sortie, lecon=None):
    for t in doc.get("trades") or []:
        if t.get("id") == trade_id:
            t["sortie"] = sortie
            t["statut"] = "cloture"
            t["duree"] = _duree(t.get("date"), t.get("heure"), sortie.get("date"), sortie.get("heure")) or VIDE
            if lecon not in (None, ""):
                t["lecon"] = lecon
            apply_risque_calcs(t)
            return t
    raise KeyError(trade_id)


def rebuild_and_save():
    doc = build_journal()
    save_journal(doc)
    return doc


def main(argv=None):
    p = argparse.ArgumentParser(description="Rebuild du journal de trades APEX.")
    p.add_argument("--rebuild", action="store_true", help="Régénère data/journal_trades.json depuis le livre et l'historique figé.")
    args = p.parse_args(argv)
    if args.rebuild:
        doc = rebuild_and_save()
        k = doc["kpis"]
        print(
            f"journal écrit : {JOURNAL_PATH} — {k['n_trades']} trades "
            f"({k['n_clos']} clos, {k['n_ouverts']} ouverts, {k['n_en_attente']} en attente)"
        )
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
