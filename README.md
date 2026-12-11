# SleepFM Pipeline

[![CI](https://github.com/sumarc183-design/sleepfm-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/sumarc183-design/sleepfm-pipeline/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
[![Ruff](https://img.shields.io/badge/code%20style-ruff-261230)](https://docs.astral.sh/ruff/)
[![Ouvrir dans Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/sumarc183-design/sleepfm-pipeline/blob/main/notebooks/sleepfm_embeddings_physionet2018.ipynb)
[![Ouvrir dans Kaggle](https://kaggle.com/static/images/open-in-kaggle.svg)](https://kaggle.com/kernels/welcome?src=https://github.com/sumarc183-design/sleepfm-pipeline/blob/main/notebooks/sleepfm_embeddings_physionet2018.ipynb)

Évaluation indépendante de [SleepFM](https://github.com/rthapa84/sleepfm-codebase) et
d'[OSF](https://github.com/yang-ai-lab/OSF-Open-Sleep-FM), deux modèles fondamentaux du sommeil, à
partir de leurs embeddings figés : **stadification** en 5 classes (Wake, N1, N2, N3, REM) sur PhysioNet
2018 puis MESA, et **apnée du sommeil** (IAH ≥ 15 par nuit) sur des cohortes externes (UCDDB, NSRR MESA
et SHHS-1, PSG-Audio). Chaque confirmation suit un plan figé avant le calcul et se fait en un seul
passage ; les échecs sont publiés comme les succès.

> **In short.** An independent evaluation of the public SleepFM checkpoint on open
> PhysioNet 2018 data: 5-class sleep staging from frozen embeddings, with subject-level
> splits and bootstrap confidence intervals. On 100 test nights, a bidirectional GRU reaches
> κ 0.664 to 0.682 over three seeds, against 0.599 for the official logistic baseline. A single
> pre-registered pass on 494 never-opened subjects confirmed the gain: κ 0.672 against 0.578
> (difference +0.094, 95 % CI +0.086 to +0.103). For sleep apnea (AHI ≥ 15), SleepFM fails once
> respiration is recorded at low sampling rates, as in most external cohorts, so only OSF is judged
> externally; on UCDDB it ranks nights well (AUC 0.88) but underestimates the AHI. This is
> neither a strict reproduction of the paper nor a clinical validation. On MESA (500 test nights, probes
> re-learned on the cohort), SleepFM and OSF show no demonstrated difference (κ 0.772 and 0.766). On
> MESA, about 800 scored nights were enough to re-learn the staging probe: a descriptive benchmark
> from one cohort and a single draw at that size, not a general rule. Probes learned on PhysioNet
> transferred poorly to MESA. On SHHS-1 (679 test nights, single pass), OSF is ahead of SleepFM
> (κ 0.798 vs 0.768, +0.030 [+0.024 ; +0.036]); these nights were part of OSF's self-supervised
> pretraining, but the gap is the same on the 91 test nights OSF never saw (exploratory). OSF is
> therefore the recommended representation for staging, with the probe re-learned at each site:
> probes learned on MESA lose 0.06 (OSF) to 0.40 (SleepFM) of κ on SHHS-1. Likewise, the apnea rule
> learned on PhysioNet fails on MESA, and a rule re-learned on MESA fails on SHHS-1 (1,349 nights:
> sensitivity 22%, specificity 96%; AUC 0.75, no better than age, sex and BMI). Recalibrated within
> SHHS-1, the threshold passes on 800 unseen nights, but the embeddings add nothing demonstrable to
> oximetry (ODI) alone. In a simulation of a watch's SpO2 sensor, the ODI still meets the criterion
> (SHHS-1: 85% and 66%), while a wrist accelerometer alone gives a weak, descriptive signal (DREAMT, 80
> nights, AUC 0.76); neither is a device test. Documentation is in French; a partner sheet in English is in
> [docs/PARTNERS.md](docs/PARTNERS.md).

```mermaid
flowchart LR
    A[PSG EDF<br/>PhysioNet 2018 · MESA · SHHS-1<br/>UCDDB · PSG-Audio] --> B[Époques de 30 s]
    B --> C[Modèles figés<br/>SleepFM · OSF]
    C --> D[Embeddings]
    D --> E[Sondes<br/>logistique · BiGRU]
    E --> F[Stades : κ · F1<br/>Apnée : sensibilité · spécificité · AUC]
    P[Plan figé<br/>avant calcul] -.-> G[Passage unique<br/>cohortes de confirmation]
    F --> G
```

## Résultats en bref

Sur 100 nuits de test PhysioNet 2018 (89 132 époques), un BiGRU qui lit la nuit entière fait mieux
que la baseline officielle : son gain de κ va de +0,065 à +0,083 selon la graine.

| Sonde (test, 100 nuits) | Cohen's κ [IC 95 %] | F1 macro | ROC-AUC | AUPRC |
|---|---|---|---|---|
| Régression logistique pondérée (baseline officielle) | 0,599 [0,570 ; 0,627] | 0,686 | 0,921 | 0,750 |
| **BiGRU sur la nuit**, graine 42 | **0,664** [0,634 ; 0,694] | **0,731** | **0,940** | **0,800** |
| Article SleepFM 2024, tableau 8 (pas de κ publié) | | 0,700 | 0,924 | 0,759 |

**Confirmation sur 494 sujets jamais ouverts** (passage unique, protocole fixé à l'avance, modèles figés de la
graine 42) : κ 0,672 pour le BiGRU contre 0,578 pour la baseline, écart **+0,094 [+0,086 ; +0,103]**,
gain confirmé ([protocole et résultat](docs/PROTOCOLE_CONFIRMATION.md#résultat-2026-11-09-passage-unique)).

Sur 3 graines, le κ du BiGRU va de 0,664 à 0,682. Comparaison à l'article, effet du volume, ablation par
capteurs et nuits difficiles : **[résultats détaillés](docs/RESULTATS.md)**.

**Limites à garder en tête**
- **Pas une reproduction stricte de l'article :** seul le nombre de nuits de test est identique ; sujets, découpage, sonde et poids exacts restent différents ou inconnus.
- **Pas une validation clinique :** sur les 100 nuits de test PhysioNet, 40 avaient déjà été examinées ; la confirmation sur 494 sujets réservés reste dans la même cohorte.

**Sur MESA** (500 nuits de test, passage unique, sondes apprises sur la cohorte) : κ 0,772 pour SleepFM et
0,766 pour OSF avec le BiGRU, **aucune différence démontrée** (écart −0,005 [−0,014 ; +0,003]). Les
sondes apprises sur PhysioNet se transfèrent mal (κ 0,30 et 0,57) : il faut les réapprendre par centre,
avec de l'ordre de **800 nuits annotées** d'après la courbe d'apprentissage (repère descriptif, un seul
centre). Voir [résultats](docs/RESULTATS.md) et [adapter le pipeline à un centre](docs/ADAPTATION_CENTRE.md).

**Sur SHHS-1** (679 nuits de test, passage unique fini le 7 décembre 2026) : **OSF au-dessus**, κ 0,798
contre 0,768 pour SleepFM, écart +0,030 [+0,024 ; +0,036]. Ces nuits ont servi au préentraînement
auto-supervisé d'OSF (résultat « externe exposé ») ; l'écart est le même sur les 91 nuits qu'OSF n'a
jamais vues (lecture exploratoire). OSF devient la représentation recommandée pour la stadification,
avec une sonde réapprise sur chaque centre : une sonde apprise sur MESA perd 0,06 de κ sur SHHS-1 avec
OSF et 0,40 avec SleepFM. [Détail](docs/RESULTATS.md#confirmation-sur-shhs-1-3-décembre-2026--osf-au-dessus).

## Apnée du sommeil en bref

| Résultat | Où |
|---|---|
| IAH ≥ 15 sur 100 nuits de test PhysioNet (exploratoire) : SleepFM sensibilité 83 %, spécificité 74 % ; OSF 69 % et 83 % ; AUC 0,81 et 0,84 | [Résultats](docs/RESULTATS.md#iah--15-par-nuit-12-novembre-2026) |
| **SleepFM inutilisable dès que la respiration est enregistrée à basse fréquence** (AUC 0,57 à 0,75, la plupart des nuits à zéro), ce qui est le cas des cohortes externes ; la perte d'EEG pèse peu | [Robustesse](docs/RESULTATS.md#robustesse-de-sleepfm-aux-canaux-16-novembre-2026) |
| Contrôle externe UCDDB (25 nuits) : OSF classe bien les nuits (AUC 0,88) mais sous-estime l'IAH (sensibilité 50 %, spécificité 100 %) ; SleepFM ne détecte rien | [UCDDB](docs/RESULTATS.md#contrôle-externe-ucddb-13-novembre-2026) |
| Décision du 18 novembre : sur NSRR et PSG-Audio, **OSF seul est jugé**, SleepFM publié « non jugé » ; au moins 80 nuits par classe, sinon « non concluant » | [Plan NSRR](docs/plans/Plan%20confirmation%20IAH%20NSRR%20SleepFM%20OSF%2013-11.md) |
| Seconde lecture hors plan : VPP, VPN, F1, AUPRC, compromis à plusieurs seuils, calibration de l'IAH | [Seconde lecture](docs/RESULTATS.md#seconde-lecture-de-liah-20-novembre-2026-hors-plan) |
| **MESA, 2 053 nuits (passage unique) : la règle PhysioNet échoue** (sensibilité 56 %, spécificité 75 %, AUC 0,72) | [Résultats](docs/RESULTATS.md) |
| Règle réapprise sur MESA : sensibilité 84 %, spécificité 67 %, AUC 0,83 en validation croisée interne | [Plan du 24 novembre](docs/plans/Plan%20recalibration%20IAH%20MESA%20confirmation%20SHHS-1%2024-11.md) |
| **SHHS-1, 1 349 nuits (passage unique) : la règle réapprise échoue** (sensibilité 22 %, spécificité 96 %, AUC 0,75, comme la démographie seule) | [Résultats](docs/RESULTATS.md#confirmation-sur-shhs-1-1er-décembre-2026--échec-au-critère) |
| **SHHS-1, 800 nuits jamais vues (passage unique) : seuil recalé réussi** (72 % / 68 %) ; embeddings et ODI 93 % / 92 %, **sans gain démontré sur l'ODI seul** | [Résultats](docs/RESULTATS.md#seuil-recalé-et-odi-sur-800-nuits-shhs-1-jamais-vues-2-décembre-2026) |
| PSG-Audio, 284 nuits (passage unique) : **non concluant**, 10 nuits négatives seulement (sensibilité 73 %, AUC 0,93) | [Résultats](docs/RESULTATS.md) |
| **Montre simulée** (SpO2 de PSG dégradée, ODI) : critère atteint sur SHHS-1 (sensibilité 85 %, spécificité 66 %) ; 78 % et 82 % sur MESA, transfert exploratoire. Verdict sous les hypothèses de simulation, sans doute optimistes : un vrai prototype au poignet publié fait moins bien (AUC 0,76 contre 0,85) | [Phase A](docs/RESULTATS.md#faisabilité-objet-connecté-phase-a--odi-dune-spo2-de-bague-ou-de-montre-9-décembre-2026) |
| **Accéléromètre du poignet seul** (DREAMT, 80 nuits) : signal faible, descriptif (sensibilité 62 %, spécificité 59 %, AUC 0,76) | [Scénario C](docs/RESULTATS.md#faisabilité-objet-connecté-scénario-c--accéléromètre-du-poignet-sur-dreamt-10-décembre-2026) |

## État du projet

| Jalon | Échéance | État |
|---|---|---|
| J30, reproduction | 1er décembre 2026 | Atteint le 9 novembre : pipeline, mesures et confirmation sur 494 sujets réservés |
| J60, comparaison | 31 décembre 2026 | Livré le 10 décembre ([note J60](docs/NOTE_J60.md)) : OSF au-dessus sur PhysioNet 2018 (4 canaux absents) et SHHS-1 (externe exposé) ; aucune différence démontrée sur MESA |
| J90, différenciation | 30 janvier 2027 | Livré le 10 décembre, version 1.0.0 ([note J90](docs/NOTE_SYNTHESE_J90.md)) : OSF recommandé pour la stadification, sonde réapprise par centre ; l'apnée passe par l'oxymétrie |
| Faisabilité objet connecté | décembre 2026 | Version 1.1.0 ([note](docs/NOTE_FAISABILITE_1.1.md)) : phase A (SpO2 simulée) et scénario C (accéléromètre) faits ; phase B en attente de vrais enregistrements au poignet |

Détail : [ROADMAP](docs/ROADMAP.md).

**Exploration apnées/hypopnées** : baseline, comparaison OSF/SleepFM et
[démonstration comparative d'une nuit](results/demo_night_comparison.html)
(HTML à télécharger et ouvrir localement). Commandes dans le [guide](docs/GUIDE.md#baseline-respiratoire-et-démonstration-dune-nuit),
résultats dans [RESULTATS.md](docs/RESULTATS.md#exploration-apnéeshypopnées-12-novembre-2026).

**Confirmation NSRR de l'IAH** : accès NSRR ouvert le 20 novembre ; règle figée
sur PhysioNet appliquée sans réajustement à MESA, en un seul passage ([plan validé](docs/plans/Plan%20confirmation%20IAH%20NSRR%20SleepFM%20OSF%2013-11.md)).
1. Listes de nuits figées depuis l'index public NSRR : `configs/nsrr_mesa_subjects.json` (2 056 nuits),
   `configs/nsrr_shhs1_subjects.json` (5 793), via `scripts/freeze_nsrr_subjects.py`.
2. Extraction par parties de 400 nuits sur Kaggle (`notebooks/sleepfm_nsrr_embeddings.ipynb`) ou en local
   (`scripts/run_nsrr_local.py`) : EDF téléchargés par lots avec le jeton NSRR, lus puis supprimés,
   `scripts/embed_nsrr.py`, une fiche empreintée par nuit ; parties réunies par
   `scripts/merge_embedding_parts.py`. Prérequis : accord d'utilisation NSRR compatible avec le lieu de calcul.
3. Évaluation en local : `scripts/evaluate_nsrr_ahi.py`. Précontrôle sans cible (code et plan commités,
   liste approuvée, contrat d'extraction, caches, concepts XML, CSV officiel), puis marqueur de passage
   unique dans `results/nsrr_runs/`.
4. **MESA (24 novembre)** : OSF échoue au critère (sensibilité 56 %, spécificité 75 %,
   [résultats](docs/RESULTATS.md)). Nouveau plan validé par le tuteur
   ([plan du 24 novembre](docs/plans/Plan%20recalibration%20IAH%20MESA%20confirmation%20SHHS-1%2024-11.md)) :
   règle réapprise sur MESA (`scripts/fit_mesa_ahi_rule.py`), confirmée en un seul passage sur un
   échantillon SHHS-1 de 1 600 nuits (`notebooks/sleepfm_nsrr_shhs1_embeddings.ipynb`,
   `scripts/evaluate_shhs1_rule.py`).
   **SHHS-1 (1er décembre)** : la règle réapprise échoue au critère (sensibilité 22 %, spécificité
   96 % sur 1 349 nuits).
   **800 nuits SHHS-1 jamais vues (2 décembre)** : seuil recalé réussi (72 %, 68 %) ; embeddings et
   ODI 93 % et 92 %, mais sans gain démontré sur l'ODI seul (`scripts/evaluate_shhs1_recalibrated.py`).
5. **PSG-Audio (26 novembre)** : 284 nuits évaluées, 3 exclues ; OSF **non concluant**, faute de nuits
   négatives (10 pour 80 requises) ; sensibilité 73 %, AUC 0,93 ([résultats](docs/RESULTATS.md)).

## Démarrage rapide

**Dépôt privé depuis le 26 novembre 2026** : les boutons Colab et Kaggle ne s'ouvrent qu'avec un compte
GitHub autorisé ; sinon, importer le fichier du notebook. Chaque notebook clone le dépôt avec un jeton
GitHub en lecture seule (*fine-grained*, permission *Contents : Read-only* sur ce dépôt), rangé dans les
secrets Kaggle ou Colab sous le nom `GITHUB_TOKEN`, jamais affiché. Sans ce secret, ou si le clonage
échoue, la cellule d'installation s'arrête.

**Sans installation** : bouton *Open in Colab* ci-dessus, `GPU T4`, `Tout exécuter`. Quota Colab épuisé : bouton *Open in Kaggle*, même notebook ([détails](docs/GUIDE.md#kaggle-autre-gpu-gratuit)).

**En local** : cloner avec un compte GitHub autorisé (`gh auth login` ou jeton), puis :

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
bash scripts/setup_sleepfm.sh   # checkpoint officiel best.pt
python scripts/download_physionet2018.py --out data/raw/physionet2018/training --limit 20
python run_baseline.py --raw-data data/raw/physionet2018/training \
    --checkpoint third_party/sleepfm/sleepfm/checkpoint/best.pt
python -m pytest -q             # unitaires + bout-en-bout
```

Prédiction après enregistrement sur une PSG PhysioNet 2018 sans annotations :
`scripts/predict_raw_night.py`, voir le [guide](docs/GUIDE.md#prédire-sur-une-psg-brute-sans-annotations).

Mode par lots pour 100 sujets et plus, détails des sondes, tests et points
d'attention : [docs/GUIDE.md](docs/GUIDE.md).

## Données

| Base | Accès | Usage |
|---|---|---|
| PhysioNet Challenge 2018 | Public (994 sujets annotés) | Stades et apnée : développement, test, confirmation sur 494 sujets réservés |
| UCDDB (PhysioNet) | Public (25 nuits) | Apnée : contrôle externe descriptif |
| PSG-Audio (Sci Data 2021) | Public (287 patients) | Apnée : contrôle externe, non concluant (284 nuits, 10 négatives) |
| MESA (NSRR) | Sur demande (DUA), accès ouvert le 20-11 | Apnée : confirmation externe (2 056 nuits) ; stadification SleepFM contre OSF (500 nuits de test) |
| SHHS-1 (NSRR) | Sur demande (DUA), accès ouvert le 20-11 | Apnée : confirmation de la règle réapprise sur MESA, échantillon de 1 600 nuits tirées sur 5 793 |

Procédure NSRR : [docs/DATA_ACCESS.md](docs/DATA_ACCESS.md). Licences et citations à faire pour chaque jeu de
données et chaque modèle : [docs/DROITS_DONNEES.md](docs/DROITS_DONNEES.md). PhysioNet 2018 et UCDDB sont sous
licence ODC-BY 1.0 : toute réutilisation doit citer leurs sources.
Toute publication utilisant MESA ou SHHS doit reprendre les remerciements et références exigés par l'accord
NSRR : [docs/ACKNOWLEDGEMENTS.md](docs/ACKNOWLEDGEMENTS.md).

## Structure

```
run_baseline.py   point d'entrée : split par sujet -> extraction -> embeddings -> sondes -> évaluation
src/data/         lecture et découpage des PSG en époques
src/models/       encodeurs SleepFM, sondes (logistique, MLP, XGBoost, BiGRU), backbone OSF
src/evaluation.py, src/single_pass.py   critères de verdict et garde-fous du passage unique
scripts/          téléchargement, analyses, confirmation, prédiction, générateur de données synthétiques
notebooks/        notebook Google Colab / Kaggle
tests/            tests unitaires, bout-en-bout synthétique, données réelles
results/          sorties des runs réels
configs/          découpage figé, sujets réservés et empreintes de la confirmation
docs/             résultats, guide, carte du modèle, protocole, roadmap, accès NSRR, comparaison OSF
```

## Documentation

| Document | Contenu |
|---|---|
| [RESULTATS.md](docs/RESULTATS.md) | Tous les résultats, comparaison à l'article, limites ; comptes rendus datés dans [docs/resultats/](docs/resultats/) |
| [GUIDE.md](docs/GUIDE.md) | Installation, modes d'exécution, sondes, tests, pièges connus |
| [MODEL_CARD.md](docs/MODEL_CARD.md) | Usage prévu, données, métriques, limites |
| [NOTE_J60.md](docs/NOTE_J60.md), [NOTE_SYNTHESE_J90.md](docs/NOTE_SYNTHESE_J90.md), [NOTE_FAISABILITE_1.1.md](docs/NOTE_FAISABILITE_1.1.md) | Notes de synthèse : comparaison, bilan J90 ([résumé anglais](docs/SUMMARY_J90.en.md)), objet connecté |
| [PROTOCOLE_CONFIRMATION.md](docs/PROTOCOLE_CONFIRMATION.md) | Protocole et résultat de la confirmation sur les 494 sujets réservés |
| [ROADMAP.md](docs/ROADMAP.md) | Jalons J30 / J60 / J90 |
| [DATA_ACCESS.md](docs/DATA_ACCESS.md) | Accès NSRR (MESA, SHHS) |
| [DROITS_DONNEES.md](docs/DROITS_DONNEES.md) | Licences des données et des modèles, citations |
| [docs/plans/](docs/plans/README.md) | Plans d'expérience, fixés avant chaque calcul |
| [OSF_COMPARISON.md](docs/OSF_COMPARISON.md) | Ce qu'il faut aligner avant de comparer SleepFM et OSF |
| [PARTENAIRES.md](docs/PARTENAIRES.md) | Fiche pour de futurs collaborateurs : apport, limites, FAQ ; version anglaise [PARTNERS.md](docs/PARTNERS.md) |
| [ADAPTATION_CENTRE.md](docs/ADAPTATION_CENTRE.md) | Ce qu'un centre doit fournir, et le temps et le calcul nécessaires pour adapter le pipeline |
| [CONTEXTE.md](docs/CONTEXTE.md) | Besoin, acteurs existants, cadre réglementaire et données |
| [GLOSSAIRE.md](docs/GLOSSAIRE.md) | Termes du sommeil, des modèles et de la méthode, pour non-spécialistes |
| [CHANGELOG.md](CHANGELOG.md) | Historique des versions |

## Licence et attributions

**Licence :** tous droits réservés, voir [LICENSE](LICENSE). Le dépôt peut être consulté, mais pas réutilisé
sans accord écrit. Le code de modèle et d'extraction adapté de SleepFM et d'OSF reste sous licence MIT :
voir [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Pour citer ce travail : [CITATION.cff](CITATION.cff).

⚠️ Projet de recherche, pas un dispositif médical.
