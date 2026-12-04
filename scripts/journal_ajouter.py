#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ajout, clôture ou synchronisation d'un trade dans data/journal_trades.json.

Exemples :

  python3 scripts/journal_ajouter.py --id exemple-2026-12-05 --date 2026-12-05 --heure 09:00 \\
      --actif NVIDIA --ticker NVDA --sens long --support action \\
      --compte "courtage Revolut" --quantite 3.57276106 --prix 150.39 \\
      --stop 140 --objectif 172 --levier 1 --frais 1.09 --montant 537.31 \\
      --statut ouvert --note-apex 180 --note-apex-date 2026-12-05 \\
      --signaux "RSI hebdo" --source "idée du titulaire"

  python3 scripts/journal_ajouter.py --cloturer cfd-bkng-2026-12-01 \\
      --sortie-date 2026-12-03 --sortie-heure 06:22 --sortie-prix 150.78 \\
      --pnl-usd 0 --pnl-qualite reel --frais-sortie 2.26

  python3 scripts/journal_ajouter.py --sync

Ne pas inventer un champ : omettre plutôt qu'estimer. P&L uniquement s'il est relu
sur une capture ou déjà au site.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from journal_trades import (  # noqa: E402
    JOURNAL_PATH, POS_PATH, VIDE, add_trade, avertissements_trade,
    cloturer_trade, load_journal, save_journal, trades_depuis_positions,
    trades_depuis_revolutx, _raison,
)


