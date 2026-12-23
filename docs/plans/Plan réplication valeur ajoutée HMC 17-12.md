# Valeur ajoutée face aux outils existants : second centre (HMC, La Haye) — plan du 17 décembre 2026

> **Statut : proposé, à discuter avant le gel.** Aucun score n'a été calculé sur HMC. Seuls les en-têtes, le format des fichiers
> de stades et le nombre de fenêtres ont été lus. Les outils notent ces nuits à l'aveugle.

## En bref

Le [plan sur PSG-Audio](Plan%20valeur%20ajoutée%20stadification%20outils%20existants%2017-12.md) répond à la question dans un seul
centre. Celui-ci pose **la même question, avec la même règle**, dans un second hôpital. Un argument commercial demande le même résultat
dans les deux.

| | PSG-Audio | HMC |
|---|---|---|
| Lieu | Athènes | La Haye |
| Nuits utilisées | 284, une par patient | 151, une par patient |
| Patients | Presque tous avec apnée, souvent sévère | Consultation du sommeil, troubles variés ; IAH moyen 14,6 |
| Durée | Courte (médiane 4 h 30) | Nuit complète (7,6 h au lit en moyenne) |
| Droits | Licence des données non trouvée | CC BY 4.0 : usage commercial permis, avec citation |

**Indépendance.** Lu dans les articles le 17 décembre : OSF (neuf cohortes), SLEEPYLAND (dix-sept cohortes d'entraînement, sept de
test) et YASA (sept cohortes) ne citent pas HMC parmi leurs données. L'entraînement des trois vient de NSRR, aux États-Unis.

## Ce qui ne change pas

