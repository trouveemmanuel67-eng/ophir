"""Onglet SCÉNARIOS : contenu sourcé du thème « Dévaluation des monnaies » (data/scenarios.json).

Chaque chiffre porte ses sources (numéros -> liste `sources`). Aucune donnée inventée :
ce qui n'a pas été trouvé figure dans `non_trouve`. Pour ajouter un thème : ajouter un objet
à THEMES (statut 'actif') ; les autres restent 'bientôt'. Les positions du titulaire sont lues
à l'affichage dans positions.json / positions_revolutx.json (ids listés dans `pos`).
"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

SOURCES = {
 1: ("World Gold Council · Gold Demand Trends T3 2026 (03/11/2026)", "https://www.gold.org/news-and-events/press-releases/central-bank-buying-and-etf-inflows-support-gold-demand-q3"),
 2: ("World Gold Council · Banques centrales T3 2026 (03/11/2026)", "https://www.gold.org/goldhub/research/gold-demand-trends/gold-demand-trends-q3-2026/central-banks"),
 3: ("World Gold Council · Gold Market Commentary octobre 2026 (05/11/2026)", "https://www.gold.org/goldhub/research/gold-market-commentary-october-2026"),
 4: ("World Gold Council · Flux des ETF or, octobre 2026 (05/11/2026)", "https://www.gold.org/goldhub/research/gold-etfs-holdings-and-flows/2026/11"),
 5: ("GoldPrice.com · clôtures du 27/11/2026 (or, argent)", "https://www.goldprice.com/gold-price-today/2026-11-27"),
 6: ("Kitco · sondage hebdo et rapport PM du 27/11/2026", "https://www.kitco.com/news/article/2026-11-27/wall-streets-bullish-bets-tick-higher-after-gold-bounces-back-above-3600"),
 7: ("Corgano · bilan du soir 27/11/2026 (10 ans US 4,94 %)", "https://corgano.com/evening-market-recap-2026-11-27/"),
 8: ("Investing.com · Bitcoin et flux ETF, 28/11/2026", "https://www.investing.com/news/cryptocurrency-news/bitcoin-price-today-falls-below-60k-as-whales-buy-dip-etf-outflows-mount-5054180"),
 9: ("Coinfolytics · Bitcoin −26 % en un mois, sorties ETF 5,78 Md$ (28/11/2026)", "https://www.coinfolytics.com/news/bitcoin-falls-26-in-a-month-as-etf-outflows-hit-5-78b"),
 10: ("The Block · ETF bitcoin, pire mois (26/11/2026) : Galaxy, 21Shares", "https://www.theblock.co/news/markets/2026-11-26-spot-bitcoin-etfs-worst-month-november-446814"),
 11: ("EconoTimes / Trésor US · dette fédérale 24/11/2026 ; ratio dette/PIB FRED", "https://econotimes.com/U-S-Treasury-reports-federal-debt-at-40-79-trillion-on-Nov-24-1780743"),
 12: ("Trésor US · Monthly Treasury Statement sept. 2026 (déficit FY2026) ; USAspending (intérêts nets)", "https://www.usaspending.us/blog/fy2026-federal-spending-final-numbers"),
 13: ("JEC (Sénat US) · mise à jour dette, 06/11/2026 (taux moyen 3,570 %)", "https://www.jec.senate.gov/public/vendor/_accounts/JEC-R/debt/Monthly%20Debt%20Update%20mobile.html"),
 14: ("CNBC · inflation US octobre 2026 (10/11/2026)", "https://www.cnbc.com/2026/11/10/cpi-inflation-report-october-2026.html"),
 15: ("CNBC · Fed, hausse de décembre (25/11/2026, CME FedWatch 97 %)", "https://www.cnbc.com/2026/11/25/fed-december-rate-hike-consumer-impact.html"),
 16: ("Eurostat · inflation zone euro octobre 2026 : 4,0 % (18/11/2026)", "https://ec.europa.eu/eurostat/web/products-euro-indicators/w/2-18112026-ap"),
 17: ("BCE · décision du 29/10/2026 (taux de dépôt 2,50 %)", "https://www.ecb.europa.eu/press/pr/date/2026/html/ecb.mp261029~9a493adf17.en.html"),
 18: ("Admirals · aperçu BCE 17/12/2026 (sondage Reuters : 71 économistes sur 71)", "https://admiralmarkets.com/analytics/traders-blog/ecb-rate-decision-december-2026-preview"),
 19: ("CNBC · BNS maintient 0 % (24/09/2026)", "https://www.cnbc.com/2026/09/24/swiss-national-bank-interest-rates-inflation.html"),
 20: ("BNS · calendrier : décision du 10/12/2026", "https://www.snb.ch/en/services-events/digital-services/event-schedule"),
 21: ("Eurostat · dette publique zone euro T2 2026 : 88,8 % du PIB (21/10/2026)", "https://ec.europa.eu/eurostat/web/products-euro-indicators/w/2-21102026-bp"),
 22: ("Portfolio Terminal (FRED DFII10) · taux réel 10 ans TIPS, novembre 2026", "https://portfolio-terminal.com/markets/10-year-tips-real-yield/november-2026"),
 23: ("Exa · indice dollar DXY, novembre 2026", "https://exa.ai/library/markets/index/mdjx0kb11w5?date=2026-11-28&view=series&from=2026-11-01"),
 24: ("Reuters / Investing.com · TIC : avoirs étrangers en Treasuries, sept. 2026", "https://www.investing.com/news/economic-indicators/foreign-holdings-of-us-treasuries-dip-in-sept-china-holdings-hit-2008-low-data-show-5037222"),
 25: ("Westmetall / FT Mercati · cuivre LME 27/11/2026 ; CNN · record de sept. 2026", "https://www.cnn.com/2026/09/10/investing/copper-price-record-high"),
 26: ("CNBC · Brent 95,44 $ le 27/11/2026", "https://www.cnbc.com/2026/11/27/brent-oil-wti-hormuz-middle-east.html"),
 27: ("Investing.com · argent : déficit et sorties d'ETF (SLV 503,5 Moz le 27/11)", "https://www.investing.com/analysis/silvers-6th-annual-deficit-masks-a-surplus-as-etf-selling-adds-supply-200691562"),
 28: ("Données APEX du site : notes /250, sentiment, positions (27/11/2026)", "https://trouveemmanuel67-eng.github.io/ophir/"),
}

THEME_DEVAL = {
 "id": "devaluation",
 "titre": "Dévaluation des monnaies",
 "accroche": "Si l'argent perd de la valeur, on sort de la monnaie : or, argent, bitcoin, actifs réels.",
 "date": "2026-11-28",
 "donnees_au": "27–28/11/2026",
 "verdict": "La thèse est en place, la confirmation par les prix non : les taux réels à 2,73 % écrasent tous les refuges.",
 "jauge": {
   "score": 5, "max": 10,
   "titre": "Avancement du scénario",
   "resume": "Causes présentes, déclencheur absent.",
   "note_methode": "Estimation APEX (5 critères × 0 à 2 points). Ce n'est pas une probabilité de gain ni une prévision.",
   "criteres": [
     {"nom": "Dettes et déficits non soutenables", "pts": 2, "etat": "ok",
      "txt": "Dette US 40,79 T$ (121,2 % du PIB), déficit FY2026 de 1,99 T$, intérêts nets 1,05 T$.", "s": [11, 12]},
     {"nom": "Banques centrales qui s'adossent à l'or", "pts": 2, "etat": "ok",
      "txt": "675 t achetées en 9 mois (+6 % sur un an), 321 t au T3, plus haut trimestre depuis fin 2024.", "s": [1, 2]},
     {"nom": "Défiance visible envers la dette et le dollar", "pts": 1, "etat": "mi",
      "txt": "10 ans US à 4,94 % (il a touché son plus haut depuis 2002 le 07/10) mais dollar en hausse (DXY +2 % en nov.) : pas de fuite hors du dollar. Avoirs étrangers en Treasuries : 9,24 T$ contre 9,49 T$ au record de février.", "s": [3, 7, 23, 24]},
     {"nom": "Taux réels bas ou en baisse", "pts": 0, "etat": "ko",
      "txt": "Taux réel 10 ans à 2,73 % contre 1,79 % il y a un an : le contraire du scénario.", "s": [22]},
     {"nom": "Les prix et les flux confirment", "pts": 0, "etat": "ko",
      "txt": "Or −32 % du record, argent −39 % depuis janvier, bitcoin −52 % du record, ETF bitcoin US : −5,78 Md$ en novembre (record). Seuls les ETF or européens continuent d'entrer.", "s": [4, 5, 9]},
   ],
 },
 "cles": [
   {"l": "Or", "v": "3 652 $", "d": "−32 % vs record · −16 % depuis début 2026", "c": "ko", "s": [5],
    "h": "Clôture du 27/11 : 3 652,33 $/once (≈ 3 337 € au EUR/USD 1,0946, calcul APEX). Record 5 405 $ le 29/01. Plus bas de la semaine : 3 426 $ (25/11), plus bas depuis août 2025."},
   {"l": "Argent", "v": "43,71 $", "d": "−39 % depuis début 2026 · ratio or/argent 83,6", "c": "ko", "s": [5],
    "h": "Plus haut sur 52 semaines 118,45 $, plus bas 40,92 $. SLV : 503,5 millions d'onces au 27/11, soit 24,4 M de moins qu'à fin 2025."},
   {"l": "Bitcoin", "v": "59 857 $", "d": "−52 % vs record · ETF US −5,78 Md$ en nov.", "c": "ko", "s": [8, 9],
    "h": "Clôture du 27/11 : 59 857 $. Plus bas en séance 55 300 $ le 21/11 (2 ans). Sorties d'ETF bitcoin US de novembre : record historique (ancien : 4,51 Md$ en juin). Record : 123 482 $ le 03/10/2025 (clôture, données APEX) : −51,5 %."},
   {"l": "Cuivre", "v": "12 312 $/t", "d": "−17 % vs record de sept.", "c": "mi", "s": [25],
    "h": "LME comptant 12 311,50 $/t le 27/11. Record de septembre autour de 14 850 $/t (IA, tarifs, offre minière limitée)."},
   {"l": "Taux réel 10 ans", "v": "2,73 %", "d": "+0,94 pt sur 1 an", "c": "ko", "s": [22],
    "h": "TIPS 10 ans : 2,73 % au 25/11 contre 1,79 % fin nov. 2025 ; plus haut de novembre 2,92 % le 16/11 ; 2,60 % fin octobre. C'est le prix du papier : plus il monte, plus les refuges sans rendement souffrent."},
   {"l": "Dollar (DXY)", "v": "103,79", "d": "+2,0 % en novembre", "c": "mi", "s": [23],
    "h": "DXY 101,80 le 02/11, 103,79 le 26/11 (+1,96 %). Le 27/11, +0,34 % selon Corgano (niveau exact non trouvé)."},
   {"l": "Dette US", "v": "40,79 T$", "d": "121 % du PIB · intérêts nets 1,05 T$", "c": "ko", "s": [11, 12],
    "h": "Dette brute 40,79 T$ au 24/11 (+2,46 T$ sur un an). Intérêts nets FY2026 : 1,052 T$, soit 14,2 % des dépenses, plus que la défense (965 Md$). Zone euro : dette publique 88,8 % du PIB au T2 2026."},
   {"l": "Banques centrales (or)", "v": "675 t", "d": "9 mois 2026 · T3 : 321 t", "c": "ok", "s": [1, 2],
    "h": "321 t au T3 (+42 % sur un an), 675 t cumulées (+6 %). Achats déclarés : seulement 120 t au T3, environ 63 % de la demande n'est pas déclarée. Chine et Pologne : 104 t."},
   {"l": "Inflation", "v": "4,0 %", "d": "zone euro oct. · PCE US 3,8 %", "c": "ko", "s": [16, 6],
    "h": "Zone euro 4,0 % en octobre (énergie +21 %, hors énergie 2,3 %). États-Unis : PCE 3,8 % sur un an en octobre. L'inflation annuelle (IPC) US n'a pas été publiée par le BLS (shutdown 2025)."},
   {"l": "Fed", "v": "3,75–4,00 %", "d": "hausse 9/12 · BCE 2,5 % (17/12) · BNS 0 % (10/12)", "c": "mi", "s": [15, 17, 18, 19, 20],
    "h": "Fed : 3,75–4,00 %, hausse de 25 pb à 97 % pour le 09/12 (50 pb : 10–15 % juste après l'IPC). BCE : dépôt 2,50 %, 2,75 % attendu le 17/12. BNS : 0 %, décision le 10/12 ; probabilité de hausse divergente selon les sources."},
 ],
 "integre": [
   {"t": "Hausse de la Fed en décembre", "x": "25 pb à 97 % (CME), vers 4,00–4,25 %. Une hausse de 50 pb serait la vraie surprise.", "s": [14, 15]},
   {"t": "Hausse de la BCE", "x": "2,75 % le 17/12 : 71 économistes sur 71 l'attendent (Reuters).", "s": [18]},
   {"t": "Inflation haute et choc d'énergie", "x": "Zone euro 4,0 %, énergie +21 % ; US : PCE 3,8 %. Brent 95,44 $.", "s": [16, 6, 26]},
   {"t": "Dollar fort, taux longs hauts", "x": "10 ans US 4,94 %, taux réel 2,73 % : le marché paie cher le papier.", "s": [7, 22]},
   {"t": "Banques centrales acheteuses d'or", "x": "675 t depuis janvier : connu. ETF or européens : 18 semaines d'entrées d'affilée à fin octobre.", "s": [1, 4]},
 ],
 "non_pense": [
   {"t": "Une Fed qui monte dans un mur de dette", "x": "Coût moyen de la dette 3,57 % contre 4,94 % pour le 10 ans : chaque refinancement alourdit la charge. Intérêts nets +11–12 % en un an. Une Fed qui doit s'arrêter ou pivoter ferait baisser les taux réels d'un coup.", "s": [7, 12, 13]},
   {"t": "L'acheteur majeur est invisible", "x": "Au T3, 321 t estimées contre 120 t déclarées : environ 63 % des achats des banques centrales ne sont pas publiés.", "s": [2]},
   {"t": "Le bitcoin n'est pas un refuge (pour l'instant)", "x": "Il a rebondi avec le Nasdaq (+6,5 % le 23/11) puis a tout rendu : il se comporte en actif de croissance, pas en or numérique.", "s": [8, 9]},
   {"t": "Le franc suisse, refuge fragilisé", "x": "BNS à 0 % pendant que Fed et BCE montent ; franc −3 % pondéré depuis juin (sept.). Décision le 10/12 : une hausse le ferait remonter.", "s": [19, 20]},
   {"t": "En euros, l'or protège mieux", "x": "Fin octobre : −5,6 % depuis janvier en euros contre −10,4 % en dollars. Le dollar fort amortit la baisse pour un Européen, et l'inverse si le dollar recule.", "s": [3]},
   {"t": "L'énergie masque la monnaie", "x": "Zone euro hors énergie : 2,3 % contre 4,0 % au total. Si le pétrole se calme, les taux réels peuvent baisser sans « dévaluation ».", "s": [16, 26]},
   {"t": "La fuite des Treasuries est lente", "x": "Avoirs étrangers 9,24 T$ (record 9,49 T$ en février). Chine 564 Md$, plus bas depuis 2008 ; Japon plus bas depuis fin 2024. Ce n'est pas une panique.", "s": [24]},
 ],
 "contrarien": {
   "verdict": "Aucun refuge n'est euphorique : tous sont boudés.",
   "avertissement": "Peur extrême n'est pas un plancher : taux réels et Fed jouent contre. Fin octobre, le WGC jugeait la purge des positions spéculatives incomplète.",
   "items": [
     {"a": "Or", "v": "7,7", "e": "Peur extrême", "x": "Sentiment APEX métaux (20/11). Sondage Kitco : 43 % des particuliers baissiers.", "s": [28, 6]},
     {"a": "Argent", "v": "8,4", "e": "Peur extrême", "x": "Sentiment APEX (20/11). Plus haut 52 semaines : 118 $. L'euphorie était là-haut.", "s": [28, 5]},
     {"a": "Bitcoin", "v": "12", "e": "Peur extrême", "x": "Fear & Greed crypto (27/11). Sorties d'ETF record : peut signaler une capitulation.", "s": [28, 9]},
   ],
 },
 "actifs": {
   "gagnants": [
     {"n": "Or", "note": 148, "nl": "APEX métaux", "pos": ["XAU"], "x": "Cœur du scénario, achats des banques centrales."},
     {"n": "Argent", "note": 218, "nl": "APEX métaux", "pos": ["XAG"], "x": "Plus fort levier, ratio or/argent 83,6."},
     {"n": "Mineurs d'argent", "note": 213, "nl": "PAAS 213 · AG 205", "pos": [], "x": "Démultiplient l'argent. En watchlist, pas en position."},
     {"n": "Mineurs d'or", "note": 142, "nl": "AGI 142 · NEM 108", "pos": [], "x": "Levier sur le prix de l'or."},
     {"n": "Bitcoin", "note": 189, "nl": "APEX crypto", "pos": ["RX-BTC"], "x": "Gagnant seulement si le marché le traite en refuge."},
     {"n": "Ether", "note": 222, "nl": "APEX crypto", "pos": ["RX-ETH"], "x": "Même logique, plus risqué."},
     {"n": "Strategy (MSTR, CFD)", "note": 139, "nl": "APEX actions", "pos": ["CFD-MSTR"], "x": "Bitcoin à effet de levier : gain comme perte amplifiés.", "levier": True},
     {"n": "Cuivre · Freeport", "note": 171, "nl": "FCX", "pos": [], "x": "Actif réel, mais cyclique (IA, tarifs)."},
     {"n": "Uranium · Pétrole (URNU, MAU)", "note": 172, "nl": "MAU 172", "pos": ["URNU", "XTB-MAU"], "x": "Actifs réels énergétiques."},
   ],
   "perdants": [
     {"n": "Obligations nominales longues", "pos": [], "x": "Taux qui montent, valeur qui baisse."},
     {"n": "Liquidités en euros et dollars", "pos": ["CASH-REV-EUR-REG", "CASH-REV-USD-REG", "CASH-REV"], "x": "Pouvoir d'achat érodé si l'inflation dépasse le rendement (rendement du cash : non trouvé)."},
     {"n": "Haut rendement euro (XHYG)", "pos": ["XHYG"], "x": "Sensible aux spreads si le crédit se tend."},
   ],
   "hors_these": {"n": "Platine et palladium", "pos": ["XPT", "XPD", "CFD-XPD"], "x": "Métaux industriels : exposés au cycle, pas à la monnaie. Notes APEX 205 et 221."},
   "note": "Positions lues dans ton relevé du site (valeur en $, part du total). CFD en exposition."
 },
 "signaux": [
   {"n": "Taux réel 10 ans (TIPS)", "now": "2,73 %", "pos": "< 2,45 % (niveau d'août)", "neg": "> 3,00 % (sept. : 2,93 %)", "s": [22]},
   {"n": "Fed 08–09/12 et BCE 17/12", "now": "+25 pb attendu (97 %)", "pos": "pause ou « dernière hausse »", "neg": "+50 pb ou ton plus dur", "s": [14, 15, 18]},
   {"n": "Dollar (DXY) et 10 ans US", "now": "103,79 · 4,94 %", "pos": "DXY < 101,8 (bas de nov.) ou 10 ans en hausse malgré un dollar en baisse", "neg": "DXY > 103,8 (haut de nov.)", "s": [7, 23]},
   {"n": "Achats des banques centrales", "now": "321 t au T3", "pos": "au-dessus de 227 t (moyenne 5 ans)", "neg": "sous 227 t", "s": [2]},
   {"n": "Bitcoin : clôture et flux ETF", "now": "59 857 $ · −5,78 Md$", "pos": "3 séances d'entrées et > 64 500 $", "neg": "clôture < 58 525 $", "s": [9, 10]},
   {"n": "Or", "now": "3 652 $", "pos": "> 3 705 $ (résistance)", "neg": "< 3 426 $ puis 3 300 $", "s": [6]},
 ],
 "risques": [
   "Si la Fed et la BCE gagnent contre l'inflation, les taux réels dépassent 3 % : l'or peut viser 3 300 $ puis 3 000 $ (niveaux cités par des analystes).",
   "Bitcoin : une clôture sous 58 525 $ ouvrirait un nouveau plus bas ; prix réalisé vers 53 250 $ (21Shares).",
   "Le WGC écarte le parallèle avec 2011–2015, mais une longue période sans refuge reste possible.",
   "Ton CFD MSTR (levier) amplifie une baisse du bitcoin ; le palladium CFD ne couvre pas ce scénario.",
   "Anticipation de comportements, pas une prévision. Aucun rendement n'est promis.",
 ],
 "non_trouve": [
   "Inflation annuelle (IPC) américaine d'octobre : non publiée par le BLS.",
   "EUR/CHF actuel et probabilité de hausse de la BNS : sources divergentes (85 % contre ≈ 25 %), non tranché.",
   "Niveau exact du DXY le 27/11 et plus haut du 10 ans US du 07/10 : non trouvés.",
   "Masse monétaire M2 : donnée non trouvée.",
   "Flux mensuels des ETF argent et flux or de novembre (WGC début décembre) : non trouvés.",
   "Date de publication du WGC pour le T4 2026 : non trouvée.",
   "Rendement des liquidités Revolut : non trouvé.",
 ],
}

THEMES = [
  THEME_DEVAL,
  {"id": "taux", "titre": "Taux", "statut": "bientôt"},
  {"id": "dollar", "titre": "Dollar", "statut": "bientôt"},
  {"id": "banques", "titre": "Banques régionales", "statut": "bientôt"},
  {"id": "ia", "titre": "IA", "statut": "bientôt"},
  {"id": "petrole", "titre": "Pétrole", "statut": "bientôt"},
]

def build():
    out = {
      "generated": "2026-11-28 22:00",
      "avertissement": "Scénarios d'anticipation : indications, jamais des certitudes. Ni conseil ni ordre. Aucun rendement n'est promis.",
      "sources": {str(k): {"l": v[0], "u": v[1]} for k, v in SOURCES.items()},
      "themes": THEMES,
    }
    (ROOT / "data" / "scenarios.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("scenarios.json", len(json.dumps(out, ensure_ascii=False)))

if __name__ == "__main__":
    build()