def _num(s):
    if s is None or s == "":
        return None
    return json.loads(s) if isinstance(s, str) and any(c in s for c in ".eE") else (float(s) if "." in str(s) else int(s) if str(s).lstrip("-").isdigit() else float(s))


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Ajouter ou clôturer un trade dans le journal APEX, sans inventer de champ.",
    )
    p.add_argument("--id", help="Identifiant unique du trade")
    p.add_argument("--date", help="Date Paris (YYYY-MM-DD)")
    p.add_argument("--heure", help="Heure Paris (HH:MM)")
    p.add_argument("--actif", help="Nom de l'actif")
    p.add_argument("--ticker")
    p.add_argument("--tv", help="Symbole TradingView")
    p.add_argument("--sens", choices=("long", "short"))
    p.add_argument("--support", choices=("action", "ETF", "CFD", "crypto spot", "ETP crypto", "ETP", "obligation", "métal"))
    p.add_argument("--compte", choices=("courtage Revolut", "CFD Revolut", "Revolut X", "XTB"))
    p.add_argument("--quantite", type=float)
    p.add_argument("--prix", type=float)
    p.add_argument("--frais", type=float)
    p.add_argument("--montant", type=float)
    p.add_argument("--levier", type=float)
    p.add_argument("--devise", default="USD")
    p.add_argument("--statut", choices=("ouvert", "cloture", "ordre_en_attente"), default="ouvert")
    p.add_argument("--note-apex", type=float)
    p.add_argument("--signaux", help="Signaux d'entrée tels que relus, sinon omis")
    p.add_argument("--source", default=VIDE, help="Meilleures entrées, Meilleurs SHORT, idée du titulaire, ou non renseigné")
    p.add_argument("--lecon", default=None, help="Leçon de clôture, 25 mots au plus")
    p.add_argument("--stop", type=float, help="Stop (même devise que le prix d'entrée)")
    p.add_argument("--objectif", type=float, help="Objectif (même devise que le prix d'entrée)")
    p.add_argument("--r-prevu", dest="r_prevu", type=float, help="R prévu ; calculé si stop, objectif et entrée sont fournis")
    p.add_argument("--risque-usd", dest="risque_usd", type=float, help="Risque en USD ; calculé si stop, entrée et quantité sont fournis")
    p.add_argument("--note-apex-date", dest="note_apex_date", help="Date de la note APEX (YYYY-MM-DD)")
    p.add_argument("--r-realise", dest="r_realise", type=float, help="R réalisé à la clôture ; calculé si P&L et 1 R sont connus")
    p.add_argument("--cloturer", metavar="ID", help="Clôturer un trade déjà au journal")
    p.add_argument("--sortie-date")
    p.add_argument("--sortie-heure")
    p.add_argument("--sortie-prix", type=float)
    p.add_argument("--pnl-usd", type=float)
    p.add_argument("--pnl-qualite", choices=("reel", "estime", "affiche", "approx"))
    p.add_argument("--frais-sortie", type=float)
    p.add_argument("--sync", action="store_true", help="Ajouter les lignes ouvertes du livre encore absentes (sans P&L).")
    p.add_argument("--journal", default=str(JOURNAL_PATH))
    args = p.parse_args(argv)

    path = Path(args.journal)
    doc = load_journal(path)

    if args.sync:
        pos = json.loads(POS_PATH.read_text(encoding="utf-8"))
        have = {t.get("id") for t in doc.get("trades") or []}
        added = 0
        for t in trades_depuis_positions(pos) + trades_depuis_revolutx():
            if t["id"] not in have:
                doc.setdefault("trades", []).append(t)
                added += 1
                have.add(t["id"])
        save_journal(doc, path)
        print(f"sync : {added} trade(s) ajouté(s), journal {path}")
        return 0

    if args.cloturer:
        if not args.sortie_date:
            p.error("--sortie-date est obligatoire pour clôturer")
        sortie = {
            "date": args.sortie_date,
            "heure": args.sortie_heure,
            "prix": args.sortie_prix,
            "pnl_usd": args.pnl_usd,
            "pnl_qualite": args.pnl_qualite,
            "frais": args.frais_sortie,
        }
        t = cloturer_trade(doc, args.cloturer, sortie, lecon=args.lecon)
        if args.r_realise is not None and t.get("r_realise") is None:
            t["r_realise"] = args.r_realise
        save_journal(doc, path)
        print(f"clôturé : {t['id']}")
        for w in avertissements_trade(t, a_la_cloture=True):
            print(f"Avertissement : {w}")
        return 0

    if not args.id:
        p.error("--id est obligatoire (ou bien --cloturer / --sync)")
    trade = {
        "id": args.id,
        "date": args.date,
        "heure": args.heure,
        "actif": args.actif,
        "ticker": args.ticker,
        "tv": args.tv,
        "sens": args.sens,
        "support": args.support,
        "compte": args.compte,
        "quantite": args.quantite,
        "prix": args.prix,
        "frais": args.frais,
        "montant": args.montant,
        "levier": args.levier,
        "devise": args.devise,
        "statut": args.statut,
        "raison_entree": _raison(
            note=args.note_apex,
            signaux=args.signaux,
            source=args.source,
            note_apex_date=args.note_apex_date,
        ),
        "stop": args.stop,
        "objectif": args.objectif,
        "r_prevu": args.r_prevu,
        "risque_usd": args.risque_usd,
        "r_realise": args.r_realise,
        "lecon": args.lecon,
        "sources_donnees": ["saisie journal_ajouter.py"],
    }
    if args.statut == "cloture":
        trade["sortie"] = {
            "date": args.sortie_date or args.date,
            "heure": args.sortie_heure,
            "prix": args.sortie_prix,
            "pnl_usd": args.pnl_usd,
            "pnl_qualite": args.pnl_qualite,
            "frais": args.frais_sortie,
        }
    t = add_trade(doc, trade)
    save_journal(doc, path)
    print(f"ajouté : {args.id}")
    if args.stop is None or args.objectif is None:
        print("Avertissement : stop et/ou objectif non renseignés (non bloquant).")
    if t.get("risque_usd") is not None:
        print(f"risque : {t['risque_usd']} $", end="")
        if t.get("risque_pct_patrimoine") is not None:
            print(f" ({str(t['risque_pct_patrimoine']).replace('.', ',')} % du patrimoine)", end="")
        print()
    if t.get("r_prevu") is not None:
        print(f"R prévu : {t['r_prevu']}")
    for w in avertissements_trade(t, a_la_cloture=t.get("statut") == "cloture"):
        print(f"Avertissement : {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
