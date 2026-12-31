# SleepFM Pipeline

[![CI](https://github.com/sumarc183-design/sleepfm-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/sumarc183-design/sleepfm-pipeline/actions/workflows/ci.yml)
[![Version](https://img.shields.io/github/v/release/sumarc183-design/sleepfm-pipeline?label=version)](https://github.com/sumarc183-design/sleepfm-pipeline/releases)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
[![Licence](https://img.shields.io/badge/licence-tous%20droits%20r%C3%A9serv%C3%A9s-lightgrey)](LICENSE)
[![Ruff](https://img.shields.io/badge/code%20style-ruff-261230)](https://docs.astral.sh/ruff/)
[![Ouvrir dans Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/sumarc183-design/sleepfm-pipeline/blob/main/notebooks/sleepfm_embeddings_physionet2018.ipynb)
[![Ouvrir dans Kaggle](https://kaggle.com/static/images/open-in-kaggle.svg)](https://kaggle.com/kernels/welcome?src=https://github.com/sumarc183-design/sleepfm-pipeline/blob/main/notebooks/sleepfm_embeddings_physionet2018.ipynb)

- **Ce que c'est** : une application Windows, et les mêmes fonctions en commandes Python, qui lit l'EDF d'une nuit
  enregistrée dans un centre, contrôle ses voies, propose un hypnogramme à relire et estime la sévérité de l'apnée
  par l'oxymètre seul, avec un rapport PDF. Les stades s'adaptent aux nuits notées du centre dans l'application,
  l'échelle de l'oxymètre en commande.
- **Pour qui** : les équipes de recherche et les professionnels du sommeil, sur leurs propres données autorisées.
  Outil de recherche, hors parcours de soin ([statut réglementaire](docs/REGLEMENTAIRE.md)).
- **L'essayer** : [installer sous Windows](docs/INSTALLATION_WINDOWS.md), puis « Essayer la démo », un signal
  synthétique de 10 minutes, sans aucune donnée de patient ([captures](#application-windows)).

Le dépôt rassemble aussi l'évaluation indépendante de [SleepFM](https://github.com/rthapa84/sleepfm-codebase) et
d'[OSF](https://github.com/yang-ai-lab/OSF-Open-Sleep-FM), deux modèles fondamentaux du sommeil, sur deux
tâches : classer les **stades du sommeil** et repérer l'**apnée** (IAH ≥ 15). Ce qu'elle a mesuré :

- **Stades du sommeil : entre SleepFM et OSF, on recommande OSF**, avec une sonde réapprise dans chaque centre. Il
  est au-dessus sur PhysioNet (κ 0,717 contre 0,664) et sur SHHS-1, qu'il avait en partie vu à son préentraînement ;
  aucune différence démontrée sur MESA.
- **Face aux outils existants** (U-Sleep, SLEEPYLAND, YASA), sur deux centres jamais lus, Athènes (PSG-Audio) et
  La Haye (HMC) : OSF adapté avec 100 nuits du centre bat les outils tels quels (κ +0,19 à Athènes, +0,04 à La Haye),
  mais SLEEPYLAND réappris sur les mêmes nuits fait mieux qu'OSF (−0,04 et −0,05). **La valeur est dans l'adaptation
  locale, pas dans OSF** ([résultats](docs/RESULTATS.md#athènes-psg-audio-23-décembre-2026--au-dessus-des-outils-tels-quels-pas-des-outils-réappris)).
- **Apnée : l'oxymétrie est la piste.** Une règle apprise dans un centre échoue dans un autre ; recalée dans le
  centre, elle atteint le critère (72 % / 68 % sur SHHS-1). Les embeddings avec l'oxymétrie atteignent 93 % / 92 %,
  et l'ODI seul 94 % / 90 % : sur ces 679 nuits SHHS-1, l'ajout des embeddings n'a pas démontré de gain
  par rapport à l'ODI seul.
- **Capteur porté : l'oxymètre seul, avec une échelle apprise, est l'avantage mesuré.** L'ODI appris une fois sur
  SHHS-1 classe la sévérité mieux que l'ODI brut d'un oxymètre sur MESA, une autre cohorte (κ 0,842 contre 0,787,
  +0,056 [0,034 ; 0,077]). À Athènes, aucun gain sans recalage, mais recalée sur 50 nuits notées du centre,
  l'échelle porte le κ de 0,386 à 0,599 (+0,214 [0,079 ; 0,323]). Une vraie montre actimètre
  n'apporte aucun gain démontré à l'oxymètre sur MESA, et le pouls optique d'un bracelet fait moins bien que son accéléromètre (DREAMT).
- **Sans EEG, la durée de sommeil est plus juste que le temps d'enregistrement**, avec une sonde réapprise sur
  100 nuits du centre : −12,0 min d'erreur en polygraphie à Athènes (sous la marge de 15 min), −25,5 min
  [−38,2 ; −10,1] à l'ECG seul à La Haye. Les stades fins, eux, se dégradent nettement
  ([résultats](docs/RESULTATS.md#stades-sans-eeg--polygraphie-et-ecg-seul-28-décembre-2026)).
- **Méthode :** plan écrit avant chaque confirmation, un seul passage, échecs publiés comme les succès.

**[Lire les résultats](docs/NOTE_SYNTHESE_J90.md)** · **[Démarrer](#démarrage-rapide)** ·
**[Collaborer](docs/PARTENAIRES.md)** · **[English summary](docs/SUMMARY_J90.en.md)**

> **In short.** Independent evaluation of two sleep foundation models, SleepFM and OSF, from frozen embeddings.
> Between the two, OSF is recommended for sleep staging, with a probe re-learned at each site. On two unseen sites
> (Athens, The Hague), OSF adapted with 100 local nights beats existing tools used as they are, but SLEEPYLAND
> re-learned on the same nights does better than OSF: the value lies in local adaptation, not in OSF.
> With a worn sensor, an ODI scale learned once on SHHS-1 classifies apnea severity better than the raw oximeter ODI
> on MESA (κ +0.056 [0.034; 0.077]), with no gain shown in Athens without local recalibration; a real wrist
> actigraph shows no gain over the oximeter on MESA. Without EEG, sleep time estimated with a re-learned probe is
> closer than recording time (−12.0 min with polygraphy in Athens, −25.5 min with ECG alone in The Hague).
> For sleep apnea (AHI ≥ 15), rules learned at one site fail at another; recalibrated at the site they pass, and the
> embeddings show no gain over oximetry alone. Not a clinical validation.
> Documentation is in French; in English: the [summary](docs/SUMMARY_J90.en.md), the [partner sheet](docs/PARTNERS.md),
> the [model card](docs/MODEL_CARD.en.md), the [Windows installation](docs/INSTALLATION_WINDOWS.en.md) and the
> [interface guide](docs/INTERFACE.en.md).

```mermaid
flowchart LR
    A[PSG EDF<br/>PhysioNet 2018 · MESA · SHHS-1<br/>UCDDB · PSG-Audio · HMC] --> B[Époques de 30 s]
    B --> C[Modèles figés<br/>SleepFM · OSF]
    C --> D[Embeddings]
    D --> E[Sondes<br/>logistique · BiGRU]
    E --> F[Stades : κ · F1<br/>Apnée : sensibilité · spécificité · AUC]
    P[Plan figé<br/>avant calcul] -.-> G[Passage unique<br/>cohortes de confirmation]
    F --> G
```

## Par où commencer

| Je veux… | Aller à |
|---|---|
| Lire ce qui a été trouvé | [Résultats en bref](#résultats-en-bref), puis la [note de synthèse](docs/NOTE_SYNTHESE_J90.md) |
| Essayer l'application sur une nuit | [Application Windows](#application-windows) : bouton **Essayer la démo** |
| Appliquer OSF aux EDF d'un centre | [Import EDF](docs/IMPORT_EDF.md), [prédiction avec rapport PDF](docs/PREDICTION_EDF.md), [adaptation locale](docs/ADAPTATION_LOCALE.md) |
| Refaire les calculs | [Démarrage rapide](#démarrage-rapide), puis le [guide](docs/GUIDE.md) |
| Vérifier la méthode | [plans figés](docs/plans/README.md), [protocole de confirmation](docs/PROTOCOLE_CONFIRMATION.md) |

## Résultats en bref

**Stades du sommeil**, κ du BiGRU qui lit la nuit entière, sondes apprises sur chaque cohorte :

| Nuits de test | SleepFM | OSF | Lecture |
|---|---|---|---|
| PhysioNet 2018, 100 | 0,664 | **0,717** | OSF au-dessus |
| MESA, 500 | 0,772 | 0,766 | Aucune différence démontrée |
| SHHS-1, 679 | 0,768 | **0,798** | OSF au-dessus, mais il avait déjà vu la plupart de ces nuits |

- **Gain du BiGRU confirmé** sur 494 sujets jamais ouverts : κ 0,672 contre 0,578 pour la baseline officielle,
  écart **+0,094 [+0,086 ; +0,103]** ([protocole](docs/PROTOCOLE_CONFIRMATION.md#résultat-2026-11-09-passage-unique)).
- **Sondes à réapprendre dans chaque centre** : apprises sur PhysioNet, elles tombent à κ 0,30 (SleepFM) et 0,57
  (OSF) sur MESA. Repère : de l'ordre de 800 nuits annotées ([adapter à un centre](docs/ADAPTATION_CENTRE.md)).

**Apnée (IAH ≥ 15)**, avec OSF puis avec l'oxymétrie. Critère : bornes basses des IC 95 % de la sensibilité et de
la spécificité au-dessus de 60 %. Les deux premiers tests ont échoué : une règle ne se transporte pas d'un centre à
l'autre. Le plan suivant, écrit avant le calcul, a recalé le seuil dans SHHS-1 et ajouté l'oxymétrie, puis a jugé sur
des nuits que la règle n'avait jamais lues :

| Test | Sens. / spéc. | Critère |
|---|---|---|
| Règle PhysioNet sur MESA, 2 053 nuits | 56 % / 75 % | **Échec** |
| Règle réapprise sur MESA, testée sur SHHS-1, 1 349 nuits | 22 % / 96 % | **Échec** |
| Seuil recalé dans SHHS-1, testé sur 679 autres nuits | 72 % / 68 % | Atteint |
| Embeddings et oxymétrie, mêmes nuits | 93 % / 92 % | Atteint, sans gain démontré sur l'oxymétrie seule |
| Oxymétrie seule (ODI), mêmes nuits | 94 % / 90 % | Référence, hors critère |
| Montre simulée (oxymétrie dégradée), mêmes nuits | 85 % / 66 % | Atteint, de justesse : 88 % de 500 autres tirages du bruit |

PSG-Audio est non concluant (10 nuits négatives). UCDDB et l'accéléromètre de poignet (DREAMT) sont descriptifs.

**Capteurs portés et oxymètre seul**, classes de sévérité (< 5, 5-15, 15-30, ≥ 30), κ pondéré, passages uniques du
23 et du 24 décembre :

| Test | Résultat | Lecture |
|---|---|---|
| ODI appris sur SHHS-1 contre ODI brut, MESA, 499 nuits | 0,842 contre 0,787, +0,056 [0,034 ; 0,077] | **Gain net** |
| Même échelle, telle quelle, Athènes, 212 nuits | 0,386 contre 0,361, +0,024 [−0,011 ; 0,059] | Aucun gain démontré |
| Montre actimètre + oxymètre contre oxymètre seul, MESA, 447 nuits | +0,007 [−0,009 ; 0,024] | Aucun gain de la montre |
| Pouls optique (PaPaGei) contre accéléromètre, DREAMT, 80 nuits | AUC 0,547 contre 0,766 | Moins bien |

**Limites**
- **Pas une validation clinique**, et pas une reproduction stricte de l'article : sujets, découpage et sonde exacts
  restent différents ou inconnus. Sur les 100 nuits PhysioNet, 40 avaient déjà été examinées.
- **SleepFM ne détecte presque plus l'apnée quand la respiration est enregistrée à basse fréquence**, comme dans les
  cohortes externes : seul OSF y est jugé sur l'apnée.
- **Montre** : le résultat dépend en partie du hasard du bruit simulé (critère atteint dans 88 % des tirages sur
  SHHS-1, 61 % sur MESA), et un vrai prototype au poignet publié fait moins bien (AUC 0,76 contre 0,85, autres patients,
  [arXiv 2507.08399](https://arxiv.org/abs/2507.08399)).

Intervalles, autres mesures et analyses exploratoires : **[résultats détaillés](docs/RESULTATS.md)** ·
[objet connecté](docs/NOTE_FAISABILITE_1.1.md) · [plans](docs/plans/README.md).

## Versions

| Version | Date | Contenu |
|---|---|---|
| 1.0.0 | 10 décembre 2026 | Comparaison SleepFM et OSF : OSF recommandé pour la stadification, avec une sonde réapprise par centre ; l'apnée passe par l'oxymétrie ([note de synthèse](docs/NOTE_SYNTHESE_J90.md)) |
| 1.1.0 | 10 décembre 2026 | Faisabilité d'un objet connecté : SpO2 de montre et de bague simulées, accéléromètre du poignet ([note](docs/NOTE_FAISABILITE_1.1.md)) |
| 1.2.0 | 23 décembre 2026 | Comparaison aux outils existants à Athènes et à La Haye ; application Windows de contrôle, de stadification et de relecture |
| En cours | — | Stades sans EEG (polygraphie, ECG seul) et oxymètre seul avec échelle recalée dans le centre ; essai sur un vrai capteur porté ([protocole](docs/plans/Plan%20phase%20B%20capteur%20r%C3%A9el%20apn%C3%A9e%2011-12.md)) en attente d'enregistrements |

Historique complet : [CHANGELOG.md](CHANGELOG.md) · feuille de route : [ROADMAP.md](docs/ROADMAP.md).

## Application Windows

[Installation Windows](docs/INSTALLATION_WINDOWS.md), ou depuis le dépôt, sous Windows, Linux ou macOS :

```bash
python -m pip install -e .        # dans un environnement Python 3.11 ou plus
python scripts/setup_models.py    # poids OSF et sonde des stades (≈ 340 Mo), vérifiés par SHA-256
sleepfm-desktop                   # puis « Essayer la démo »
```

[Guide de l’interface et de la relecture](docs/INTERFACE.md) · [adaptation locale sur EDF annotés](docs/ADAPTATION_LOCALE.md).

| Contrôle des voies | Relecture de l'hypnogramme |
|---|---|
| ![Contrôle des voies de la démo](docs/images/interface_controle.png) | ![Relecture de la démo](docs/images/interface_relecture.png) |

*Démo synthétique, 10 minutes de signal artificiel : l'hypnogramme y est plat, ce qui est attendu ; il ne mesure
aucune performance.*

**Exports d’un centre** : [import EDF et contrôle qualité local](docs/IMPORT_EDF.md), sur un fichier ou un lot, et
[prédiction OSF avec rapport PDF](docs/PREDICTION_EDF.md) (prototypes, exactitude non mesurée).

**Depuis le dépôt, en paquet Python** : `python -m pip install -e .` installe les commandes `sleepfm-desktop`
(interface), `sleepfm-check`, `sleepfm-predict`, `sleepfm-oximeter` et `sleepfm-recalibrate` ; les stades lisent les
modèles placés par `scripts/setup_models.py`.
Messages d'erreur et quoi faire : [ERREURS.md](docs/ERREURS.md) · données sur le poste :
[CONFIDENTIALITE.md](docs/CONFIDENTIALITE.md) · statut réglementaire : [REGLEMENTAIRE.md](docs/REGLEMENTAIRE.md).

Démonstration comparative d'une nuit PhysioNet 2018 (hypnogramme de l'expert et des deux sondes, apnées
SleepFM et OSF) ; la page interactive [demo_night_comparison.html](results/demo_night_comparison.html) s'ouvre
après téléchargement :

<details><summary>Aperçu de la démonstration</summary>

![Une nuit, deux tâches : hypnogramme, score du stade et apnées](docs/images/demo_nuit.png)

</details>

## Démarrage rapide

**Sans installation** : bouton *Open in Colab* ci-dessus, `GPU T4`, `Tout exécuter`. Quota Colab épuisé : bouton *Open in Kaggle*, même notebook ([détails](docs/GUIDE.md#kaggle-autre-gpu-gratuit)).

**En local**, essai sur données synthétiques, sans GPU ni base à télécharger (vérifie que le pipeline tourne,
les scores n'ont pas de sens ; quelques minutes) :

```bash
git clone https://github.com/sumarc183-design/sleepfm-pipeline.git && cd sleepfm-pipeline
python -m venv .venv && source .venv/bin/activate   # Windows (Git Bash) : source .venv/Scripts/activate
python -m pip install -r requirements-dev.txt
python run_baseline.py
```

Sur de vraies nuits :

```bash
bash scripts/setup_sleepfm.sh   # checkpoint officiel best.pt
python scripts/download_physionet2018.py --out data/raw/physionet2018/training --limit 20
python run_baseline.py --raw-data data/raw/physionet2018/training \
    --checkpoint third_party/sleepfm/sleepfm/checkpoint/best.pt
python -m pytest -q             # unitaires + bout-en-bout
```

Prédiction après enregistrement sur une PSG PhysioNet 2018 sans annotations :
`scripts/predict_raw_night.py`, voir le [guide](docs/GUIDE.md#prédire-sur-une-psg-brute-sans-annotations).

Mode par lots pour 100 sujets et plus, détails des sondes, tests et points
d'attention : [docs/GUIDE.md](docs/GUIDE.md). Déroulé de la confirmation NSRR, en local seulement :
[guide](docs/GUIDE.md#cohortes-externes--iah--15-nsrr-ucddb-psg-audio). Comparaison aux outils existants et reprise
après un redémarrage : [guide](docs/GUIDE.md#comparaison-aux-outils-existants--enchaînement-et-reprise).

## Données

| Base | Accès | Usage |
|---|---|---|
| PhysioNet Challenge 2018 | Public (994 sujets annotés) | Stades et apnée : développement, test, confirmation sur 494 sujets réservés |
| UCDDB (PhysioNet) | Public (25 nuits) | Apnée : contrôle externe descriptif |
| PSG-Audio (Sci Data 2021) | Public (287 patients) | Apnée : contrôle externe, non concluant (284 nuits, 10 négatives), puis ODI appris (212 nuits) ; outils existants : passage unique du 23 décembre (100 nuits de test) |
| MESA (NSRR) | Sur demande (accord d'utilisation NSRR) | Apnée : confirmation externe (2 056 nuits), ODI appris, montre actimètre (447 nuits) ; stadification SleepFM contre OSF (500 nuits de test) |
| SHHS-1 (NSRR) | Sur demande (accord d'utilisation NSRR) | Apnée : confirmation de la règle réapprise sur MESA, échantillon de 1 600 nuits tirées sur 5 793 |
| DCSM (Copenhague) | Public | Outils existants : réglage avant le gel, 99 nuits sur 100 (une refusée par le contrôle d'amplitude) |
| HMC (PhysioNet, La Haye) | Public | Outils existants : réplication, passage unique du 23 décembre (151 nuits) |
| DREAMT (PhysioNet) | Accès restreint (accord d'utilisation PhysioNet) | Accéléromètre et pouls optique de poignet : descriptif |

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

Tous les documents, rangés par usage : [docs/README.md](docs/README.md).

| Document | Contenu |
|---|---|
| [RESULTATS.md](docs/RESULTATS.md) | Tous les résultats, comparaison à l'article, limites ; comptes rendus datés dans [docs/resultats/](docs/resultats/) |
| [GUIDE.md](docs/GUIDE.md) | Installation, modes d'exécution, sondes, tests, pièges connus |
| [MODEL_CARD.md](docs/MODEL_CARD.md) | Usage prévu, données, métriques, limites ([version anglaise](docs/MODEL_CARD.en.md)) |
| [NOTE_J60.md](docs/NOTE_J60.md), [NOTE_SYNTHESE_J90.md](docs/NOTE_SYNTHESE_J90.md), [NOTE_FAISABILITE_1.1.md](docs/NOTE_FAISABILITE_1.1.md) | Notes de synthèse : comparaison des deux modèles, bilan ([résumé anglais](docs/SUMMARY_J90.en.md)), objet connecté |
| [PROTOCOLE_CONFIRMATION.md](docs/PROTOCOLE_CONFIRMATION.md) | Protocole et résultat de la confirmation sur les 494 sujets réservés |
| [ROADMAP.md](docs/ROADMAP.md) | Feuille de route et étapes franchies |
| [DATA_ACCESS.md](docs/DATA_ACCESS.md) | Accès NSRR (MESA, SHHS) |
| [DROITS_DONNEES.md](docs/DROITS_DONNEES.md) | Licences des données et des modèles, citations |
| [docs/plans/](docs/plans/README.md) | Plans d'expérience, fixés avant chaque calcul |
| [OSF_COMPARISON.md](docs/OSF_COMPARISON.md) | Ce qu'il faut aligner avant de comparer SleepFM et OSF |
| [PARTENAIRES.md](docs/PARTENAIRES.md) | Fiche pour de futurs collaborateurs : apport, limites, FAQ ; version anglaise [PARTNERS.md](docs/PARTNERS.md) |
| [ADAPTATION_CENTRE.md](docs/ADAPTATION_CENTRE.md) | Ce qu'un centre doit fournir, et le temps et le calcul nécessaires pour adapter le pipeline |
| [CONTEXTE.md](docs/CONTEXTE.md) | Besoin, acteurs existants, cadre réglementaire et données |
| [GLOSSAIRE.md](docs/GLOSSAIRE.md) | Termes du sommeil, des modèles et de la méthode, pour non-spécialistes |
| [INTERFACE.md](docs/INTERFACE.md), [INSTALLATION_WINDOWS.md](docs/INSTALLATION_WINDOWS.md) | Application Windows : installation, écrans, relecture |
| [IMPORT_EDF.md](docs/IMPORT_EDF.md), [PREDICTION_EDF.md](docs/PREDICTION_EDF.md), [ADAPTATION_LOCALE.md](docs/ADAPTATION_LOCALE.md) | EDF d'un centre : contrôle qualité, prédiction OSF, sonde adaptée sur place |
| [ACKNOWLEDGEMENTS.md](docs/ACKNOWLEDGEMENTS.md) | Remerciements exigés par NSRR et PhysioNet |
| [CHANGELOG.md](CHANGELOG.md) | Historique des versions |

## Licence et attributions

**Licence :** tous droits réservés, voir [LICENSE](LICENSE). Le dépôt peut être consulté, mais pas réutilisé
sans accord écrit. Le code de modèle et d'extraction adapté de SleepFM et d'OSF reste sous licence MIT :
voir [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Pour citer ce travail : [CITATION.cff](CITATION.cff).
Questions, problèmes et propositions : [CONTRIBUTING.md](CONTRIBUTING.md) ; faille de sécurité : [SECURITY.md](SECURITY.md).

⚠️ Projet de recherche, pas un dispositif médical.
