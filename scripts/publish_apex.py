#!/usr/bin/env python3
"""Script unique de publication APEX en mode code (Pilier 3 · MODULE-APEX-FIABILITE-v2026-12-20-a).

Enchaîne dans un seul run reproductible :
  1. Verrou anti-doublon (/tmp/apex_publish.lock) ;
  2. Rafraîchissement des sources externes (Yahoo ^GSPC, FRED WTI) avec 2 nouvelles
     tentatives espacées + repli cache daté (Pilier 4) ;
  3. Recalcul & génération du site (recalcul_complet.sh ou mode --fast / --skip-recalcul) ;
  4. Tests (confidentialité publique bloquante + 0 nouvelle régression par rapport au socle) ;
  5. Garde-fou de fraîcheur bloquant avant push (marge CFD, ^GSPC, WTI · Pilier 5) ;
  6. Commit + pull --rebase + push (JAMAIS --force), ignoré en mode --dry-run.

Écrit un journal dans /workspace/invest/recalcul_logs/publish_YYYYMMDD-HHMMSS.log
dont la DERNIÈRE LIGNE est exactement :
  - « OK — publication autorisée » (mode réel)
  - « OK — dry-run réussi » (mode --dry-run)
  - « BLOQUÉ : <raison exacte> » (en cas d'échec ou de donnée périmée)
"""
from __future__ import annotations

import argparse
import datetime as D
import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
ROOT = Path(os.environ.get("APEX_ROOT") or Path(__file__).resolve().parents[1]).resolve()
LOG_DIR = Path(os.environ.get("APEX_LOG_DIR") or (ROOT.parent / "recalcul_logs"))
BASELINE_KNOWN_FAILS = 37


class TeeLogger:
    def __init__(self, log_path: Path):
        log_path.parent.mkdir(parents=True, exist_ok=True)
        self.path = log_path
        self._fp = log_path.open("w", encoding="utf-8", buffering=1)

    def log(self, msg: str) -> None:
        print(msg, flush=True)
        self._fp.write(msg + "\n")
        self._fp.flush()

    def close(self) -> None:
        self._fp.close()


def _run(cmd: list[str], cwd: Path, logger: TeeLogger, env: dict[str, str] | None = None, capture: bool = False) -> subprocess.CompletedProcess:
    logger.log(f"$ {' '.join(cmd)}")
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if not capture and proc.stdout:
        for line in proc.stdout.splitlines():
            logger.log(line)
    return proc


