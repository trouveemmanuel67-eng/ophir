#!/usr/bin/env python3
"""Met à jour data/scan_invest.json depuis les déclarations publiques SEC 13F-HR.

Suit 5 grands investisseurs institutionnels (BlackRock, Vanguard, State Street,
Fidelity FMR, Berkshire Hathaway) et compare le dernier trimestre disponible
au trimestre précédent pour identifier les principaux achats et ventes.
"""
from __future__ import annotations

import json
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "data" / "scan_invest.json"

UA = {
    "User-Agent": "APEX-ScanInvest/1.0 (contact@apex-invest.local)",
    "Accept-Encoding": "identity",
}

INVESTORS = [
    {
        "id": "blackrock",
        "nom": "BlackRock",
        "nom_officiel": "BlackRock, Inc.",
        "profil": "N° 1 mondial de la gestion d'actifs (ETF iShares et fonds institutionnels)",
        "ciks": ["0002012383"],
    },
    {
        "id": "vanguard",
        "nom": "Vanguard",
        "nom_officiel": "Vanguard Portfolio Management LLC + Vanguard Capital Management LLC",
        "profil": "N° 2 mondial, géant de la gestion indicielle et des ETF à frais réduits",
        "ciks": ["0002100121", "0002100119"],
        "note_entite": "En 2026, Vanguard dépose ses 13F américains sous deux entités principales (Portfolio Management et Capital Management), additionnées ici sur le même trimestre.",
    },
    {
        "id": "state-street",
        "nom": "State Street",
        "nom_officiel": "State Street Corp",
        "profil": "N° 3 mondial de la gestion indicielle (ETF SPDR, dont SPY)",
        "ciks": ["0000093751"],
    },
    {
        "id": "fidelity",
        "nom": "Fidelity (FMR)",
        "nom_officiel": "FMR LLC",
        "profil": "Géant américain de la gestion active et de l'épargne retraite",
        "ciks": ["0000315066"],
    },
    {
        "id": "berkshire",
        "nom": "Berkshire Hathaway",
        "nom_officiel": "Berkshire Hathaway Inc",
        "profil": "Holding de conviction (portefeuille concentré, mouvements très lisibles)",
        "ciks": ["0001067983"],
    },
]

LEGAL_SUFFIXES = {
    "INC", "CORP", "CORPORATION", "CO", "COMPANY", "LTD", "LIMITED",
    "PLC", "LLC", "LP", "NV", "SA", "AG", "SE", "SPA", "HOLDINGS",
    "HLDGS", "HLDNGS", "GROUP", "NEW", "DEL", "COM", "THE", "INTL",
}


def http_get(url: str, retries: int = 3) -> bytes:
    last_err = None
    for attempt in range(retries):
        try:
            time.sleep(0.15)
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read()
        except Exception as exc:
            last_err = exc
            time.sleep(1.0 * (attempt + 1))
    raise RuntimeError(f"Échec téléchargement {url}: {last_err}")


def quarter_label_fr(report_date: str) -> str:
    y, m, _ = report_date.split("-")
    q = (int(m) - 1) // 3 + 1
    return f"T{q} {y}"


def date_fr(iso_date: str) -> str:
    y, m, d = iso_date.split("-")
    return f"{d}/{m}/{y}"


def normalize_issuer_key(name: str) -> str:
    tokens = re.findall(r"[A-Za-z0-9]+", (name or "").upper())
    core = [t for t in tokens if t not in LEGAL_SUFFIXES]
    return "".join(core)


