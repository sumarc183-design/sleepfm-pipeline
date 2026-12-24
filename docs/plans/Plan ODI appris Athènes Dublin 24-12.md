# ODI appris sur SHHS-1, testé à Athènes et à Dublin — plan du 24 décembre 2026

> **Statut : gelé le 24 décembre 2026**, avec son code et ses tests, avant tout calcul d'ODI sur ces deux centres.
> Les IAH de référence d'Athènes (PSG-Audio, 26 novembre) et de Dublin (UCDDB, 13 novembre) sont déjà connus.
> **Aucun ODI n'y a jamais été calculé.**

## Question

Le plan « ODI appris contre ODI brut » du même jour apprend l'échelle de l'ODI sur SHHS-1 et la teste sur MESA, deux
cohortes américaines de NSRR. Ici, la même échelle, apprise une fois sur SHHS-1, est appliquée **telle quelle** à deux
centres européens, d'autres oxymètres et d'autres équipes de cotation : **l'ODI appris classe-t-il mieux la sévérité
que l'ODI brut à Athènes ?** Dublin, 25 nuits, reste descriptif.

## Données, fixées

- **Apprentissage :** les nuits SHHS-1 d'apprentissage de `configs/faisabilite_spo2_nights.json` (SHA-256
  `20834898…07bf74`), mêmes exclusions et même régression que le plan du même jour (`scripts/evaluate_odi_calibration.py`).
- **Athènes :** les 284 nuits PSG-Audio du contrôle externe du 26 novembre, avec leur IAH de référence
  (`prive/resultats/psgaudio_ahi.nights.npz`, règle de la faisabilité, événements cotés par le centre, par heure de
  sommeil cotée).
- **Dublin :** les 25 nuits UCDDB du 13 novembre, avec leur IAH de référence (`results/ucddb_ahi_v2.nights.npz`).
- **SpO2 :** la voie SpO2 des fichiers bruts, extraite par `scripts/extract_spo2_external.py`, sans lire ni ODI ni
  annotation.
- **Exclusions, avant tout score :** voie SpO2 illisible, IAH de référence absent, moins de 4 h de SpO2 valide.

## Méthode, fixée

- **ODI :** celui du 7 décembre (`src/data/oximetry.py`), sur la SpO2 telle quelle, par heure de SpO2 valide.
- **E, existant :** l'ODI brut, lu comme estimation de l'IAH.
- **A, appris :** l'IAH estimé par la régression de log(1 + IAH) sur log(1 + ODI) apprise sur SHHS-1 (A0), appliquée
  telle quelle ; aucun réapprentissage sur Athènes ni Dublin.

## Mesures

- **Principale :** à Athènes, écart de κ pondéré quadratique (quatre classes de sévérité) entre A et E, IC à 95 % par
  bootstrap apparié sur les nuits (2 000 tirages, graine 42).
- **Descriptives :** pour E et A, à Athènes et à Dublin, AUC pour IAH ≥ 15, sensibilité et spécificité de
  « estimation ≥ 15 », erreur absolue médiane, biais médian (estimation − référence), part de nuits bien classées par
  classe ; à Athènes, le même κ pour l'IAH estimé par OSF sur la polysomnographie complète le 26 novembre, pour situer
  un oxymètre seul face au modèle qui lit toute la polysomnographie ; répartition des nuits par classe.

## Lecture fixée avant le calcul

| IC à 95 % de l'écart de κ, A − E, Athènes | Ce qu'on écrit | Suite |
|---|---|---|
| Entièrement au-dessus de 0 | L'échelle apprise sur SHHS-1 améliore l'ODI brut aussi dans un centre européen, avec un autre oxymètre | L'ODI appris devient la sortie apnée proposée pour un oxymètre ; à mesurer sur un vrai capteur grand public (phase B) |
| Contient 0 | Aucun gain démontré à Athènes | Le gain, s'il existe ailleurs, ne se transporte pas tel quel : apprendre sur les nuits du centre |
| Entièrement sous 0 | L'échelle apprise sur SHHS-1 dégrade l'ODI à Athènes | Même suite |

Le résultat est publié dans les trois cas, quel que soit celui du plan SHHS-1 vers MESA.

## Ce que cet essai ne dira pas

- Athènes vient d'une consultation d'apnée : 274 des 284 nuits ont un IAH ≥ 15 (26 novembre). Le κ y mesure surtout
  la séparation entre 15 à 30 et 30 et plus ; la spécificité n'y est pas jugeable.
- Les IAH de référence sont déjà connus ; ce n'est pas une validation indépendante au sens strict, mais aucun ODI n'a
  été calculé sur ces nuits, et rien n'y est appris.
- L'oxymètre est celui de la polysomnographie.
- Aucun essai avec d'autres réglages sur ces nuits, quel que soit le résultat.

## Passage

`scripts/evaluate_odi_external.py` : `--precheck-only` contrôle les fichiers, les empreintes des références et les
exclusions sans calculer d'ODI, puis **un seul passage avec l'accord de Marc**, après le commit du plan et du code.
Valeurs par nuit dans `prive/`, agrégats dans `results/odi_appris_athenes_dublin.json`, sans aucun identifiant de nuit.

## Gel du plan

Gelé le 24 décembre 2026, avant tout calcul d'ODI à Athènes et à Dublin. Rien d'autre ne change dans ce plan.

- SpO2 extraite le 24 décembre : 284 nuits d'Athènes et 25 de Dublin, aucune écartée, sans lecture d'ODI ni
  d'annotation (`scripts/extract_spo2_external.py`, SHA-256 `102a3e51450809e2f234c5a4ef8b94f38810a7326eaf4adf244b93dd7a079a75`).
- Références : `prive/resultats/psgaudio_ahi.nights.npz` (SHA-256
  `143719f44d7d96d488b713a94f28c1aacfc3413261527433fc05968296dfa9fa`) et `results/ucddb_ahi_v2.nights.npz` (SHA-256
  `00eaac84ae61189826d55a0d23b3d1b0f3d3270c42c6bc0fdb9867a1aae49848`), revérifiées par le script.
- Script : SHA-256 `a4c9fddbbb3254f66a0f6f4fa7d0ae366d03cba4f85c0a2bbebe1aa886c27c03` (`scripts/evaluate_odi_external.py`, fins de ligne LF, tel que commité), tests dans
  `tests/test_odi_external.py`.

## Sources

- PSG-Audio : Korompili et al., *Scientific Data* 2021, 8:197 ; UCDDB : St Vincent's University Hospital / University
  College Dublin, PhysioNet ; SHHS : Quan et al., *Sleep* 1997, 20(12):1077-1085.