def _collect_pytest_failures(root: Path, logger: TeeLogger, env: dict[str, str]) -> set[str]:
    proc = _run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
        cwd=root,
        logger=logger,
        env=env,
        capture=True,
    )
    fails: set[str] = set()
    for line in (proc.stdout or "").splitlines():
        if line.startswith("FAILED "):
            fails.add(line.split(" - ", 1)[0].strip())
    summary = (proc.stdout or "").strip().splitlines()[-1] if (proc.stdout or "").strip() else ""
    logger.log(f"pytest résumé : {summary} ({len(fails)} échecs)")
    return fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Publication unique APEX en mode code")
    ap.add_argument("--dry-run", action="store_true", help="Exécute tout sauf commit et git push")
    ap.add_argument("--sans-fetch", action="store_true", help="Ne retélécharge pas les séries Yahoo/FRED")
    ap.add_argument("--forcer-fetch", action="store_true", help="Force le rafraîchissement des bougies hebdo Yahoo")
    ap.add_argument("--fast", action="store_true", help="Reconstruit uniquement secteurs, rotation et site (build.py)")
    ap.add_argument("--skip-recalcul", action="store_true", help="Saute le recalcul (tests + garde-fou + push uniquement)")
    ap.add_argument("--commit-message", default="", help="Message de commit personnalisé")
    args = ap.parse_args(argv)

    t0 = time.monotonic()
    now = D.datetime.now(PARIS)
    log_path = LOG_DIR / f"publish_{now.strftime('%Y%m%d-%H%M%S')}.log"
    logger = TeeLogger(log_path)

    lock_fp = open("/tmp/apex_publish.lock", "w")
    try:
        fcntl.flock(lock_fp.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        logger.log("BLOQUÉ : une publication APEX tourne déjà")
        logger.close()
        return 75

    env = os.environ.copy()
    env["APEX_ROOT"] = str(ROOT)
    env["PYTHONPATH"] = f"{ROOT}:{ROOT / 'src'}:{env.get('PYTHONPATH', '')}"
    env["TZ"] = "Europe/Paris"

    def finish(final_line: str, rc: int) -> int:
        elapsed = time.monotonic() - t0
        logger.log(f"Durée : {elapsed:.1f} s · Journal : {log_path}")
        logger.log(final_line)
        logger.close()
        lock_fp.close()
        return rc

    try:
        mode = "DRY-RUN" if args.dry_run else "PUBLICATION"
        logger.log(f"==== {now.isoformat()} APEX {mode} (APEX_ROOT={ROOT}) ====")

        # 1. Socle de tests AVANT recalcul
        logger.log("---- 1. Socle de tests avant recalcul ----")
        base_fails = _collect_pytest_failures(ROOT, logger, env)

        # 2. Recalcul / génération
        if not args.skip_recalcul:
            if args.fast:
                logger.log("---- 2. Recalcul rapide (rotation + build.py) ----")
                rot_cmd = [sys.executable, "-u", str(ROOT / "src" / "build_rotation.py")]
                if not args.sans_fetch:
                    rot_cmd.append("--refresh")
                for cmd in (
                    rot_cmd,
                    [sys.executable, "-u", str(ROOT / "src" / "build.py")],
                ):
                    p = _run(cmd, cwd=ROOT / "src", logger=logger, env=env)
                    if p.returncode != 0:
                        return finish(f"BLOQUÉ : échec étape {Path(cmd[2]).name} (rc={p.returncode})", 1)
            else:
                logger.log("---- 2. Recalcul complet (src/recalcul_complet.sh) ----")
                # Rafraîchir WTI/SPX avec secours avant le recalcul complet si fetch actif
                if not args.sans_fetch:
                    p_rot = _run(
                        [sys.executable, "-u", str(ROOT / "src" / "build_rotation.py"), "--refresh"],
                        cwd=ROOT / "src",
                        logger=logger,
                        env=env,
                    )
                    if p_rot.returncode != 0:
                        logger.log("AVERTISSEMENT : refresh rotation rc!=0, poursuite sur cache")
                rc_cmd = ["bash", str(ROOT / "src" / "recalcul_complet.sh")]
                if args.sans_fetch:
                    rc_cmd.append("--sans-fetch")
                elif args.forcer_fetch:
                    rc_cmd.append("--forcer-fetch")
                p = _run(rc_cmd, cwd=ROOT, logger=logger, env=env)
                if p.returncode != 0:
                    return finish(f"BLOQUÉ : échec recalcul_complet.sh (rc={p.returncode})", p.returncode)

        # 3. Tests : confidentialité bloquante + 0 nouvelle régression
        logger.log("---- 3. Tests confidentialité et non-régression ----")
        p_conf = _run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_confidentialite_publique.py"],
            cwd=ROOT,
            logger=logger,
            env=env,
        )
        if p_conf.returncode != 0:
            return finish("BLOQUÉ : échec test_confidentialite_publique.py", 1)

        after_fails = _collect_pytest_failures(ROOT, logger, env)
        new_fails = sorted(after_fails - base_fails)
        if new_fails:
            logger.log(f"Nouvelles régressions ({len(new_fails)}) :")
            for nf in new_fails:
                logger.log(f"  - {nf}")
            return finish(f"BLOQUÉ : {len(new_fails)} nouvelle(s) régression(s) de test", 3)
        logger.log(f"Tests OK : 0 nouvelle régression ({len(after_fails)} échecs préexistants)")

        # 4. Garde-fou de fraîcheur bloquant avant push (marge CFD, ^GSPC, WTI)
        logger.log("---- 4. Garde-fou de fraîcheur (marge CFD, ^GSPC, WTI) ----")
        gf_cmd = [sys.executable, "-u", str(ROOT / "scripts" / "garde_fou_fraicheur.py"), "--root", str(ROOT), "--auto-sync"]
        p_gf = _run(gf_cmd, cwd=ROOT, logger=logger, env=env)
        if p_gf.returncode != 0:
            blk = next((ln for ln in reversed((p_gf.stdout or "").splitlines()) if ln.startswith("BLOQUÉ :")), "BLOQUÉ : garde-fou fraîcheur en échec")
            return finish(blk, 2)

        # 5. Publication Git (jamais --force)
        if args.dry_run:
            logger.log("---- 5. Mode --dry-run : aucun commit ni git push effectué ----")
            return finish("OK — dry-run réussi", 0)

        logger.log("---- 5. Commit + rebase + push (sans --force) ----")
        _run(
            ["git", "add", "-u", "data", "config", "src", "scripts", "tests", "index.html",
             "positions.json", "positions_revolut.json", "positions_revolutx.json"],
            cwd=ROOT,
            logger=logger,
            env=env,
        )
        p_diff = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=str(ROOT))
        if p_diff.returncode == 0:
            logger.log("Aucune modification à commiter.")
            return finish("OK — publication autorisée", 0)

        msg = args.commit_message or f"APEX · publication script unique ({D.datetime.now(PARIS).strftime('%d/%m/%Y %H:%M')} Europe/Paris)"
        p_cm = _run(["git", "commit", "-q", "-m", msg], cwd=ROOT, logger=logger, env=env)
        if p_cm.returncode != 0:
            return finish("BLOQUÉ : échec git commit", 1)

        p_rb = _run(["git", "pull", "--rebase", "-q", "origin", "main"], cwd=ROOT, logger=logger, env=env)
        if p_rb.returncode != 0:
            return finish("BLOQUÉ : échec git pull --rebase origin main", 1)

        # JAMAIS --force
        p_ps = _run(["git", "push", "-q", "origin", "HEAD:main"], cwd=ROOT, logger=logger, env=env)
        if p_ps.returncode != 0:
            return finish("BLOQUÉ : échec git push origin HEAD:main", 1)

        try:
            ver = json.loads((ROOT / "data" / "build-version.json").read_text(encoding="utf-8")).get("version", "")
        except Exception:
            ver = ""
        logger.log(f"Site publié : https://trouveemmanuel67-eng.github.io/ophir/?v={ver}")
        return finish("OK — publication autorisée", 0)

    except Exception as exc:
        return finish(f"BLOQUÉ : exception inattendue ({exc})", 1)


if __name__ == "__main__":
    raise SystemExit(main())