def clean_issuer_name(name: str) -> str:
    raw_up = re.sub(r"\s+", " ", (name or "").strip()).upper()
    # Remplacements directs pour les noms abrégés fréquents en 13F
    direct = [
        ("NVIDIA CORPORATION", "NVIDIA"),
        ("NVIDIA CORP", "NVIDIA"),
        ("APPLE INC", "Apple"),
        ("MICROSOFT CORP", "Microsoft"),
        ("AMAZON COM INC", "Amazon"),
        ("AMAZON.COM INC", "Amazon"),
        ("ALPHABET INC", "Alphabet"),
        ("META PLATFORMS INC", "Meta Platforms"),
        ("TESLA INC", "Tesla"),
        ("BROADCOM INC", "Broadcom"),
        ("JPMORGAN CHASE & CO", "JPMorgan Chase"),
        ("BANK OF AMER CORP", "Bank of America"),
        ("BANK AMER CORP", "Bank of America"),
        ("CAPITAL ONE FINL CORP", "Capital One"),
        ("AMERICAN EXPRESS CO", "American Express"),
        ("COCA COLA CO", "Coca-Cola"),
        ("DELTA AIR LINES INC", "Delta Air Lines"),
        ("ADVANCED MICRO DEVICES INC", "AMD"),
        ("MICRON TECHNOLOGY INC", "Micron"),
        ("INTEL CORP", "Intel"),
        ("SANDISK CORP", "SanDisk"),
        ("EXXON MOBIL CORP", "ExxonMobil"),
        ("EXXONMOBIL HOLDINGS CORP", "ExxonMobil"),
        ("BERKSHIRE HATHAWAY INC DEL", "Berkshire Hathaway"),
        ("ELECTRONIC ARTS INC", "Electronic Arts"),
        ("AVALONBAY CMNTYS INC", "AvalonBay Communities"),
        ("HONEYWELL INTL INC", "Honeywell"),
        ("THERMO FISHER SCIENTIFIC INC", "Thermo Fisher"),
        ("MARATHON PETE CORP", "Marathon Petroleum"),
        ("SEAGATE TECHNOLOGY HLDNGS PL", "Seagate Technology"),
        ("TEVA PHARMACEUTICAL INDS LTD", "Teva Pharmaceutical"),
        ("SPACE EXPLORATION TECHN CORP", "SpaceX (Space Exploration Tech)"),
        ("LENNAR CORP", "Lennar"),
        ("VERISIGN INC", "VeriSign"),
        ("KROGER CO", "Kroger"),
        ("NUCOR CORP", "Nucor"),
        ("DAVITA INC", "DaVita"),
        ("MACYS INC", "Macy's"),
        ("BENDING SPOONS SPA", "Bending Spoons"),
        ("CARNIVAL CORP", "Carnival"),
        ("ONEOK INC NEW", "ONEOK"),
        ("ELI LILLY & CO", "Eli Lilly"),
        ("UNITEDHEALTH GROUP INC", "UnitedHealth"),
        ("TAIWAN SEMICONDUCTOR MFG LTD", "TSMC"),
        ("ORACLE CORP", "Oracle"),
        ("SALESFORCE INC", "Salesforce"),
        ("PALANTIR TECHNOLOGIES INC", "Palantir"),
        ("NETFLIX INC", "Netflix"),
    ]
    for k, v in direct:
        if raw_up == k or raw_up.startswith(k + " "):
            return v
    words = []
    for w in raw_up.split(" "):
        if w in {"INC", "CORP", "CO", "LTD", "DEL", "NEW", "PLC", "LLC", "SPA", "LP", "NV"}:
            continue
        if len(w) <= 3 and w.isalpha() and w not in {"OF", "AND", "THE", "AIR"}:
            words.append(w)
        else:
            words.append(w.capitalize())
    return " ".join(words) or name.strip()


def get_two_latest_13f(cik: str) -> tuple[dict, dict]:
    data = json.loads(http_get(f"https://data.sec.gov/submissions/CIK{cik}.json"))
    rec = data["filings"]["recent"]
    by_period: dict[str, dict] = {}
    for i, form in enumerate(rec["form"]):
        if form != "13F-HR":
            continue
        rdate = rec["reportDate"][i]
        if rdate not in by_period:
            by_period[rdate] = {
                "cik": cik,
                "form": form,
                "filingDate": rec["filingDate"][i],
                "reportDate": rdate,
                "accession": rec["accessionNumber"][i],
                "primaryDocument": rec["primaryDocument"][i],
            }
        if len(by_period) >= 2:
            break
    periods = sorted(by_period.keys(), reverse=True)
    if len(periods) < 2:
        raise RuntimeError(f"Moins de 2 dépôts 13F-HR trouvés pour CIK {cik}")
    return by_period[periods[0]], by_period[periods[1]]


