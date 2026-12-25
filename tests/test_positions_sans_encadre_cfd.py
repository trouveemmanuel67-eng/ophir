"""t672u : l'encadré rouge d'alerte CFD n'est plus affiché dans Mes positions.
Addendum 01/12 : encart neutre exposition / solde du compte, pas une alerte rouge.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "src" / "positions.js").read_text(encoding="utf-8")
CSS = (ROOT / "src" / "template.html").read_text(encoding="utf-8")


def test_pos_cfd_alert_html_encart_neutre():
    m = re.search(r"function posCfdAlertHTML\(\)\{", JS)
    assert m, "function posCfdAlertHTML manquante"
    # Corps jusqu'à la fonction suivante
    rest = JS[m.start():]
    end = rest.find("\nfunction ", 1)
    body = rest if end < 0 else rest[:end]
    assert "pos-cfd-alert" not in body
    assert "afficher_encadre" not in body
    assert "pos-cfd-expo" in body
    assert "${posCfdAlertHTML()}" not in JS
    # Plus d'encadré rouge : l'encart est rendu dans le bandeau du total
    assert "pos-cfd-expo" in CSS
    assert ".pos-cfd-alert{" not in CSS
    assert ".pos-cfd-alert {" not in CSS


def test_css_encadre_rouge_retire():
    assert ".pos-cfd-alert{" not in CSS
    assert ".pos-cfd-alert {" not in CSS
    # L'encart Frais CFD n'est pas touché (le JS ne le rend plus, le style peut rester).
    assert ".pos-frais-cfd{" in CSS
    assert ".pos-cfd-expo{" in CSS
