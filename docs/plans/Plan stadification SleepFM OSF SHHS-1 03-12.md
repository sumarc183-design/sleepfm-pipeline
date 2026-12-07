# Stadification SleepFM contre OSF sur SHHS-1 — plan du 3 décembre 2026

**Proposé le 3 décembre 2026, validé par le tuteur le même jour** (section datée en fin de plan). Rien
n'est calculé avant cette validation. Les choix marqués « à trancher » sont des propositions.

## Pourquoi ce plan

Décision du tuteur du 2 décembre : J90 conclut sur la stadification. Deux cohortes ont été mesurées :

- **PhysioNet 2018** (exploratoire, 10 novembre) : OSF au-dessus, BiGRU κ 0,717 contre 0,664, écart
  +0,052 [+0,032 ; +0,073], avec 4 des 12 canaux d'OSF absents ;
- **MESA** (passage unique, 26 novembre) : aucune différence démontrée, κ 0,772 pour SleepFM et 0,766
  pour OSF, écart −0,005 [−0,014 ; +0,003].

Les deux cohortes ne disent pas la même chose. SHHS-1 est une troisième cohorte, indépendante de
MESA, déjà extraite pour les deux modèles : 2 029 nuits, dans les mêmes fichiers et sur les mêmes
fenêtres de 30 s (`embeddings/nsrr_shhs1`, `X_sleepfm` et `X_osf`). Aucun nouveau calcul de signal.

Deux questions :

1. **Principale.** Avec des sondes apprises sur SHHS-1, quelle représentation stadifie le mieux ?
2. **Secondaire.** Une sonde apprise sur MESA tient-elle sur SHHS-1, sans réapprentissage ? C'est la
   question pratique pour un partenaire qui n'a pas 800 nuits annotées (courbe d'apprentissage du
   27 novembre).

## Ce qui a déjà été vu de SHHS-1

- Les annotations respiratoires, l'IAH officiel et l'ODI ont servi aux passages apnée du 1er et du
  2 décembre, sur ces mêmes nuits.
- **Les stades de SHHS-1 n'ont jamais servi à apprendre ni à évaluer un modèle de stadification.**
  Le parseur les lit pour calculer le temps de sommeil de l'IAH (`reference_ahi_nsrr`). Aucune
  performance de stadification sur SHHS-1 n'a été calculée ni regardée.

## Données et découpage

Le découpage reprend les deux listes déjà figées et commitées, sans nouveau tirage :

- **Apprentissage** : les 1 350 nuits extraites de l'échantillon de 1 600
  (`configs/nsrr_shhs1_sample1600.json`, positions 1 à 1 600 du tirage de graine 42) ;
- **Test** : les 679 nuits extraites de l'échantillon de 800 (`configs/nsrr_shhs1_eval800.json`,
  positions 1 601 à 2 400, SHA `b2338711…`).

Les empreintes SHA-256 des deux listes sont citées dans les résultats. Chaque sujet SHHS-1 n'a qu'une
nuit dans la visite 1 : le découpage par nuit est un découpage par sujet.

- **Étiquettes** : stades des XML NSRR (`annotations-events-nsrr`), lus par
  `src/data/nsrr_annotations.py` (`epoch_stages`), qui regroupe les stades 3 et 4 en N3. Cinq
  classes : éveil, N1, N2, N3, REM. Les fenêtres sans stade valide sont exclues et comptées.
- **Exclusions déclarées** : une nuit sans aucune fenêtre stadifiée est exclue. Le nombre de nuits et
  de fenêtres exclues est rapporté, par motif.

## Sondes et réglages

Ce sont les mêmes que sur PhysioNet et MESA (`scripts/compare_osf_sleepfm.py`) : régression
logistique pondérée et BiGRU (`train_probe`, graine 42). Les réglages sont inchangés, sans aucune
recherche d'hyperparamètres. Seule la représentation change entre les deux modèles.

## Critère principal (question 1)

- **Écart de κ, OSF moins SleepFM**, sonde BiGRU, 5 classes, sur les 679 nuits de test.
- IC à 95 % par bootstrap apparié par nuit (1 000 tirages, graine 42), comme sur MESA.
- **Lecture** :
  - IC entièrement au-dessus de 0 : OSF au-dessus ;
  - IC entièrement en dessous de 0 : SleepFM au-dessus ;
  - IC qui contient 0 : aucune différence démontrée.
- **Conséquence proposée pour J90 (à trancher)** :
  - aucune différence démontrée : SleepFM et OSF sont équivalents pour la stadification sur les deux
    cohortes NSRR ; l'avantage d'OSF sur PhysioNet n'est pas reproduit ;
  - OSF au-dessus : OSF est au moins équivalent partout et au-dessus sur deux cohortes sur trois ; il
    devient la représentation recommandée (768 dimensions contre 1 536). SleepFM reste décrit ;
  - SleepFM au-dessus : les cohortes se contredisent ; aucune recommandation, résultats décrits.

## Analyses secondaires (n'entrent pas dans le critère)

- **Logistique** : même écart de κ.
- **4 classes** (éveil, sommeil léger N1 + N2, profond, REM), comme dans l'article OSF.
- **F1 macro et F1 par stade**, pour les deux modèles et les deux sondes.
- **Transfert MESA → SHHS-1 (question 2)** : sondes BiGRU réapprises sur les 1 556 nuits
  d'apprentissage MESA, avec le code et la graine du 26 novembre. Contrôle de reproduction avant
  usage : elles doivent retrouver κ 0,772 (SleepFM) et 0,766 (OSF) sur le test MESA, à 0,001 près ; sinon, l'écart
  est rapporté et la question 2 n'est pas lue. Elles sont ensuite appliquées telles quelles aux 679
  nuits de test SHHS-1. On rapporte le κ de chaque modèle, et la perte par rapport à la sonde apprise
  sur SHHS-1 avec son IC par bootstrap apparié.
  **Lecture fixée avant** : la sonde MESA est dite transférable si la perte est inférieure à 0,02,
  le seuil de la courbe d'apprentissage du 27 novembre. C'est une description, pas une confirmation.