def find_infotable_url(cik: str, accession: str) -> str:
    cik_num = str(int(cik))
    adsh = accession.replace("-", "")
    base = f"https://www.sec.gov/Archives/edgar/data/{cik_num}/{adsh}"
    idx = json.loads(http_get(f"{base}/index.json"))
    items = idx.get("directory", {}).get("item", [])
    xml_candidates = []
    for it in items:
        name = it.get("name", "")
        low = name.lower()
        if not low.endswith(".xml"):
            continue
        if "primary_doc" in low or low == "xslform13f_x02":
            continue
        size = int(it.get("size") or 0)
        score = 0
        if "infotable" in low or "info_table" in low or "13f" in low or "form13f" in low:
            score += 10
        xml_candidates.append((score, size, name))
    if not xml_candidates:
        raise RuntimeError(f"Aucun XML infotable trouvé pour {cik} {accession}")
    xml_candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return f"{base}/{xml_candidates[0][2]}"


def parse_infotable(xml_bytes: bytes) -> dict[str, dict]:
    """Parse le XML 13F et agrège les actions (hors options put/call) par CUSIP."""
    root = ET.fromstring(xml_bytes)
    holdings: dict[str, dict] = {}
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag != "infoTable":
            continue
        rec = {}
        shares = 0
        sh_type = ""
        for ch in elem:
            ctag = ch.tag.split("}")[-1]
            if ctag == "shrsOrPrnAmt":
                for sub in ch:
                    stag = sub.tag.split("}")[-1]
                    if stag == "sshPrnamt":
                        try:
                            shares = int(float((sub.text or "0").strip()))
                        except ValueError:
                            shares = 0
                    elif stag == "sshPrnamtType":
                        sh_type = (sub.text or "").strip().upper()
            else:
                rec[ctag] = (ch.text or "").strip()
        if rec.get("putCall"):
            continue
        if sh_type and sh_type != "SH":
            continue
        cusip = rec.get("cusip", "").upper()
        if not cusip or shares <= 0:
            continue
        try:
            val = float(rec.get("value", "0"))
        except ValueError:
            val = 0.0
        cur = holdings.get(cusip)
        if cur is None:
            holdings[cusip] = {
                "cusip": cusip,
                "nom_brut": rec.get("nameOfIssuer", ""),
                "classe": rec.get("titleOfClass", ""),
                "valeur_usd": val,
                "titres": shares,
            }
        else:
            cur["valeur_usd"] += val
            cur["titres"] += shares
    return holdings


def merge_holdings(list_of_maps: list[dict[str, dict]]) -> dict[str, dict]:
    merged: dict[str, dict] = {}
    for hmap in list_of_maps:
        for cusip, item in hmap.items():
            if cusip not in merged:
                merged[cusip] = dict(item)
            else:
                merged[cusip]["valeur_usd"] += item["valeur_usd"]
                merged[cusip]["titres"] += item["titres"]
    return merged


def reconcile_cusip_changes(
    prev_map: dict[str, dict], cur_map: dict[str, dict]
) -> tuple[dict[str, dict], dict[str, dict]]:
    """Réconcilie les changements de CUSIP (ex. réorganisation juridique ExxonMobil, ONEOK)
    pour ne pas les compter comme une vente totale + un nouvel achat fictif.
    """
    prev_copy = {k: dict(v) for k, v in prev_map.items()}
    cur_copy = {k: dict(v) for k, v in cur_map.items()}

    exited = [c for c in prev_copy if c not in cur_copy]
    entered = [c for c in cur_copy if c not in prev_copy]

    entered_by_key: dict[str, list[str]] = {}
    for c in entered:
        key = normalize_issuer_key(cur_copy[c]["nom_brut"])
        if key:
            entered_by_key.setdefault(key, []).append(c)

    for old_c in exited:
        key = normalize_issuer_key(prev_copy[old_c]["nom_brut"])
        matches = entered_by_key.get(key)
        if matches and len(matches) == 1:
            new_c = matches[0]
            # Aligner l'ancien CUSIP sur le nouveau pour comparer la vraie variation
            old_rec = prev_copy.pop(old_c)
            old_rec["cusip"] = new_c
            prev_copy[new_c] = old_rec
            entered_by_key.pop(key, None)

    return prev_copy, cur_copy


