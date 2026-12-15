#!/usr/bin/env python3
"""ETF d'indices à rendement (distribuants) de l'onglet Actions, note APEX −50 à 250.

Demande du 15/12/2026 (t961u) : ETF distribuants sur S&P 500, Nasdaq-100,
Dow Jones et MSCI World, affichés dans l'onglet Actions comme les autres lignes
notées, courtier Revolut (compte-titres), hors PEA.

Grille : celle des ETF à rendement de l'onglet PEA (src/build_pea_notes.py),
mêmes fonctions techniques que les autres ETF du site :
  Technique 110 (RSI 30, MACD 30, Fibo 30, CCI 20), à contre-courant ;
  MM40 hebdo à contre-courant 0 à +30 ;
  Sentiment maison ±50 à contre-courant (pays:US pour les indices US ;
  MSCI World pondéré par pays justETF, résidu = pays:EU) ;
  Fondamental 90 (rendement 20, TER 15, encours 15, ancienneté 15,
  stabilité du dividende 15, valorisation PER 10).
Critère manquant = 0, sans redistribution. Série introuvable = n.c. (pas de chiffre).
"""
from __future__ import annotations

import json
import sys
import datetime as D
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import ind_core as K
import charte as CH
import fibo as FB
from apex.score import (
    metaux_band, fmt10, round_half, fg_points,
    mm40_hebdo_points, mm40_hebdo_texte, MM40_HEBDO_MAX_AUTRES,
)
from build_apex_achat_v2_pilot import rsi_points, macd_points, fibo_points, cci_points
import build_pea_notes as PN

OUT = ROOT / "data" / "etf_indices.json"
SENT_JSON = ROOT / "data" / "sentiment_secteurs.json"
WK_DIR = ROOT / "data" / "etf_indices_weekly"
PARIS = ZoneInfo("Europe/Paris")
TODAY = D.datetime.now(PARIS).date()

SRC_JUSTETF = "justETF, fiche de l'ETF (politique de distribution, rendement actuel, TER, encours, lancement, distributions annuelles en EUR), lue le 15/12/2026"
SRC_REVOLUT_VU = "Vu au comptant dans Revolut Invest France le 17/11/2026 (config/dispo_etf_etc_2026-11-24.csv, data/disponibilites.json)."
SRC_REVOLUT_NV = "Revolut ne publie pas de liste d'ETF ; aucun relevé APEX ni source publique fiable ne confirme cet ETF chez Revolut au 15/12/2026. À vérifier dans l'app (recherche par ISIN) avant tout achat."

# Distributions annuelles en EUR (justETF) : 2022, 2023, 2024, 2025.
ETFS = [
    {"id": "EXXT", "tv": "XETR:EXXT", "yahoo": ["EXXT.DE"], "isin": "DE000A0F5UF5",
     "nom": "iShares NASDAQ-100 UCITS ETF (DE)", "indice": "Nasdaq-100",
     "frequence": "annuelle", "rendement_actuel_pct": 0.15, "ter_pct": 0.30, "encours_meur": 5191,
     "lancement": "2006-03-27", "dist_eur": [0.35, 0.47, 0.51, 0.41],
     "sent": {"pays:US": 100.0}, "revolut": "oui"},
    {"id": "EXI3", "tv": "XETR:EXI3", "yahoo": ["EXI3.DE"], "isin": "DE0006289390",
     "nom": "iShares Dow Jones Industrial Average UCITS ETF (DE)", "indice": "Dow Jones Industrial Average",
     "frequence": "trimestrielle", "rendement_actuel_pct": 0.57, "ter_pct": 0.51, "encours_meur": 315,
     "lancement": "2001-09-19", "dist_eur": [2.88, 3.10, 3.04, 2.58],
     "sent": {"pays:US": 100.0}, "revolut": "oui"},
    {"id": "VUSA", "tv": "XETR:VUSA", "yahoo": ["VUSA.DE", "VUSA.AS"], "isin": "IE00B3XXRP09",
     "nom": "Vanguard S&P 500 UCITS ETF (USD) Distributing", "indice": "S&P 500",
     "frequence": "trimestrielle", "rendement_actuel_pct": 0.87, "ter_pct": 0.07, "encours_meur": 45403,
     "lancement": "2012-05-22", "dist_eur": [0.99, 1.03, 1.07, 1.08],
     "sent": {"pays:US": 100.0}, "revolut": "a_verifier"},
    {"id": "IUSA", "tv": "XETR:IUSA", "yahoo": ["IUSA.DE", "IUSA.AS"], "isin": "IE0031442068",
     "nom": "iShares Core S&P 500 UCITS ETF USD (Dist)", "indice": "S&P 500",
     "frequence": "trimestrielle", "rendement_actuel_pct": 0.66, "ter_pct": 0.07, "encours_meur": 19643,
     "lancement": "2002-03-15", "dist_eur": [0.52, 0.54, 0.56, 0.55],
     "sent": {"pays:US": 100.0}, "revolut": "a_verifier"},
    {"id": "IQQW", "tv": "XETR:IQQW", "yahoo": ["IQQW.DE", "IWRD.AS"], "isin": "IE00B0M62Q58",
     "nom": "iShares MSCI World UCITS ETF (Dist)", "indice": "MSCI World",
     "frequence": "", "rendement_actuel_pct": 0.69, "ter_pct": 0.50, "encours_meur": 8204,
     "lancement": "2005-10-28", "dist_eur": [0.77, 0.81, 0.80, 0.77],
     # Répartition pays justETF au 30/10/2026 : USA 70,54 ; Japon 5,69 ; Canada 3,40 ;
     # Royaume-Uni 3,75 + autres 16,62 → résidu pays:EU (approximation, comme le PEA).
     "sent": {"pays:US": 70.54, "pays:JP": 5.69, "pays:CA": 3.40, "pays:EU": 20.37},
     "sent_date": "2026-10-30", "revolut": "a_verifier"},
]


