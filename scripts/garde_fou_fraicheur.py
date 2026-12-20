#!/usr/bin/env python3
"""Garde-fou de fraîcheur bloquant avant tout push (Pilier 5 · MODULE-APEX-FIABILITE-v2026-12-20-a).

Compare la date et la valeur publiées avec la donnée la plus récente disponible sur le box pour :
  1. Marge CFD (data/exposition_cfd.json vs relevés CFD disponibles sur le box) ;
  2. ^GSPC (Yahoo : data/rotation.json et data/secteurs/ vs tous les caches ^GSPC du box) ;
  3. WTI (FRED : data/rotation.json vs tous les CSV fred_DCOILWTICO.csv du box).

Code de sortie :
  0 : OK — fraîcheur vérifiée
  2 : BLOQUÉ : <raison exacte>
"""
from __future__ import annotations

import argparse
import csv
import datetime as D
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(os.environ.get("APEX_ROOT") or Path(__file__).resolve().parents[1]).resolve()
sys.path.insert(0, str(ROOT / "src"))
import sources_secours as SS  # noqa: E402


def _parse_iso_date(val: str | None) -> str | None:
    if not val:
        return None
    m = re.search(r"(\d{4}-\d{2}-\d{2})", str(val))
    if not m:
        return None
    try:
        D.date.fromisoformat(m.group(1))
        return m.group(1)
    except ValueError:
        return None


