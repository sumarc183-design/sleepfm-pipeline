# Note de synthèse SleepFM — J90 (30 janvier 2027)

**Brouillon, squelette du 25 novembre 2026.** Les chiffres présents sont déjà publiés dans
[RESULTATS.md](RESULTATS.md). Les passages marqués **[à venir]** attendent un calcul planifié. Un
résultat n'entre dans cette note qu'une fois son passage fait, et un échec y figure comme les succès.

## 1. Question

Un modèle de fondation du sommeil, appliqué sans réentraînement à des polysomnographies d'autres
centres, permet-il de stadifier le sommeil et de repérer l'apnée du sommeil (IAH ≥ 15) ? Et SleepFM
est-il le meilleur choix face à OSF, un modèle concurrent ?

- **J30, reproduction** : SleepFM sur PhysioNet 2018, comparé à l'article.
- **J60, comparaison** : SleepFM contre OSF, sur PhysioNet 2018 puis sur MESA.
- **J90, différenciation** : l'apnée, la tâche retenue avec le tuteur le 12 novembre.

## 2. Données

| Cohorte | Nuits | Rôle | Statut |
|---|---|---|---|
| PhysioNet 2018 (500 sujets) | 400 apprentissage, 100 test | Reproduction, sondes, règles figées | Fait |
| PhysioNet 2018 (494 sujets jamais ouverts) | 494 | Confirmation de la stadification | Fait (9 nov.) |
| UCDDB (Dublin) | 25 | Contrôle externe de l'IAH, descriptif | Fait (13 nov.) |
| MESA (NSRR) | 2 056 | Confirmation de l'IAH, puis apprentissage de la règle réapprise ; stadification | IAH fait (24 nov.) ; stadification faite (26 nov.) |
| SHHS-1 (NSRR) | 1 600 tirées au sort sur 5 793 | Confirmation de la règle réapprise | Fait (1er déc.), 1 349 évaluées ; 251 exclues (250 refusées pour qualité du signal), jamais remplacées |
| PSG-Audio (ScienceDB) | 287 | Contrôle externe de l'IAH | Fait (26 nov.), 284 évaluées, 3 exclues |

Les données NSRR ne sont jamais republiées. Seuls les résultats agrégés sont publics.

## 3. Méthode commune

- Embeddings figés, sans réentraînement des modèles de fondation : sondes linéaires ou BiGRU par-dessus.
- Plans écrits et validés **avant** chaque calcul, dans `docs/plans/`, avec leur empreinte.
- Cohortes de confirmation évaluées **en un seul passage**, avec un marqueur qui interdit un
  second passage. Aucun seuil n'est réajusté après avoir vu un résultat.
- Critère pour l'IAH ≥ 15 : bornes basses des IC 95 % de la sensibilité et de la spécificité
  au-dessus de 60 %. Il faut au moins 80 nuits par classe, sinon le verdict est « non concluant ».

## 4. Résultats

### 4.1 Reproduction (J30, atteint le 9 novembre)

- PhysioNet 2018, 100 nuits de test : κ 0,599 [0,570 ; 0,627] avec la logistique pondérée
  (baseline officielle), et 0,664 [0,634 ; 0,694] avec le BiGRU.
- Même ordre de grandeur que l'article : ROC-AUC 0,921, AUPRC 0,750, F1 0,686, contre 0,924 / 0,759 /
  0,700. Une reproduction stricte n'est pas démontrée (sujets, découpage et sonde de l'article
  inconnus).
- **Confirmation sur 494 sujets jamais ouverts** (passage unique) : κ 0,672 contre 0,578, gain du
  BiGRU +0,094 [+0,086 ; +0,103].

### 4.2 Comparaison SleepFM / OSF (J60)

- **PhysioNet 2018** (critère fixé avant) : OSF au-dessus, κ 0,717 contre 0,664 avec le BiGRU, écart
  +0,052 [+0,032 ; +0,073], alors que 4 des 12 canaux d'OSF y manquent.
