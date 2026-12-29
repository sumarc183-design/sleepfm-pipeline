# Résultats détaillés

Résumé dans le [README](../README.md).

Tableau des scores déjà enregistrés : [Markdown](../results/consolidated_physionet2018.md)
et [CSV](../results/consolidated_physionet2018.csv), régénérés par
`scripts/consolidate_results.py` sans entraîner ni réévaluer de modèle. Les tests
et prétraitements diffèrent entre runs ; ce tableau ne constitue pas un classement.

## Vue d'ensemble par cohorte (3 décembre 2026)

Récapitulatif des chiffres déjà publiés plus bas, sans nouveau calcul. Les protocoles diffèrent d'une
ligne à l'autre (effectifs, références, statut) : ce tableau situe les résultats, il ne les classe pas.
Le statut dit si le chiffre vient d'un passage unique au critère fixé avant (confirmation), d'une
analyse exploratoire ou d'une description.

**Stadification** (κ 5 classes, sonde BiGRU, IC à 95 % par bootstrap sur les nuits)

| Cohorte | Nuits de test | SleepFM | OSF | OSF − SleepFM | Statut | Section |
|---|---|---|---|---|---|---|
| PhysioNet 2018 | 100 | 0,664 [0,634 ; 0,694] | 0,717 | +0,052 [+0,032 ; +0,073] | exploratoire | [détail](#comparaison-exploratoire-avec-osf) |
| PhysioNet 2018 | 494 jamais ouvertes | 0,672 (logistique 0,578) | non mesuré | — | confirmation du gain BiGRU | [détail](#run-de-référence-à-500-sujets) |
| MESA | 500 | 0,772 | 0,766 | −0,005 [−0,014 ; +0,003] | confirmation : aucune différence démontrée | [détail](#confirmation-sur-mesa-26-novembre-2026--aucune-différence-démontrée) |
| SHHS-1 | 679 | 0,768 | 0,798 | +0,030 [+0,024 ; +0,036] | confirmation : OSF au-dessus (externe exposé pour OSF) | [détail](#confirmation-sur-shhs-1-3-décembre-2026--osf-au-dessus) |

Les sondes ne se transfèrent pas d'une cohorte à l'autre : apprises sur PhysioNet et appliquées à MESA,
κ 0,298 pour SleepFM et 0,568 pour OSF ; apprises sur MESA et appliquées à SHHS-1, perte de 0,395 pour
SleepFM et de 0,060 pour OSF.

**Exposition au préentraînement** (vérifiée le 7 décembre 2026) : les nuits SHHS-1 figurent dans le
préentraînement auto-supervisé d'OSF (588 des 679 nuits de test), pas MESA ni PhysioNet 2018. SleepFM a
très probablement été préentraîné sur la seule base interne de Stanford. MESA est donc la comparaison
**externe indépendante** pour les deux modèles ; SHHS-1 est **externe exposé** pour OSF. Les passages
apnée SHHS-1 des 1er et 2 décembre (OSF) sont exposés de la même façon.

**Apnée** (IAH ≥ 15 par nuit ; sensibilité et spécificité avec IC à 95 %)

| Cohorte | Nuits | Modèle ou règle | Sensibilité | Spécificité | AUC | Statut | Section |
|---|---|---|---|---|---|---|---|
| PhysioNet 2018 | 100 | SleepFM | 83 % [73 ; 92] | 74 % [60 ; 86] | 0,81 | exploratoire | [détail](#iah--15-par-nuit-12-novembre-2026) |
| PhysioNet 2018 | 100 | OSF | 69 % [55 ; 81] | 83 % [71 ; 93] | 0,84 | exploratoire | [détail](#iah--15-par-nuit-12-novembre-2026) |
| UCDDB | 25 | OSF, règle PhysioNet | 50 % [23 ; 76] | 100 % (11 sur 11) | 0,88 | descriptif | [détail](#contrôle-externe-ucddb-13-novembre-2026) |
| PSG-Audio | 284 | OSF, règle PhysioNet | 73 % [68 ; 78] | 100 % [69 ; 100] | 0,93 | non concluant (10 nuits négatives) | [détail](#contrôle-externe-psg-audio-26-novembre-2026--non-concluant) |
| MESA | 2 053 | OSF, règle PhysioNet | 56 % [54 ; 59] | 75 % [72 ; 79] | 0,72 | échoué | [détail](#confirmation-nsrr-mesa-24-novembre-2026--échec-au-critère) |
| SHHS-1 | 1 349 | OSF, règle réapprise sur MESA | 22 % [17 ; 25] | 96 % [94 ; 97] | 0,75 | échoué | [détail](#confirmation-sur-shhs-1-1er-décembre-2026--échec-au-critère) |
| SHHS-1 | 679 | C : seuil recalé | 72 % [66 ; 77] | 68 % [64 ; 72] | 0,75 | réussi | [détail](#seuil-recalé-et-odi-sur-800-nuits-shhs-1-jamais-vues-2-décembre-2026) |
| SHHS-1 | 679 | B : embeddings OSF et ODI | 93 % [90 ; 96] | 92 % [89 ; 94] | 0,98 | réussi | [détail](#seuil-recalé-et-odi-sur-800-nuits-shhs-1-jamais-vues-2-décembre-2026) |
| SHHS-1 | 679 | A : ODI seul | 94 % | 90 % | 0,97 | référence, hors verdict | [détail](#seuil-recalé-et-odi-sur-800-nuits-shhs-1-jamais-vues-2-décembre-2026) |

SleepFM n'est pas jugé pour l'apnée hors PhysioNet : il reçoit la respiration à basse fréquence et ne
détecte presque aucun événement (décision du 18 novembre). Sur SHHS-1, B ne fait pas mieux que l'ODI
seul : +0,004 [−0,007 ; +0,014]. L'oxymétrie porte l'essentiel du signal.

## Run de référence à 500 sujets


**Évaluation élargie, avec réutilisation partielle du test : ce n'est pas une reproduction stricte
de l'article, ni une validation clinique.** 500 sujets PhysioNet 2018 (les premiers par identifiant,
pas un tirage au hasard parmi les 994), découpage **par sujet** figé
([`configs/split_physionet2018.json`](../configs/split_physionet2018.json) : 400 nuits d'entraînement,
100 de test, 89 132 époques de test), embeddings SleepFM figés (prétraitement version 2). Run de
référence du 2026-11-05 ([`results/…_500`](../results/results_physionet2018_500.txt), avec les prédictions
du test époque par époque ; embeddings calculés sur Kaggle, sondes sur CPU). IC à 95 % par bootstrap sur
les sujets de test : ils décrivent l'incertitude liée aux nuits pour ces modèles, pas la variabilité
entre entraînements ou centres.

Le test ne sert à aucun choix automatique de modèle, mais **40 des 100 nuits avaient déjà été examinées**
et aucun protocole n'avait été écrit avant ce run. La
[confirmation](PROTOCOLE_CONFIRMATION.md#résultat-2026-11-09-passage-unique) sur 494 sujets jamais ouverts,
faite le 2026-11-09 en un seul passage, confirme le gain : κ 0,672 contre 0,578, écart +0,094 [+0,086 ; +0,103].

| Sonde (test) | Accuracy | Cohen's κ [IC 95 %] | F1 macro [IC 95 %] | ROC-AUC | AUPRC | Gap F1 train − test |
|---|---|---|---|---|---|---|
| **Régression logistique pondérée** (baseline officielle) | 0,691 | 0,599 [0,570 ; 0,627] | 0,686 [0,664 ; 0,707] | 0,921 | 0,750 | +0,037 |
| Régression logistique non pondérée | 0,716 | 0,613 [0,581 ; 0,641] | 0,688 [0,666 ; 0,708] | 0,921 | 0,751 | +0,044 |
| MLP | 0,704 | 0,591 [0,558 ; 0,621] | 0,666 [0,643 ; 0,688] | 0,916 | 0,736 | +0,036 |
| **BiGRU sur la nuit** | **0,753** | **0,664** [0,634 ; 0,694] | **0,731** [0,708 ; 0,752] | **0,940** | **0,800** | +0,040 |

AUPRC = *average precision* (scikit-learn), un stade contre tous, moyennée. Mêmes sondes qu'aux runs à
100 et 200 sujets ; la sélection MLP / XGBoost n'a pas été refaite à 500 sujets (XGBoost, éliminé à 100
sujets, ne tourne pas sur Mac, voir le [guide](GUIDE.md)).

- **Le BiGRU fait mieux que la baseline sur ces 100 nuits** : en comparaison appariée (mêmes nuits,
  bootstrap sur les sujets), κ +0,065 [+0,047 ; +0,083], F1 macro +0,046 [+0,031 ; +0,062], et κ supérieur sur
  81 nuits sur 100. Le gain se retrouve à part sur les 60 nuits ajoutées (κ 0,659 contre 0,588) et sur les
  40 déjà vues (0,672 contre 0,616). Ce tableau est celui de la graine 42. Sur les graines 42, 43 et 44,
  le κ du BiGRU va de 0,664 à 0,682 (moyenne 0,673) et son gain de +0,065 à +0,083
  ([synthèse](../results/synthese_graines_volume_physionet2018_500.txt)) : 0,664 est la plus basse des trois.
- **Le MLP n'apporte pas de gain** : κ −0,008 [−0,027 ; +0,012], F1 macro −0,019 [−0,034 ; −0,003].
- **Effet du volume d'entraînement : modeste, mesuré sur le même test.** Même cache, mêmes 100 nuits de
  test, 160 nuits d'entraînement (les premières par ID, pas tirées au hasard) contre 400 : baseline κ
  +0,026 [+0,015 ; +0,037] ; BiGRU +0,012 [−0,005 ; +0,027], +0,019 [+0,002 ; +0,038] et
  +0,035 [+0,017 ; +0,053] selon la graine, +0,022 en moyenne
  ([synthèse](../results/synthese_graines_volume_physionet2018_500.txt)). Ces nuits ont déjà été examinées :
  c'est une mesure exploratoire.
- **Sur ces données, l'EEG/EOG porte presque toute la performance**
  ([script](../scripts/ablation_modalites.py), [synthèse](../results/synthese_graines_volume_physionet2018_500.txt)).
  κ moyen du BiGRU sur 3 graines : 0,673 avec tous les capteurs, 0,442 sans EEG/EOG (respiration + ECG).
  Avec la graine 42 seule, l'EEG/EOG seul donne 0,669. Le gain apparent sans ECG (0,687) n'est pas établi :
  +0,023, +0,013 et +0,006 selon la graine, IC contenant 0 pour deux d'entre elles. Exploratoire, encodeurs
  figés conçus pour la polysomnographie : ce n'est pas la limite de ces capteurs, et ça ne simule ni un
  téléphone ni un objet connecté. Le bloc respiration semble peu informatif, sans cause établie.
- **N1 reste difficile** : F1 0,500 pour la baseline, 0,505 pour le BiGRU. Pas de gain établi.
- **Quelques nuits pèsent sur le total** : 5 nuits sur 100 ont un κ sous 0,3 avec la baseline (κ médian
  par nuit 0,583). Sur les deux plus basses, tr03-1292 (κ 0,08, 69 % d'éveil selon l'expert, surtout lu en
  N2 par le BiGRU) et tr04-0133 (κ 0,24, 76 % de N1), l'expert et les modèles sont en désaccord
  ([mesures et hypothèses](../results/nuits_atypiques_physionet2018_500.txt)). Sur tr03-1292, les époques
  notées en éveil et lues en N2 ont 93 % de puissance lente en C3, contre 31 % pour celles où les deux
  s'accordent sur l'éveil. Ce sont des observations : ni une erreur d'annotation ni une erreur de modèle
  ne sont établies, et une relecture indépendante reste à faire. Toutes les nuits restent dans le test.

## Prédiction sur PSG brute, grille fixe

Mesure du 10 novembre 2026 (`results/raw_grid_physionet2018.json`, embeddings du commit
`e94dbd7`) : les 100 nuits de test, découpées en fenêtres de 30 s depuis le début de
l'enregistrement, **sans lire les annotations**, puis prédites par les modèles figés du
run à 500 sujets, sans entraînement.

| 100 nuits, 76 626 fenêtres notées | κ [IC 95 %] | F1 macro | Grille annotée, mêmes nuits (κ) |
|---|---|---|---|
| Baseline | 0,634 [0,603 ; 0,664] | 0,707 | 0,599 |
| BiGRU | **0,711** [0,678 ; 0,742] | **0,759** | 0,664 |

- **Fenêtres notées** : 76 626 sur 91 947 (83 %). Non notées : 12 606 à cheval sur deux
  stades et 2 715 hors annotation (début de l'enregistrement, en général). Les modèles
  prédisent toute la nuit ; seules ces fenêtres sont exclues du score.
- **Lecture** : sur les fenêtres d'un seul stade, la prédiction sur PSG brute ne perd rien.
  Le score est plus haut que sur la grille annotée, mais les deux ne se comparent pas
  directement : les fenêtres exclues sont surtout des transitions, les plus difficiles, que
  la grille annotée garde. **Le score de la grille brute est donc possiblement optimiste.**
- F1 par stade, baseline puis BiGRU : éveil 0,797 / 0,827 ; N1 0,496 / 0,520 ; N2 0,745 /
  0,837 ; N3 0,765 / 0,787 ; REM 0,730 / 0,825.
- **Limite** : les transitions ne sont pas mesurées sur cette grille ; nuits de test déjà
  ouvertes, même cohorte.
- **Complément du 12 novembre** : les fenêtres mixtes entièrement annotées sont réintégrées par
  majorité stricte (89 116 fenêtres notées) : BiGRU κ 0,664 [0,634 ; 0,694], baseline 0,600.
  Les 12 490 fenêtres réintégrées n'ont qu'un échantillon minoritaire (5 ms) en fin de fenêtre :
  ce ne sont pas des transitions cliniques. Détail : [fenêtres mixtes](resultats/grille_brute_transitions_2026-11-12.md)
  et [frontières de stade](resultats/frontieres_stade_2026-11-12.md).

## Exploration apnées/hypopnées (12 novembre 2026)

Sur les mêmes 100 nuits de test (partition 360/40/100, embeddings figés, sans les 494 sujets de
confirmation) : **OSF AP 0,661 contre 0,593 pour SleepFM**, écart **+0,068 [+0,023 ; +0,116]** ;
sensibilité 62,2 % contre 59,8 %. Les hypopnées concentrent 73,7 % des fenêtres positives manquées
par OSF. Exploratoire : cible regroupant plusieurs événements, même cohorte.
Détail : [baseline et comparaison OSF](resultats/respiratoire_baseline_osf_2026-11-12.md),
[analyse des erreurs](resultats/respiratoire_erreurs_2026-11-12.md) ; plans fixés avant calcul dans
[`plans/`](plans/).

**Compromis des seuils** (seuils choisis sur les 40 nuits de validation, appliqués au test) :

| Modèle | Seuil | Sensibilité test | Précision | Rappel hypopnées | Fausses fenêtres positives | Séquences de faux positifs / h évaluée |
|---|---|---:|---:|---:|---:|---|
| SleepFM | F1 initial | 59,8 % | 51,2 % | 54,1 % | 6 520 | 6,17 [5,18 ; 7,21] |
| SleepFM | Cible 80 % | 76,8 % | 38,1 % | 74,2 % | 14 300 | 11,13 [10,13 ; 12,17] |
| OSF | F1 initial | 62,2 % | 59,8 % | 48,9 % | 4 777 | 4,42 [3,62 ; 5,27] |
| OSF | Cible 80 % | 74,1 % | 49,0 % | 63,3 % | 8 817 | 7,23 [6,26 ; 8,18] |

Une cible de validation ne garantit pas la même sensibilité sur le test ; les deux modèles ne sont
donc pas comparés à rappel identique. Environ 70 % des séquences de faux positifs ne durent qu'une
fenêtre. Ce sont des fenêtres, pas des événements ni des alertes cliniques.
Détail : [seuils](resultats/respiratoire_seuils_2026-11-12.md) (cibles 70 et 90 % incluses),
[séquences](resultats/respiratoire_sequences_2026-11-12.md).

Diagnostics sur les seules 40 nuits de validation (aucune nouvelle lecture du test) :

- **Événements** : pour OSF au seuil initial, 72,5 % des événements évaluables sont recouverts,
  mais 33,5 % seulement sont appariés un à un aux séquences prédites
  ([compte rendu](resultats/respiratoire_evenements_validation_2026-11-12.md)).
- **Stabilité des seuils** : pour OSF à la cible 80 %, le rappel des nuits absentes du tirage
  va de 63,8 à 89,5 % ; le choix du seuil dépend nettement des nuits de calibration
  ([compte rendu](resultats/respiratoire_stabilite_seuils_2026-11-12.md)).

### Fenêtres respiratoires : variabilité selon les nuits de validation (26 novembre 2026)

[Plan du 25 novembre](plans/Plan%20variabilit%C3%A9%20partition%20respiratoire%20SleepFM%20OSF%2025-11.md),
code `425b559`, `results/respiratory_partition_variability.json`. Seul change le tirage des 40 nuits de
validation parmi les 400 d'apprentissage ; test, sondes, seuil au F1 maximal et bootstrap inchangés.

| Graine | AP SleepFM | AP OSF | OSF − SleepFM [IC 95 %] | Seuil SleepFM / OSF |
|---|---|---|---|---|
| 42 | 0,593 | 0,661 | +0,068 [+0,023 ; +0,116] | 0,691 / 0,804 |
| 1 | 0,590 | 0,655 | +0,065 [+0,020 ; +0,116] | 0,663 / 0,709 |
| 2 | 0,591 | 0,661 | +0,070 [+0,026 ; +0,115] | 0,683 / 0,697 |
| 3 | 0,597 | 0,639 | +0,042 [−0,020 ; +0,104] | 0,675 / 0,788 |
| 4 | 0,586 | 0,656 | +0,070 [+0,012 ; +0,127] | 0,728 / 0,783 |

- **Lecture fixée avant : sensible à la partition.** L'écart reste en faveur d'OSF sur les 5 tirages
  (+0,042 à +0,070, médiane +0,068), mais son IC exclut 0 sur 4 tirages seulement.
- Le seuil d'OSF varie beaucoup (0,70 à 0,80), celui de SleepFM moins (0,66 à 0,73).
- **Reproductibilité entre machines** : la graine 42 recalculée sur le PC Windows (numpy 2.5) redonne
  les AP du 12 novembre (Mac, numpy 1.26) à 0,001 près et le même écart (+0,068), mais le seuil d'OSF
  passe de 0,764 à 0,804 (sensibilité −3,7 points, précision +3,2 points). Le seuil choisi sur
  40 nuits est fragile ; l'AP, qui ne dépend d'aucun seuil, ne l'est pas.

### IAH ≥ 15 par nuit (12 novembre 2026)

Calibration sur les 40 nuits de validation, un seul passage sur les 100 nuits de test
(54 à IAH ≥ 15), modèles et seuils figés :

| 100 nuits de test | SleepFM | OSF |
|---|---|---|
| Sensibilité IAH ≥ 15 | 83,3 % [72,9 ; 92,3] | 68,5 % [55,2 ; 80,7] |
| Spécificité | 73,9 % [60,0 ; 86,0] | 82,6 % [71,4 ; 92,6] |
| AUC de l'indice | 0,807 | 0,843 (écart +0,036 [−0,050 ; +0,131]) |
| Erreur absolue moyenne sur l'IAH | 9,0 /h | 8,6 /h |

Exploratoire ; confirmation prévue sur NSRR. Détail : [compte rendu](resultats/respiratoire_iah_2026-11-12.md).

### Contrôle externe UCDDB (13 novembre 2026)

25 nuits d'UCDDB (St Vincent's University Hospital, Dublin), aucune exclue, 14 à IAH ≥ 15 ; un seul
passage, règle figée sur PhysioNet appliquée sans réajustement, analyse descriptive
([plan](plans/Plan%20contr%C3%B4le%20externe%20IAH%20UCDDB%20PSG-Audio%2013-11.md), `e9624b5`,
`results/ucddb_ahi.json`).

| 25 nuits | SleepFM | OSF |
|---|---|---|
| Sensibilité IAH ≥ 15 | 0 % (0 sur 14) | **50 %** (7 sur 14) [23 ; 76] |
| Spécificité | 100 % (11 sur 11) | **100 %** (11 sur 11) |
| AUC de l'indice | 0,50 | **0,88** [0,71 ; 1,00] |
| Erreur absolue moyenne sur l'IAH | 22,6 /h | 11,2 /h |
| Biais (estimé − référence) | −22,6 /h | −10,7 /h |

OSF classe bien les nuits mais sous-estime l'IAH. SleepFM ne produit aucune fenêtre positive : ses
voies EEG non calibrées gardent une ligne de base loin de zéro. Un second passage exploratoire avec la
règle v2, qui recentre les voies (`results/ucddb_ahi_v2.json`), ne change rien : OSF AUC 0,89, SleepFM
toujours sans détection.

### Contrôle externe PSG-Audio (26 novembre 2026) : non concluant

Passage unique, règle figée sur PhysioNet appliquée sans réajustement
([plan](plans/Plan%20contr%C3%B4le%20externe%20IAH%20UCDDB%20PSG-Audio%2013-11.md)). 287 patients
listés, 284 évalués, 3 exclus avant le passage pour défaut du fichier source (2 tranches non
contiguës, 1 en-tête EDF illisible). Valeurs par nuit dans `prive/`, jamais publiées.

| 284 nuits (274 à IAH ≥ 15, 10 en dessous) | SleepFM | OSF |
|---|---|---|
| Sensibilité IAH ≥ 15 | 1 % [0 ; 3] | **73 %** [68 ; 78] (201 sur 274) |
| Spécificité | 100 % [69 ; 100] | 100 % [69 ; 100] (10 sur 10) |
| AUC de l'indice | 0,60 | **0,93** [0,88 ; 0,97] |
| Erreur absolue moyenne sur l'IAH | 55,4 /h | 24,0 /h |
| Biais (estimé − référence) | — | −17,2 /h |
| Verdict | non jugé (respiration à basse fréquence, décision du 18-11) | **non concluant** (10 nuits négatives, il en faut 80) |

- La cohorte vient d'une consultation d'apnée : presque tous les patients sont positifs, la
  spécificité ne peut donc pas être jugée. Côté positifs, la borne basse de la sensibilité d'OSF
  (68 %) dépasse 60 %, contrairement à MESA (54 %).
- OSF **sous-estime encore l'IAH** (−17 /h en moyenne), comme sur UCDDB et MESA.

### Robustesse de SleepFM aux canaux (16 novembre 2026)

40 nuits de validation PhysioNet, dégradées pour imiter les cohortes externes ; plan fixé avant, avec
une lecture fixée avant : rédhibitoire si AUC < 0,70 ou plus de la moitié des nuits à taux nul
([plan](plans/Plan%20robustesse%20SleepFM%20canaux%20PhysioNet%2016-11.md),
`results/robustness_sleepfm_channels.json`).

| Condition | AUC du taux | Nuits à taux nul | Rédhibitoire |
|---|---|---|---|
| Intacte | 0,91 | 0 | non |
| EEG réduit comme MESA | 0,95 | 1 | non |
| Respiration à 8 Hz | 0,75 | 25 | oui |
| Voies comme MESA | 0,62 | 33 | oui |
| Voies comme UCDDB | 0,64 | 34 | oui |
| Voies comme SHHS | 0,57 | 37 | oui |

**La respiration enregistrée à basse fréquence rend SleepFM inutilisable pour l'apnée** ; la perte
d'EEG pèse peu. Décision du tuteur (18 novembre) : sur NSRR et PSG-Audio, seul OSF est jugé ;
SleepFM est publié « non jugé ».

### Seconde lecture de l'IAH (20 novembre 2026, hors plan)

Mesures **absentes des plans**, ajoutées après coup : elles n'entrent dans aucun verdict et ne
réajustent ni seuil ni règle. Calculées sur les nuits archivées (`scripts/secondary_reading_ahi.py`,
`src/data/ahi_secondary.py`) ; IC exacts (Clopper-Pearson) pour les proportions, bootstrap par nuit
(1 000 tirages, graine 42) pour F1, AUPRC et pente. Brier : non applicable, les modèles donnent un IAH
estimé et non une probabilité par nuit. Les futures évaluations NSRR et PSG-Audio contiendront la même
section (`secondary_reading`).

| IAH ≥ 15 | PhysioNet test, SleepFM | PhysioNet test, OSF | UCDDB, OSF |
|---|---|---|---|
| Nuits (positives) | 100 (54) | 100 (54) | 25 (14) |
| VPP | 79 % [66 ; 89] | 82 % [68 ; 92] | 100 % [59 ; 100] |
| VPN | 79 % [64 ; 90] | 69 % [55 ; 81] | 61 % [36 ; 83] |
| F1 | 0,81 [0,72 ; 0,88] | 0,75 [0,64 ; 0,84] | 0,67 [0,38 ; 0,87] |
| AUPRC du taux (hasard = prévalence) | 0,77 [0,64 ; 0,90] (0,54) | 0,83 [0,72 ; 0,93] (0,54) | 0,93 [0,82 ; 1,00] (0,56) |
| Pente référence / estimé (1 = juste) | 0,62 [0,45 ; 0,87] | 0,64 [0,45 ; 0,82] | 0,87 [0,61 ; 1,00] |

UCDDB, SleepFM : IAH estimé constant (aucune fenêtre positive), VPN 44 %, AUPRC égale à la
prévalence ; aucune autre mesure n'a de sens.

**Calibration de l'IAH.** Les IAH sévères sont sous-estimés par les deux modèles : sur PhysioNet, pour
les 14 nuits à IAH ≥ 30 (moyenne 46,2 /h), l'estimation moyenne est de 36,8 /h (SleepFM) et 35,2 /h
(OSF) ; sur UCDDB, 32,7 /h pour 48,7 /h (8 nuits). SleepFM surestime les nuits normales (7,4 /h pour
1,9 /h, 17 nuits à IAH < 5), OSF non (2,0 /h).

**Compromis selon le seuil appliqué à l'IAH estimé** (cible : IAH de référence ≥ 15 ; le plan fixe 15) :

| Seuil | PhysioNet SleepFM sens. / spéc. / VPP | PhysioNet OSF sens. / spéc. / VPP | UCDDB OSF sens. / spéc. |
|---|---|---|---|
| 5 /h | 96 % / 30 % / 62 % | 93 % / 57 % / 71 % | 79 % / 82 % |
| 10 /h | 93 % / 57 % / 71 % | 85 % / 74 % / 79 % | 57 % / 100 % |
| **15 /h** | **83 % / 74 % / 79 %** | **69 % / 83 % / 82 %** | **50 % / 100 %** |
| 20 /h | 54 % / 83 % / 78 % | 57 % / 85 % / 82 % | 50 % / 100 % |
| 30 /h | 31 % / 87 % / 74 % | 24 % / 93 % / 81 % | 36 % / 100 % |

Sur UCDDB, OSF sous-estime l'IAH : un seuil de 5 /h sur l'estimation retrouve 11 nuits positives sur
14, au prix de 2 fausses alertes sur 11. Constat descriptif sur 25 nuits ; le seuil figé n'est pas
modifié. Fichiers : `results/*.secondary.json`.

### Confirmation NSRR MESA (24 novembre 2026) : échec au critère

Passage unique le 24 novembre 2026, avec la règle figée sur PhysioNet appliquée sans réajustement
([plan du 13 novembre](plans/Plan%20confirmation%20IAH%20NSRR%20SleepFM%20OSF%2013-11.md) ; marqueur
`results/nsrr_runs/mesa-aef9d758bca2-eda69eb95c16-physionet_median_v2.json`). 2 056 nuits listées :
2 053 évaluées, 3 exclues, et 1 377 à IAH ≥ 15 selon la référence principale du plan. Les valeurs
par nuit restent privées, conformément au DUA NSRR.

| 2 053 nuits | OSF (jugé) | SleepFM (non jugé) |
|---|---|---|
| Sensibilité IAH ≥ 15 | **56 %** [54 ; 59] | 0 % |
| Spécificité | 75 % [72 ; 79] | 100 % |
| AUC de l'indice | 0,72 [0,70 ; 0,74] | 0,54 |
| Erreur absolue moyenne sur l'IAH | 14,4 /h | 21,4 /h |
| VPP / VPN (seconde lecture) | 82 % / 46 % | — |
| Verdict | **échoué** (borne basse de la sensibilité < 60 %) | respiration à basse fréquence |

**OSF classe les nuits mieux que le hasard, mais sous-estime l'IAH**, comme sur UCDDB : il manque
44 % des nuits positives. La définition de la référence pèse lourd :

- notre référence (tous les événements annotés, y compris en éveil) compte **1 377 nuits positives** ;
- l'IAH officiel NSRR en compte 998 à 3 % de désaturation (`ahi_a0h3`) et 692 à 4 % (`ahi_a0h4`) ;
- avec `ahi_a0h3` comme référence, OSF obtiendrait 70 % de sensibilité et 77 % de spécificité.

Cette dernière mesure est une référence secondaire du plan : elle n'entre pas dans le verdict.

Le verdict reste « échoué ». La suite fait l'objet d'un nouveau plan, validé le 24 novembre : une
règle réapprise sur MESA sera confirmée en un seul passage sur 1 600 nuits SHHS-1 jamais vues
([plan du 24 novembre](plans/Plan%20recalibration%20IAH%20MESA%20confirmation%20SHHS-1%2024-11.md)).

### Règle réapprise sur MESA (24 novembre 2026)

Le plan du 24 novembre a été appliqué avec `scripts/fit_mesa_ahi_rule.py`. La validation croisée porte
sur 5 plis de nuits (graine 42), les 2 053 nuits du passage et la référence `ahi_a0h3` (998 nuits
positives). Les prédictions sont toutes hors pli.

| | Sensibilité | Spécificité | Moyenne | AUC |
|---|---|---|---|---|
| A : règle PhysioNet, droite réajustée | 79 % | 65 % | 0,721 | 0,81 |
| **B : sonde OSF réapprise (retenue)** | **84 %** | **67 %** | **0,757** | **0,83** |
| Démographie (âge, sexe, IMC) | — | — | — | 0,71 |
| ODI 3 % seul (2 023 nuits) | — | — | — | 0,98 |

B gagne 0,036 sur A, au-delà du seuil de 0,02 fixé par le plan. Il a été réajusté sur toutes les nuits,
puis figé : seuil de fenêtre 0,645, `IAH = −3,36 + 0,80·x`. La règle reste privée, car elle est
dérivée de NSRR. Sur les 5 plis, le seuil varie de 0,64 à 0,66 et la pente de 0,79 à 0,82.

L'AUC de l'ODI est en partie circulaire, puisque `ahi_a0h3` compte les hypopnées à 3 % de désaturation.
Elle montre tout de même que l'oxymétrie seule suffit presque pour cette cible, alors qu'OSF ne reçoit
pas la SpO2.

Ces chiffres valent sur MESA, la cohorte d'apprentissage. Seul le passage SHHS-1 jugera la règle.

### Confirmation sur SHHS-1 (1er décembre 2026) : échec au critère

Passage unique le 1er décembre 2026, avec la règle réapprise sur MESA appliquée sans réajustement
([plan du 24 novembre](plans/Plan%20recalibration%20IAH%20MESA%20confirmation%20SHHS-1%2024-11.md) ;
marqueur `results/nsrr_runs/shhs1-regle_mesa-869822fd7566-baf28370c8c0.json`).

- **Nuits** : 1 600 tirées au sort, 1 349 évaluées. 251 sont exclues : 250 refusées à l'extraction
  pour la qualité du signal (voies AIRFLOW, ABD ou CHEST plates), et une avec moins d'une heure de
  sommeil.
- **Positives** : 465 nuits (34 %) à IAH ≥ 15 selon `ahi_a0h3`.

Les valeurs par nuit restent privées, conformément au DUA NSRR.

| 1 349 nuits | Règle MESA (OSF) | IC 95 % (bootstrap) |
|---|---|---|
| Sensibilité IAH ≥ 15 | **22 %** (100 / 465) | [17 ; 25] |
| Spécificité | 96 % (845 / 884) | [94 ; 97] |
| AUC de l'indice | 0,75 | [0,72 ; 0,77] |
| Verdict | **échoué** (borne basse de la sensibilité < 60 %) | |

Les intervalles de Clopper-Pearson donnent la même conclusion : sensibilité [18 ; 26], spécificité
[94 ; 97].

**Comparaisons de référence** (sur les mêmes nuits, hors verdict) :

| | AUC | Écart de la règle (IC 95 %) |
|---|---|---|
| Démographie ajustée sur MESA (1 341 nuits) | 0,75 | [−0,04 ; +0,03] |
| ODI 3 % de SHHS-1 | 0,98 | [−0,26 ; −0,20] |

Avec la référence `ahi_a0h4` (281 nuits positives), la sensibilité est de 30 % et la spécificité de 95 %.

**Lecture** :
- **Le seuil ne se transfère pas.** Calé sur MESA, il sous-estime l'IAH sur SHHS-1 et laisse passer
  près de 4 nuits positives sur 5.
- **Le classement des nuits reste faible**, quel que soit le seuil. L'AUC ne dépasse pas celle de l'âge,
  du sexe et de l'IMC seuls. Elle reste très en dessous de l'oxymétrie, en partie par circularité (voir
  plus haut).

Le verdict reste « échoué ». Un nouveau plan, validé par le tuteur le 1er décembre 2026, recale le seuil et
ajoute l'ODI sur ces 1 349 nuits. Il juge ensuite sur 800 nuits SHHS-1 jamais vues, dont 679 analysées
(`configs/nsrr_shhs1_eval800.json`), en comparant les embeddings avec l'ODI contre l'ODI seul.

### Seuil recalé et ODI sur 800 nuits SHHS-1 jamais vues (2 décembre 2026)

Passage unique le 2 décembre 2026, avec trois règles ajustées une seule fois sur les 1 349 nuits
précédentes, puis figées par empreinte avant toute lecture des nouvelles nuits
([plan du 1er décembre](plans/Plan%20seuil%20recalibr%C3%A9%20et%20ODI%20IAH%20SHHS-1%2001-12.md) ;
marqueur `results/nsrr_runs/shhs1-recalibree-b2338711ff60-92c7851abec8.json`).

- **Nuits** : 800 tirées au sort, disjointes des 1 600 précédentes ; 679 évaluées, toutes avec un ODI.
  121 sont refusées à l'extraction pour la qualité du signal.
- **Positives** : 248 nuits (37 %) à IAH ≥ 15 selon `ahi_a0h3`.
- **Seuils figés** : C, IAH estimé par la règle MESA ≥ 2,60 (au lieu de 15) ; A, ODI ≥ 11,5 ; B,
  probabilité ≥ 0,358 (régression sur l'IAH estimé et l'ODI).

| 679 nuits | Sensibilité [IC 95 %] | Spécificité [IC 95 %] | Verdict |
|---|---|---|---|
| C : seuil recalé | 72 % [66 ; 77] | 68 % [64 ; 72] | **réussi** |
| B : embeddings et ODI | 93 % [90 ; 96] | 92 % [89 ; 94] | **réussi** |
| A : ODI seul (référence) | 94 % [91 ; 97] | 90 % [87 ; 93] | — |

IC par bootstrap des nuits ; les intervalles de Clopper-Pearson donnent la même conclusion.

**B contre A** : moyenne de la sensibilité et de la spécificité 0,924 pour B, 0,920 pour A, écart
+0,004 [−0,007 ; +0,014]. **Aucun gain démontré des embeddings sur l'oxymétrie.**

Seconde lecture, hors plan : AUC 0,75 pour l'IAH estimé (C), 0,97 pour l'ODI (A), 0,98 pour B.

**Lecture** :
- **L'échec du 1er décembre venait surtout du seuil.** Recalé dans SHHS-1, il passe le critère sur des
  nuits neuves. C'est une validation interne à SHHS-1 après adaptation, pas un transfert vers un autre
  centre. Le classement des nuits par les embeddings reste faible (AUC 0,75, comme la démographie).
- **Aucun gain démontré sur l'oxymétrie seule.** B réussit largement, mais l'ODI seul aussi. Une partie de
  cette performance est mécanique : la référence `ahi_a0h3` compte les hypopnées avec 3 % de
  désaturation, et l'ODI est coté par un technicien, plus fiable que celui d'une montre.

Décisions du tuteur du 2 décembre 2026 : l'oxymétrie est présentée comme la piste pour l'apnée, avec
l'apport des embeddings non démontré, et la suite passe par l'étude de faisabilité objet connecté.

### Faisabilité objet connecté, phase A : ODI d'une SpO2 de bague ou de montre (9 décembre 2026)

Passage unique le 9 décembre 2026 (code `da08931`), avec les paramètres figés les 7 et 8 décembre avant
toute lecture de nuit
([plan](plans/Plan%20%C3%A9tude%20de%20faisabilit%C3%A9%20objet%20connect%C3%A9%20apn%C3%A9e%2007-12.md) ;
marqueur `results/nsrr_runs/faisabilite_odi_07-12.json` ; rapport agrégé `results/faisabilite_odi.json`).
La SpO2 de la polysomnographie est dégradée selon les erreurs publiées des capteurs, puis un ODI
automatique (désaturations ≥ 3 % par heure de signal valide) est comparé à `ahi_a0h3` ≥ 15.

- **Nuits** : 399 nuits SHHS-1 pour apprendre le seuil (139 positives), 679 nuits SHHS-1 de test
  (248 positives), 499 nuits MESA de test (240 positives) ; une nuit écartée en apprentissage et une
  sur MESA (moins de 4 h de SpO2 valide).
- **Seuils appris** sur les nuits d'apprentissage (moyenne de la sensibilité et de la spécificité) :
  ODI ≥ 9,0 sans dégradation, ≥ 29,3 pour la bague, ≥ 33,6 pour la montre.

| Scénario (SHHS-1, 679 nuits) | Sensibilité [IC 95 %] | Spécificité [IC 95 %] | AUC | Verdict |
|---|---|---|---|---|
| **A2, montre** (erreur 3,5 %, 32 % de la nuit perdue) | 85 % [80 ; 89] | 66 % [61 ; 70] | 0,85 | **réussi** |
| A1, bague (erreur 2 %, 4 % perdus) | 90 % [85 ; 93] | 85 % [81 ; 88] | 0,95 | — |
| A0, ODI automatique sans dégradation | 94 % [90 ; 96] | 83 % [80 ; 87] | 0,95 | — |
| ODI du technicien (même règle de seuil) | 94 % [91 ; 97] | 90 % [87 ; 93] | 0,97 | — |

| Scénario (MESA, 499 nuits, seuils SHHS-1 tels quels) | Sensibilité [IC 95 %] | Spécificité [IC 95 %] | AUC | Verdict |
|---|---|---|---|---|
| **A2, montre** | 78 % [72 ; 82] | 82 % [77 ; 86] | 0,87 | **réussi** |
| A1, bague | 80 % [75 ; 85] | 93 % [89 ; 96] | 0,94 | — |
| A0, ODI automatique sans dégradation | 92 % [88 ; 95] | 81 % [76 ; 86] | 0,95 | — |
| ODI du technicien | 99 % [98 ; 100] | 42 % [36 ; 48] | 0,95 | — |

IC par bootstrap des nuits (1 000 tirages, graine 42) ; les intervalles de Clopper-Pearson donnent la
même conclusion.

**Sensibilité à l'erreur lente** (montre, décalage et pertes inchangés, descriptif, sans verdict) :

| Erreur lente | SHHS-1 : sensibilité / spécificité | MESA : sensibilité / spécificité |
|---|---|---|
| 0 % | 90 % / 87 % | 80 % / 93 % |
| 0,5 % | 91 % / 89 % | 83 % / 92 % |
| 1 % | 92 % / 88 % | 81 % / 95 % |
| 2 % | 79 % / 86 % | 72 % / 92 % |
| 2,87 % (A2) | 85 % / 66 % | 78 % / 82 % |

**Lecture** :
- **La montre passe le critère sur les deux cohortes**, sous l'hypothèse d'erreur du plan. Ce verdict
  dépend des hypothèses de simulation : il ne permet pas, à lui seul, de dire que les montres
  conviennent ou ne conviennent pas en général. Sur SHHS-1,
  la spécificité passe de justesse (borne basse 0,613) : environ une nuit sur trois sans apnée
  significative est signalée à tort.
- **Un seul tirage du bruit** (précision du 15 décembre 2026). Chaque nuit est dégradée une seule fois par
  scénario. Les intervalles ne comptent ni ce hasard, ni l'incertitude du seuil appris sur 399 nuits. Comme la
  spécificité sur SHHS-1 passe de justesse (0,613 pour un minimum de 0,60), un autre tirage pourrait changer le
  verdict ; ce n'est pas mesuré. Chiffres et verdict inchangés.
- **Mesuré le 16 décembre 2026 : le verdict dépend en partie du tirage** ([plan](plans/Plan%20montre%20simul%C3%A9e%20plusieurs%20tirages%2016-12.md) commité avant le calcul,
  code `b759440`, rapport `results/montre_tirages.json`, marqueur `results/nsrr_runs/montre_tirages_16-12.json`).
  Analyse exploratoire sur les mêmes nuits : 500 nouveaux tirages, seuil réappris à chaque fois. **Le critère est
  atteint dans 87,8 % des tirages sur SHHS-1** et 61,4 % sur MESA. Lecture fixée d'avance : la réussite est
  probable, pas acquise. Le verdict publié reste celui du passage unique.

| Montre simulée, 500 tirages : médiane [2,5e ; 97,5e centiles] | SHHS-1 | Tirage publié | MESA | Tirage publié |
|---|---|---|---|---|
| Sensibilité | 75 % [63 ; 86] | 85 % | 68 % [55 ; 80] | 78 % |
| Spécificité | 77 % [62 ; 87] | 66 % | 89 % [78 ; 96] | 82 % |
| AUC | 0,85 [0,82 ; 0,87] | 0,85 | 0,88 [0,85 ; 0,90] | 0,87 |
| Intervalle élargi, sensibilité | [57 ; 88] | — | [51 ; 84] | — |
| Intervalle élargi, spécificité | [59,9 ; 90] | — | [75 ; 98] | — |

  Le seuil va de 33,4 à 35,4 (médiane 34,4 ; publié 33,6). L'AUC bouge peu : c'est surtout le seuil qui déplace
  l'équilibre entre sensibilité et spécificité. Le tirage publié avait un seuil bas, donc une sensibilité plus haute
  que dans 96 % des tirages et une spécificité plus basse que dans 95 %. L'intervalle élargi compte le bruit, le
  seuil et les nuits à la fois.

- **Simulation sans doute optimiste pour le poignet** (ajout du 11 décembre 2026). L'étude d'où viennent les
  paramètres ([ODI, arXiv 2507.08399](https://arxiv.org/abs/2507.08399), 170 patients) mesure l'ODI du vrai
  prototype au poignet : AUC 0,76, sensibilité 82 %, spécificité 58 % (IAH > 15, seuil choisi sur les mêmes
  patients), contre 0,92, 96 % et 70 % au bras. Patients, seuils et calculs d'ODI différents : la comparaison
  est indicative et l'écart ne mesure pas l'erreur de la simulation. Chiffres et verdict de la phase A inchangés.
- **Statut des nuits.** Les 679 nuits SHHS-1 de test sont celles du passage ODI du 2 décembre : sur
  SHHS-1, la phase A **mesure la perte par rapport à ce passage**, ce n'est pas une nouvelle validation
  indépendante (le plan le prévoyait). Les 500 nuits MESA font toutes partie des 2 056 nuits des
  analyses d'apnée du 24 novembre, où l'ODI du technicien avait déjà été regardé (AUC 0,98). Le seuil
  n'a jamais été appris sur MESA, mais ces nuits ne sont pas neuves pour la question de l'oxymétrie :
  le volet MESA se lit comme un **transfert exploratoire** vers un autre centre, pas comme une
  confirmation indépendante.
- **L'erreur lente du capteur pèse plus que les pertes de signal** : avec une erreur lente de 1 % ou
  moins, la montre rejoint la bague malgré un tiers de la nuit perdu. C'est une hypothèse de
  modélisation (bruit corrélé sur 60 s), pas une mesure sur un vrai capteur ; la phase B le vérifiera.
- L'ODI du technicien ne se transfère pas à MESA avec le seuil SHHS-1 (spécificité 42 %) : les
  variables officielles de désaturation ne sont pas calculées de la même façon dans les deux cohortes.
  Lecture descriptive.
- Le résultat reste optimiste pour un produit : la référence `ahi_a0h3` compte les hypopnées avec 3 %
  de désaturation, ce qui avantage tout indice fondé sur la SpO2.

### Faisabilité objet connecté, scénario C : accéléromètre du poignet sur DREAMT (10 décembre 2026)

Passage unique le 10 décembre 2026, de 12 h 40 à 13 h 03 (code `8b5ca9d`), avec les paramètres figés
le même jour avant tout calcul d'indice
([plan](plans/Plan%20%C3%A9tude%20de%20faisabilit%C3%A9%20objet%20connect%C3%A9%20apn%C3%A9e%2007-12.md),
section « Scénario C : paramètres figés » ; marqueur `results/nsrr_runs/faisabilite_dreamt_10-12.json` ;
rapport agrégé `results/faisabilite_dreamt.json`). Sur DREAMT 2.2.0 (bracelet Empatica E4 et
polysomnographie la même nuit), une règle simple compte les chutes d'amplitude respiratoire mesurées
par l'accéléromètre du poignet (sous 70 % de la référence pendant au moins 10 s), par heure de sommeil.
Référence : IAH ≥ 15 de `participant_info.csv`. Deux plis croisés stratifiés (graine 42) : chaque
nuit est lue avec un seuil appris sur l'autre moitié. **Descriptif, sans verdict** : moins de
80 nuits par classe.

- **Nuits** : 82 nuits d'au moins 4 h de sommeil ; 2 écartées pour moins de 4 h de signal valide
  pendant le sommeil ; **80 lues** (39 d'IAH ≥ 15, 41 sous 15).

| Lecture | Nuits | Sensibilité [IC 95 %] | Spécificité [IC 95 %] | AUC |
|---|---|---|---|---|
| **Principale** : chutes par heure de sommeil | 80 | 62 % [45 ; 76] | 59 % [44 ; 74] | 0,76 |
| Bracelet seul : chutes par heure de signal valide | 80 | 62 % [44 ; 76] | 54 % [38 ; 70] | 0,75 |
| Secondaire : nuits d'au moins 2 h de sommeil | 96 | 56 % [42 ; 69] | 60 % [47 ; 75] | 0,72 |

IC par bootstrap des nuits (1 000 tirages, graine 42) ; ils tiennent les deux seuils pour fixés et
sous-estiment donc un peu l'incertitude. Seuils appris : 17,8 et 24,5 chutes par heure de sommeil selon
le pli.

**Lecture** :
- **Le signal existe mais il est faible.** L'indice est plus élevé chez les patients d'IAH ≥ 15
  (médiane 23,6 chutes par heure de sommeil, contre 18,2) et suit l'IAH modérément (corrélation de
  Spearman 0,46). Mais les deux classes se chevauchent largement : la règle compte environ 18 chutes par
  heure même sans apnée significative, donc beaucoup de variations normales passent pour des
  événements.
- **Nettement en dessous de l'oxymétrie** : la montre simulée de la phase A donnait 85 % de
  sensibilité, 66 % de spécificité et une AUC de 0,85 sur SHHS-1. Les deux résultats ne portent pas sur
  les mêmes patients ; l'écart reste net.
- Le résultat tient sans le sommeil de la PSG (indice par heure de signal valide, ce que calculerait un
  bracelet seul) et en gardant presque toutes les nuits (96 nuits).
- **Limite du capteur** : une unité de l'accéléromètre de l'Empatica E4 vaut 0,016 g, du même ordre que
  l'amplitude respiratoire au poignet. On ne peut pas séparer ce qui vient de la règle et ce qui vient
  de la résolution du capteur ; le résultat se lit « signal faible avec ce capteur », pas « l'accéléromètre
  ne convient pas ».
- Les chiffres déclarés par Apple pour sa fonction apnée (sensibilité 66,3 %, spécificité 98,5 %) ne se
  comparent pas directement : autre capteur, autre algorithme, seuil choisi pour la spécificité. Un
  bracelet de recherche n'est pas une Apple Watch.
- **Conséquence pour l'étude** : l'oxymétrie reste la piste principale ; l'accéléromètre seul n'est ni
  exclu ni démontré. Une suite possible : des cohortes avec des capteurs plus récents (cohortes Amazfit
  de Stanford, accès sur demande).

#### Essai exploratoire du 16 décembre 2026 : encodeur AcceleRest, aucun gain démontré

Un encodeur préentraîné sur UK Biobank ([AcceleRest](https://doi.org/10.1038/s44323-026-00116-x)) remplace la règle
simple, sur les mêmes 80 nuits et les mêmes deux moitiés. Un détecteur linéaire d'événements respiratoires est appris
sur une moitié et lit l'autre, puis l'inverse. [Plan](plans/Plan%20acc%C3%A9l%C3%A9rom%C3%A8tre%20AcceleRest%20DREAMT%2016-12.md) commité avant le calcul, un seul passage (code `0ec8cac`),
marqueur `results/nsrr_runs/accelerest_dreamt_16-12.json`, rapport `results/accelerest_dreamt.json`.

| Méthode (80 nuits, pendant le sommeil) | Sensibilité [IC 95 %] | Spécificité [IC 95 %] | AUC, moyenne des deux moitiés [IC 95 %] |
|---|---|---|---|
| Encodeur AcceleRest | 67 % [51 ; 81] | 59 % [44 ; 74] | 0,774 [0,659 ; 0,865] |
| Règle simple du 10 décembre | 62 % [45 ; 76] | 59 % [44 ; 74] | 0,766 [0,650 ; 0,865] |
| **Écart d'AUC, mesure principale** | — | — | **+0,007 [−0,109 ; +0,116]** |

- **Aucun gain démontré.** Suite fixée d'avance : arrêt de l'accéléromètre seul sur DREAMT, sans autre réglage.
- **Ce n'est pas une preuve d'égalité** : l'intervalle laisse possible un écart d'environ 0,11 dans les deux sens.
- Le détecteur reconnaît une partie des événements (AUC par tranche de 30 s : 0,76 et 0,75 selon la moitié). Sans le
  sommeil de la PSG, le résultat est le même (écart +0,002 [−0,121 ; +0,120]).
- Deux méthodes très différentes arrivent au même niveau. Cela évoque une limite du signal de ce bracelet plutôt que
  de la règle, sans le prouver. La séparer de celle de l'accéléromètre demande un capteur plus récent.

Source : DREAMT 2.2.0, PhysioNet, DOI 10.13026/3f7y-2d80 ; citations dans
[ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md).

#### Essai exploratoire du 23 décembre 2026 : pouls optique lu par PaPaGei, moins bien que l'accéléromètre

Le pouls optique (BVP, 64 Hz) du même bracelet est lu par l'encodeur préentraîné
[PaPaGei-S](https://github.com/Nokia-Bell-Labs/papagei-foundation-model) (5,8 millions de paramètres, figé, jamais
entraîné sur DREAMT), sur les mêmes 80 nuits et les mêmes deux moitiés. [Plan](plans/Plan%20pouls%20optique%20PaPaGei%20DREAMT%2023-12.md)
gelé avec son code avant le calcul, un seul passage (code `a04211d`), marqueur `results/nsrr_runs/papagei_dreamt_23-12.json`,
rapport `results/papagei_dreamt.json`.

| Méthode (80 nuits, pendant le sommeil) | Sensibilité [IC 95 %] | Spécificité [IC 95 %] | AUC, moyenne des deux moitiés [IC 95 %] |
|---|---|---|---|
| Pouls optique, PaPaGei | 54 % [37 ; 70] | 49 % [33 ; 65] | 0,547 [0,408 ; 0,681] |
| Règle simple de l'accéléromètre (10 décembre) | 62 % [45 ; 76] | 59 % [44 ; 74] | 0,766 [0,650 ; 0,865] |
| **Écart d'AUC, mesure principale** | — | — | **−0,220 [−0,394 ; −0,049]** |

- **Moins bien que l'accéléromètre.** Face à AcceleRest, écart −0,227 [−0,374 ; −0,082]. Suite fixée d'avance :
  sans oxymétrie, le poignet s'arrête sur DREAMT ; l'apnée passe par l'oxymétrie d'un vrai capteur (phase B).
- Le détecteur reconnaît à peine les événements (AUC par tranche de 30 s : 0,58 et 0,53 selon la moitié) ; corrélation
  avec l'IAH : Spearman 0,14.
- Stades de sommeil à quatre classes (seconde mesure du plan) : κ 0,09 pour PaPaGei, 0,30 pour AcceleRest, 0,31 pour
  les deux ensemble. Le pouls optique n'ajoute presque rien.
- Coût : 6,9 s par nuit en médiane (20,4 s au plus) sur ce PC sans carte graphique ; fichier de 23,3 Mo.
- Essai descriptif : nuits déjà lues, moins de 80 nuits par classe, aucun verdict sur le critère du projet.

Source : DREAMT 2.2.0, PhysioNet, DOI 10.13026/3f7y-2d80 ; PaPaGei (Nokia Bell Labs, ICLR 2025) ; citations dans
[ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md).

### Montre actimètre et oxymètre de doigt sur MESA (24 décembre 2026) : aucun gain démontré de la montre

Dans MESA, chaque personne a porté chez elle, la même nuit que la polysomnographie, une montre actimètre (Actiwatch
Spectrum) et un oxymètre de doigt. Question : le sommeil vu par la montre améliore-t-il la classe de sévérité estimée
par l'oxymètre seul ? [Plan](plans/Plan%20montre%20et%20oxym%C3%A8tre%20MESA%2024-12.md) gelé avec son code avant tout
calcul, un seul passage (code `c25b993`), marqueur `results/nsrr_runs/montre_oxymetre_mesa_24-12.json`, rapport
`results/montre_oxymetre_mesa.json`. 447 des 499 nuits de test du 7 décembre (51 sans montre ou sans alignement, 2 avec
moins de 4 h de SpO2 valide montre portée) ; 96, 135, 119 et 97 nuits dans les classes < 5, 5-15, 15-30 et ≥ 30.

| Méthode (447 nuits) | κ pondéré, 4 classes | AUC, IAH ≥ 15 | Sensibilité / spécificité à 15 | Erreur absolue médiane |
|---|---|---|---|---|
| E1, oxymètre seul, ODI brut | 0,790 | 0,954 | 70 % / 97 % | 4,3 |
| E2, oxymètre + algorithme de la montre, brut | 0,799 | 0,959 | 69 % / 98 % | 4,4 |
| C, oxymètre seul, appris | 0,838 | 0,953 | 85 % / 91 % | 3,1 |
| M, oxymètre + montre, appris | 0,845 | 0,958 | 87 % / 91 % | 2,8 |
| **Écart M − C, mesure principale** | **+0,007 [−0,009 ; 0,024]** | — | — | — |

- **Aucun gain démontré de la montre.** Suite fixée d'avance : l'oxymètre seul reste la référence, et la phase B garde
  l'oxymétrie comme voie.
- Pourquoi : la montre voit trop de sommeil. Sommeil médian selon la montre 450 min, selon la polysomnographie 361 min :
  l'éveil calme compte comme du sommeil, et le dénominateur de l'ODI change à peine (83 % de l'enregistrement en
  médiane).
- Descriptif, sans intervalle prévu au plan : l'apprentissage de l'échelle sur des nuits notées (C contre E1) pèse
  plus que la montre (κ 0,838 contre 0,790 ; sensibilité 85 % contre 70 %).
- SpO2 dégradée comme une montre (scénario A2 du 7 décembre) : écart M − C +0,020 [−0,003 ; 0,044], aucun gain
  démontré non plus. L'ODI brut y devient inutilisable (κ 0,09 : presque toutes les nuits passent au-dessus de 30),
  alors que l'ODI appris garde κ 0,65.
- Pas une validation indépendante : nuits et IAH déjà connus, C et M appris sur ces nuits en validation croisée à
  5 blocs. L'oxymètre est celui de la polysomnographie.

Source : MESA Sleep, NSRR (Chen et al., *Sleep* 2015 ; Zhang et al., *JAMIA* 2018).

### ODI appris sur SHHS-1 contre ODI brut des oxymètres (24 décembre 2026) : gain net sur MESA

L'existant pour l'apnée sur objet porté est l'oxymètre seul, dont l'ODI est lu tel quel comme estimation de l'IAH. Ici,
l'échelle de l'ODI est apprise une fois sur 399 nuits SHHS-1 (régression de log(1 + IAH) sur log(1 + ODI)), puis
appliquée telle quelle à 499 nuits MESA, une autre cohorte, avec un autre oxymètre.
[Plan](plans/Plan%20ODI%20appris%20contre%20ODI%20brut%20SHHS-1%20MESA%2024-12.md) gelé avec son code avant le calcul,
un seul passage (code `548d4fc`), marqueur `results/nsrr_runs/odi_appris_shhs1_mesa_24-12.json`, rapport
`results/odi_appris_shhs1_mesa.json`.

| SpO2 telle quelle | κ pondéré, 4 classes | Sensibilité / spécificité à 15 | Erreur absolue médiane | Bien classées, 15-30 / ≥ 30 |
|---|---|---|---|---|
| MESA, ODI brut | 0,787 | 69 % / 98 % | 4,3 | 51 % / 44 % |
| MESA, ODI appris sur SHHS-1 | 0,842 | 79 % / 95 % | 2,9 | 60 % / 70 % |
| **MESA, écart appris − brut (principal)** | **+0,056 [0,034 ; 0,077]** | — | — | — |
| SHHS-1 test (679 nuits), ODI brut | 0,760 | 60 % / 98 % | 3,2 | 39 % / 40 % |
| SHHS-1 test, ODI appris | 0,811 | 76 % / 95 % | 2,7 | 54 % / 62 % |
| SHHS-1 test, écart appris − brut | +0,050 [0,028 ; 0,073] | — | — | — |

- **Gain net, fixé d'avance comme principal.** L'ODI brut sous-estime l'IAH : il manque une nuit sur trois au-dessus de
  15 et classe moins de la moitié des nuits sévères (≥ 30) comme telles. L'échelle apprise corrige surtout ces deux
  classes, sans changer l'ordre des nuits (AUC 0,955 dans les deux cas), au prix de 3 points de spécificité.
- SpO2 dégradée comme une montre (scénario A2) : l'ODI brut devient inutilisable (κ 0,08 sur MESA, toutes les nuits
  au-dessus de 15), l'ODI appris remonte à κ 0,54 (écart +0,46 [0,41 ; 0,51]) mais ne détecte que 36 % des nuits
  au-dessus de 15. Une montre bruitée reste loin d'un oxymètre de doigt.
- Descriptif : l'ODI du technicien de la polysomnographie, lu de la même façon, donne κ 0,70 sur MESA et 0,86 sur
  SHHS-1.
- Pas une validation indépendante : nuits et IAH déjà connus, et l'écart observé le matin même sur MESA a suggéré cet
  essai. L'apprentissage reste sur une autre cohorte que le test principal. L'oxymètre est celui de la
  polysomnographie, au doigt.

Source : SHHS et MESA Sleep, NSRR (Quan et al., *Sleep* 1997 ; Chen et al., *Sleep* 2015 ; Zhang et al., *JAMIA* 2018).

### ODI appris sur SHHS-1, à Athènes et à Dublin (24 décembre 2026) : aucun gain démontré à Athènes

Même échelle de l'ODI, apprise sur les 399 nuits SHHS-1 de l'essai précédent, appliquée telle quelle à deux centres
hospitaliers européens : Athènes (PSG-Audio, test principal) et Dublin (UCDDB, 25 nuits, descriptif). IAH de référence
du 26 et du 13 novembre, figés par empreinte.
[Plan](plans/Plan%20ODI%20appris%20Ath%C3%A8nes%20Dublin%2024-12.md) gelé avec son code avant tout calcul d'ODI sur ces
centres, un seul passage (code `d960751`), marqueur `results/nsrr_runs/odi_appris_athenes_dublin_24-12.json`, rapport
`results/odi_appris_athenes_dublin.json`.

| SpO2 telle quelle | κ pondéré, 4 classes | Sensibilité / spécificité à 15 | Erreur absolue médiane | Biais médian | Bien classées, 15-30 / ≥ 30 |
|---|---|---|---|---|---|
| Athènes (212 nuits), ODI brut | 0,361 | 69 % / 100 % | 22,3 | −22,3 | 11 % / 55 % |
| Athènes, ODI appris sur SHHS-1 | 0,386 | 75 % / 90 % | 17,9 | −13,9 | 14 % / 61 % |
| **Athènes, écart appris − brut (principal)** | **+0,024 [−0,011 ; 0,059]** | — | — | — | — |
| Dublin (25 nuits), ODI brut | 0,751 | 86 % / 91 % | 6,1 | −5,8 | 83 % / 63 % |
| Dublin, ODI appris sur SHHS-1 | 0,833 | 93 % / 82 % | 5,4 | −2,2 | 83 % / 88 % |
| Dublin, écart appris − brut | +0,082 [−0,029 ; 0,230] | — | — | — | — |

- **Aucun gain démontré à Athènes, lecture fixée d'avance.** L'écart va dans le sens de l'échelle apprise, mais son
  intervalle contient zéro. À Athènes, l'ODI sous-estime fortement l'IAH (biais médian −22) : l'échelle apprise sur
  SHHS-1 en corrige une partie (−14), pas assez. Le centre est très sévère (174 nuits sur 212 à 30 ou plus) et sa
  cotation de l'IAH ne se déduit pas de celle de SHHS-1.
- Dublin : même sens, intervalle trop large sur 25 nuits pour conclure, comme prévu au plan.
- Descriptif, à Athènes : OSF sur la polysomnographie complète donne κ 0,298 sur les mêmes classes ; l'oxymètre seul
  fait au moins autant (0,361 brut, 0,386 appris). Ce n'est pas une comparaison testée.
- 72 nuits d'Athènes exclues, avec moins de 4 h de SpO2 valide, selon la règle du plan.
- Avec l'essai sur MESA : l'échelle apprise se transporte d'une cohorte américaine à l'autre, pas démontré vers un
  centre hospitalier européen sans recalage local, comme pour les outils comparés le 23 décembre.

Source : PSG-Audio, Korompili et al., Scientific Data 2021, DOI 10.1038/s41597-021-00977-w ; UCDDB, PhysioNet ;
SHHS, NSRR ; citations dans [DROITS_DONNEES.md](DROITS_DONNEES.md).

### ODI recalé par centre à Athènes et oxymètre grand public sur MESA (24 décembre 2026) : 50 nuits locales suffisent, l'oxymètre grand public non concluant

Deux questions posées après l'essai précédent. A : un centre peut-il recaler lui-même l'échelle de l'ODI sur quelques
nuits notées par ses soins ? B : l'échelle tient-elle avec un oxymètre grand public, au signal lissé et arrondi ?
[Plan](plans/Plan%20ODI%20recal%C3%A9%20par%20centre%20et%20oxym%C3%A8tre%20grand%20public%2024-12.md) gelé avec son
code avant tout calcul, un seul passage (code `0bc48b3`), marqueur
`results/nsrr_runs/odi_recale_grand_public_24-12.json`, rapport `results/odi_recale_grand_public.json`.

**A. Recalage local à Athènes (212 nuits, test principal à 50 nuits).** Échelle réapprise sur n nuits du centre, évaluée
sur les autres, vingt tirages en plis croisés ; comparée à l'échelle SHHS-1 telle quelle sur les mêmes nuits.

| Nuits locales pour recaler | κ pondéré moyen, 4 classes | Écart avec l'échelle SHHS-1 | κ, décalage seul (descriptif) |
|---|---|---|---|
| Aucune (échelle SHHS-1 telle quelle) | 0,386 | — | — |
| 10 | 0,521 | +0,135 [0,025 ; 0,225] | 0,572 |
| 25 | 0,556 | +0,171 [0,037 ; 0,278] | 0,602 |
| **50 (principal)** | **0,599** | **+0,214 [0,079 ; 0,323]** | 0,605 |
| 100 | 0,617 | +0,231 [0,091 ; 0,342] | 0,613 |

- **Recaler l'échelle sur 50 nuits notées du centre améliore nettement la classe de sévérité à Athènes, lecture fixée
  d'avance.** Le gain apparaît dès 10 nuits ; la sensibilité au seuil de 15 passe de 75 % à 99 % en moyenne (spécificité
  non rapportée par le plan pour le recalage local).
- Un simple décalage, sans changer la pente, fait aussi bien : ce qui différait à Athènes était surtout le niveau de
  l'IAH pour un même ODI, conforme au biais de −14 vu dans l'essai précédent.
- Conséquence pratique : un centre qui adopte l'outil note une cinquantaine de nuits par polysomnographie, et
  l'échelle s'ajuste à sa cotation.

**B. Oxymètre grand public sur MESA (499 nuits).** SpO2 moyennée sur les 16 s précédentes puis arrondie au point, avec
une échelle réapprise sur SHHS-1 dégradée de la même façon ; comparée à la SpO2 telle quelle. Marge de non-infériorité
de 0,05 de κ.

| SpO2 sur MESA | κ, ODI brut | κ, ODI appris | Écart appris avec la SpO2 telle quelle |
|---|---|---|---|
| Telle quelle | 0,787 | 0,842 | — |
| **Grand public : lissée 16 s, arrondie (principal)** | 0,685 | 0,788 | **−0,054 [−0,078 ; −0,030]** |
| Arrondie seulement | 0,787 | 0,790 | −0,052 [−0,076 ; −0,030] |
| Lissée 8 s | 0,667 | 0,796 | −0,047 [−0,069 ; −0,026] |
| Lissée 16 s | 0,542 | 0,762 | −0,080 [−0,109 ; −0,053] |
| Un point toutes les 4 s | 0,763 | 0,842 | −0,001 [−0,009 ; 0,007] |

- **Non concluant, lecture fixée d'avance : une perte de plus de 0,05 de κ n'est pas exclue avec un oxymètre grand
  public.** La perte est réelle (intervalle entièrement sous zéro) et voisine de la marge.
- L'échelle apprise rattrape une grande part de la perte : sans elle, l'ODI brut tombe à 0,685 (0,542 avec un lissage de
  16 s seul), parce que le lissage efface les petites désaturations.
- La SpO2 de MESA est déjà en points entiers : l'arrondi n'y change pas l'ODI brut (0,787). La perte de la variante
  « arrondie seulement » vient donc de l'échelle réapprise sur la SpO2 de SHHS-1 arrondie, pas du signal de MESA ; une
  part de la perte principale a probablement la même origine. Constat après lecture, non testé. Un point toutes les 4 s
  ne coûte rien.
- Le signal grand public reste simulé à partir d'un oxymètre médical ; un vrai appareil grand public porté la même nuit
  reste à mesurer (phase B).

**C. Coût.** Lecture de la SpO2, ODI et échelle : 0,10 s par nuit en médiane (au plus 0,14 s, 20 nuits MESA), sur le
processeur d'un PC portable, sans carte graphique.

Source : PSG-Audio, Korompili et al., Scientific Data 2021, DOI 10.1038/s41597-021-00977-w ; MESA et SHHS, NSRR ;
citations dans [DROITS_DONNEES.md](DROITS_DONNEES.md).

## Stades sans EEG : polygraphie et ECG seul (28 décembre 2026)

Question : un polygraphe ou un capteur d'ECG, sans EEG, peut-il estimer la durée de sommeil mieux que le temps
d'enregistrement, que les polygraphes utilisent à la place ? OSF reçoit les mêmes nuits avec seulement les voies
gardées (les autres mises à zéro), puis sa sonde est réapprise sur des nuits notées du centre. Plans gelés avec leur
code avant toute lecture d'un stade, un seul passage chacun (code `b77c579`), marge de 15 min sur l'erreur de durée de
sommeil.

### Athènes, PSG-Audio : plus juste, gain sous la marge

[Plan](plans/Plan%20stades%20sans%20EEG%20polygraphie%20Ath%C3%A8nes%2026-12.md), marqueur
`results/nsrr_runs/stades_polygraphie_athenes_26-12.json`, rapport `results/staging_polygraphy_psgaudio.json`.
184 patients pour réapprendre la sonde, 100 pour le test ; polygraphie = ECG, sangles abdominale et thoracique, débit.

| Durée de sommeil, 100 nuits de test | Erreur absolue moyenne |
|---|---|
| Temps d'enregistrement | 23,3 min |
| **Polygraphie, sonde réapprise sur 100 nuits (principal)** | **11,3 min** |
| Écart | **−12,0 min [−15,0 ; −8,6]** |

- **Plus juste, mais gain trop faible pour compter en pratique, lecture fixée d'avance** : l'intervalle est entièrement
  du côté du gain, le gain moyen reste sous 15 min.
- Effet sur l'IAH (descriptif) : divisé par le sommeil estimé plutôt que par le temps d'enregistrement, la bonne classe
  de sévérité passe de 95 % à 97 % des nuits, le κ pondéré de 0,854 à 0,905, le biais médian de −3,7 à −0,2.

| Stades, κ moyen | 25 nuits | 100 nuits | 184 nuits |
|---|---|---|---|
| PSG complète | 0,415 | 0,515 | 0,509 |
| Polygraphie | 0,241 | 0,334 | 0,379 |
| ECG seul | 0,045 | 0,083 | 0,217 |

- Sans EEG, les stades fins se dégradent nettement : à 100 nuits, −0,18 [−0,21 ; −0,15] de κ en polygraphie, −0,43
  [−0,47 ; −0,39] à l'ECG seul. L'ECG seul ne suffit pas à Athènes (erreur de durée de sommeil 17,7 min, descriptif).

### La Haye, HMC : l'ECG seul nettement plus juste

[Plan](plans/Plan%20stades%20ECG%20seul%20La%20Haye%2026-12.md), marqueur
`results/nsrr_runs/stades_ecg_la_haye_26-12.json`, rapport `results/staging_ecg_hmc.json`. 151 nuits en plis croisés
(plis du 17 décembre).

| Durée de sommeil, 151 nuits | Erreur absolue moyenne |
|---|---|
| Temps d'enregistrement | 78,4 min |
| **ECG seul, sonde réapprise sur 100 nuits (principal)** | **52,9 min** |
| Écart | **−25,5 min [−38,2 ; −10,1]** |

- **La durée de sommeil estimée avec l'ECG seul est nettement plus juste que le temps d'enregistrement, lecture fixée
  d'avance** : intervalle entièrement du côté du gain, gain moyen au-dessus de 15 min. Le bas de l'intervalle (10 min)
  reste sous la marge : le gain est sûr, sa taille imprécise.

| Stades, κ moyen | 25 nuits | 50 nuits | 100 nuits |
|---|---|---|---|
| PSG complète | 0,708 | 0,717 | 0,726 |
| ECG seul | 0,191 | 0,266 | 0,317 |

### Lecture d'ensemble

Sans EEG, les stades fins restent faibles. La durée de sommeil, elle, est plus juste que le temps d'enregistrement dans
les deux centres ; le gain dépasse la marge de 15 min à La Haye, où les enregistrements débordent largement le sommeil,
pas à Athènes. Les représentations restent calculées sur une PSG dont on a retiré des voies : un vrai polygraphe porté
reste à mesurer.

Source : PSG-Audio, Korompili et al., Scientific Data 2021, DOI 10.1038/s41597-021-00977-w ; HMC, Alvarez-Estevez et
Rijsman, PhysioNet ; citations dans [DROITS_DONNEES.md](DROITS_DONNEES.md).

## Comparaison exploratoire avec OSF

Mêmes 100 nuits de test, mêmes fenêtres et mêmes sondes ; seule la représentation change
(critère fixé avant le calcul, `docs/OSF_COMPARISON.md`). Avec le BiGRU, **OSF obtient κ 0,717
contre 0,664 pour SleepFM, écart +0,052 [+0,032 ; +0,073]**, et fait mieux sur les 5 stades,
alors que 4 de ses 12 canaux manquent dans PhysioNet 2018. Résultat exploratoire, à confirmer
sur MESA ou SHHS : [détail](OSF_COMPARISON.md#option-a--résultat-passage-unique-critère-fixé-avant).

### Confirmation sur MESA (26 novembre 2026) : aucune différence démontrée

Passage unique du [plan du 25 novembre](plans/Plan%20stadification%20SleepFM%20OSF%20MESA%2025-11.md)
(code `d7e6792`, `results/staging_mesa.json`). Découpage tiré au sort avant tout calcul : 1 556 nuits
d'apprentissage, 500 de test (629 439 fenêtres, 89 non stadifiées retirées). Mêmes sondes et réglages
que sur PhysioNet 2018, apprises sur MESA ; IC par bootstrap apparié par nuit (1 000 tirages).

| 500 nuits de test, κ 5 classes | SleepFM | OSF | OSF − SleepFM [IC 95 %] |
|---|---|---|---|
| **BiGRU (critère principal)** | **0,772** | **0,766** | **−0,005 [−0,014 ; +0,003]** |
| Logistique | 0,638 | 0,657 | +0,019 [+0,010 ; +0,028] |
| BiGRU appris sur PhysioNet, appliqué à MESA | 0,298 | 0,568 | — |
| Logistique apprise sur PhysioNet, appliquée à MESA | 0,300 | 0,376 | +0,076 [+0,059 ; +0,090] |

- **Critère principal : aucune différence démontrée.** L'avantage d'OSF vu sur PhysioNet 2018
  (+0,052) ne se retrouve pas sur MESA, où ses 12 canaux sont présents. La règle du 12 novembre,
  prévue si OSF restait au-dessus, ne s'applique pas.
- Secondaires : avec le BiGRU, SleepFM a un F1 macro un peu plus haut (0,738 contre 0,710, écart
  −0,028 [−0,037 ; −0,020]) et un κ 4 classes un peu plus haut (0,826 contre 0,816). Avec la
  logistique, OSF est un peu au-dessus. Les écarts restent de l'ordre de 0,01 à 0,03.
- F1 par stade, BiGRU (SleepFM / OSF) : éveil 0,94 / 0,94, N1 0,43 / 0,38, N2 0,83 / 0,83,
  N3 0,63 / 0,53, REM 0,85 / 0,87.
- **Les sondes ne se transfèrent pas d'un centre à l'autre** : apprises sur PhysioNet, elles perdent
  beaucoup sur MESA, surtout SleepFM (κ 0,30). Il faut réapprendre la sonde sur chaque cohorte.
- κ du BiGRU selon `ahi_a0h3` (SleepFM / OSF) : < 5, 0,785 / 0,800 (110 nuits) ; 5 à 15, 0,787 / 0,769
  (149) ; 15 à 30, 0,773 / 0,765 (135) ; ≥ 30, 0,727 / 0,723 (106). La stadification se dégrade un
  peu avec l'apnée, de la même façon pour les deux modèles.

### Confirmation sur SHHS-1 (3 décembre 2026) : OSF au-dessus

Passage unique du [plan du 3 décembre](plans/Plan%20stadification%20SleepFM%20OSF%20SHHS-1%2003-12.md)
(code `69cd4a8`, lancé le 3 décembre, fini le 7 décembre ; `results/staging_shhs1.json`). Listes déjà
figées, sans nouveau tirage : 1 350 nuits d'apprentissage, 679 de test (692 260 fenêtres, 39 non
stadifiées retirées). Mêmes sondes et réglages que sur MESA, apprises sur SHHS-1 ; IC par bootstrap
apparié par nuit (1 000 tirages).

| 679 nuits de test, κ 5 classes | SleepFM | OSF | OSF − SleepFM [IC 95 %] |
|---|---|---|---|
| **BiGRU (critère principal)** | **0,768** | **0,798** | **+0,030 [+0,024 ; +0,036]** |
| Logistique | 0,587 | 0,724 | +0,137 [+0,129 ; +0,145] |
| BiGRU appris sur MESA, appliqué à SHHS-1 | 0,373 | 0,738 | +0,365 [+0,348 ; +0,380] |
| BiGRU appris sur PhysioNet, appliqué à SHHS-1 | 0,176 | 0,734 | +0,558 [+0,544 ; +0,573] |
| Logistique apprise sur PhysioNet, appliquée à SHHS-1 | 0,066 | 0,647 | +0,580 [+0,569 ; +0,593] |

- **Critère principal : OSF au-dessus.** Conséquence fixée avant le calcul : OSF, au-dessus sur deux
  cohortes sur trois et sans différence démontrée sur MESA, devient la représentation
  recommandée (768 dimensions contre 1 536), SleepFM reste décrit.
- **Statut : externe exposé pour OSF.** 588 des 679 nuits de test ont servi au préentraînement d'OSF
  (section du 7 décembre du plan, écrite avant le résultat, `e531696`). L'écart n'est donc pas attribué
  à la seule représentation.
- **Lecture exploratoire** (définie le 7 décembre avant le résultat d'OSF) : même BiGRU, même écart,
  selon que la nuit de test a servi ou non à l'apprentissage ou à la validation du préentraînement d'OSF.

  | Nuits de test | Nuits | SleepFM | OSF | OSF − SleepFM [IC 95 %] |
  |---|---|---|---|---|
  | non vues par OSF | 91 | 0,743 | 0,772 | +0,029 [+0,008 ; +0,049] |
  | vues par OSF | 588 | 0,772 | 0,802 | +0,030 [+0,023 ; +0,037] |

  L'écart est le même sur les nuits qu'OSF n'a jamais vues : l'exposition ne semble pas l'expliquer.
  C'est un indice sur 91 nuits, pas une confirmation.
- Transfert MESA → SHHS-1, SleepFM : κ MESA reproduit à 0,7717 (référence 0,7717) ; perte 0,395
  [IC de l'écart −0,409 ; −0,381] : **non transférable** (lecture descriptive, seuil 0,02 fixé avant).
- Transfert MESA → SHHS-1, OSF : κ MESA reproduit à 0,7662 (référence 0,7662) ; perte 0,060
  [IC de l'écart −0,066 ; −0,055] : **non transférable** (lecture descriptive, seuil 0,02 fixé avant).
  La sonde se réapprend donc sur chaque centre, pour les deux modèles.
- Secondaires, BiGRU : F1 macro 0,740 / 0,777 (écart +0,037 [+0,032 ; +0,042]) ; κ 4 classes
  0,791 / 0,818 (écart +0,027 [+0,021 ; +0,034]).
- F1 par stade, BiGRU (SleepFM / OSF) : éveil 0,91 / 0,93, N1 0,34 / 0,45, N2 0,84 / 0,86,
  N3 0,76 / 0,75, REM 0,85 / 0,89.
- κ du BiGRU selon `ahi_a0h3` (SleepFM / OSF) : < 5, 0,781 / 0,819 (191 nuits) ; 5 à 15,
  0,771 / 0,793 (240) ; 15 à 30, 0,770 / 0,796 (148) ; ≥ 30, 0,735 / 0,774 (100).

### Combien de nuits annotées pour réapprendre la sonde ? (27 novembre 2026, descriptif)

Analyse du [plan du 26 novembre](plans/Plan%20courbe%20d'apprentissage%20sonde%20MESA%2026-11.md)
(code `d794a4c`, `results/staging_learning_curve_mesa.json`). Sonde BiGRU réapprise sur 50 à 800 nuits
MESA tirées au sort parmi les 1 556, mêmes 500 nuits de test et mêmes réglages que ci-dessus. Ces
nuits de test avaient déjà été évaluées : c'est une description, pas une confirmation.

| κ 5 classes (min – max des tirages) | OSF | SleepFM |
|---|---|---|
| 50 nuits (3 tirages) | 0,643 – 0,713 | 0,589 – 0,659 |
| 100 nuits (3 tirages) | 0,685 – 0,725 | 0,701 – 0,708 |
| 200 nuits (3 tirages) | 0,733 – 0,743 | 0,696 – 0,737 |
| 400 nuits (3 tirages) | 0,742 – 0,754 | 0,750 – 0,752 |
| 800 nuits (1 tirage) | 0,767 | 0,765 |
| Référence, 1 556 nuits | 0,766 | 0,772 |
| Cible (référence − 0,02) | 0,746 | 0,752 |

- **Taille suffisante, lecture fixée avant : 800 nuits pour les deux modèles.** À 400 nuits, le moins
  bon tirage manque la cible de peu (OSF 0,742 pour 0,746 ; SleepFM 0,750 pour 0,752) ; la médiane est
  à 0,014 (OSF) et 0,020 (SleepFM) sous la référence.
- À 800 nuits, un seul tirage : la condition « tous les tirages » ne porte que sur lui. C'est un ordre
  de grandeur pour un centre comme MESA, pas une garantie.
- À 50 et 200 nuits, OSF est un peu au-dessus ; à 100, 400 et 800 nuits, les deux modèles sont proches.
- Durée : 13 h 30 sur le PC (OSF environ 3 h, SleepFM environ 10 h 30), plus que les 4 à 6 h estimées
  dans le plan ; l'apprentissage de SleepFM s'allonge nettement avec la taille.

## Outils existants : répétition sur PhysioNet (18 décembre 2026, exploratoire)

[Plan écrit avant le calcul](plans/Plan%20r%C3%A9p%C3%A9tition%20outils%20existants%20PhysioNet%2017-12.md),
[résultat](../results/tools_rehearsal_physionet2018.json). **Aucun verdict** : les 100 nuits de test PhysioNet étaient
déjà connues et les réglages de la sonde BiGRU ont été choisis sur PhysioNet. Cinq plis croisés par patient ; κ sur les
100 nuits, écart et IC 95 % par bootstrap apparié sur les patients (1 000 tirages). Le calcul a été lancé avant le commit
du script (`code_modified=true` dans le JSON, commit de base `598e977`) ; le script publié est celui de `52af67e`.

| Nuits d'adaptation | OSF − SLEEPYLAND réappris (témoin) | OSF − YASA réappris (témoin) | OSF − ensemble SLEEPYLAND | OSF − U-Sleep | OSF − YASA |
|---|---|---|---|---|---|
| 10 | −0,059 [−0,078 ; −0,040] | +0,038 [+0,016 ; +0,061] | −0,025 [−0,044 ; −0,007] | −0,012 [−0,033 ; +0,009] | +0,017 [−0,003 ; +0,038] |
| 25 | −0,046 [−0,066 ; −0,029] | +0,029 [+0,007 ; +0,052] | −0,012 [−0,033 ; +0,006] | +0,001 [−0,021 ; +0,023] | +0,030 [+0,007 ; +0,054] |
| 50 | −0,037 [−0,050 ; −0,023] | +0,036 [+0,014 ; +0,058] | +0,009 [−0,010 ; +0,027] | +0,022 [+0,000 ; +0,043] | +0,051 [+0,030 ; +0,075] |
| 80 | −0,036 [−0,054 ; −0,019] | +0,029 [+0,006 ; +0,056] | +0,013 [−0,008 ; +0,033] | +0,026 [+0,002 ; +0,049] | +0,055 [+0,032 ; +0,082] |

Outils non adaptés : κ 0,674 (ensemble SLEEPYLAND), 0,661 (U-Sleep), 0,632 (YASA). Tirages : trois par taille, un à 80.

Lecture : adapté avec 50 nuits ou plus, OSF dépasse U-Sleep et YASA tels quels, et rejoint l'ensemble SLEEPYLAND sans
s'en distinguer. Mais **le témoin SLEEPYLAND réappris avec les mêmes nuits fait mieux qu'OSF à toutes les tailles**
(de 0,036 à 0,059 de κ). Sur ces nuits, le gain vient de l'adaptation au centre, pas d'OSF. Le passage unique sur
PSG-Audio et HMC dira si cela se confirme sur des nuits jamais lues ; les plans restent inchangés.

### Réglage avant le gel : présélection (21 décembre 2026, exploratoire)

[Plan écrit avant tout essai](plans/Plan%20r%C3%A9glage%20avant%20gel%20outils%20existants%2018-12.md),
[résultat](../results/tuning_tools_before_freeze.json). **Aucun verdict** : nuits de développement seulement,
400 nuits d'apprentissage PhysioNet et 99 nuits DCSM (Copenhague, une nuit refusée par le contrôle d'amplitude). Ni
PSG-Audio ni HMC ne sont lus. Cinq plis par patient, 50 nuits d'adaptation, graine 1. Chaque essai change la sonde à
l'identique pour OSF et pour le témoin SLEEPYLAND réappris. Le calcul a été repris après une coupure du PC ; les essais
déjà finis sont gardés (`resumed` dans le JSON), et le code de base est `144ec26` avec des modifications locales
(`code_modified=true`) qui ne touchent pas le calcul du réglage.

| Essai | κ OSF, PhysioNet | κ OSF, DCSM | κ SLEEPYLAND réappris, PhysioNet / DCSM | Combinaison, PhysioNet / DCSM |
|---|---|---|---|---|
| E0 référence | 0,683 | 0,839 | 0,733 / 0,877 | — |
| E1 combinaison OSF + SLEEPYLAND | 0,683 | 0,839 | 0,733 / 0,877 | 0,729 / 0,867 |
| E2 réseau plus petit, plus régularisé | 0,688 | 0,837 | 0,733 / 0,876 | — |
| E3 apprentissage plus long | 0,683 | 0,839 | 0,730 / 0,877 | — |

Lecture : aucun essai ne remplit la règle sur cette graine. E1 gagne nettement sur OSF seul (+0,046 et +0,028), mais
**reste sous SLEEPYLAND réappris seul** (−0,004 et −0,011), ce que la règle exige de dépasser. E2 ne change presque rien
(+0,001 en moyenne), E3 rien. Les deux finalistes du plan, E1 et E2, passent au tour de choix sur trois graines avec E0.

### Réglage avant le gel : choix (22 décembre 2026) — E0 reste

[Résultat](../results/tuning_tools_before_freeze_choix.json). Mêmes nuits et mêmes plis que la présélection ; E0, E1 et
E2 avec les graines 1 à 3, mêmes tirages pour tous. Code de base `d928234` avec des modifications locales qui ne
touchent pas le calcul du réglage (`code_modified=true`). Moyennes des trois tirages, κ :

| | OSF, PhysioNet / DCSM | SLEEPYLAND réappris, PhysioNet / DCSM | Combinaison, PhysioNet / DCSM |
|---|---|---|---|
| E0 référence | 0,687 / 0,837 | 0,735 / 0,876 | — |
| E1 combinaison | — | — | 0,730 / 0,869 |
| E2 petite sonde | 0,684 / 0,837 | 0,729 / 0,876 | — |

Lecture : **aucun essai ne remplit la règle, E0 reste**. La combinaison E1 améliore OSF seul de +0,044 (PhysioNet) et
+0,032 (DCSM), mais reste sous SLEEPYLAND réappris seul (−0,005 et −0,007) : elle n'apporte rien de plus que l'outil
existant adapté au centre. E2 perd un peu (−0,001 en moyenne). Comme prévu dans le plan (ajout du 22 décembre), il n'y a
rien à confirmer : **les 494 nuits réservées ne sont pas ouvertes**. Les comparaisons de PSG-Audio et de HMC gardent la
sonde actuelle.

Ce que cela dit, avant tout passage sur des nuits jamais lues : sur deux centres, avec 50 nuits annotées, l'ensemble
SLEEPYLAND réappris fait mieux qu'OSF (environ +0,04 à +0,05 de κ), et l'associer à OSF ne le dépasse pas.

### Coût d'OSF par nuit (22 décembre 2026)

[Mesure](../results/osf_time_per_night.json) sur ce PC sans carte graphique, 4 fils, 10 nuits PhysioNet de test tirées
d'avance (graine 42), sans aucun score, aucun autre calcul du projet en cours : **71 s par nuit** en médiane (60 à 82 s),
dont 18 s de préparation des signaux et 52 s de représentations, pour 718 à 1 025 époques. À titre indicatif seulement,
les durées enregistrées sur les 400 nuits d'apprentissage pendant que d'autres calculs tournaient : YASA 17 s et
SLEEPYLAND (neuf modèles, quatre nuits à la fois dans Docker) 419 s en médiane. Les rapports de PSG-Audio et de HMC
publieront les durées de chaque méthode (ajout du 21 décembre aux plans).

### Athènes, PSG-Audio (23 décembre 2026) : au-dessus des outils tels quels, pas des outils réappris

[Plan](plans/Plan%20valeur%20ajout%C3%A9e%20stadification%20outils%20existants%2017-12.md) gelé avant toute lecture des
stades, un seul passage (code `6138c1c`), marqueur `results/nsrr_runs/outils_psgaudio_17-12.json`, rapport
`results/tools_comparison_psgaudio.json`. 284 nuits : 184 patients d'adaptation, 100 de test jamais lus (58 475 époques).
Mesure principale : κ à cinq stades d'OSF adapté avec 100 nuits du centre (sonde E0, moyenne de cinq tirages), face à
chaque outil tel quel ; marge de 0,02.

| Méthode, 100 nuits de test | κ | F1 macro | Erreur sur le temps de sommeil (min) |
|---|---|---|---|
| OSF adapté, 100 nuits | **0,515** | 0,565 | 11 |
| U-Sleep (SLEEPYLAND), tel quel | 0,328 | 0,466 | 70 |
| Ensemble SLEEPYLAND, tel quel | 0,323 | 0,462 | 81 |
| YASA, tel quel | 0,244 | 0,381 | 110 |
| SLEEPYLAND réappris, 100 nuits (témoin) | 0,552 | 0,589 | 12 |
| YASA réappris, 100 nuits (témoin) | 0,502 | 0,567 | 10 |

- **Lecture fixée d'avance : supérieur aux outils ouverts testés, après adaptation, dans ce centre.** Écart face au
  meilleur, U-Sleep : +0,187 [0,141 ; 0,234] ; face à YASA : +0,271 [0,228 ; 0,316]. OSF passe devant le meilleur outil
  dès 10 nuits annotées.
- **Les témoins disent d'où vient l'avantage : de l'adaptation, pas d'OSF.** SLEEPYLAND réappris sur les mêmes nuits
  fait mieux qu'OSF : écart OSF − témoin −0,036 [−0,060 ; −0,011] à 100 nuits, −0,083 [−0,114 ; −0,055] à 184. YASA
  réappris est à égalité (+0,013 [−0,017 ; 0,040] à 100 nuits). Même constat que sur PhysioNet.
- κ moyen selon le nombre de nuits d'adaptation (OSF / SLEEPYLAND réappris / YASA réappris) : 10 nuits 0,43 / 0,42 /
  0,38 ; 25 nuits 0,42 / 0,46 / 0,42 ; 50 nuits 0,55 / 0,57 / 0,47 ; 184 nuits 0,51 / 0,59 / 0,52.
- Coût par nuit sur ce PC sans carte graphique : YASA 1,4 s en médiane, SLEEPYLAND 267 s ; sonde OSF 107 s par
  apprentissage à 100 nuits, SLEEPYLAND réappris 93 s, YASA réappris 5 s.
- Stades automatiques de l'appareil d'enregistrement, présents pour 35 nuits : κ 0,11.

Source : PSG-Audio, Korompili et al., Scientific Data 2021, DOI 10.1038/s41597-021-00977-w ; citations dans [DROITS_DONNEES.md](DROITS_DONNEES.md).

### La Haye, HMC (23 décembre 2026) : même lecture qu'à Athènes

[Plan](plans/Plan%20r%C3%A9plication%20valeur%20ajout%C3%A9e%20HMC%2017-12.md) gelé avant toute lecture des stades, un seul
passage (code `6138c1c`), marqueur `results/nsrr_runs/outils_hmc_17-12.json`, rapport `results/tools_comparison_hmc.json`.
151 nuits, trois plis par patient (graine 42) : chaque patient est noté une fois par un modèle appris sur 100 nuits des
deux autres plis. Même mesure principale et même marge qu'à Athènes.

| Méthode, 151 nuits | κ | F1 macro | Erreur sur le temps de sommeil (min) |
|---|---|---|---|
| OSF adapté, 100 nuits | **0,726** | 0,763 | 16 |
| Ensemble SLEEPYLAND, tel quel | 0,688 | 0,718 | 23 |
| U-Sleep (SLEEPYLAND), tel quel | 0,685 | 0,721 | 23 |
| YASA, tel quel | 0,650 | 0,695 | 35 |
| SLEEPYLAND réappris, 100 nuits (témoin) | 0,777 | 0,807 | 10 |
| YASA réappris, 100 nuits (témoin) | 0,700 | 0,750 | 18 |

- **Lecture fixée d'avance : supérieur aux outils ouverts testés, après adaptation, dans ce centre.** Écart face à
  l'ensemble SLEEPYLAND : +0,038 [0,020 ; 0,055] ; face à U-Sleep : +0,041 [0,021 ; 0,061] ; face à YASA : +0,076
  [0,058 ; 0,093]. Ici les outils tels quels sont bien meilleurs qu'à Athènes, et l'écart est plus petit.
- OSF passe devant le meilleur outil à partir de 25 nuits annotées ; à 10 nuits, il est en dessous de l'ensemble
  SLEEPYLAND (−0,019 [−0,037 ; −0,001]).
- **Témoins : même constat qu'à Athènes.** SLEEPYLAND réappris fait mieux qu'OSF à toutes les tailles (−0,051
  [−0,065 ; −0,038] à 100 nuits) ; OSF fait mieux que YASA réappris (+0,026 [0,009 ; 0,042]).
- κ moyen selon le nombre de nuits d'adaptation (OSF / SLEEPYLAND réappris / YASA réappris) : 10 nuits 0,67 / 0,75 /
  0,63 ; 25 nuits 0,71 / 0,77 / 0,68 ; 50 nuits 0,72 / 0,77 / 0,69.
- Coût par nuit sur ce PC sans carte graphique : YASA 15 s en médiane, SLEEPYLAND 509 s ; apprentissage à 100 nuits :
  sonde OSF 472 s, SLEEPYLAND réappris 399 s, YASA réappris 20 s.

**Ce que disent les deux centres ensemble.** Adapter au centre avec quelques dizaines de nuits annotées bat les outils
libres tels quels, dans les deux centres. Mais un outil libre réappris de la même façon (SLEEPYLAND) fait mieux qu'OSF
dans les deux : l'avantage vient de l'adaptation, pas du modèle. Conséquence fixée d'avance par le plan (« meilleur que
les outils, pas que les témoins ») : **la valeur est dans l'adaptation locale, pas dans OSF ; le produit peut être plus
simple et moins coûteux**.

Source : HMC 1.1, Alvarez-Estevez et Rijsman, PhysioNet 2022, DOI 10.13026/t79q-fr32 ; citations dans
[DROITS_DONNEES.md](DROITS_DONNEES.md).

## Analyses détaillées du run à 100 sujets

Les analyses ci-dessous portent sur le run à 100 sujets du
2026-11-04 ([`results/…_100_auprc`](../results/results_physionet2018_100_auprc.txt) :
80 / 20 nuits, baseline κ 0,607, BiGRU κ 0,685, écart apparié +0,078
[+0,042 ; +0,114]) : prétraitement version 1, 20 nuits de test. Elles n'ont pas été refaites à 500 sujets.
- **Il tient d'une graine à l'autre, avec une marge**
  ([ablation, 3 graines](../results/ablation_sequence_physionet2018_100.txt)) :
  κ du BiGRU de 0,666 à 0,684, gain de +0,060 à +0,077, significatif à
  chaque fois. Le 0,685 du run de référence est donc plutôt haut ; compter
  environ ±0,01 de variation due à l'entraînement.
- **D'où vient le gain** : il grandit avec le contexte lu à la prédiction
  (+0,02 à +0,03 avec 5 min, +0,06 à +0,07 avec 1 h, +0,06 à +0,08 avec la
  nuit). Avec les époques mélangées dans chaque nuit, il reste +0,03 à +0,04 :
  voir toute la nuit du sujet aide déjà. L'ordre chronologique ajoute
  +0,02 à +0,04 en comparaison directe, significatif sur une graine sur trois
  seulement : sa part exacte n'est pas établie. Le BiGRU lit aussi les
  époques futures : analyse après l'enregistrement, pas temps réel.
- **Où le BiGRU gagne** ([analyse des erreurs](../results/errors_sequence_vs_logistic_physionet2018_100.txt)) :
  surtout sur N2, que la baseline confond avec N3, N1 et REM (N2 bien classé :
  5 826 époques contre 4 300). Le gain se fait au milieu des segments stables
  (+0,07 à +0,10 de précision), presque pas aux changements de stade (+0,01),
  qui restent le point dur (55 % de précision, 21 % des époques). 17 nuits de
  test sur 20 progressent (gain médian de κ +0,06).
- **N1 : pas de gain établi.** Dans le run de référence, F1 0,52 contre 0,51
  pour la baseline, mais 0,46 à 0,48 sur les 3 graines de l'ablation. Le
  rappel baisse (0,47 contre 0,53) : le BiGRU lisse davantage les vraies
  époques N1 en éveil (873 contre 718).
- **Deux nuits ratées par les deux modèles** (κ ≈ 0,34,
  [examen](../results/nuits_ratees_physionet2018_100.txt)) : presque tout leur
  REM est pris pour de l'éveil. Dans l'une, l'EMG du menton est
  quasi plat (électrode probable) ; dans l'autre, le REM ressemble à l'éveil
  (peu d'atonie, pas de mouvements oculaires), à montrer au médecin du
  sommeil.
- **Pondérer les stades dans le BiGRU ne paie pas**
  ([essai](../results/bigru_pondere_physionet2018_100.txt)) : le rappel de N1
  remonte (0,58 contre 0,47) mais son F1 ne bouge pas (0,52), N2 recule
  (0,74 contre 0,83) et le κ perd 0,056 [−0,083 ; −0,033]. Même compromis que
  pour la régression logistique : le BiGRU reste non pondéré.
- **La ROC-AUC varie peu** (0,924 à 0,936) : les probabilités classent bien
  les époques pour toutes les sondes ; elles se distinguent sur la décision
  finale, que mesurent le κ et le F1.
- **Le MLP essayé n'apporte rien** : il fait jeu égal avec la régression
  logistique (une autre architecture non linéaire n'est pas exclue). XGBoost,
  un peu moins bon en validation croisée (F1 0,669 contre 0,672), est en plus
  éliminé pour surapprentissage (gap F1 +0,32).
- **Pondérer les classes déplace les erreurs** : la baseline officielle
  reconnaît mieux N1 (F1 0,51 contre 0,45), mais confond davantage N2 avec
  N3, N1 et REM, d'où un κ plus bas (0,607 contre 0,645).
- **N1 reste le stade le plus difficile** (F1 ≈ 0,51), confondu surtout avec
  l'éveil (718 époques sur 2 571) et le REM (308). C'est aussi le stade le
  moins concordant entre experts humains.
- **Reproductible** : un même run donne les mêmes chiffres sur GPU (Kaggle)
  et sur CPU (Colab, Mac), à 0,001 près. Les embeddings recalculés en
  prétraitement v2 sont identiques à ceux de la v1 sur 91 des 100 premières
  nuits ; sur les 9 autres, la v2 récupère 480 époques de début de nuit que
  la v1 coupait, avec les mêmes stades sur les époques communes.

## Sorties et runs antérieurs

Sorties brutes dans [`results/`](../results/) : texte, JSON (sujets, réglages,
matrices de confusion), prédictions du test, ablation (avec ses prédictions)
et analyse d'erreurs. Runs antérieurs gardés pour l'historique :
`…_200` (160 / 40, prétraitement version 2), `…_100_auprc` (référence à 100 sujets), `…_100`
(Kaggle), `…_cpu`, `…_paired`.

Avant le 2026-11-04 : κ 0,584 (20 sujets) puis 0,622 (100 sujets, split
75/25), avec la régression **non pondérée**, qui n'est pas le protocole
officiel ([détail](../results/results_physionet2018_100_v0.1.0_non_pondere.txt)).

## Comparaison à l'article

L'article SleepFM 2024 ([Thapa et al., ICML 2024](https://arxiv.org/abs/2405.17766),
section 4.6, tableau 8) évalue SleepFM sur PhysioNet 2018, en validation
externe, avec 100 participants en test. Nous utilisons le checkpoint public
`best.pt` du dépôt officiel ; rien ne garantit qu'il soit identique aux
poids de l'article (son empreinte SHA-256 est enregistrée dans le manifeste
du cache). Ses résultats principaux
portent sur les données internes de Stanford, non publiques ; MESA n'y
apparaît pas. Il ne publie pas de κ sur PhysioNet 2018.

| Test | ROC-AUC macro | AUPRC macro | F1 macro | F1 Wake / N1 / N2 / N3 / REM |
|---|---|---|---|---|
| Article (tableau 8) | 0,924 | 0,759 | 0,700 | 0,79 / 0,44 / 0,79 / 0,74 / 0,72 |
| Logistique pondérée (baseline officielle) | 0,921 | 0,750 | 0,686 | 0,77 / 0,50 / 0,72 / 0,74 / 0,70 |
| Logistique non pondérée | 0,921 | 0,751 | 0,688 | 0,77 / 0,45 / 0,78 / 0,74 / 0,70 |
| BiGRU sur la nuit | 0,940 | 0,800 | 0,731 | 0,80 / 0,50 / 0,81 / 0,75 / 0,80 |

- **Même ordre de grandeur que l'article, avec le même nombre de nuits de test (100)** : ROC-AUC 0,921
  contre 0,924, AUPRC 0,750 contre 0,759, F1 macro 0,686 contre 0,700 pour la baseline officielle. Par
  stade, l'écart de ROC-AUC et d'AUPRC reste sous 0,025 ; celui du F1 vient surtout de N2 (0,72 contre
  0,79), avec N1 au-dessus (0,50 contre 0,44).
- **Le BiGRU est numériquement au-dessus des valeurs publiées**, sur notre propre test : cela ne démontre
  pas une supériorité à protocole identique.
- **Le profil du F1 de la logistique non pondérée colle à celui de
  l'article**, stade par stade (N1 0,45 contre 0,44 ; N2 0,78 contre 0,79).
  La pondérée s'en écarte : meilleure sur N1, moins bonne sur N2. C'est une
  hypothèse à vérifier : l'évaluation de l'article n'a peut-être pas pondéré
  les classes, alors que le code officiel le fait.
- **Pas une reproduction stricte** : seul l'effectif de test est identique. Les sujets et le découpage
  sont les nôtres, 40 de nos nuits de test avaient déjà été examinées, et l'article ne précise ni le
  nombre de nuits d'entraînement ni la sonde utilisée pour cette évaluation.

Chiffres du run de référence ci-dessus. L'AUPRC de l'article n'indique pas
sa méthode de calcul ; la nôtre est l'*average precision*. La sortie du script
compare la baseline au tableau 8 stade par stade. Sondes et règle de
sélection : [guide](GUIDE.md#sondes-et-sélection-de-modèle).
