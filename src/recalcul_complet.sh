#!/bin/bash
# Recalcul complet APEX après la clôture US (routine quotidienne 22 h 30, Europe/Paris).
#
# Une seule commande, idempotente :
#   1. rafraîchit les bougies hebdo Yahoo seulement si le cache n'a pas encore la dernière
#      séance US close (sinon rien n'est retéléchargé) ;
#   2. reconstruit tous les onglets (secteurs, pays, énergie, métaux, obligations, crypto, devises…) ;
#   3. recalcule les notes Actions /250 (build_apex_achat_v2_world.py), puis remet toutes les
#      classes hors actions sur l'échelle unique −50..250 (build_long250.py : 1 seul ETC par métal,
#      énergie /250, obligations notées) et applique les retraits du site (harmonise250.py :
#      PHAG, PHPT, IFRB… via config/retraits_site.json) ;
#   4. applique H, sentiment de secteur, MM40 hebdo et Fusion V2 / ATR (scripts idempotents), puis les notes /10 ;
#   5. Meilleurs SHORT (univers forcé à neuf, plus de cache périmé) et Meilleures entrées ;
#   6. data/maj.json (bandeau « Mise à jour ») puis build du site, tests (confidentialité bloquante) et, avec --publier, commit + rebase + push.
#
# Usage : src/recalcul_complet.sh [--publier] [--sans-fetch] [--forcer-fetch]
set -uo pipefail
: "${APEX_ROOT:=$(cd "$(dirname "$0")/.." && pwd)}"
export APEX_ROOT
export PYTHONPATH="$APEX_ROOT:$APEX_ROOT/src:${PYTHONPATH:-}"
export TZ=Europe/Paris
PUBLIER=0; FETCH=auto
for a in "$@"; do
  case "$a" in
    --publier) PUBLIER=1 ;;
    --sans-fetch) FETCH=non ;;
    --forcer-fetch) FETCH=oui ;;
    *) echo "option inconnue : $a" >&2; exit 64 ;;
  esac
done
LOGDIR="$APEX_ROOT/../recalcul_logs"; mkdir -p "$LOGDIR"
LOG="$LOGDIR/recalcul_$(date +%Y%m%d-%H%M%S).log"
exec > >(tee -a "$LOG") 2>&1
cd "$APEX_ROOT/src"
echo "==== $(date -Iseconds) recalcul complet APEX (APEX_ROOT=$APEX_ROOT) ===="

# Verrou : deux recalculs simultanés se marcheraient dessus.
exec 9>/tmp/apex_recalcul_complet.lock
if ! flock -n 9; then echo "un recalcul tourne déjà, abandon"; exit 75; fi

step() {  # stoppe tout au premier échec
  echo "---- $* $(date +%H:%M:%S) ----"
  if ! python3 -u "$@"; then echo "ÉCHEC : $*"; exit 1; fi
}
step_tolerant() {  # code 2 = avertissement (ex. CNN F&G indisponible) : on continue
  echo "---- $* $(date +%H:%M:%S) ----"
  python3 -u "$@"; rc=$?
  if [ $rc -ne 0 ] && [ $rc -ne 2 ]; then echo "ÉCHEC : $* (rc=$rc)"; exit 1; fi
  [ $rc -eq 2 ] && echo "AVERTISSEMENT : $* rc=2 (voir ci-dessus)"
  return 0
}

# 0. Garde-fou de non-régression : liste des tests en échec AVANT recalcul (état publié).
cd "$APEX_ROOT"
if ! git diff --quiet -- data config index.html; then
  echo "données modifiées non commitées : abandon (rien n'est écrasé)"; exit 1
fi
BASE_FAIL=$(mktemp); APRES_FAIL=$(mktemp)
python3 -m pytest -q -p no:cacheprovider tests 2>&1 | grep '^FAILED' | sed 's/ - .*//' | sort > "$BASE_FAIL"
echo "tests en échec avant recalcul : $(wc -l < "$BASE_FAIL")"
cd "$APEX_ROOT/src"

