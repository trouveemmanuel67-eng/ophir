"""Secours propre sur les sources externes Yahoo (^GSPC, indices) et FRED (WTI).

Pilier 4 du module MODULE-APEX-FIABILITE-v2026-12-20-a :
- 2 nouvelles tentatives espacées en cas d'échec réseau/HTTP (3 essais au total) ;
- repli propre sur le dernier fichier valide en cache avec sa date affichée
  (ex. « WTI au 15/12 », « ^GSPC au 18/12 ») et mention dans le journal ;
- aucun FileNotFoundError bloquant pour un fichier Yahoo/FRED manquant.
"""
from __future__ import annotations

import csv
import datetime as D
import io
import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Sequence

UA_DEFAULT = {"User-Agent": "Mozilla/5.0 (compatible; APEX/1.0)"}
YAHOO_P1_MAX = -2208988800  # 1900-01-01


def format_date_fr(iso_date: str | None) -> str:
    """Formate 'YYYY-MM-DD' en 'JJ/MM' (ou 'date inconnue' si vide)."""
    if not iso_date:
        return "date inconnue"
    s = str(iso_date).strip()[:10]
    try:
        d = D.date.fromisoformat(s)
        return d.strftime("%d/%m")
    except ValueError:
        return s


def _validate_yahoo_chart(raw: bytes) -> bool:
    try:
        js = json.loads(raw.decode("utf-8"))
        res = (js.get("chart") or {}).get("result") or []
        if not res:
            return False
        ts = res[0].get("timestamp") or []
        return len(ts) > 0
    except Exception:
        return False


def _validate_fred_csv(raw: bytes) -> bool:
    try:
        text = raw.decode("utf-8", errors="replace")
        head = text[:200].lower()
        if "<html" in head or "<!doctype" in head:
            return False
        lines = [ln for ln in text.splitlines() if ln.strip()]
        if len(lines) < 2:
            return False
        hdr = lines[0].upper()
        if "DATE" not in hdr and "OBSERVATION_DATE" not in hdr:
            return False
        reader = csv.reader(io.StringIO(text))
        next(reader, None)
        for row in reader:
            if len(row) >= 2 and row[1].strip() not in ("", "."):
                float(row[1].strip())
                return True
        return False
    except Exception:
        return False


