# Règle d'IAH réapprise sur MESA, confirmée sur SHHS-1 — plan du 24 novembre 2026

**Proposé le 24 novembre 2026, à valider par le tuteur** (point du 25 novembre). Rien n'est calculé
avant cette validation. Les choix marqués « à trancher » sont des propositions.

## Pourquoi ce plan

Le passage unique MESA du 24 novembre (plan du 13 novembre, règle figée sur PhysioNet 2018) a
échoué au critère : OSF obtient une sensibilité de 56 % [54-59] et une spécificité de 75 % [72-79]
à IAH ≥ 15 sur 2 053 nuits, alors que les deux bornes basses devaient atteindre 60 %. L'IAH estimé
est trop bas, et la nuit positive est souvent manquée. SleepFM reste non jugé (respiration à basse
fréquence).

Ce verdict **ne change pas** : il est rapporté tel quel. Ce plan est une nouvelle question. Une règle
réapprise sur MESA est-elle confirmée sur une cohorte jamais vue ? MESA, dont le résultat agrégé est
connu, devient la cohorte d'apprentissage. SHHS-1, dont aucune annotation, aucun IAH et aucune
prédiction n'a été lu, devient la cohorte de confirmation.

Ce plan est écrit après avoir vu le résultat agrégé de MESA. C'est permis, puisque MESA n'est
plus une cohorte de confirmation. En revanche, aucune donnée SHHS-1 ne doit être lue avant que
la règle soit figée.

## Référence (à trancher)

- **Principale, proposée** : IAH officiel NSRR à 3 % de désaturation (`ahi_a0h3`). Raisons :
  - sa définition est documentée et comparable à la littérature ;
  - la référence du plan du 13 novembre compte tous les événements annotés, y compris en éveil, et
    toutes les hypopnées. Elle donne 1 377 nuits positives sur 2 053 dans MESA, contre 998 avec
    `ahi_a0h3` et 692 avec `ahi_a0h4`.
- **Secondaires** : `ahi_a0h4`, et la référence du 13 novembre.
- **Alternative pour le tuteur** : garder la référence du 13 novembre comme référence principale,
  pour rester dans la continuité de PhysioNet et de l'étude de faisabilité.

Les deux colonnes existent dans SHHS-1 sous les mêmes noms. Seuls les noms ont été vérifiés le
24 novembre, sans lire aucune valeur.

## Candidats, choisis sur MESA seulement

La liste est fixée ici, et aucun autre candidat ne sera ajouté. Les embeddings OSF sont ceux de
l'extraction MESA, sans aucun nouveau calcul de signal.

| | Fenêtres positives | Conversion en IAH | Décision |
|---|---|---|---|
| **A. Recalibration** | sonde OSF et seuil de fenêtre du 12 novembre, inchangés | `IAH = a + b·x` réajusté sur MESA | IAH estimé ≥ 15 |
| **B. Sonde réapprise** | régression logistique sur les embeddings OSF des fenêtres MESA (même famille et même pondération des classes que la sonde PhysioNet) ; seuil de fenêtre choisi sur MESA | `IAH = a + b·x` réajusté sur MESA | IAH estimé ≥ 15 |

- `x` a la même définition que le 13 novembre : fenêtres prédites positives par heure de fenêtres
  disponibles.
- **Étiquettes des fenêtres (B)** : même règle que PhysioNet (plan du 12 novembre), appliquée aux
  apnées et hypopnées des annotations XML NSRR.
- **Choix entre A et B** : validation croisée à 5 plis par participant sur MESA (graine 42).
  - Critère : moyenne de la sensibilité et de la spécificité à IAH ≥ 15 contre la référence
    principale.
  - B n'est retenu que si son gain sur A dépasse 0,02 ; sinon, on garde A, plus simple.
- **Ajustement final** : le candidat retenu est réajusté sur toutes les nuits MESA, puis figé avec une
  empreinte SHA-256 (modèle, seuil, `a`, `b`), comme `FROZEN_AHI_SHA256`.

## Comparaisons de référence (n'entrent pas dans le verdict)

Elles sont ajustées sur MESA et appliquées telles quelles à SHHS-1.

- **Démographie** : régression logistique sur l'âge, le sexe et l'IMC.
  - Colonnes MESA : `sleepage5c`, `gender1`, `bmi5c`.
  - Colonnes SHHS-1 : `age_s1`, `gender`, `bmi_s1` (noms vérifiés, aucune valeur lue).
- **Index de désaturation (ODI)** : `odi35` dans MESA.
  - C'est un concurrent simple et fort, l'oxymétrie seule.
  - Aucune colonne équivalente n'a encore été identifiée dans SHHS-1. Elle sera cherchée **dans le
    dictionnaire de données uniquement**, avant toute lecture de valeur. Si aucune n'existe, cette
    comparaison se limite à MESA.
- **Mesure** : AUC de chaque comparaison et écart d'AUC apparié avec la règle figée. IC par
  bootstrap des participants (1 000 tirages, graine 42).

