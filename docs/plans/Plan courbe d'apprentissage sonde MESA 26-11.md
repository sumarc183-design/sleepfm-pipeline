# Combien de nuits annotées pour réapprendre la sonde de stadification ? — plan du 26 novembre 2026

**Principe accepté par le tuteur le 26 novembre 2026.** Analyse descriptive, sans verdict. Rien n'est
calculé avant le commit de ce plan et du script.

## Pourquoi

Sur MESA, les sondes apprises sur PhysioNet perdent beaucoup (κ 0,30 à 0,57), alors qu'une sonde
réapprise sur les 1 556 nuits d'apprentissage MESA atteint κ 0,766 (OSF) et 0,772 (SleepFM) avec le
BiGRU ([résultat du 26 novembre](../RESULTATS.md)). La note J90 recommande donc de réapprendre la
sonde sur chaque centre. Il reste à dire **combien de nuits annotées il faut** pour s'approcher de ce
niveau.

## Ce qui est fixé

- **Cohorte** : MESA, découpage préenregistré du 25 novembre (`configs/mesa_staging_split.json`,
  SHA-256 `74c9df5a…`). Les mêmes 500 nuits de test servent à toutes les mesures. Elles ont déjà été
  évaluées le 26 novembre : l'analyse est donc descriptive, pas une confirmation.
- **Sonde** : BiGRU, mêmes réglages que le passage du 26 novembre (`train_probe("sequence", …)`,
  graine 42 pour l'apprentissage). La logistique n'est pas refaite : elle a pris environ 11 h sur
  SleepFM et n'est pas le critère principal.
- **Modèles** : OSF (modèle recommandé) et SleepFM (comparaison).
- **Tailles d'apprentissage** : 50, 100, 200, 400 et 800 nuits, tirées au sort parmi les 1 556 nuits
  d'apprentissage, sur les identifiants triés (`numpy.random.default_rng(graine).choice`, sans
  remise). 3 tirages (graines 1, 2, 3) pour 50 à 400 nuits, 1 tirage (graine 1) pour 800 nuits.
  Les mêmes tirages servent aux deux modèles.
- **Référence pleine** : le κ du passage du 26 novembre (1 556 nuits), lu dans `results/staging_mesa.json`,
  sans nouveau calcul.

## Mesures

Pour chaque modèle, taille et tirage : κ 5 classes et F1 macro sur les 500 nuits de test. Par taille :
minimum, médiane et maximum sur les tirages, et écart à la référence pleine.

## Lecture, fixée avant

Pour chaque modèle, la **taille suffisante** est la plus petite taille dont **tous** les tirages
atteignent κ ≥ κ de référence − 0,02 (0,746 pour OSF, 0,752 pour SleepFM). Si aucune taille n'y
arrive, la note J90 dit « plus de 800 nuits ». Cette taille entre dans la recommandation J90 comme
ordre de grandeur, pas comme garantie : un seul centre (MESA), une seule cohorte de test.

## Mise en œuvre

- Script `scripts/staging_learning_curve_mesa.py`, qui reprend les fonctions de
  `scripts/compare_staging_mesa.py`. Il refuse du code non commité et n'écrase aucun résultat.
- Calcul local sur CPU. Leçon du 26 novembre : la durée est d'abord mesurée sur le premier tirage
  (50 nuits) et affichée, la progression est écrite après chaque tirage. Estimation avant mesure :
  environ 2 à 3 h par modèle.
- Sortie agrégée dans `results/staging_learning_curve_mesa.json` (aucun identifiant de nuit).
  Données NSRR jamais republiées.
