# Stadification SleepFM contre OSF sur MESA — plan du 25 novembre 2026

**Proposé le 25 novembre 2026, à valider par le tuteur.** Rien n'est calculé avant cette
validation. Les choix marqués « à trancher » sont des propositions.

## Pourquoi ce plan

Jalon J60 : comparer SleepFM et OSF. Sur PhysioNet 2018, la comparaison du 10 novembre (option A
de `docs/OSF_COMPARISON.md`, critère fixé avant) donne OSF au-dessus : κ 0,717 contre 0,664 avec
la sonde BiGRU, écart +0,052 [+0,032 ; +0,073]. C'est une seule cohorte, et 4 des 12 canaux d'OSF
y manquent.

MESA permet de refaire cette comparaison sur une deuxième cohorte, beaucoup plus grande, sans aucun
nouveau calcul de signal. Les 2 056 nuits sont déjà extraites pour les deux modèles, dans les mêmes
fichiers et sur les mêmes fenêtres de 30 s (`embeddings/nsrr_mesa`, `X_sleepfm` et `X_osf`).

Deux questions :

1. **Principale.** Avec des sondes apprises sur MESA, quelle représentation stadifie le mieux ?
2. **Secondaire.** Les sondes apprises sur PhysioNet 2018 tiennent-elles sur MESA, sans
   réapprentissage ?

## Ce qui a déjà été vu de MESA

- Les annotations respiratoires et l'IAH ont servi au passage unique du 24 novembre et à la règle
  réapprise.
- **Les stades de MESA n'ont jamais servi à apprendre ni à évaluer un modèle de stadification.**
  Le parseur les lit pour calculer le temps de sommeil de l'IAH (`reference_ahi_nsrr`). Aucune
  performance de stadification sur MESA n'a été calculée ni regardée.

## Données

- **Nuits** : les 2 056 nuits extraites de MESA.
- **Étiquettes** : stades des XML NSRR (`annotations-events-nsrr`), lus par
  `src/data/nsrr_annotations.py` (`epoch_stages`), qui regroupe les stades 3 et 4 en N3. Cinq
  classes : éveil, N1, N2, N3, REM. Les fenêtres sans stade valide sont exclues et comptées.
- **Exclusions déclarées** : une nuit sans aucune fenêtre stadifiée est exclue. Le nombre de nuits et
  de fenêtres exclues est rapporté, par motif.

## Découpage, tiré avant toute lecture d'étiquette

- **Test** : 500 nuits tirées au sort (graine 42) parmi les 2 056 identifiants extraits. Le tirage
  ne lit que la liste des identifiants.
- **Apprentissage** : les 1 556 autres nuits.
- La liste est enregistrée dans `configs/mesa_staging_split.json`, et son empreinte SHA-256 est
  citée dans les résultats. Elle est commitée avant le calcul.

## Sondes et réglages

Ce sont les mêmes que sur PhysioNet (`scripts/compare_osf_sleepfm.py`) : régression logistique
pondérée et BiGRU (`train_probe`, graine 42). Les réglages sont inchangés, sans aucune recherche
d'hyperparamètres. Seule la représentation change entre les deux modèles.

## Critère principal (question 1)

- **Écart de κ, OSF moins SleepFM**, sonde BiGRU, 5 classes, sur les 500 nuits de test.
- IC à 95 % par bootstrap apparié par nuit (1 000 tirages, graine 42), comme sur PhysioNet.
- **Lecture** :
  - IC entièrement au-dessus de 0 : OSF au-dessus ;
  - IC entièrement en dessous de 0 : SleepFM au-dessus ;
  - IC qui contient 0 : aucune différence démontrée.
- **Conséquence proposée (à trancher)** : si OSF est au-dessus sur MESA comme sur PhysioNet, la
  conclusion J60 est qu'OSF domine aussi pour la stadification. On applique alors la règle du 12-11 :
  abandonner SleepFM là où OSF le dépasse partout. SleepFM reste décrit dans les résultats publiés.

## Analyses secondaires (n'entrent pas dans le critère)

- **Logistique** : même écart de κ.
- **4 classes** (éveil, sommeil léger N1 + N2, profond, REM), comme dans l'article OSF.
- **F1 macro et F1 par stade**, pour les deux modèles et les deux sondes.
- **Transfert sans réapprentissage (question 2)** : sondes apprises sur les 400 nuits
  d'apprentissage de PhysioNet 2018, avec le code et la graine de la comparaison du 10 novembre,
  qui retrouve exactement κ 0,599 et 0,664 pour SleepFM. Elles sont appliquées telles quelles aux
  500 nuits de test MESA. On rapporte le κ de chaque modèle et la perte par rapport à la sonde
  apprise sur MESA.
- **Sous-groupes descriptifs** : κ par catégorie d'IAH officiel `ahi_a0h3` (< 5, 5-15, 15-30,
  ≥ 30), car l'apnée fragmente le sommeil. C'est descriptif, sans test.

## Limites connues

- Les montages diffèrent : SleepFM reçoit la respiration de MESA à basse fréquence, qui l'éteint
  pour l'apnée (test de robustesse du 16 novembre). L'effet sur la stadification n'est pas connu :
  il fait partie de ce que la comparaison mesure, et il sera discuté.
- Les stades de MESA sont annotés selon les règles de Rechtschaffen-Kales. Les stades 3 et 4 sont
  regroupés en N3, ce qui n'est pas strictement AASM.
- C'est une seule cohorte d'apprentissage et de test. Le découpage par nuit suffit, car chaque
  sujet MESA n'a qu'une nuit.

## Mise en œuvre

- Nouveau script `scripts/compare_staging_mesa.py`, qui réutilise `compare_osf_sleepfm.py`
  (chargement aligné, sondes, bootstrap apparié). Les tests utilisent des données synthétiques.
- **Un seul passage**, avec l'accord de Marc, une fois le plan validé et le script commité.
- Calcul local sur CPU, après la réextraction PSG-Audio, pour ne pas la ralentir.
- **Sorties** : les résultats agrégés vont dans `results/`, les prédictions par nuit dans `prive/`
  (dérivées de NSRR, jamais republiées).

## Décision du tuteur (25 novembre 2026)

Plan validé au point du 25 novembre, avant tout calcul :

- **Taille du test** : 500 nuits, tirées comme décrit ci-dessus.
- **Conséquence** : si OSF est au-dessus sur MESA, la conclusion J60 est qu'OSF domine aussi pour la
  stadification, et la règle du 12-11 s'applique. SleepFM reste décrit dans les résultats publiés.