# 1. Bougies hebdo : dernière séance US close attendue (lun-ven ; après 22 h 15 Paris = jour même).
ATTENDU=$(python3 - <<'PY'
import datetime as D
n = D.datetime.now()
d = n.date() if (n.hour, n.minute) >= (22, 15) else n.date() - D.timedelta(days=1)
while d.weekday() >= 5:
    d -= D.timedelta(days=1)
print(d.isoformat())
PY
)
DERNIER=$(python3 - <<'PY'
import json, os, datetime as D
p = os.path.join(os.environ['APEX_ROOT'], 'data', 'actions', 'yahoo_1wk_ABBV.json')
try:
    ts = json.load(open(p))['chart']['result'][0]['timestamp'][-1]
    print(D.datetime.fromtimestamp(ts, D.timezone.utc).date().isoformat())
except Exception:
    print('0000-00-00')
PY
)
echo "dernière séance attendue $ATTENDU · cache $DERNIER"
if [ "$FETCH" = oui ] || { [ "$FETCH" = auto ] && [[ "$DERNIER" < "$ATTENDU" ]]; }; then
  step fetch_weekly_refresh.py
else
  echo "cache hebdo déjà à jour : pas de retéléchargement"
fi

# 1b. Crypto BTC/ETH (15/12/2026) : bougies hebdo Binance, CoinMetrics, Fear & Greed crypto.
#     Toujours tenté (même avec --sans-fetch) ; jamais bloquant : source en panne = avertissement et ancien cache gardé.
#     Avertit si les bougies hebdo BTC/ETH ont plus de 8 jours.
echo "---- fetch_crypto_refresh.py $(date +%H:%M:%S) ----"
python3 -u fetch_crypto_refresh.py || echo "AVERTISSEMENT crypto : fetch_crypto_refresh.py rc=$? ; recalcul poursuivi"

# 2. Onglets
# build_fx_apex.py APRÈS build_data_tabs.py : build_data_tabs réécrit tabs_data.json et
# effacerait liquidites.fx.assets, dont build_long250.py a besoin (KeyError 'assets').
for s in build_secteurs.py build_pays.py build_energie.py build_metaux.py build_obligations.py \
         build_crypto_fiches.py build_apex_bars.py build_indicateur.py \
         build_sentiment_secteurs.py build_rotation.py build_rotation_capitaux.py build_achatvente.py \
         build_data_tabs.py build_fx_apex.py build_obpays.py; do
  step "$s"
done
# 3. Notes /10 d'abord : build_apex10.py réécrit apex10 en /100 dans apex_bars/tabs_data ;
#    harmonise250.py doit passer APRÈS pour remettre chaque note sur l'échelle −50..250
#    (sinon les actions sortent des Meilleures entrées : note 51 « hors échelle » au lieu de 205).
step build_apex10.py
# 4. Notes Actions /250 puis échelle unique −50..250 et retraits
step_tolerant build_apex_achat_v2_world.py
step build_long250.py
step harmonise250.py
# 5. H, sentiment de secteur, MM40 hebdo (idempotents)
step apply_attention.py
step apply_sentiment.py
step apply_mm40.py
# 20/12/2026 : Fusion V2 (bonus +5 par confirmation, max +10, jamais bloquant, actions et ETF/ETC non obligataires) et ATR (information : taille, paliers d'achat) ; idempotent.
step apply_fusion.py
# apply_mm40 modifie les notes des membres sans recalculer les moyennes de segment (pays, secteurs, obligations…) :
# second passage idempotent d'apply_sentiment pour les recalculer (sinon ex. France 59 au lieu de 57, garde-fou publication en échec).
step apply_sentiment.py
# 01/01/2027 : bonus +5 « double cyan » (APEX Kijun + APEX CMA) sur la note Actions, sans condition de vague.
# Le signal est recalculé ici (il l'est aussi avant le build) pour que le bonus utilise le signal du jour ; idempotent.
echo "---- signal_double_kijun_cma.py (avant bonus) $(date +%H:%M:%S) ----"
python3 -u signal_double_kijun_cma.py || echo "AVERTISSEMENT : signal double cyan/violet non recalculé (dernier fichier conservé)"
step apply_double_cyan.py
# moyennes de segment recalculées après le bonus (idempotent)
step apply_sentiment.py
# 6. Meilleurs SHORT (à neuf) puis Meilleures entrées
step_tolerant fetch_valo_short.py
step build_univers_short.py --force
step build_short250.py
step build_good_invest.py
# t917u : pastilles des récits (narratif) et des scénarios = notes /250 fraîches et positions actuelles (comme Mes positions ; note SHORT pour les shorts)
step sync_notes_recits.py
# 7. Bandeau « Mise à jour » = vraie date du recalcul (data/maj.json), puis site + contrôles
python3 - <<'PY'
import datetime as D, json, os
from zoneinfo import ZoneInfo
n = D.datetime.now(ZoneInfo('Europe/Paris')).replace(second=0, microsecond=0)
doc = {'at': n.isoformat(), 'label': n.strftime('%d/%m/%Y %H:%M') + ' Europe/Paris',
       'date': n.date().isoformat(), 'timezone': 'Europe/Paris'}
