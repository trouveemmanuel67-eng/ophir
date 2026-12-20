"""Tests unitaires du module MODULE-APEX-FIABILITE-v2026-12-20-a (Piliers 3, 4 et 5)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import sources_secours as SS
import garde_fou_fraicheur as GF


def _make_yahoo_bytes(ts_iso: str = "2026-12-18", close: float = 6900.0) -> bytes:
    import datetime as D
    ts = int(D.datetime.fromisoformat(ts_iso + "T21:00:00+00:00").timestamp())
    payload = {
        "chart": {
            "result": [{
                "meta": {"symbol": "^GSPC", "exchangeTimezoneName": "America/New_York"},
                "timestamp": [ts],
                "indicators": {"quote": [{"open": [close], "high": [close], "low": [close], "close": [close], "volume": [1000]}]},
            }],
            "error": None,
        }
    }
    return json.dumps(payload).encode("utf-8")


def test_yahoo_retry_2_fois_puis_repli_cache_date(tmp_path):
    cache = tmp_path / "yahoo_1wk_%5EGSPC.json"
    cache.write_bytes(_make_yahoo_bytes("2026-12-18", 6893.46))

    calls = []
    sleeps = []
    logs = []

    def failing_opener(url, hdrs, timeout):
        calls.append(url)
        raise OSError("HTTP 503 Service Unavailable")

    res = SS.fetch_yahoo_or_fallback(
        "^GSPC",
        [cache],
        retries=2,
        delays=(2.0, 5.0),
        log_fn=logs.append,
        opener=failing_opener,
        sleep_fn=sleeps.append,
    )
    assert len(calls) == 3  # 1 essai initial + 2 nouvelles tentatives
    assert sleeps == [2.0, 5.0]
    assert res["ok"] is True
    assert res["from_fallback"] is True
    assert res["date"] == "2026-12-18"
    assert res["date_fr"] == "18/12"
    assert any("18/12" in m for m in logs)


def test_fred_retry_2_fois_rejet_403_html_et_repli_wti_au_15_12(tmp_path):
    csv_path = tmp_path / "fred_DCOILWTICO.csv"
    csv_path.write_text("observation_date,DCOILWTICO\n2026-12-14,76.50\n2026-12-15,77.73\n", encoding="utf-8")

    calls = []
    sleeps = []
    logs = []

    def html_403_opener(url, hdrs, timeout):
        calls.append(url)
        return b"<!DOCTYPE html><html><body>403 Forbidden</body></html>"

    res = SS.fetch_fred_or_fallback(
        "DCOILWTICO",
        csv_path,
        label="WTI",
        col="DCOILWTICO",
        retries=2,
        delays=(2.0, 5.0),
        log_fn=logs.append,
        opener=html_403_opener,
        sleep_fn=sleeps.append,
    )
    assert len(calls) == 3
    assert sleeps == [2.0, 5.0]
    assert res["ok"] is True
    assert res["from_fallback"] is True
    assert res["date"] == "2026-12-15"
    assert res["date_fr"] == "15/12"
    assert res["value"] == 77.73
    assert any("WTI au 15/12" in m for m in logs)


def test_resolve_yahoo_weekly_sans_file_not_found(tmp_path):
    # Cas 1 : %5EGSPC absent dans secteurs/, présent dans actions/
    (tmp_path / "secteurs").mkdir()
    (tmp_path / "actions").mkdir()
    (tmp_path / "actions" / "yahoo_1wk_^GSPC.json").write_bytes(_make_yahoo_bytes("2026-12-18"))
    logs = []
    p, warn = SS.resolve_yahoo_weekly_path(
        tmp_path, "secteurs", "yahoo_1wk_%5EGSPC.json", allow_fetch=False, log_fn=logs.append
    )
    assert p is not None and p.is_file()
    assert warn is not None and "18/12" in warn

    # Cas 2 : fichier totalement absent partout et réseau HS -> retourne (None, warn), jamais FileNotFoundError
    p2, warn2 = SS.resolve_yahoo_weekly_path(
        tmp_path, "secteurs", "yahoo_1wk_INCONNU.json", allow_fetch=False, log_fn=logs.append
    )
    assert p2 is None
    assert warn2 is not None


def test_garde_fou_bloque_marge_perimee_89_vs_104_4(tmp_path):
    data_dir = tmp_path / "data"
    (data_dir / "secteurs").mkdir(parents=True)
    (data_dir / "rotation").mkdir(parents=True)
    box_revolut = tmp_path / "box_revolut"
    box_revolut.mkdir()

    # Donnée publiée : 89 % du 18/12
    (data_dir / "exposition_cfd.json").write_text(json.dumps({
        "lignes": [{"date": "2026-12-18", "niveau_marge_pct": 88.6}]
    }), encoding="utf-8")
    # Relevé plus récent sur le box : 104,4 % du 20/12
    (box_revolut / "dernier_releve_cfd.json").write_text(json.dumps({
        "date": "2026-12-20", "valeur_compte_cfd_usd": 3498.37, "marge_reservee_usd": 3351.02
    }), encoding="utf-8")

    # ^GSPC et WTI à jour
    (data_dir / "secteurs" / "yahoo_1wk_%5EGSPC.json").write_bytes(_make_yahoo_bytes("2026-12-18"))
    (data_dir / "rotation" / "spx_daily.csv").write_text("date,close\n2026-12-18,7301.33\n", encoding="utf-8")
    (data_dir / "rotation" / "fred_DCOILWTICO.csv").write_text("observation_date,DCOILWTICO\n2026-12-15,77.73\n", encoding="utf-8")
    (data_dir / "rotation.json").write_text(json.dumps({
        "historique": {"spx_dernier": "2026-12-18", "wti_daily_dernier": "2026-12-15"},
        "provisoire": {"date": "2026-12-15", "wti": 77.73},
    }), encoding="utf-8")

    res = GF.run_all_checks(root=tmp_path, box_dirs=[data_dir, data_dir / "rotation", box_revolut])
    assert res["ok"] is False
    assert res["marge"]["ok"] is False
    assert "marge périmée" in res["marge"]["reason"]
    assert "104.4" in res["marge"]["reason"]
    assert res["gspc"]["ok"] is True
    assert res["wti"]["ok"] is True


def test_garde_fou_bloque_gspc_et_wti_perimes(tmp_path):
    data_dir = tmp_path / "data"
    (data_dir / "secteurs").mkdir(parents=True)
    (data_dir / "rotation").mkdir(parents=True)

    (data_dir / "exposition_cfd.json").write_text(json.dumps({
        "lignes": [{"date": "2026-12-20", "niveau_marge_pct": 104.4}]
    }), encoding="utf-8")
    (data_dir / "secteurs" / "yahoo_1wk_%5EGSPC.json").write_bytes(_make_yahoo_bytes("2026-12-18"))
    # CSV sur le box plus récents que rotation.json
    (data_dir / "rotation" / "spx_daily.csv").write_text("date,close\n2026-12-19,7310.00\n", encoding="utf-8")
    (data_dir / "rotation" / "fred_DCOILWTICO.csv").write_text("observation_date,DCOILWTICO\n2026-12-18,78.10\n", encoding="utf-8")
    (data_dir / "rotation.json").write_text(json.dumps({
        "historique": {"spx_dernier": "2026-12-15", "wti_daily_dernier": "2026-12-15"},
        "provisoire": {"date": "2026-12-15", "wti": 77.73},
    }), encoding="utf-8")

    res = GF.run_all_checks(root=tmp_path, box_dirs=[data_dir, data_dir / "rotation"])
    assert res["ok"] is False
    assert res["marge"]["ok"] is True
    assert res["gspc"]["ok"] is False and "^GSPC périmé" in res["gspc"]["reason"]
    assert res["wti"]["ok"] is False and "WTI périmé" in res["wti"]["reason"]


def test_publish_apex_jamais_de_force_push():
    src = (ROOT / "scripts" / "publish_apex.py").read_text(encoding="utf-8")
    push_lines = [ln for ln in src.splitlines() if '"push"' in ln or "'push'" in ln]
    assert push_lines, "commande git push introuvable"
    for ln in push_lines:
        assert "--force" not in ln and '"-f"' not in ln and "'-f'" not in ln
