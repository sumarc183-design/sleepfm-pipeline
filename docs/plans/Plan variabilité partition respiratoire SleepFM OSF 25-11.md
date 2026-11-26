# Fenêtres respiratoires : variabilité selon les nuits mises de côté — plan du 25 novembre 2026

**Proposé le 25 novembre 2026, à valider par le tuteur.** Analyse descriptive, sans verdict. Rien
n'est calculé avant validation.

## Pourquoi

Les sondes respiratoires du 12 novembre (`scripts/compare_respiratory_osf.py`) sont des régressions
logistiques. Leur apprentissage ne dépend d'aucune graine. La graine 42 sert seulement à choisir les
40 nuits de validation parmi les 400 nuits d'apprentissage (`partition_subjects`), puis au bootstrap.
La sonde apprend sur les 360 autres nuits, et le seuil est choisi sur ces 40.

Le plan du 12 novembre sur la stabilité des seuils mesure déjà la sensibilité au choix des nuits de
calibration, à sonde fixe. Reste une question non traitée : **l'écart d'AP en faveur d'OSF
(+0,068 [+0,023 ; +0,116]) dépend-il des 40 nuits retirées de l'apprentissage ?**

## Ce qui change, et ce qui ne change pas

- **Change** : le tirage des 40 nuits de validation parmi les 400 nuits d'apprentissage. On fait
  5 tirages avec les graines 42 (le tirage publié), 1, 2, 3 et 4.
- **Ne change pas** : les 100 nuits de test, les labels, les embeddings, la sonde (logistique
  pondérée, C = 1, 1 000 itérations), la règle de seuil (F1 maximal) et le bootstrap (1 000 tirages,
  graine 42).
- La graine 42 doit redonner exactement le résultat publié (AP et seuils). Sinon, l'analyse s'arrête.

## Mesures (pour chaque tirage, puis minimum, médiane et maximum sur les 5)

- AP sur le test pour SleepFM et pour OSF, écart OSF − SleepFM avec son IC 95 % (bootstrap apparié
  par nuit, comme le 12 novembre).
- Seuil au F1 maximal, choisi sur les 40 nuits de validation ; sensibilité et précision sur le test
  à ce seuil.
- Nombre de tirages sur 5 où l'IC de l'écart exclut 0.

## Lecture, fixée avant

C'est descriptif. Si l'écart garde le même signe et un IC qui exclut 0 sur les 5 tirages, la
conclusion du 12 novembre est dite **stable vis-à-vis de la partition**. Sinon, elle est dite
**sensible à la partition**, et la note J90 le mentionne. Le test PhysioNet a déjà été lu : ce n'est
pas une confirmation.

## Mise en œuvre

- Petit script qui reprend les fonctions de `compare_respiratory_osf.py` en faisant varier seulement
  la graine de `partition_subjects`. Calcul local sur CPU, quelques minutes par tirage.
- Sortie agrégée dans `results/respiratory_partition_variability.json` (PhysioNet 2018, données
  ouvertes).
- Aucune donnée NSRR, aucun des 494 sujets de confirmation.

## Décision du tuteur (25 novembre 2026)

Plan validé tel quel, après la stadification sur MESA. Script :
`scripts/respiratory_partition_variability.py`, lancé une fois, sur du code commité.

## Décision du tuteur (26 novembre 2026, reproduction de la graine 42)

Premier lancement, le 26 au matin : arrêt au contrôle de départ, aucun résultat écrit. Recalculée sur
le PC Windows (numpy 2.5), la graine 42 ne redonne pas exactement le résultat du 12 novembre, calculé
sur le Mac (numpy 1.26) : seuil OSF 0,804 au lieu de 0,764, seuil SleepFM 0,691 au lieu de 0,693.
Le tuteur accepte la modification proposée :
- la référence devient la graine 42 recalculée sur le PC ; les 5 tirages y sont tous calculés ;
- l'écart avec le résultat publié est rapporté tel quel, comme constat de reproductibilité entre
  machines (`recomputed_minus_published_seed_42` dans la sortie) ;
- le reste du plan (mesures, lecture fixée avant) ne change pas.