p = os.path.join(os.environ['APEX_ROOT'], 'data', 'maj.json')
open(p, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
print('maj.json :', doc['label'])
PY
# 01/01/2027 : signal double cyan / double violet (APEX Kijun + APEX CMA, hebdo), avant le build du site
echo "---- signal_double_kijun_cma.py $(date +%H:%M:%S) ----"
python3 -u signal_double_kijun_cma.py || echo "AVERTISSEMENT : signal double cyan/violet non recalculé (dernier fichier conservé)"
step build.py
# 14/12/2026 : build.py vient d'écrire apex_achat_v2_site.json (notes publiées) ; resynchroniser les pastilles
# des récits et scénarios sur ces notes, puis reconstruire index.html.
step sync_notes_recits.py
step build.py
cd "$APEX_ROOT"
python3 - <<'PY'
import json
g = json.load(open('data/good_invest.json'))
print('Meilleures entrées :', g['n'], '·', ', '.join('%s %.0f' % (x['tv'], x['note']) for x in g['liste'][:8]))
PY
if ! python3 -m pytest -q -p no:cacheprovider tests/test_confidentialite_publique.py; then
  echo "ÉCHEC confidentialité : publication bloquée"; exit 1
fi
python3 -m pytest -q -p no:cacheprovider tests 2>&1 | grep '^FAILED' | sed 's/ - .*//' | sort > "$APRES_FAIL"
NOUV=$(comm -23 "$APRES_FAIL" "$BASE_FAIL")
if [ -n "$NOUV" ]; then
  echo "RÉGRESSIONS ($(echo "$NOUV" | wc -l)) : données restaurées, rien n'est publié"
  echo "$NOUV"
  git checkout -- data config index.html positions.json positions_revolut.json positions_revolutx.json
  exit 3
fi
echo "0 nouvelle régression ($(wc -l < "$APRES_FAIL") échecs déjà présents avant)"
if [ "$PUBLIER" = 1 ]; then
  BUILD=$(python3 -c "import json;print(json.load(open('data/build-version.json'))['version'])")
  git add -u data config src index.html positions.json positions_revolut.json positions_revolutx.json
  if git diff --cached --quiet; then echo "rien à publier"; exit 0; fi
  git commit -q -m "APEX · recalcul complet après clôture US ($(date '+%d/%m/%Y %H:%M') Europe/Paris)"
  git pull --rebase -q origin main || { echo "ÉCHEC rebase : intervention manuelle"; exit 1; }
  git push -q origin HEAD:main || { echo "ÉCHEC push"; exit 1; }
  echo "publié : https://trouveemmanuel67-eng.github.io/ophir/?v=$BUILD"
fi
echo "==== done $(date -Iseconds) ===="
