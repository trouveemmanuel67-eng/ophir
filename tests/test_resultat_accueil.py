"""Ligne d'accueil : Résultat mois et Résultat année (25/12/2026)."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "src" / "accueil.js").read_text(encoding="utf-8")


def _hero() -> str:
    start = JS.index("function homeHeroHTML(P,cards){")
    end = JS.index("\nfunction ", start + 1)
    return JS[start:end]


def test_hero_affiche_resultat_mois_et_annee():
    hero = _hero()
    assert "Résultat mois" in hero
    assert "Résultat année" in hero
    assert ">Latent<" not in hero
    assert "home-sum-res" in hero


def test_resultat_signe_et_couleur():
    bloc = JS[JS.index("function homeResultatTxt"):JS.index("function homeResultatDate")]
    assert "'up'" in bloc and "'down'" in bloc
    assert "€" in bloc


def _copie(tmp_path: Path) -> Path:
    dst = tmp_path / "site"
    (dst / "data").mkdir(parents=True)
    (dst / "scripts").mkdir()
    for f in ("data/positions.json", "data/resultat_patrimoine.json", "scripts/resultat_patrimoine.py"):
        shutil.copy(ROOT / f, dst / f)
    return dst


def _run(dst: Path):
    subprocess.run([sys.executable, str(dst / "scripts" / "resultat_patrimoine.py")], check=True, capture_output=True)
    return json.loads((dst / "data" / "positions.json").read_text(encoding="utf-8"))["totaux"]["resultat"]


def test_sans_point_de_depart_le_resultat_reste_vide(tmp_path):
    dst = _copie(tmp_path)
    r = _run(dst)
    assert r["mois"]["eur"] is None
    assert r["annee"]["eur"] is None


def test_calcul_corrige_des_flux(tmp_path):
    dst = _copie(tmp_path)
    h = json.loads((dst / "data" / "resultat_patrimoine.json").read_text(encoding="utf-8"))
    h["instantanes"] = [
        {"date": "2026-11-30T22:00:00+01:00", "patrimoine_usd": 33000.0, "patrimoine_eur": 30000.0, "convention": "valeur_nette_cfd", "complet": True, "source": "test"},
        {"date": "2026-12-20T18:00:00+01:00", "patrimoine_usd": 34500.0, "patrimoine_eur": 31500.0, "convention": "valeur_nette_cfd", "complet": True, "source": "test"},
    ]
    # Sans flux déclarés complets : rien n'est affiché.
    (dst / "data" / "resultat_patrimoine.json").write_text(json.dumps(h, ensure_ascii=False), encoding="utf-8")
    pos = json.loads((dst / "data" / "positions.json").read_text(encoding="utf-8"))
    pos["releve"] = "2026-12-20T18:00:00+01:00"
    (dst / "data" / "positions.json").write_text(json.dumps(pos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    r = _run(dst)
    assert r["mois"]["eur"] is None

    h["flux_externes"] = [{"date": "2026-12-10", "sens": "depot", "montant_eur": 500.0}]
    h["flux_complets"] = [{"du": "2026-11-30", "au": "2026-12-31"}]
    (dst / "data" / "resultat_patrimoine.json").write_text(json.dumps(h, ensure_ascii=False), encoding="utf-8")
    r = _run(dst)
    # 31 500 − 30 000 − 500 = +1 000 €
    assert r["mois"]["eur"] == 1000.0
    # Pas de point avant le 1er janvier : l'année reste vide.
    assert r["annee"]["eur"] is None
