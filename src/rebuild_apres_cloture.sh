#!/bin/bash
# Ancien point d'entrée, conservé pour compatibilité : l'ancienne chaîne n'avait ni build_apex_achat_v2_world
# (notes Actions /250), ni build_long250, harmonise250, apply_attention, apply_mm40 : le 12/12/2026 les notes
# long des actions n'avaient donc pas été régénérées (fichiers restés au 27/11, clôture du 20/11).
# Tout passe désormais par recalcul_complet.sh (chaîne complète ordonnée + garde-fou de non-régression).
exec "$(dirname "$0")/recalcul_complet.sh" "$@"