## Confirmation sur SHHS-1 (un seul passage)

- **Nuits (à trancher)** : soit les 5 793 nuits de la liste figée du 13 novembre, soit un
  sous-échantillon tiré au sort (graine 42), fixé avant toute extraction de label.
  - Proposition : 1 600 nuits, soit 4 parties Kaggle d'environ 6 à 7 h chacune.
  - Avec une prévalence attendue de l'ordre de 20 % à 30 % pour IAH ≥ 15, ce sous-échantillon donne
    largement plus de 80 nuits par classe, d'après la littérature et sans lecture de SHHS-1.
  - La liste complète demanderait 15 parties, soit 3 à 4 semaines de quota.
- **Critère** : le même que le 13 novembre, avec la règle figée de ce plan et la référence
  principale ci-dessus.
  - Bornes basses de l'IC 95 % de la sensibilité et de la spécificité ≥ 60 %.
  - Au moins 80 nuits par classe, sinon « non concluant ».
  - IC par bootstrap des participants et IC de Clopper-Pearson en complément.
- **Exécution** : précontrôle, puis marqueur de passage unique, comme pour MESA. La seconde
  lecture (VPP, VPN, AUC, compromis de seuil) reste hors verdict.
- **Avant la validation de ce plan, sur SHHS-1** :
  - **autorisé** : l'extraction des embeddings sur Kaggle, car elle ne lit aucun label ;
  - **interdit** : lire les annotations XML et les valeurs du CSV.

## Mise en œuvre

- Un nouveau script ajuste et fige la règle sur MESA. `scripts/evaluate_nsrr_ahi.py` et sa règle du
  13 novembre ne sont pas modifiés. Une version de l'évaluation prendra en paramètre une règle figée
  par empreinte, et elle sera testée sur des données synthétiques avant le passage.
- Le contrat des caches d'embeddings n'est pas modifié.

## Limites connues

- SHHS-1 (1995-1998) diffère de MESA (2010-2013) : appareils, débit par thermistance, population
  plus âgée. Un échec de transfert reste possible, et il sera alors rapporté tel quel.
- Les hypopnées des annotations XML ne suivent pas exactement la définition de `ahi_a0h3`. Pour le
  candidat B, les étiquettes des fenêtres et la référence de la nuit diffèrent donc.
- SleepFM n'est pas jugé : sa voie respiratoire n'est pas utilisable à basse fréquence.
- Ce résultat ne vaut que pour la recherche et ne permet aucun usage clinique.

## Décision du tuteur (24 novembre 2026)

Plan validé le 24 novembre 2026, avant tout calcul, avec les propositions retenues :

- référence principale : `ahi_a0h3` ; secondaires : `ahi_a0h4` et la référence du 13 novembre ;
- candidats A et B et règle de choix inchangés ;
- confirmation sur un sous-échantillon SHHS-1 de 1 600 nuits, tiré au sort (graine 42) dans la liste
  figée du 13 novembre, sans lecture d'aucun label : `configs/nsrr_shhs1_sample1600.json`.

## Précisions d'exécution (24 novembre 2026, avant tout calcul)

Ces précisions ne changent aucune décision du plan.

- **Nuits** : les 2 053 nuits évaluées lors du passage MESA du 24 novembre, lues dans l'archive des
  nuits de ce passage (empreinte contrôlée par le rapport). Une nuit sans `ahi_a0h3` est écartée et
  comptée.
- **Plis** : 5 plis tirés sur les nuits (une nuit par participant), mélangés avec la graine 42 ; les
  mêmes plis servent aux deux candidats et aux comparaisons de référence.
- **Candidat B** :
  - fenêtres étiquetées comme sur PhysioNet : positives si elles recouvrent au moins 10 s
    d'événement, négatives si elles n'en recouvrent aucun, ignorées sinon ;
  - pondération équilibrée des classes, calculée sur les fenêtres d'apprentissage ;
  - seuil de fenêtre choisi au F1 maximal sur les probabilités des fenêtres d'apprentissage, comme
    `select_threshold` sur PhysioNet ;
  - `x` est calculé sur toutes les fenêtres de la nuit, comme pour la règle du 13 novembre.
- **Critère du choix** : moyenne de la sensibilité et de la spécificité calculée une seule fois, sur
  l'ensemble des prédictions hors pli.