def fetch_with_retry(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    retries: int = 2,
    delays: Sequence[float] = (2.0, 5.0),
    timeout: int = 30,
    validator: Callable[[bytes], bool] | None = None,
    opener: Callable[..., bytes] | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> bytes:
    """Télécharge url avec retries nouvelles tentatives espacées (1 + retries essais)."""
    hdrs = dict(UA_DEFAULT)
    if headers:
        hdrs.update(headers)
    last_err: Exception | None = None
    total_attempts = 1 + max(0, int(retries))
    for attempt in range(total_attempts):
        try:
            if opener is not None:
                data = opener(url, hdrs, timeout)
            else:
                req = urllib.request.Request(url, headers=hdrs)
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    data = resp.read()
            if validator is not None and not validator(data):
                raise ValueError("contenu invalide ou vide")
            return data
        except Exception as exc:
            last_err = exc
            if attempt < total_attempts - 1:
                delay = delays[min(attempt, len(delays) - 1)] if delays else 2.0
                if delay > 0:
                    sleep_fn(delay)
    assert last_err is not None
    raise last_err


def last_date_from_yahoo_bytes(raw: bytes) -> str | None:
    try:
        js = json.loads(raw.decode("utf-8"))
        res = (js.get("chart") or {}).get("result") or []
        if not res:
            return None
        ts = res[0].get("timestamp") or []
        if not ts:
            return None
        return D.datetime.fromtimestamp(int(ts[-1]), D.timezone.utc).date().isoformat()
    except Exception:
        return None


def last_date_from_yahoo_file(path: str | Path) -> str | None:
    try:
        return last_date_from_yahoo_bytes(Path(path).read_bytes())
    except Exception:
        return None


def last_date_from_fred_csv(path: str | Path, col: str | None = None) -> tuple[str | None, float | None]:
    """Retourne (dernière_date_iso, dernière_valeur) d'un CSV FRED valide."""
    try:
        with Path(path).open(newline="", encoding="utf-8") as f:
            r = csv.DictReader(f)
            last_d: str | None = None
            last_v: float | None = None
            for row in r:
                d = (row.get("observation_date") or row.get("DATE") or "").strip()[:10]
                raw_v = row.get(col) if col else None
                if raw_v is None:
                    raw_v = row.get("VALUE")
                if raw_v is None:
                    for k, v in row.items():
                        if k and k.upper() not in ("DATE", "OBSERVATION_DATE"):
                            raw_v = v
                            break
                if not d or raw_v is None or str(raw_v).strip() in ("", "."):
                    continue
                try:
                    v = float(str(raw_v).replace(",", "").strip())
                except ValueError:
                    continue
                if last_d is None or d >= last_d:
                    last_d = d
                    last_v = v
            return last_d, last_v
    except Exception:
        return None, None


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def _filename_variants(filename: str) -> list[str]:
    """Génère les variantes encodée/décodée d'un nom de fichier Yahoo (ex. %5EGSPC <-> ^GSPC)."""
    variants = [filename]
    unq = urllib.parse.unquote(filename)
    if unq not in variants:
        variants.append(unq)
    for pref in ("yahoo_1wk_", "yahoo_1d_", "y_", "w_"):
        if unq.startswith(pref) and unq.endswith(".json"):
            sym = unq[len(pref):-5]
            enc = f"{pref}{urllib.parse.quote(sym, safe='.-=')}.json"
            if enc not in variants:
                variants.append(enc)
            break
    return variants


def fetch_yahoo_or_fallback(
    sym: str,
    cache_paths: Sequence[str | Path],
    *,
    interval: str = "1wk",
    period1: int = YAHOO_P1_MAX,
    retries: int = 2,
    delays: Sequence[float] = (2.0, 5.0),
    timeout: int = 30,
    log_fn: Callable[[str], None] = print,
    opener: Callable[..., bytes] | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict:
    """Télécharge un chart Yahoo avec 2 nouvelles tentatives espacées, sinon repli sur le cache le plus récent."""
    p2 = int(time.time())
    qsym = urllib.parse.quote(sym)
    url = (
        f"https://query2.finance.yahoo.com/v8/finance/chart/{qsym}"
        f"?period1={period1}&period2={p2}&interval={interval}&events=history"
    )
    paths = [Path(p) for p in cache_paths]
    err_msg = None
    try:
        data = fetch_with_retry(
            url,
            retries=retries,
            delays=delays,
            timeout=timeout,
            validator=_validate_yahoo_chart,
            opener=opener,
            sleep_fn=sleep_fn,
        )
        for p in paths:
            _atomic_write_bytes(p, data)
        last_d = last_date_from_yahoo_bytes(data)
        return {
            "ok": True,
            "from_fallback": False,
            "date": last_d,
            "date_fr": format_date_fr(last_d),
            "path": str(paths[0]) if paths else None,
            "bytes": data,
            "warning": None,
        }
    except Exception as exc:
        err_msg = str(exc)

    best_path: Path | None = None
    best_date: str | None = None
    best_bytes: bytes | None = None
    for p in paths:
        if not p.is_file():
            continue
        try:
            raw = p.read_bytes()
        except OSError:
            continue
        if not _validate_yahoo_chart(raw):
            continue
        d = last_date_from_yahoo_bytes(raw)
        if best_path is None or (d and (best_date is None or d > best_date)):
            best_path = p
            best_date = d
            best_bytes = raw

    if best_path is not None and best_bytes is not None:
        if paths and not paths[0].is_file():
            try:
                _atomic_write_bytes(paths[0], best_bytes)
            except OSError:
                pass
        d_fr = format_date_fr(best_date)
        warn = f"AVERTISSEMENT Yahoo ({sym}) indisponible ({err_msg}) : repli sur {sym} au {d_fr} ({best_path})"
        log_fn(warn)
        return {
            "ok": True,
            "from_fallback": True,
            "date": best_date,
            "date_fr": d_fr,
            "path": str(best_path),
            "bytes": best_bytes,
            "warning": warn,
        }

    warn = f"AVERTISSEMENT Yahoo ({sym}) indisponible ({err_msg}) et aucun cache valide trouvé"
    log_fn(warn)
    return {
        "ok": False,
        "from_fallback": True,
        "date": None,
        "date_fr": "date inconnue",
        "path": None,
        "bytes": None,
        "warning": warn,
    }


def fetch_fred_or_fallback(
    series_id: str,
    cache_path: str | Path,
    *,
    label: str | None = None,
    col: str | None = None,
    extra_cache_paths: Sequence[str | Path] = (),
    retries: int = 2,
    delays: Sequence[float] = (2.0, 5.0),
    timeout: int = 30,
    log_fn: Callable[[str], None] = print,
    opener: Callable[..., bytes] | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict:
    """Télécharge un CSV FRED avec 2 nouvelles tentatives espacées, sinon repli sur le dernier CSV valide."""
    lbl = label or series_id
    col_name = col or series_id
    target = Path(cache_path)
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={urllib.parse.quote(series_id)}"
    err_msg = None
    try:
        data = fetch_with_retry(
            url,
            retries=retries,
            delays=delays,
            timeout=timeout,
            validator=_validate_fred_csv,
            opener=opener,
            sleep_fn=sleep_fn,
        )
        _atomic_write_bytes(target, data)
        last_d, last_v = last_date_from_fred_csv(target, col_name)
        return {
            "ok": True,
            "from_fallback": False,
            "date": last_d,
            "date_fr": format_date_fr(last_d),
            "value": last_v,
            "path": str(target),
            "warning": None,
        }
    except Exception as exc:
        err_msg = str(exc)

    candidates = [target] + [Path(p) for p in extra_cache_paths]
    best_path: Path | None = None
    best_date: str | None = None
    best_val: float | None = None
    for p in candidates:
        if not p.is_file():
            continue
        try:
            raw = p.read_bytes()
        except OSError:
            continue
        if not _validate_fred_csv(raw):
            continue
        d, v = last_date_from_fred_csv(p, col_name)
        if d and (best_date is None or d > best_date):
            best_path = p
            best_date = d
            best_val = v

    if best_path is not None:
        if best_path != target and not target.is_file():
            try:
                _atomic_write_bytes(target, best_path.read_bytes())
            except OSError:
                pass
        d_fr = format_date_fr(best_date)
        warn = f"AVERTISSEMENT FRED ({lbl}) indisponible ({err_msg}) : repli sur {lbl} au {d_fr} ({best_path})"
        log_fn(warn)
        return {
            "ok": True,
            "from_fallback": True,
            "date": best_date,
            "date_fr": d_fr,
            "value": best_val,
            "path": str(best_path),
            "warning": warn,
        }

    warn = f"AVERTISSEMENT FRED ({lbl}) indisponible ({err_msg}) et aucun cache valide trouvé"
    log_fn(warn)
    return {
        "ok": False,
        "from_fallback": True,
        "date": None,
        "date_fr": "date inconnue",
        "value": None,
        "path": None,
        "warning": warn,
    }


def resolve_yahoo_weekly_path(
    data_root: str | Path,
    subdir: str,
    filename: str,
    *,
    allow_fetch: bool = True,
    log_fn: Callable[[str], None] = print,
    opener: Callable[..., bytes] | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> tuple[Path | None, str | None]:
    """Résout un fichier Yahoo hebdo sans jamais lever FileNotFoundError."""
    root = Path(data_root)
    primary_dir = root / subdir
    variants = _filename_variants(filename)

    for v in variants:
        cand = primary_dir / v
        if cand.is_file():
            try:
                if _validate_yahoo_chart(cand.read_bytes()):
                    if cand.name != filename:
                        d_fr = format_date_fr(last_date_from_yahoo_file(cand))
                        warn = f"AVERTISSEMENT {filename} absent dans {subdir}/ : variante {cand.name} utilisée (au {d_fr})"
                        log_fn(warn)
                        return cand, warn
                    return cand, None
            except OSError:
                pass

    fallback_dirs = [
        "secteurs", "actions", "energie", "crypto", "fx", "liquidites", "pays", "obligations", "yahoo_cache",
    ]
    unq = urllib.parse.unquote(filename)
    sym = unq[:-5] if unq.endswith(".json") else unq
    for pref in ("yahoo_1wk_", "y_", "w_"):
        if sym.startswith(pref):
            sym = sym[len(pref):]
            break

    best_cand: Path | None = None
    best_date: str | None = None
    for dname in fallback_dirs:
        if dname == subdir:
            continue
        ddir = root / dname
        if not ddir.is_dir():
            continue
        extra_names = list(variants)
        if dname == "obligations":
            extra_names.extend([f"w_{sym}.json", f"w_{urllib.parse.quote(sym, safe='.-=')}.json"])
        elif dname == "yahoo_cache":
            extra_names.extend([f"{sym}.json", f"{urllib.parse.quote(sym, safe='.-=')}.json"])
        for v in extra_names:
            cand = ddir / v
            if cand.is_file():
                try:
                    raw = cand.read_bytes()
                except OSError:
                    continue
                if not _validate_yahoo_chart(raw):
                    continue
                dt = last_date_from_yahoo_bytes(raw)
                if best_cand is None or (dt and (best_date is None or dt > best_date)):
                    best_cand = cand
                    best_date = dt

    if best_cand is not None:
        target = primary_dir / filename
        try:
            _atomic_write_bytes(target, best_cand.read_bytes())
        except OSError:
            target = best_cand
        d_fr = format_date_fr(best_date)
        warn = f"AVERTISSEMENT {subdir}/{filename} absent : repli sur {best_cand.relative_to(root)} ({sym} au {d_fr})"
        log_fn(warn)
        return target, warn

    if allow_fetch and sym:
        target = primary_dir / filename
        res = fetch_yahoo_or_fallback(
            sym,
            [target],
            interval="1wk",
            retries=2,
            delays=(2.0, 5.0),
            log_fn=log_fn,
            opener=opener,
            sleep_fn=sleep_fn,
        )
        if res["ok"] and res["path"]:
            return Path(res["path"]), res["warning"]
        return None, res["warning"]

    warn = f"AVERTISSEMENT {subdir}/{filename} introuvable (aucun cache de secours)"
    log_fn(warn)
    return None, warn
