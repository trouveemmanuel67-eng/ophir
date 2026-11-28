"""Onglet Scénarios : données sourcées, branché dans le template et le build."""
import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
D = json.loads((ROOT / "data" / "scenarios.json").read_text(encoding="utf-8"))
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")


def _ids(th):
    out = set()
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "s" and isinstance(v, list):
                    out.update(v)
                else:
                    walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(th)
    return out


def test_theme_actif_et_themes_a_venir():
    ids = [t["id"] for t in D["themes"]]
    assert ids[0] == "devaluation" and len(ids) >= 6
    assert all(t.get("statut") == "bientôt" for t in D["themes"][1:])


def test_chaque_source_citee_existe():
    th = D["themes"][0]
    assert _ids(th) <= {int(k) for k in D["sources"]}
    assert all(v["u"].startswith("https://") for v in D["sources"].values())


def test_contenu_minimal_et_jauge():
    th = D["themes"][0]
    assert 4 <= len(th["signaux"]) <= 6 and len(th["cles"]) >= 8
    g = th["jauge"]
    assert g["score"] == sum(c["pts"] for c in g["criteres"]) and g["max"] == 2 * len(g["criteres"])
    assert th["non_trouve"]


def test_chaque_chiffre_cle_est_source():
    for k in D["themes"][0]["cles"]:
        assert k["s"], k["l"]


def test_aucune_mention_interdite():
    assert not re.search(r"xrp|ripple", json.dumps(D, ensure_ascii=False), re.I)


def test_onglet_branche():
    assert "id:'scenarios',label:'Scénarios'" in TPL and 'id="dataScenarios"' in TPL
    assert "/*__SCENARIOS_JS__*/" in TPL and "__DATA_SCENARIOS__" in TPL
    b = (ROOT / "src" / "build.py").read_text(encoding="utf-8")
    assert "__DATA_SCENARIOS__" in b and "scenarios.js" in b
