"""Correspondance ticker → sous-jacent (métaux, cryptos, ETC/ETF mono-sous-jacent).

Utilisé par le build de Meilleures entrées et de Meilleurs SHORT : une position
déjà détenue sur un sous-jacent exclut toutes les formes du même actif
(spot, CFD, ETC, ETF, ETP). Les minières, les sociétés de redevances et les
ETF indiciels larges ne sont pas traités comme des doublons.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import paths

_CACHE = None
_EXCHANGE_SFX = (".L", ".DE", ".AS", ".PA", ".UK", ".LON", ".US")
_POS_SFX = ("-CFD", "-RSU")


def _load():
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    p = paths.root() / "config" / "sous_jacents.json"
    doc = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"groupes": []}
    index = {}
    groups = {}
    for g in doc.get("groupes") or []:
        gid = g.get("id")
        if not gid:
            continue
        keys = set()
        for t in g.get("tickers") or []:
            for k in _expand_one(t):
                keys.add(k)
                index[k] = gid
        groups[gid] = keys
    _CACHE = {"doc": doc, "index": index, "groups": groups}
    return _CACHE


def reload():
    """Pour les tests qui réécrivent la table."""
    global _CACHE
    _CACHE = None
    return _load()


def _expand_one(s):
    u = str(s or "").strip()
    if not u or u.upper() in {"PEA", "CASH", "CASH-PERS", "CASH-XTB"}:
        return []
    out = [u, u.upper()]
    bare = u.split(":")[-1] if ":" in u else u
    out.extend([bare, bare.upper()])
    bu = bare.upper()
    for sfx in _POS_SFX:
        if bu.endswith(sfx):
            bu = bu[: -len(sfx)]
            out.extend([bu, bu.lower()])
            break
    for sfx in _EXCHANGE_SFX:
        if bu.endswith(sfx):
            core = bu[: -len(sfx)]
            out.extend([core, core.lower()])
            break
    # dédoublonner en conservant l'ordre
    seen, uniq = set(), []
    for k in out:
        if k and k not in seen:
            seen.add(k)
            uniq.append(k)
    return uniq


def tokens(*symbols):
    """Toutes les clés comparables (alias du groupe inclus) pour un ou plusieurs symboles."""
    data = _load()
    out, seen = [], set()
    gids = set()
    base = []
    for s in symbols:
        for k in _expand_one(s):
            base.append(k)
            if k in data["index"]:
                gids.add(data["index"][k])
    for gid in gids:
        base.extend(sorted(data["groups"][gid]))
    for k in base:
        if k not in seen:
            seen.add(k)
            out.append(k)
    return out


def underlying_id(*symbols):
    """Identifiant de sous-jacent : id de groupe (or, btc…) ou ticker nu pour une action."""
    data = _load()
    for s in symbols:
        for k in _expand_one(s):
            if k in data["index"]:
                return data["index"][k]
    for s in symbols:
        parts = _expand_one(s)
        if parts:
            # ticker nu sans suffixe bourse / CFD
            u = parts[-1] if parts else None
            # préférer la forme courte sans point d'échange
            for k in parts:
                ku = k.upper()
                if ":" not in k and "." not in ku and not ku.endswith("-USD") and ku not in {"PEA"}:
                    return ku
            return parts[0].upper()
    return None


def add_position_keys(held, pos):
    """Ajoute au set `held` toutes les clés d'une ligne de position active."""
    if not pos or not isinstance(pos, dict):
        return
    st = str(pos.get("statut") or "active").lower()
    if st in ("solde", "sold", "ferme", "closed", "annule"):
        return
    for s in (
        pos.get("fiche_tv"),
        pos.get("tv_note"),
        pos.get("tv"),
        pos.get("ticker"),
        pos.get("yahoo"),
        pos.get("sym"),
        pos.get("sous_jacent"),
    ):
        if not s or str(s).strip() in ("PEA", "pas de note"):
            continue
        for k in tokens(s):
            held.add(k)


def is_held(symbols, held):
    if not held:
        return False
    for s in symbols:
        if not s:
            continue
        for k in tokens(s):
            if k in held:
                return True
    return False


def groupes():
    return (_load()["doc"].get("groupes") or [])