def _extract_margin_from_exposition(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    lignes = doc.get("lignes")
    if not isinstance(lignes, list) or not lignes:
        return None
    best = None
    for row in lignes:
        if not isinstance(row, dict):
            continue
        pct = row.get("niveau_marge_pct")
        dt = _parse_iso_date(row.get("date"))
        if pct is None or not dt:
            continue
        try:
            pct_f = round(float(pct), 2)
        except (TypeError, ValueError):
            continue
        # Date réelle du relevé si mentionnée dans note/libellé ou date de ligne
        cand = {
            "date": dt,
            "niveau_marge_pct": pct_f,
            "source": str(path),
            "row": row,
        }
        if best is None or cand["date"] >= best["date"]:
            best = cand
    return best


def _extract_margin_from_releve_json(path: Path) -> dict | None:
    """Lit un fichier de relevé CFD structuré (ex. dernier_releve_cfd.json, releve_cfd_*.json)."""
    if not path.is_file():
        return None
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(doc, dict):
        return None
    dt = _parse_iso_date(doc.get("date") or doc.get("releve") or doc.get("at"))
    pct = doc.get("niveau_marge_pct")
    if pct is None:
        val = doc.get("valeur_compte_cfd_usd") or doc.get("compte_cfd_usd")
        res = doc.get("marge_reservee_usd")
        if val is not None and res is not None and float(res) > 0:
            pct = float(val) / float(res) * 100.0
    if not dt or pct is None:
        return None
    try:
        pct_f = round(float(pct), 2)
    except (TypeError, ValueError):
        return None
    return {"date": dt, "niveau_marge_pct": pct_f, "source": str(path), "doc": doc}


def _default_box_dirs(root: Path) -> list[Path]:
    dirs = [
        root / "data",
        root / "data" / "revolut",
        root / "data" / "rotation",
    ]
    parent = root.parent
    for extra in (
        parent / "revolut",
        parent / "ophir-site" / "data",
        parent / "ophir-site" / "data" / "rotation",
    ):
        if extra.is_dir() and extra.resolve() != (root / "data").resolve():
            dirs.append(extra)
    env_dirs = os.environ.get("APEX_BOX_DATA_DIRS", "").strip()
    if env_dirs:
        for p in env_dirs.split(os.pathsep):
            if p.strip():
                dirs.append(Path(p.strip()))
    seen = set()
    out = []
    for d in dirs:
        try:
            rd = d.resolve()
        except OSError:
            continue
        if rd not in seen and rd.is_dir():
            seen.add(rd)
            out.append(rd)
    return out


def check_marge_cfd(root: Path, box_dirs: list[Path]) -> dict:
    pub_path = root / "data" / "exposition_cfd.json"
    pub = _extract_margin_from_exposition(pub_path)
    if pub is None:
        return {
            "ok": False,
            "reason": f"marge CFD introuvable ou sans niveau_marge_pct dans {pub_path}",
            "published": None,
            "latest_box": None,
        }

    candidates = [pub]
    for d in box_dirs:
        exp = d / "exposition_cfd.json"
        if exp.is_file() and exp.resolve() != pub_path.resolve():
            c = _extract_margin_from_exposition(exp)
            if c:
                candidates.append(c)
        for pat in ("*releve_cfd*.json", "*marge_cfd*.json", "dernier_releve_cfd.json"):
            for fp in sorted(d.glob(pat)):
                c = _extract_margin_from_releve_json(fp)
                if c:
                    candidates.append(c)

    # Trouver la donnée la plus récente sur le box
    latest = max(candidates, key=lambda c: (c["date"], c["source"] != str(pub_path)))

    # Si une source externe a une date strictement plus récente, OU même date avec valeur différente
    if latest["date"] > pub["date"]:
        return {
            "ok": False,
            "reason": (
                f"marge périmée (publiée : {pub['niveau_marge_pct']} % du {SS.format_date_fr(pub['date'])}, "
                f"box : {latest['niveau_marge_pct']} % du {SS.format_date_fr(latest['date'])} dans {latest['source']})"
            ),
            "published": pub,
            "latest_box": latest,
        }
    if (
        latest["date"] == pub["date"]
        and latest["source"] != str(pub_path)
        and abs(latest["niveau_marge_pct"] - pub["niveau_marge_pct"]) >= 0.5
    ):
        return {
            "ok": False,
            "reason": (
                f"marge périmée (publiée : {pub['niveau_marge_pct']} % du {SS.format_date_fr(pub['date'])}, "
                f"relevé box : {latest['niveau_marge_pct']} % du {SS.format_date_fr(latest['date'])} dans {latest['source']})"
            ),
            "published": pub,
            "latest_box": latest,
        }

    return {
        "ok": True,
        "reason": None,
        "published": pub,
        "latest_box": latest,
    }


def _last_spx_csv_date(path: Path) -> str | None:
    if not path.is_file():
        return None
    last_d = None
    try:
        with path.open(newline="", encoding="utf-8") as f:
            r = csv.DictReader(f)
            for row in r:
                d = _parse_iso_date(row.get("date"))
                v = (row.get("close") or "").strip()
                if d and v:
                    if last_d is None or d > last_d:
                        last_d = d
    except Exception:
        return None
    return last_d


def check_gspc(root: Path, box_dirs: list[Path], auto_sync: bool = False) -> dict:
    rot_path = root / "data" / "rotation.json"
    pub_rot_date = None
    if rot_path.is_file():
        try:
            rot = json.loads(rot_path.read_text(encoding="utf-8"))
            pub_rot_date = _parse_iso_date((rot.get("historique") or {}).get("spx_dernier"))
        except Exception:
            pass

    # Date weekly ^GSPC dans data/secteurs/
    sec_candidates = [
        root / "data" / "secteurs" / "yahoo_1wk_%5EGSPC.json",
        root / "data" / "secteurs" / "yahoo_1wk_^GSPC.json",
    ]
    pub_sec_date = None
    for sc in sec_candidates:
        d = SS.last_date_from_yahoo_file(sc)
        if d and (pub_sec_date is None or d > pub_sec_date):
            pub_sec_date = d

    # Scanner tous les fichiers ^GSPC sur le box
    latest_daily_date = pub_rot_date
    latest_daily_src = str(rot_path)
    latest_weekly_date = pub_sec_date
    latest_weekly_src = str(sec_candidates[0])
    latest_weekly_path: Path | None = None

    for d in box_dirs:
        # CSV quotidiens
        for csv_p in (d / "spx_daily.csv", d / "rotation" / "spx_daily.csv"):
            cd = _last_spx_csv_date(csv_p)
            if cd and (latest_daily_date is None or cd > latest_daily_date):
                latest_daily_date = cd
                latest_daily_src = str(csv_p)
        # JSON 1d
        for p1d in list(d.glob("yahoo_1d_*GSPC.json")) + list(d.glob("sentiment_cache/yahoo_1d_*GSPC.json")):
            jd = SS.last_date_from_yahoo_file(p1d)
            if jd and (latest_daily_date is None or jd > latest_daily_date):
                latest_daily_date = jd
                latest_daily_src = str(p1d)
        # JSON 1wk
        for sub in (".", "secteurs", "actions", "energie", "crypto", "fx", "liquidites", "obligations", "yahoo_cache"):
            sdir = d if sub == "." else (d / sub)
            if not sdir.is_dir():
                continue
            for pat in ("yahoo_1wk_*GSPC.json", "w_*GSPC.json", "*GSPC.json"):
                for fp in sdir.glob(pat):
                    if "1d_" in fp.name:
                        continue
                    wd = SS.last_date_from_yahoo_file(fp)
                    if wd and (latest_weekly_date is None or wd > latest_weekly_date):
                        latest_weekly_date = wd
                        latest_weekly_src = str(fp)
                        latest_weekly_path = fp

    # Auto-sync du cache hebdo ^GSPC dans secteurs/ si autorisé
    if auto_sync and latest_weekly_path is not None and (pub_sec_date is None or latest_weekly_date > pub_sec_date):
        raw = latest_weekly_path.read_bytes()
        for sc in sec_candidates:
            SS._atomic_write_bytes(sc, raw)
        pub_sec_date = latest_weekly_date

    if pub_rot_date is None:
        return {
            "ok": False,
            "reason": f"^GSPC absent dans {rot_path}",
            "published_daily": pub_rot_date,
            "latest_daily": latest_daily_date,
            "published_weekly": pub_sec_date,
            "latest_weekly": latest_weekly_date,
        }
    if latest_daily_date and latest_daily_date > pub_rot_date:
        return {
            "ok": False,
            "reason": (
                f"^GSPC périmé dans rotation.json (publié : {SS.format_date_fr(pub_rot_date)}, "
                f"box : {SS.format_date_fr(latest_daily_date)} dans {latest_daily_src})"
            ),
            "published_daily": pub_rot_date,
            "latest_daily": latest_daily_date,
            "published_weekly": pub_sec_date,
            "latest_weekly": latest_weekly_date,
        }
    if latest_weekly_date and (pub_sec_date is None or latest_weekly_date > pub_sec_date):
        return {
            "ok": False,
            "reason": (
                f"^GSPC hebdo périmé dans secteurs/ (publié : {SS.format_date_fr(pub_sec_date)}, "
                f"box : {SS.format_date_fr(latest_weekly_date)} dans {latest_weekly_src})"
            ),
            "published_daily": pub_rot_date,
            "latest_daily": latest_daily_date,
            "published_weekly": pub_sec_date,
            "latest_weekly": latest_weekly_date,
        }
    return {
        "ok": True,
        "reason": None,
        "published_daily": pub_rot_date,
        "latest_daily": latest_daily_date,
        "published_weekly": pub_sec_date,
        "latest_weekly": latest_weekly_date,
    }


def check_wti(root: Path, box_dirs: list[Path]) -> dict:
    rot_path = root / "data" / "rotation.json"
    pub_wti_date = None
    pub_wti_val = None
    if rot_path.is_file():
        try:
            rot = json.loads(rot_path.read_text(encoding="utf-8"))
            pub_wti_date = _parse_iso_date((rot.get("historique") or {}).get("wti_daily_dernier"))
            prov = rot.get("provisoire") or {}
            if not pub_wti_date:
                pub_wti_date = _parse_iso_date(prov.get("date"))
            pub_wti_val = prov.get("wti")
        except Exception:
            pass

    latest_wti_date = pub_wti_date
    latest_wti_val = pub_wti_val
    latest_wti_src = str(rot_path)

    for d in box_dirs:
        for csv_p in (d / "fred_DCOILWTICO.csv", d / "rotation" / "fred_DCOILWTICO.csv"):
            if not csv_p.is_file():
                continue
            cd, cv = SS.last_date_from_fred_csv(csv_p, "DCOILWTICO")
            if cd and (latest_wti_date is None or cd > latest_wti_date):
                latest_wti_date = cd
                latest_wti_val = cv
                latest_wti_src = str(csv_p)

    if pub_wti_date is None:
        return {
            "ok": False,
            "reason": f"WTI absent dans {rot_path}",
            "published_date": pub_wti_date,
            "latest_date": latest_wti_date,
        }
    if latest_wti_date and latest_wti_date > pub_wti_date:
        return {
            "ok": False,
            "reason": (
                f"WTI périmé dans rotation.json (publié : {SS.format_date_fr(pub_wti_date)}, "
                f"box : {SS.format_date_fr(latest_wti_date)} dans {latest_wti_src})"
            ),
            "published_date": pub_wti_date,
            "latest_date": latest_wti_date,
            "published_val": pub_wti_val,
            "latest_val": latest_wti_val,
        }
    return {
        "ok": True,
        "reason": None,
        "published_date": pub_wti_date,
        "latest_date": latest_wti_date,
        "published_val": pub_wti_val,
        "latest_val": latest_wti_val,
    }


def run_all_checks(root: Path = ROOT, box_dirs: list[Path] | None = None, auto_sync: bool = False) -> dict:
    bdirs = box_dirs if box_dirs is not None else _default_box_dirs(root)
    marge = check_marge_cfd(root, bdirs)
    gspc = check_gspc(root, bdirs, auto_sync=auto_sync)
    wti = check_wti(root, bdirs)
    reasons = [c["reason"] for c in (marge, gspc, wti) if not c["ok"] and c.get("reason")]
    return {
        "ok": len(reasons) == 0,
        "reasons": reasons,
        "marge": marge,
        "gspc": gspc,
        "wti": wti,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Garde-fou de fraîcheur bloquant avant push APEX")
    ap.add_argument("--root", default=str(ROOT), help="Racine du worktree APEX")
    ap.add_argument("--box-dir", action="append", default=[], help="Dossier supplémentaire à inspecter sur le box")
    ap.add_argument("--auto-sync", action="store_true", help="Synchronise automatiquement le cache hebdo ^GSPC si plus récent")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    bdirs = _default_box_dirs(root)
    for bd in args.box_dir:
        p = Path(bd).resolve()
        if p.is_dir() and p not in bdirs:
            bdirs.append(p)

    res = run_all_checks(root=root, box_dirs=bdirs, auto_sync=args.auto_sync)
    m = res["marge"]
    g = res["gspc"]
    w = res["wti"]
    if m.get("published"):
        print(f"Marge CFD : {m['published']['niveau_marge_pct']} % au {SS.format_date_fr(m['published']['date'])} ({'OK' if m['ok'] else 'PÉRIMÉE'})")
    print(f"^GSPC     : quotidien au {SS.format_date_fr(g.get('published_daily'))} · hebdo au {SS.format_date_fr(g.get('published_weekly'))} ({'OK' if g['ok'] else 'PÉRIMÉ'})")
    print(f"WTI       : au {SS.format_date_fr(w.get('published_date'))} ({'OK' if w['ok'] else 'PÉRIMÉ'})")

    if not res["ok"]:
        print("BLOQUÉ : " + " ; ".join(res["reasons"]))
        return 2
    print("OK — fraîcheur vérifiée")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