- **Transfert PhysioNet → SHHS-1** : sondes apprises sur les 400 nuits d'apprentissage PhysioNet 2018,
  comme sur MESA, appliquées aux 679 nuits.
- **Sous-groupes descriptifs** : κ par catégorie d'IAH officiel `ahi_a0h3` (< 5, 5-15, 15-30,
  ≥ 30), comme sur MESA. C'est descriptif, sans test.

## Limites connues

- **Nuits absentes** : 250 nuits de l'échantillon de 1 600 et 121 de l'échantillon de 800 ont été
  refusées à l'extraction pour des voies respiratoires plates ; elles n'ont pas d'embeddings. Le test
  porte donc sur des nuits au signal respiratoire correct, ce qui peut flatter les deux modèles de la
  même façon.
- Le montage SHHS-1 (deux voies EEG, matériel des années 1990) diffère de MESA. L'effet fait partie
  de ce que la comparaison mesure.
- Les stades de SHHS-1 sont annotés selon les règles de Rechtschaffen-Kales. Les stades 3 et 4 sont
  regroupés en N3, ce qui n'est pas strictement AASM.
- La voie constante en entrée OSF (défaut connu, carte du modèle) n'a touché aucune nuit SHHS-1
  mesurée ; le précontrôle le vérifie de nouveau.

## Mise en œuvre

- Nouveau script `scripts/compare_staging_shhs1.py`, qui réutilise `compare_staging_mesa.py`
  (étiquettes, parties, sondes, bootstrap apparié, sous-groupes). Les tests utilisent des données
  synthétiques.
- **Précontrôle**, sans aucun calcul sur les stades : listes et empreintes, relecture de chaque NPZ, fiche
  et XML, voies constantes, CSV officiel, entrées MESA et PhysioNet, code commité, marqueur absent.
- **Un seul passage**, avec l'accord de Marc, une fois le plan validé et le script commité. Marqueur
  `results/nsrr_runs/staging_shhs1_03-12.json`.
- Calcul local sur CPU ; la durée est estimée au précontrôle (le passage MESA, 1 556 nuits
  d'apprentissage, sert de référence).
- **Sorties** : les résultats agrégés vont dans `results/staging_shhs1.json`, les prédictions par nuit
  dans `prive/` (dérivées de NSRR, jamais republiées).

## Décision du tuteur (3 décembre 2026)

Plan validé avant tout calcul, sans modification :

- **Passage unique** sur SHHS-1 : 1 350 nuits d'apprentissage, 679 de test, critère principal et
  lecture comme sur MESA.
- **Conséquences pour J90** : celles proposées pour chacune des trois issues.
- **Transfert MESA → SHHS-1** : reproduction du κ MESA à 0,001 près, puis sonde dite transférable si
  elle perd moins de 0,02 de κ ; description, pas une confirmation.

## Ajout du 7 décembre 2026 : nuits vues au préentraînement d'OSF

Écrit le 7 décembre à 9 h 50, pendant le passage unique, **avant tout résultat d'OSF** : seuls les κ
de SleepFM étaient affichés, ni le fichier de résultats ni le critère principal n'existaient. Le
critère principal, les seuils et les conséquences ci-dessus ne changent pas.

**Constat.** Un audit du 7 décembre signale que les nuits SHHS-1 de ce plan figurent dans la
partition de préentraînement d'OSF. Vérifié sur les listes officielles du dépôt OSF au commit épinglé
(`osf/splits/patient_pretrain_*_ids.csv`), en comptes agrégés seulement :

| Tirage | Apprentissage OSF | Validation OSF | Test du préentraînement OSF | Absentes d'OSF |
|---|---|---|---|---|
| Test, 800 tirées | 620 | 72 | 90 | 18 |
| Apprentissage, 1 600 tirées | 1 256 | 151 | 157 | 36 |

Parmi les **679 nuits de test** extraites, **588** ont servi à l'apprentissage ou à la validation du
préentraînement d'OSF et **91** non. Le préentraînement est auto-supervisé : les stades n'y entrent
pas, il n'y a pas de fuite des étiquettes, mais le réseau d'OSF a déjà vu ces enregistrements.
MESA et PhysioNet 2018 n'apparaissent pas dans le préentraînement d'OSF (MESA ne figure que dans ses
partitions d'évaluation aval). Les données d'entraînement de SleepFM restent à documenter.

**Statut des résultats.**

- SHHS-1 est rapporté comme **« externe exposé (préentraînement OSF) »**, MESA comme **« externe
  indépendant »** pour les deux modèles. La conclusion de stadification de J90 s'appuie d'abord sur
  MESA. Si OSF sort au-dessus sur SHHS-1, l'écart n'est pas attribué à la représentation.
- **Lecture exploratoire ajoutée**, calculée après le passage à partir des prédictions enregistrées
  dans `prive/`, sans réapprentissage ni nouveau passage : κ 5 classes du BiGRU (SleepFM, OSF et
  écart OSF − SleepFM) sur les seules **91 nuits de test non vues** par l'apprentissage et la
  validation du préentraînement d'OSF, IC 95 % par bootstrap apparié par nuit (1 000 tirages,
  graine 42), et la même mesure sur les 588 nuits vues. Lecture descriptive : elle ne change ni le
  critère principal ni les conséquences, et 91 nuits donnent un intervalle large.