def is_likely_split(h_prev: dict, h_cur: dict) -> bool:
    """Détecte une division d'action (split) entre T-1 et T."""
    if h_prev["titres"] <= 0 or h_cur["titres"] <= 0:
        return False
    p_prev = h_prev["valeur_usd"] / h_prev["titres"]
    p_cur = h_cur["valeur_usd"] / h_cur["titres"]
    if p_prev <= 0 or p_cur <= 0:
        return False
    share_ratio = h_cur["titres"] / h_prev["titres"]
    price_ratio = p_prev / p_cur
    if share_ratio >= 1.8 and price_ratio >= 1.8:
        val_ratio = h_cur["valeur_usd"] / max(h_prev["valeur_usd"], 1.0)
        if 0.4 <= val_ratio <= 2.2:
            return True
    if share_ratio <= 0.55 and price_ratio <= 0.55:
        val_ratio = h_cur["valeur_usd"] / max(h_prev["valeur_usd"], 1.0)
        if 0.4 <= val_ratio <= 2.2:
            return True
    return False


def compare_quarters(prev_map: dict[str, dict], cur_map: dict[str, dict]) -> dict:
    prev_rec, cur_rec = reconcile_cusip_changes(prev_map, cur_map)
    all_cusips = set(prev_rec.keys()) | set(cur_rec.keys())
    buys = []
    sells = []
    for cusip in all_cusips:
        hp = prev_rec.get(cusip)
        hc = cur_rec.get(cusip)
        if hp and hc and is_likely_split(hp, hc):
            continue
        sh_prev = hp["titres"] if hp else 0
        sh_cur = hc["titres"] if hc else 0
        val_prev = hp["valeur_usd"] if hp else 0.0
        val_cur = hc["valeur_usd"] if hc else 0.0
        delta_sh = sh_cur - sh_prev
        if delta_sh == 0:
            continue
        if hc and sh_cur > 0:
            unit_price = val_cur / sh_cur
        elif hp and sh_prev > 0:
            unit_price = val_prev / sh_prev
        else:
            continue
        flux_usd = delta_sh * unit_price
        nom_brut = (hc or hp)["nom_brut"]
        classe = (hc or hp).get("classe", "")
        nom = clean_issuer_name(nom_brut)
        if sh_prev == 0 and sh_cur > 0:
            action = "Nouvel achat"
            delta_pct = None
        elif sh_cur == 0 and sh_prev > 0:
            action = "Vente totale"
            delta_pct = -100.0
        elif delta_sh > 0:
            action = "Renforcement"
            delta_pct = round((delta_sh / sh_prev) * 100.0, 1)
        else:
            action = "Allègement"
            delta_pct = round((delta_sh / sh_prev) * 100.0, 1)

        row = {
            "cusip": cusip,
            "titre": nom,
            "classe": classe,
            "action": action,
            "flux_estime_musd": round(flux_usd / 1e6, 1),
            "valeur_actuelle_musd": round(val_cur / 1e6, 1),
            "titres_avant": sh_prev,
            "titres_apres": sh_cur,
            "delta_titres": delta_sh,
            "delta_pct": delta_pct,
        }
        if delta_sh > 0:
            buys.append(row)
        else:
            sells.append(row)

    buys.sort(key=lambda r: r["flux_estime_musd"], reverse=True)
    sells.sort(key=lambda r: r["flux_estime_musd"])

    # Si un même nom revient deux fois dans les 6 premiers (ex. Cl. A et Cl. B), préciser la classe
    for lst in (buys[:6], sells[:6]):
        counts: dict[str, int] = {}
        for r in lst:
            counts[r["titre"]] = counts.get(r["titre"], 0) + 1
        for r in lst:
            if counts[r["titre"]] > 1 and r.get("classe"):
                r["titre"] = f"{r['titre']} ({r['classe']})"

    top_pos = sorted(cur_rec.values(), key=lambda x: x["valeur_usd"], reverse=True)[:5]
    total_cur = sum(x["valeur_usd"] for x in cur_rec.values())
    total_prev = sum(x["valeur_usd"] for x in prev_rec.values())

    return {
        "valeur_totale_mds_usd": round(total_cur / 1e9, 1),
        "valeur_precedente_mds_usd": round(total_prev / 1e9, 1),
        "nb_positions": len(cur_rec),
        "top_positions": [
            {
                "titre": clean_issuer_name(p["nom_brut"]),
                "valeur_mds_usd": round(p["valeur_usd"] / 1e9, 2),
                "poids_pct": round((p["valeur_usd"] / total_cur) * 100.0, 1) if total_cur > 0 else 0.0,
            }
            for p in top_pos
        ],
        "achats": buys[:6],
        "ventes": sells[:6],
    }


