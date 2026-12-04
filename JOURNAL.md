# Journal de bord et module risque APEX

Module : MODULE-APEX-RISQUE-v2026-12-04-a, validé par le titulaire le 04/12/2026, applicable à partir du 05/12/2026. Ce texte complète `ARCHITECTURE_APEX.md` et ne le remplace pas.

Source unique : `data/journal_trades.json`. Ajout : `python3 scripts/journal_ajouter.py`. Les champs inconnus restent `null`, affichés « non renseigné ». On n'invente ni P&L, ni stop, ni objectif, ni leçon.

## Sept champs attendus (à partir du 05/12)

Chaque nouvelle ligne doit avoir :

1. la source (idée du titulaire, Meilleures entrées, Meilleurs SHORT, …) ;
2. la note APEX datée (`note_apex` + `note_apex_date`) ;
3. les signaux ;
4. le stop ;
5. l'objectif ;
6. le R prévu ;
7. le levier.

À la clôture : le R réalisé et une leçon de 25 mots au plus.

Un champ manquant est **signalé** (avertissement), jamais un blocage. Les lignes antérieures au 05/12 restent « non renseigné » : on ne les remplit pas au hasard.

## Calculs automatiques

- Risque en $ = |entrée − stop| × quantité (converti en USD au taux du site si la ligne est en EUR).
- R prévu = |objectif − entrée| / |entrée − stop|.
- R réalisé = P&L / 1 R (1 R = le risque en $).

Avertissements, sans bloquer :

- gain/risque inférieur à 2:1 ;
- risque supérieur à 1 % du patrimoine affiché (environ 345 $ sur 34 465,01 $) ;
- leçon trop longue.

## Seuil statistique

Aucune conclusion n'est tirée sous **30 observations** par catégorie (le journal utilisait 20 ; il est aligné sur le module).

## Exposition CFD quotidienne

Fichier : `data/exposition_cfd.json`, une ligne par jour, calculée par `python3 scripts/exposition_cfd.py --date YYYY-MM-DD` à partir des CFD actifs du livre (cours × quantité). Les ordres en attente sont exclus. La marge manquante (aujourd'hui XPD et SMR) n'est pas inventée.

Chaque ligne note : nominal long, nominal short, net, % du patrimoine (nominal total), plus grosse ligne et son % du nominal, marge utilisée.

Alertes affichées dans l'onglet positions :

- une ligne au-dessus de 25 % du nominal CFD ;
- un net qui varie de plus de 10 points de pourcentage du patrimoine par rapport à la veille.

## Exemple d'ajout avec stop et objectif

```bash
python3 scripts/journal_ajouter.py --id exemple-2026-12-05 --date 2026-12-05 --heure 09:00 \
    --actif NVIDIA --ticker NVDA --sens long --support action \
    --compte "courtage Revolut" --quantite 3.57276106 --prix 150.39 \
    --stop 140 --objectif 172 --levier 1 --frais 1.09 --montant 537.31 \
    --statut ouvert --note-apex 180 --note-apex-date 2026-12-05 \
    --signaux "RSI hebdo" --source "idée du titulaire"
```

Le script calcule alors le risque en $ et le R prévu, et signale une règle non respectée s'il y a lieu. Cet exemple n'est pas une ligne du journal.