- **Comparaisons de référence** : la démographie est une régression logistique (variables réduites
  sur l'apprentissage) ; l'ODI est utilisé tel quel comme score. AUC hors pli sur MESA.
- **Sorties** : la règle figée (modèle, seuil, `a`, `b`) et les valeurs par nuit restent dans
  `prive/regle_mesa/`, car elles sont dérivées de données NSRR. Seul le résumé agrégé est publié.

## Correspondance des variables SHHS-1 (24 novembre 2026, dictionnaire NSRR seulement)

Relevé sur les pages publiques du dictionnaire NSRR, sans lire aucune valeur SHHS-1.

| Rôle | MESA | SHHS-1 | Transformation |
|---|---|---|---|
| Âge (années) | `sleepage5c` | `age_s1` (90 = 90 ans ou plus) | aucune |
| Sexe | `gender1` (0 femme, 1 homme) | `gender` (1 homme, 2 femme) | SHHS-1 : homme = 1 si `gender` = 1, sinon 0 |
| IMC (kg/m²) | `bmi5c` | `bmi_s1` | aucune |
| ODI 3 % (par heure de sommeil) | `odi35` | `ndes3ph` (nombre total de désaturations ≥ 3 %) | `ndes3ph / (slpprdp / 60)`, `slpprdp` = temps total de sommeil en minutes |

- **Démographie** : la régression logistique est ajustée une seule fois sur les 2 049 nuits MESA
  complètes, avec les variables réduites sur MESA. Elle est ensuite appliquée telle quelle à SHHS-1.
- **ODI SHHS-1** : le nombre de désaturations est rapporté au temps de sommeil, pour suivre la
  définition de `odi35`. Si le dictionnaire montre que `ndes3ph` ne compte pas seulement le sommeil,
  l'écart sera signalé, sans changer le calcul.

## Lecture des EDF SHHS-1 (24 novembre 2026, avant toute nuit de l'échantillon extraite)

Le premier essai Kaggle a été lancé par erreur avec le notebook d'avant l'échantillon, au commit
`2dd31ee` : il a pris les 400 premières nuits de la liste complète. Il a refusé les 400 nuits, et
aucun embedding n'a été produit. Le zip n'est pas fusionné.

| Nuits | Cause du refus |
|---|---|
| 186 | deux voies de débit, `AIRFLOW` et `NEW AIR` (ou `new A/F`) |
| 161 | SaO2 sans unité dans l'en-tête |
| 52 | voie plate (échelle robuste nulle) |
| 1 | aucune voie de débit |

Les deux premières causes viennent du format des EDF SHHS-1 et non des nuits. Pour les comprendre,
4 EDF ont été lus, sur les seuls signaux, sans annotation ni variable cible, puis supprimés.

**Deux libellés de débit.** Sur les 3 EDF qui portent les deux, `AIRFLOW` est plate (échelle
robuste 0, sans unité). Le signal est sur `NEW AIR` (en µV, échelle robuste de 19 à 39).

**SaO2.** L'unité est vide, mais les valeurs sont bien en % (médiane de 93 à 97, maximum de 98 à 99).

Correction de `src/data/nsrr_channels.py` :

- **Débit, SHHS-1 seulement.** Si plusieurs libellés sont présents, l'ordre fixé est
  `NEW AIR`, puis `new A/F`, puis `AIRFLOW`. Le libellé retenu doit être unique. Les autres
  signaux et les autres cohortes gardent la règle stricte : un libellé trouvé deux fois arrête la
  préparation.
- **SaO2 sans unité.** Elle est acceptée comme des % seulement si le maximum est au plus 100 et la
  médiane au moins 50. Sinon, la nuit est refusée comme avant.
- **Nuits plates.** Les nuits dont la voie est plate restent refusées.

Sur 2 nuits réelles (`200077` à deux débits, `200001` à SaO2 sans unité), la préparation
passe sans alerte de contrôle. Le débit, ramené à l'échelle PhysioNet, a une échelle robuste de 13,3.

**Contrat des caches.** `nsrr_channels.py` fait partie de `PREPARATION_CODE`, donc son empreinte
change :

| Version | Empreinte SHA-256 |
|---|---|
| Avant | `ea64781686309532522079b0030a7b9e7d4e206f4d5b13dfb7bf548a0ee6f81a` |
| Après | `7fee3412fc44c6bc5de764255411e83aac56bea7deb7008844d1de236e083808` |

L'ancienne empreinte est celle du manifeste MESA. Le passage MESA (24 novembre, 10 h 46) et la
règle figée (11 h 33) restent vérifiables avec le code d'avant ce commit. Pour MESA, la correction ne
change rien : un seul libellé de débit (`Flow`) et une SaO2 en %, ce que vérifie un test. Les
embeddings SHHS-1 porteront la nouvelle empreinte, celle qu'attend l'évaluateur.

**Effectif.** Environ 13 % de nuits plates sur ces 400 laisse prévoir environ 1 390 nuits
évaluables sur 1 600. Le critère de 80 nuits par classe reste atteignable. Le verdict, la règle et
le seuil ne changent pas.

## Décision du tuteur (25 novembre 2026, nuits refusées)

Les nuits de l'échantillon refusées à l'extraction (voie de débit, thorax ou abdomen plats, voie de
débit absente) restent des exclusions déclarées, comptées par motif. Elles ne sont jamais remplacées
par d'autres nuits : un nouveau tirage, fait après avoir vu une partie des données, casserait
l'échantillon préenregistré. Le refus porte sur les signaux seuls, sans lecture des labels.
