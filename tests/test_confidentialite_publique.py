"""Garde-fou de confidentialité : le site publié ne contient ni IBAN, ni identité de la famille,
ni numéro de compte courtier, ni revenus du foyer.

Les noms sont comparés par empreinte SHA-256 (aucune donnée personnelle en clair dans le dépôt).
"""
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT_EXT = {".py", ".js", ".json", ".html", ".md", ".csv", ".txt", ".sh"}
INTERDITS = {
    "bf9b5951c550f519c08a4515282f5dc69e0a9e55152d5d316570436b9fa101dc",
    "7d5d4b1ff4305a25b6910f30e300ccaec1876cd8b0659d3a2f2aaece3669f3b2",
    "648aa6cc5f157873b31f0e51a73a57a72eba4552d6cbb8e64f7bd45ac7f2de73",
    "9cef9d7cf7c1ecb9b2baea9221bdb4dd43e7ea52c917a0fd6f7031547c9535ca",
    "ff92b6834bee0b1ae2936af597d07f921c58191df9df121d1627fac05a4d3091",
}
IBAN = re.compile(r"\b(?:[A-Z]{2}\d{2}(?:[ \u00a0]?[0-9A-Z]{4}){3,7}(?:[ \u00a0]?[0-9A-Z]{1,4})?|(?:FR|LT|DE|GB|BE|ES|IT|NL|CH|LU|IE|PT)\d{2}[0-9A-Z]{11,30})\b")
COMPTE_COURTIER = re.compile(r"(?:XTB|courtier|compte)[^\n\"]{0,30}(?<![\d.,])5\d{7}(?![\d]|[.,]\d)", re.I)
CLES_REVENUS = re.compile(r"^(iban|bic|adresse|revenus.*|salaire.*|france_travail.*|reste_.*|capacite_.*)$")
TOKEN = re.compile(r"[A-Za-zÀ-ÿ0-9]+")


def _fichiers():
    sortie = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    for f in sortie:
        p = ROOT / f
        if f and p.suffix in TEXT_EXT and p.is_file():
            yield f, p.read_text(encoding="utf-8", errors="ignore")


def test_aucun_iban_ni_nom_ni_compte_courtier_dans_les_fichiers_publies():
    fautes = []
    for f, txt in _fichiers():
        if IBAN.search(txt):
            fautes.append(f + " : IBAN")
        if COMPTE_COURTIER.search(txt):
            fautes.append(f + " : numéro de compte courtier")
        for tok in set(TOKEN.findall(txt)):
            if hashlib.sha256(tok.lower().encode()).hexdigest() in INTERDITS:
                fautes.append(f + " : identité ou adresse")
                break
    assert not fautes, fautes


def _cles(o, trouvees):
    if isinstance(o, dict):
        for k, v in o.items():
            if CLES_REVENUS.match(k):
                trouvees.append(k)
            _cles(v, trouvees)
    elif isinstance(o, list):
        for v in o:
            _cles(v, trouvees)


def test_aucune_donnee_de_revenus_du_foyer_dans_les_budgets_publies():
    docs = {}
    for f in sorted((ROOT / "data" / "budget").glob("*.json")):
        docs[f.name] = json.loads(f.read_text(encoding="utf-8"))
    for nom in ("positions.json", "positions_revolut.json"):
        docs[nom] = json.loads((ROOT / "data" / nom).read_text(encoding="utf-8")).get("budget", {})
    for nom, d in docs.items():
        trouvees = []
        _cles(d, trouvees)
        assert not trouvees, (nom, sorted(set(trouvees)))