- **MESA** (passage unique, 500 nuits de test, sondes apprises sur MESA) : κ 0,772 pour SleepFM contre
  0,766 pour OSF avec le BiGRU, écart −0,005 [−0,014 ; +0,003] : **aucune différence démontrée**.
  L'avantage d'OSF sur PhysioNet ne se confirme pas. Les sondes apprises sur PhysioNet se transfèrent
  mal à MESA (κ 0,30 pour SleepFM, 0,57 pour OSF avec le BiGRU) : il faut les réapprendre par centre.

### 4.3 Apnée du sommeil (J90)

**Sur PhysioNet 2018 (exploratoire)**

- Fenêtres respiratoires : AP 0,661 pour OSF contre 0,593 pour SleepFM, écart +0,068 [+0,023 ; +0,116]
  (sensible au tirage des nuits de validation : IC exclut 0 sur 4 tirages sur 5).
  Les hypopnées concentrent les fenêtres manquées.
- IAH ≥ 15 par nuit (100 nuits de test) : SleepFM 83 % de sensibilité et 74 % de spécificité ; OSF
  69 % et 83 %. AUC 0,81 contre 0,84, sans différence établie.

**Robustesse** : la respiration enregistrée à basse fréquence (8 à 32 Hz) éteint SleepFM pour
l'apnée, alors que la perte d'EEG pèse peu. Décision du tuteur (18 novembre) : sur NSRR et
PSG-Audio, seul OSF est jugé.

**Cohortes externes**

| Cohorte | Nuits | OSF : sensibilité / spécificité | AUC | Verdict |
|---|---|---|---|---|
| UCDDB | 25 | 50 % / 100 % | 0,88 | Descriptif |
| MESA, règle PhysioNet | 2 053 | 56 % [54 ; 59] / 75 % [72 ; 79] | 0,72 | **Échoué** |
| SHHS-1, règle réapprise sur MESA | 1 349 (465 positives) | 22 % [17 ; 25] / 96 % [94 ; 97] | 0,75 | **Échoué** |
| SHHS-1, seuil recalé dans SHHS-1 (800 nuits jamais vues) | 679 (248 positives) | 72 % [66 ; 77] / 68 % [64 ; 72] | 0,75 | Réussi (validation interne à SHHS-1) |
| SHHS-1, embeddings et ODI (mêmes nuits) | 679 | 93 % [90 ; 96] / 92 % [89 ; 94] | 0,98 | Réussi, sans gain sur l'ODI seul |
| PSG-Audio | 284 (274 positives) | 73 % [68 ; 78] / 100 % [69 ; 100] sur 10 nuits | 0,93 | Non concluant (10 négatives) |

- OSF classe les nuits mieux que le hasard, mais **sous-estime l'IAH** sur UCDDB, MESA et PSG-Audio.
- La définition de la référence pèse lourd : sur MESA, 1 377 nuits positives selon la référence du
  plan, contre 998 avec l'IAH officiel à 3 % (`ahi_a0h3`).
