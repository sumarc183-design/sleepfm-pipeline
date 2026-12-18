# Adapter le pipeline à un nouveau centre

Ce document répond à la question d'un service de sommeil ou d'un laboratoire : **que faut-il fournir, et
combien de temps et de calcul faut-il, pour utiliser ce pipeline sur nos propres enregistrements ?**

Les chiffres viennent de nos propres mesures, avec leur source. Ce sont des ordres de grandeur, pas des
engagements : un autre centre (autres capteurs, autre population) peut s'en écarter. État au
30 novembre 2026.

## Pourquoi adapter

Une sonde apprise sur un centre se transfère mal à un autre. En stadification, le κ tombe à 0,30
(SleepFM) ou 0,57 (OSF) au lieu de 0,77 une fois la sonde réapprise sur place. La règle d'apnée apprise
sur PhysioNet échoue aussi sur MESA. L'adaptation locale n'est donc pas une option : c'est la condition
pour que le modèle serve. Voir [RESULTATS.md](RESULTATS.md).

## Ce qu'il faut fournir

| Élément | Quantité indicative | Remarque |
|---|---|---|
| Polysomnographies au format EDF | Environ **800 nuits** pour apprendre la sonde, plus **quelques centaines** pour l'évaluer | 800 = repère descriptif mesuré sur MESA (courbe d'apprentissage du 27 novembre 2026). Les nuits d'évaluation ne doivent jamais servir à l'apprentissage. |
| Annotations des stades (époques de 30 s) | Pour toutes ces nuits | Elles existent souvent déjà : un service de sommeil annote ses examens en routine pour le compte rendu. À confirmer avec chaque centre. |
| Annotations respiratoires ou IAH par nuit | Pour toutes ces nuits | Préciser la définition des hypopnées utilisée (3 % ou 4 % de désaturation, micro-réveils) : elle change fortement le nombre de patients positifs. |
| Canaux respiratoires à fréquence suffisante | — | SleepFM échoue pour l'apnée quand la respiration est enregistrée entre 8 et 32 Hz. OSF reste utilisable. |
| Assez de patients de chaque classe | Au moins **80 nuits par classe** (IAH < 15 et ≥ 15) dans l'évaluation | En dessous, le verdict est « non concluant », comme pour PSG-Audio (10 nuits négatives seulement). |

## Les étapes et leur coût

| Étape | Mesure | Source |
|---|---|---|
| 1. Extraction des embeddings | Environ **2,5 min de calcul par nuit** sur un processeur de PC, sans GPU, soit environ 33 h pour 800 nuits. Sur un GPU Kaggle gratuit, environ 6 à 7 h pour 400 nuits, téléchargement compris. | [Carte du modèle](MODEL_CARD.md#ressources-de-calcul), mesures du 20 novembre 2026 ; durée Kaggle estimée d'après l'arrivée des fichiers |
| 2. Stockage | Environ **11 Mo par nuit**, soit environ 9 Go pour 800 nuits | Carte du modèle |
| 3. Apprentissage de la sonde de stadification (BiGRU, 800 nuits, processeur) | **36 min** pour OSF, **2 h 34** pour SleepFM | `results/staging_learning_curve_mesa.json` |
| 4. Évaluation | Quelques minutes. Un seul passage, avec un plan figé avant | [Plans d'expérience](plans/README.md) |

Les modèles de fondation ne sont jamais réentraînés : tout le calcul tient sur un PC ordinaire, ou sur
un GPU gratuit pour aller plus vite.

## Où tourne le calcul

Les données n'ont pas besoin de quitter le centre. Le pipeline tourne sur une machine du centre, et
seuls des résultats agrégés (κ, sensibilité, spécificité, intervalles de confiance) sont partagés. Depuis le
2 décembre 2026, les calculs NSRR de ce projet sont faits en local ; pour le pilote, seuls des résultats agrégés
seront partagés.

## Ce que le centre obtient

- Une sonde de stadification adaptée à ses enregistrements, avec sa performance mesurée sur ses propres
  nuits d'évaluation.
- Une règle d'apnée réapprise et évaluée de la même façon, sous réserve de la confirmation en cours sur
  SHHS-1.
- Un rapport d'évaluation reproductible : plan, empreintes des fichiers, résultats avec intervalles.

Ce n'est pas un dispositif médical. Le résultat ne doit pas servir au diagnostic, voir
[CONTEXTE.md](CONTEXTE.md#cadre-réglementaire-et-données).

## Ce qui reste incertain

- Les 800 nuits viennent d'un seul centre (MESA) et d'un seul tirage à cette taille.
- La durée Kaggle est estimée, pas chronométrée.
- La règle d'apnée réapprise n'est pas encore confirmée sur une cohorte externe.