Solutions comparées, deux témoins, réglages, mesure principale (écart de κ avec **100 nuits** d'adaptation), seuil de 0,02, bootstrap
des patients (1 000 tirages, graine 42) et tableau de lecture : ceux du plan PSG-Audio.

## Ce qui change, et pourquoi

- **Trois plis par patient**, graine 42, au lieu d'un groupe de test fixe. Avec 151 nuits, un test fixe ne laisserait que 51 patients.
  Ici, chaque patient est noté une fois par un modèle qui ne l'a jamais vu, appris sur 100 nuits des deux autres plis.
- **Tailles** : 10, 25 et 50 nuits (cinq tirages), 100 nuits (un tirage, car chaque pli n'en laisse que 100 ou 101).
- **OSF sans respiration.** HMC ne contient ni sangles ni débit : OSF reçoit cinq voies (deux EEG, un EOG, menton, ECG) au lieu de huit.
  C'est un handicap pour notre méthode, pas pour les outils. Il sera rappelé à côté du résultat, sans servir d'excuse.
- Les intervalles ignorent une petite source de hasard : les modèles des trois plis partagent une partie de leurs nuits.

## Lecture des deux centres ensemble

| PSG-Audio | HMC | Ce qu'on écrit |
|---|---|---|
| Supérieur, gain ≥ 0,02 | Supérieur, gain ≥ 0,02 | « Supérieur aux outils ouverts testés, après adaptation, dans deux centres européens » |
| Supérieur, gain ≥ 0,02 | Autre résultat | « Supérieur dans un centre, non reproduit dans l'autre » : pas d'argument général |
| Autre résultat | Supérieur, gain ≥ 0,02 | Même phrase, dans l'autre sens |
| Autre résultat | Autre résultat | Aucun argument de précision |

HMC est calculé quel que soit le résultat sur PSG-Audio. Les deux résultats sont publiés ensemble.

## Étapes

1. Nuits préparées à l'aveugle : `scripts/prepare_hmc.py`, puis `run_yasa.py` et `run_sleepyland.py`.
2. Accord sur le plan PSG-Audio et sur celui-ci.
3. Gel par une section datée : empreinte des plis, versions, empreinte des poids.
4. Passage unique : `scripts/compare_tools_hmc.py`. Seuls des agrégats sont publiés.

## Ajout du 18 décembre 2026

Droits de PSG-Audio : la licence était déjà connue au moment d'écrire ce plan. Le dépôt ScienceDB est sous **CC BY 4.0**
(relevé du 23 novembre 2026 dans [DROITS_DONNEES.md](../DROITS_DONNEES.md)). « Licence des données non trouvée » est donc
inexact. Le reste du plan ne change pas ; seuls des agrégats sont publiés.

Lecture secondaire ajoutée avant le gel et avant toute lecture des stades de ce centre : **gain de l'adaptation**, c'est-à-dire
chaque témoin réappris avec les nuits du centre contre le même outil tel quel (SLEEPYLAND réappris contre l'ensemble
SLEEPYLAND, YASA réappris contre YASA), à chaque taille, IC 95 % par bootstrap apparié des patients. Descriptive : elle ne
change ni le critère principal, ni la marge, ni les conséquences. Raison : la répétition sur PhysioNet place le témoin
SLEEPYLAND réappris au-dessus d'OSF ; si la valeur est dans l'adaptation, il faut la chiffrer. Code : `adaptation_gain`
dans `scripts/compare_tools_psgaudio.py`, repris par la comparaison HMC.

## Ajout du 21 décembre 2026

Précision avant le gel sur deux mesures de coût annoncées, sans changer le critère, la marge ni les conséquences.

- **Nuits refusées** : le rapport publie, même s'il n'y en a aucune, les nuits exportées, refusées avec leur motif, avec
  représentations OSF et réellement utilisées (`night_counts`).
- **Temps de calcul par nuit** : YASA et SLEEPYLAND, durées enregistrées par leurs scripts sur ce PC sans carte graphique
  (médiane, minimum, maximum) ; sonde, durée de chaque apprentissage avec prédiction, par méthode et par taille
  (`compute_seconds`). Ces durées ont été prises pendant que d'autres calculs tournaient : elles sont indicatives et
  plutôt pessimistes. Les représentations OSF ont été calculées avant le passage sans enregistrer leur durée ; elles seront
  chronométrées à part, sur un échantillon de nuits et sur le PC libre, avant le passage unique.

## Ajout du 22 décembre 2026, réglage terminé

Le réglage prévu avant le gel est fait ([présélection et choix](../RESULTATS.md#réglage-avant-le-gel--choix-22-décembre-2026--e0-reste)) :
**aucun essai ne remplit la règle, la sonde actuelle (E0) reste**. Rien ne change dans ce plan : même sonde, mêmes témoins,
même critère et même marge. Les 494 nuits réservées PhysioNet n'ont pas été ouvertes. Ce plan est prêt à être gelé.

## Sources

[HMC, PhysioNet 1.1](https://physionet.org/content/hmc-sleep-staging/1.1/) · [OSF](https://arxiv.org/abs/2603.00190) ·
[SLEEPYLAND](https://arxiv.org/abs/2506.08574) · [YASA](https://pmc.ncbi.nlm.nih.gov/articles/PMC8516415/)

## Gel du plan

Gelé le 23 décembre 2026, avant toute lecture des stades de ce centre. Rien d'autre ne change dans ce plan.

- Empreinte des plis (SHA-256), 151 nuits en trois plis par patient, graine 42 : `022059eae21ef3277cf01dbc19f604c84f9336e82e86080b41f89afcfb8f581e`.
- Réglage : E0, la sonde BiGRU déjà utilisée sur MESA et SHHS-1, gardée par le tour de choix du 22 décembre 2026.
- Poids d'OSF : SHA-256 `c51190b1942556969af3c3d63c2e59430ddb1ea0377c50ea87df83712fc31857` (`third_party/osf/osf_backbone.pth`).
- SLEEPYLAND : image `bspsupsi/sleepyland@sha256:2c2b523d1237f8ec3640535ee5a031c1c4edcb9b8b954a739745868f0a801217`.
- YASA 0.8.1, environnement à part décrit par `requirements-yasa.txt` (SHA-256 `678025001c53f6772c579eb5d3b7e5dacec791b33a456a58abc5ebf02e52996b`).
- Code : commit `b7d6c9304d5602d6521ed915772230ce31cd1916` ; le rapport du passage enregistre aussi le commit avec lequel il a tourné.