def sentiment(etf, classes):
    num = den = 0.0
    detail = []
    for key, w in etf["sent"].items():
        src = classes.get(key) or {}
        val = src.get("value")
        if val is None:
            continue
        num += float(w) * float(val)
        den += float(w)
        detail.append({"cle": key, "poids_pct": w, "valeur": val, "label": src.get("label"), "date": src.get("date")})
    if den <= 0:
        return None, 0, detail, "sentiment introuvable"
    v = num / den
    return v, fg_points(v), detail, None


def fond(etf):
    bits, total = [], 0
    def add(i, lab, mx, pts, **kw):
        nonlocal total
        bits.append({"id": i, "label": lab, "max": mx, "points": pts, "etat": "ok", **kw})
        total += pts
    y = etf["rendement_actuel_pct"]
    add("rendement", "Rendement de distribution", 20, 20 if y >= 5 else 15 if y >= 4 else 10 if y >= 3 else 0, valeur=y)
    t = etf["ter_pct"]
    add("ter", "Frais TER", 15, 15 if t <= 0.25 else 10 if t <= 0.30 else 5 if t <= 0.35 else 0, valeur=t)
    a = etf["encours_meur"]
    add("encours", "Encours", 15, 15 if a >= 1000 else 10 if a >= 500 else 5 if a >= 200 else 0, valeur=a)
    ans = (TODAY - D.date.fromisoformat(etf["lancement"])).days / 365.25
    add("anciennete", "Ancienneté", 15, 15 if ans >= 15 else 10 if ans >= 10 else 5 if ans >= 5 else 0, valeur_ans=round(ans, 2))
    h = etf["dist_eur"]
    up = h[1] < h[2] < h[3]
    add("dividende", "Stabilité du dividende", 15, 10 if up else 0, valeur=h,
        raison=("Distributions en EUR en hausse sur 2023, 2024 et 2025 (justETF)." if up else "Distributions en EUR non strictement croissantes sur 2023–2025 (justETF)."))
    bits.append({"id": "valorisation", "label": "Valorisation (PER)", "max": 10, "points": 0, "etat": "n.c.",
                 "raison": "Pas de PER d'émetteur vérifié au 15/12/2026."})
    return total, bits


def nc(raison):
    return {"note": None, "total": None, "display": "n.c.", "scale": 250, "total_max": 250, "total_min": -50, "erreur": raison}