def main() -> None:
    results = []
    for inv in INVESTORS:
        print(f"Traitement {inv['nom']}...")
        cur_maps = []
        prev_maps = []
        filings_cur = []
        filings_prev = []
        for cik in inv["ciks"]:
            f_cur, f_prev = get_two_latest_13f(cik)
            filings_cur.append(f_cur)
            filings_prev.append(f_prev)
            u_cur = find_infotable_url(cik, f_cur["accession"])
            u_prev = find_infotable_url(cik, f_prev["accession"])
            cur_maps.append(parse_infotable(http_get(u_cur)))
            prev_maps.append(parse_infotable(http_get(u_prev)))

        merged_cur = merge_holdings(cur_maps)
        merged_prev = merge_holdings(prev_maps)
        stats = compare_quarters(merged_prev, merged_cur)

        rep_cur = filings_cur[0]["reportDate"]
        rep_prev = filings_prev[0]["reportDate"]
        fil_cur = max(f["filingDate"] for f in filings_cur)
        cik0 = str(int(inv["ciks"][0]))
        adsh0 = filings_cur[0]["accession"].replace("-", "")
        sec_url = f"https://www.sec.gov/Archives/edgar/data/{cik0}/{adsh0}/{filings_cur[0]['accession']}-index.htm"

        entry = {
            "id": inv["id"],
            "nom": inv["nom"],
            "nom_officiel": inv["nom_officiel"],
            "profil": inv["profil"],
            "ciks": inv["ciks"],
            "date_depot": fil_cur,
            "date_depot_fr": date_fr(fil_cur),
            "trimestre": quarter_label_fr(rep_cur),
            "date_fin_trimestre": rep_cur,
            "trimestre_precedent": quarter_label_fr(rep_prev),
            "date_fin_precedent": rep_prev,
            "source_sec_url": sec_url,
            **stats,
        }
        if inv.get("note_entite"):
            entry["note_entite"] = inv["note_entite"]
        results.append(entry)

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = {
        "mise_a_jour": now_iso,
        "date_collecte_fr": datetime.now().strftime("%d/%m/%Y"),
        "source": "SEC EDGAR — déclarations officielles Form 13F-HR (actions américaines, hors options)",
        "delai_13f_note": "Les grands gestionnaires américains déclarent leurs positions une fois par trimestre auprès de la SEC (Form 13F), avec jusqu'à 45 jours de retard après la fin du trimestre. Ces mouvements montrent le dernier trimestre clos, pas les achats d'aujourd'hui.",
        "methode_note": "Variation du nombre d'actions entre les deux derniers trimestres (hors options, hors divisions d'actions et après réconciliation des changements de code CUSIP). Le montant affiché est le flux estimé au cours de fin de trimestre.",
        "investisseurs": results,
    }
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Écrit : {OUT_PATH} ({OUT_PATH.stat().st_size} octets)")


if __name__ == "__main__":
    main()