- **Règle réapprise sur MESA** (validation croisée, cohorte d'apprentissage) : 84 % de sensibilité et
  67 % de spécificité contre `ahi_a0h3`, AUC 0,83. L'oxymétrie seule (ODI) atteint 0,98, en partie
  par construction, alors qu'OSF ne reçoit pas la SpO2.
- **Sur SHHS-1**, la règle réapprise échoue : son seuil, calé sur MESA, laisse passer près de 4 nuits
  positives sur 5. Son AUC (0,75) égale celle de l'âge, du sexe et de l'IMC seuls (0,75, écart
  [−0,04 ; +0,03]), loin de l'ODI (0,98).
- **Seuil recalé et ODI** (2 décembre, 800 nuits SHHS-1 jamais vues) : recalé dans SHHS-1, le seuil
  passe le critère ; l'échec venait surtout du seuil. Avec l'ODI, la règle atteint 93 % et 92 %, mais
  l'ODI seul fait aussi bien (94 % et 90 %) : écart de la moyenne +0,004 [−0,007 ; +0,014], **aucun
  gain démontré des embeddings sur l'oxymétrie**.

**Hypopnées** : relecture à l'aveugle de 40 fenêtres PhysioNet par un médecin (25 novembre),
descriptive.

| Groupe | Fenêtres | Hypopnée nette (critères AASM) | Signal de mauvaise qualité |
|---|---|---|---|
| Hypopnées manquées par OSF | 20 | 3 | 9 |
| Hypopnées détectées par OSF | 10 | 1 | 8 |
| Fausses alertes d'OSF | 10 | 1 (événement vu) | 7 |

- La plupart des réponses sont « incertain ». La relecture ne dit pas si les hypopnées manquées sont
  de vraies hypopnées. Elle montre surtout que le signal respiratoire de ces fenêtres est souvent
  difficile à lire, y compris pour un médecin.
- Le tirage des fenêtres ne peut pas être vérifié par empreinte (page antérieure au 19 novembre).

## 5. Limites

- Une seule graine pour les sondes respiratoires, mais ce sont des logistiques, dont l'apprentissage
  ne dépend pas de la graine. La sensibilité au choix des nuits de calibration est déjà décrite :
  stabilité des seuils, 12 novembre. Selon les 40 nuits de validation tirées (5 tirages, 26 novembre),
  l'écart d'AP reste en faveur d'OSF (+0,042 à +0,070), mais son IC n'exclut 0 que sur 4 tirages :
  conclusion **sensible à la partition**. Le seuil d'OSF bouge aussi d'une machine à l'autre
  (0,764 sur le Mac, 0,804 sur le PC), alors que l'AP ne bouge pas.
- Définitions des hypopnées différentes selon les cohortes (3 % ou 4 % de désaturation,
  micro-réveils).
- OSF n'utilise pas la SpO2, qui porte une grande partie du signal de l'apnée.
- Calcul sur Kaggle et sur CPU local : les embeddings Kaggle sont vérifiés identiques au calcul local
  sur MESA.

## 6. Conclusions

- Stadification : SleepFM reproduit l'ordre de grandeur de l'article. OSF fait mieux sur PhysioNet
  2018, mais pas sur MESA : une fois la sonde apprise sur la cohorte, aucune différence n'est
  démontrée (κ 0,772 pour SleepFM, 0,766 pour OSF, écart −0,005 [−0,014 ; +0,003]).
- Apnée : SleepFM n'est pas utilisable sur les enregistrements à respiration basse fréquence. OSF
  ne passe pas le critère sur MESA avec la règle PhysioNet, ni sur SHHS-1 avec la règle réapprise sur
  MESA (1er décembre). Ses embeddings ne classent pas mieux les nuits que la démographie seule. Un seuil
  recalé dans la cohorte passe le critère (validation interne à SHHS-1, 2 décembre), mais pas de transfert
  démontré d'un centre à l'autre.
- **Orientation de la recommandation** (accord du tuteur, 26 novembre) : OSF comme modèle unique. Il
  ne fait pas moins bien que SleepFM en stadification sur MESA (aucune différence démontrée) et il est
  le seul exploitable pour l'apnée. Deux conditions :
  - réapprendre la sonde sur chaque centre, avec de l'ordre de **800 nuits annotées**. C'est un repère
    descriptif mesuré sur MESA : la plus petite taille testée qui retrouve le κ obtenu avec 1 556 nuits
    à 0,02 près, sur un seul tirage ; avec 400 nuits, on en est à 0,01–0,02 (courbe d'apprentissage du
    27 novembre). Un autre centre (autres capteurs, autre population) peut demander plus ou moins ;
  - ne pas utiliser l'IAH estimé par OSF comme diagnostic : aucune règle n'a été confirmée hors de sa
    cohorte d'apprentissage.
- **Apnée : l'oxymétrie est la piste** (décision du tuteur, 2 décembre). Sur 800 nuits SHHS-1 jamais
  vues, l'apport des embeddings au-delà de l'ODI n'est pas démontré. La suite passe par l'étude de
  faisabilité objet connecté (SpO2 d'une montre), avant tout nouveau modèle. Le résultat de l'ODI est
  optimiste pour un produit : il est coté par un technicien et entre en partie dans la définition de
  l'IAH de référence.
- **J90 se concentre sur la stadification** (décision du tuteur, 2 décembre) : aucune nouvelle règle
  d'apnée n'est cherchée sur les embeddings.