def score(etf, classes):
    raw = used = None
    WK_DIR.mkdir(exist_ok=True)
    for t in etf["yahoo"]:
        raw = PN.yahoo_chart(t)
        if raw and (raw.get("chart") or {}).get("result"):
            used = t
            (WK_DIR / f"{etf['id']}_{t.replace('.', '_')}.json").write_text(json.dumps(raw))
            break
    if not used:
        return nc("série Yahoo introuvable")
    dates, closes, opens = PN.closed_weeks(raw)
    if len(closes) < 40:
        return nc("moins de 40 semaines clôturées")
    r = K.rsi(closes)
    rsi_val = r[-1] if r else None
    rsi_pts, rsi_det = rsi_points(rsi_val, CH.divergence(closes, dates, r))
    m, _sg, h = K.macd_series(closes)
    macd_pts, macd_det = macd_points(m[-1] if m else None, h)
    o_use = [o if o and o > 0 else None for o in opens]
    fib = FB.analyse(o_use, closes, dates, adjust_splits=False, sym=used, combine=False)
    fibo_pts, fibo_det = fibo_points(fib.get("r") if fib.get("ok") else None)
    _k, d_s, _raw = K.cci_stochastic_kd(closes)
    cci_pts, cci_det = cci_points(d_s[-1] if d_s else None)
    mm40_pts, mm40_det = mm40_hebdo_points(closes, max_pts=MM40_HEBDO_MAX_AUTRES)
    mm40_pts = mm40_pts or 0
    s_val, s_pts, s_det, s_err = sentiment(etf, classes)
    f_pts, f_bits = fond(etf)
    brut = int(rsi_pts + macd_pts + fibo_pts + cci_pts + s_pts + f_pts + mm40_pts)
    n = max(-50, min(250, int(round_half(brut))))
    band = metaux_band(n)
    mm_txt = (mm40_det or {}).get("texte") or mm40_hebdo_texte((mm40_det or {}).get("ecart"), mm40_pts)
    texte = " · ".join([f"RSI {rsi_pts}", f"MACD {macd_pts}", f"Fibo {fibo_pts}", f"CCI {cci_pts}",
                        f"Sentiment {s_pts}", f"Fond. {f_pts}", str(mm_txt)]) + f"  →  {fmt10(n)} / 250"
    return {
        "note": n, "display": fmt10(n), "hex": band["hex"], "flag": band["flag"], "band": band["id"],
        "scale": 250, "total": n, "total_min": -50, "total_max": 250, "v2": True,
        "ligne": texte, "brut": brut, "technique": int(rsi_pts + macd_pts + fibo_pts + cci_pts),
        "yahoo": used, "n_semaines": len(closes), "dernier_vendredi": dates[-1],
        "decomp": {
            "texte": texte,
            "points": {"rsi": rsi_pts, "macd": macd_pts, "fibonacci": fibo_pts, "cci": cci_pts,
                       "sentiment": s_pts, "fondamental": f_pts, "mm40": mm40_pts, "total": n},
            "rsi": {"valeur": None if rsi_val is None else round(float(rsi_val), 1), "points": rsi_pts, "conditions": rsi_det},
            "macd": {"points": macd_pts, "conditions": macd_det},
            "fibonacci": {**fibo_det, "points": fibo_pts},
            "cci": {**(cci_det or {}), "points": cci_pts},
            "sentiment": {"valeur": None if s_val is None else round(float(s_val), 1), "points": s_pts,
                          "source": "sentiment maison par pays, pas le CNN", "detail": s_det, "erreur": s_err},
            "fondamental": {"points": f_pts, "max": 90, "criteres": f_bits},
            "mm40": mm40_det, "echelle": 250,
        },
    }


def main():
    classes = (json.loads(SENT_JSON.read_text()).get("classes") or {})
    out = []
    for e in ETFS:
        rec = {k: v for k, v in e.items() if k not in ("yahoo", "sent", "dist_eur")}
        rec["politique"] = "distribution"
        rec["distributions_eur_2022_2025"] = e["dist_eur"]
        rec["courtier"] = "Revolut"
        rec["compte"] = "Compte-titres Revolut (hors PEA)"
        rec["revolut_source"] = SRC_REVOLUT_VU if e["revolut"] == "oui" else SRC_REVOLUT_NV
        rec["source"] = SRC_JUSTETF
        rec["apex10"] = score(e, classes)
        print(e["id"], rec["apex10"].get("total"), rec["apex10"].get("ligne") or rec["apex10"].get("erreur"))
        out.append(rec)
    out.sort(key=lambda r: (r["apex10"].get("total") is not None, r["apex10"].get("total") or -999), reverse=True)
    doc = {
        "generated": TODAY.isoformat(),
        "zone": "Europe/Paris",
        "titre": "ETF d'indices à rendement · Revolut",
        "intro": "ETF distribuants sur les grands indices (S&P 500, Nasdaq-100, Dow Jones, MSCI World), notés comme les autres lignes du site. Courtier : Revolut, compte-titres. Ces ETF ne sont pas éligibles au PEA.",
        "note_legende": "Note APEX −50 à 250 : violet < 10, rouge 10–69, orange 70–129, vert 130–189, cyan ≥ 190. Grille des ETF à rendement : technique 110 (RSI, MACD, Fibo, CCI) + sentiment ±50 (par pays, à contre-courant) + fondamental 90 + MM40 30. Critère manquant = 0 ; note impossible à calculer = n.c.",
        "avertissement": "Disponibilité Revolut : « oui » = vu au comptant dans l'app le 17/11/2026 ; « à vérifier » = non confirmé, chercher l'ISIN dans l'app avant d'acheter. Rendements de distribution faibles (moins de 1 %) : ces indices versent peu de dividendes.",
        "sources": [
            {"nom": SRC_JUSTETF, "url": "https://www.justetf.com/fr/", "date": "2026-12-15"},
            {"nom": "Cours : Yahoo Finance, clôtures hebdomadaires confirmées (vendredi)", "url": "https://finance.yahoo.com/", "date": TODAY.isoformat()},
        ],
        "etfs": out,
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
    print("écrit", OUT)


if __name__ == "__main__":
    main()
