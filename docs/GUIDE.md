# Guide d'utilisation

Détail de tout ce que le [README](../README.md) résume : installation, modes
d'exécution, sondes, tests et points d'attention techniques.

## Sommaire

- [Installation](#installation)
- [Lancer la baseline](#lancer-la-baseline)
  - [Mode classique (quelques dizaines de sujets)](#mode-classique-quelques-dizaines-de-sujets)
  - [Mode par lots (100 sujets et plus)](#mode-par-lots-100-sujets-et-plus)
  - [Notebooks](#notebooks)
  - [Cohortes externes : IAH ≥ 15 (NSRR, UCDDB, PSG-Audio)](#cohortes-externes--iah--15-nsrr-ucddb-psg-audio)
  - [Google Colab (GPU gratuit)](#google-colab-gpu-gratuit)
  - [Kaggle (autre GPU gratuit)](#kaggle-autre-gpu-gratuit)
- [Sondes et sélection de modèle](#sondes-et-sélection-de-modèle)
  - [Prédire sur une PSG brute sans annotations](#prédire-sur-une-psg-brute-sans-annotations)
  - [MLP ou XGBoost](#mlp-ou-xgboost)
- [Consolider les résultats enregistrés](#consolider-les-résultats-enregistrés)
- [Tests](#tests)
- [Checkpoint officiel](#checkpoint-officiel)
- [Points d'attention connus](#points-dattention-connus)
- [Comparaison aux outils existants : enchaînement et reprise](#comparaison-aux-outils-existants--enchaînement-et-reprise)
- [Code adapté du dépôt officiel](#code-adapté-du-dépôt-officiel)
- [Confirmation sur les sujets réservés](#confirmation-sur-les-sujets-réservés)
- [Baseline respiratoire et démonstration d'une nuit](#baseline-respiratoire-et-démonstration-dune-nuit)
  - [Comparer OSF sur la même tâche respiratoire](#comparer-osf-sur-la-même-tâche-respiratoire)
  - [Examiner les erreurs respiratoires](#examiner-les-erreurs-respiratoires)
  - [Compléter l'évaluation de la grille brute sur les transitions](#compléter-lévaluation-de-la-grille-brute-sur-les-transitions)
  - [Examiner les fenêtres à un échantillon minoritaire](#examiner-les-fenêtres-à-un-échantillon-minoritaire)
  - [Comparer des seuils respiratoires choisis sur validation](#comparer-des-seuils-respiratoires-choisis-sur-validation)
  - [Regrouper les fenêtres respiratoires dans le temps](#regrouper-les-fenêtres-respiratoires-dans-le-temps)
  - [Estimer l'IAH ≥ 15 par nuit](#estimer-liah--15-par-nuit)
  - [Examiner les événements sur la validation](#examiner-les-événements-sur-la-validation)
  - [Quantifier la stabilité du choix des seuils](#quantifier-la-stabilité-du-choix-des-seuils)

## Installation

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt   # dépendances + pytest + ruff
pre-commit install                    # optionnel : lint et format à chaque commit
python scripts/setup_models.py        # poids OSF et sonde de l'application, vérifiés (tous systèmes)
bash scripts/setup_sleepfm.sh         # recherche : code officiel SleepFM et OSF dans third_party/ (best.pt)
```

Python 3.11 ou plus : les modèles figés sont enregistrés avec scikit-learn 1.9.1, qui n'existe pas
pour Python 3.10. `requirements.txt` borne chaque dépendance à la version majeure validée
(Windows 11, CI Linux et Windows, Colab et Kaggle ; Mac Intel jusqu'au 16 novembre 2026) et
scikit-learn à la série 1.9. Versions exactes de l'environnement local : `requirements-lock-windows.txt`.

Sous Windows (Git Bash), activer avec `source .venv/Scripts/activate` ;
`pre-commit` n'est pas dans `requirements-dev.txt` (`pip install pre-commit`).
Sans GPU NVIDIA, torch s'installe en version CPU : les longs calculs restent
sur Kaggle/Colab. Les poids OSF (`third_party/osf/osf_backbone.pth`) se
téléchargent avec `scripts/setup_models.py`, voir aussi [OSF_COMPARISON.md](OSF_COMPARISON.md).

## Lancer la baseline

`run_baseline.py` est le point d'entrée unique : split par sujet, extraction
des époques, embeddings SleepFM figés, sondes, évaluation.

### Mode classique (quelques dizaines de sujets)

```bash
python scripts/download_physionet2018.py --out data/raw/physionet2018/training --limit 20
python run_baseline.py --raw-data data/raw/physionet2018/training \
    --checkpoint third_party/sleepfm/sleepfm/checkpoint/best.pt \
    --results-json results/run.json
```

Sans `--raw-data` : données synthétiques. Sans `--checkpoint` : poids
aléatoires. Dans les deux cas, la sortie le signale (plomberie uniquement).

### Mode par lots (100 sujets et plus)

```bash
python run_baseline.py --physionet-subjects 200 --embeddings-dir embeddings/physionet2018_v2 \
    --checkpoint third_party/sleepfm/sleepfm/checkpoint/best.pt \
    --split-file configs/split_physionet2018.json
```

Chaque lot de sujets (`--chunk-size`, 8 par défaut) est téléchargé, extrait et
passé dans SleepFM, puis le brut et les époques sont supprimés : seul un `.npz`
d'embeddings par sujet (~5 Mo, contre ~0,85 Go de brut et d'époques) reste dans
`embeddings/`. Un sujet déjà présent n'est pas recalculé : relancer reprend là
où on s'était arrêté. Chaque `.npz` est écrit sous un nom temporaire puis
renommé, et un cache illisible (écriture interrompue) est recalculé au
démarrage : interrompre un run, même en pleine écriture, ne casse pas le
suivant. Même split, mêmes époques et mêmes labels que le mode
classique (vérifié par `tests/test_pipeline_smoke.py`).

Le contrat est contrôlé avant toute suppression de fichier. Le nettoyage des
temporaires et `--retry-skipped` concernent uniquement les sujets demandés :
les marqueurs d'autres sujets du dossier sont conservés. Les tests vérifient
le chevauchement téléchargement/embeddings et le nettoyage des deux lots en
cas d'erreur ; le gain de temps réel reste à mesurer sur un gros run.

Chaque `.npz` contient `X` (embeddings), `y` (stades), `epoch_idx` (numéro
d'époque, pour remettre la nuit dans l'ordre chronologique : les fichiers sont
triés par nom, `_10` avant `_2`) et `onset_s` (début de l'époque, en secondes
depuis le début de l'enregistrement d'origine : un écart de plus de 30 s
signale des époques retirées en cours de nuit). Pour un cache antérieur à
`epoch_idx`, l'ordre est reconstitué depuis ce tri.

**Découpage figé** (`--split-file`) : `configs/split_physionet2018.json` liste
les 400 sujets d'entraînement et les 100 de test du run de référence (les rôles
des runs à 100 et 200 sujets sont conservés). Un sujet
listé garde toujours son rôle ; les nouveaux sujets sont répartis (même
fraction, même graine) et ajoutés au fichier. Sans ce fichier, passer à 200
sujets refait tout le tirage et change les nuits de test.

**Provenance du cache** : le dossier garde un `manifest.json` (empreinte
SHA-256 du checkpoint, version du prétraitement, canaux, fréquence). Un autre
checkpoint est refusé ; un autre prétraitement aussi, dès qu'il reste des
sujets à calculer, pour ne jamais mélanger deux versions. Sans manifeste, un
dossier contenant déjà des caches ou rejets est refusé sans modification :
restaurer le manifeste d'origine vérifié ou repartir dans un autre dossier.
Le checkpoint passé à la commande ne suffit pas à établir cette provenance.
Les 100 caches historiques de
`embeddings/physionet2018` datent d'avant le manifeste : ils sont déclarés en
version 1 (début utile pris sur la colonne « wake »). La version 2 prend la fin
de la période « undefined », colonne désignée par son nom, comme le code
officiel. Sur les 100 mêmes nuits, 91 sont identiques et les 9 autres récupèrent
480 époques de début de nuit. Le run de référence utilise uniquement
`embeddings/physionet2018_v2` (500 sujets en version 2).

**Contrat du cache** : checkpoint, prétraitement, canaux dans le même ordre et
fréquence. Il est comparé en entier pour réunir des caches
(`src/data/cache_contract.py`, utilisé par l'import Kaggle) et pour prédire avec
des sondes exportées. Chaque fichier est aussi vérifié : formes, valeurs finies,
indices d'époque entiers et uniques, temps tous finis et croissants ou tous
absents (cache historique). Un temps manquant isolé est refusé.

Les identifiants sont des noms uniques composés de lettres ASCII, chiffres,
tirets et underscores. Les listes vides, doublons, chemins et paramètres de
lots non positifs sont refusés avant travail. `--num-workers 0` reste permis.

**Comparer deux caches** : `python scripts/compare_embedding_caches.py ancien nouveau`
aligne les lignes par numéro d'époque et compare les stades, les embeddings
(`--atol`, 0,001 par défaut) et les temps d'origine (`--onset-atol`, 0,01 s).
Les tolérances sont absolues, finies et positives ou nulles. Sans temps complets,
le résultat est « NON VÉRIFIÉ », même avec des embeddings numériquement identiques.
Un décalage temporel connu est signalé comme différence. Les fichiers temporaires
`.tmp.npz` ne comptent pas comme sujets ; aucun cache n'est modifié.

**Sujets rejetés** : la raison est écrite dans `<sujet>.skipped` (canaux
manquants, aucun stade annoté…). Une extraction interrompue ne laisse pas de
sujet à moitié traité : un sujet n'est terminé qu'une fois son fichier de
stades écrit, en dernier.

**Bilan final du run** : `run_status.json` distingue les caches valides
(`embedded`), les rejets avec leur raison (`rejected`), les caches invalides
(`invalid`), les rejets vides ou illisibles (`invalid_rejections`), les
temporaires restants (`temporary`), les sujets manquants et les doubles résultats.
Le champ `complete` exige exactement un résultat valide par sujet demandé et
aucun temporaire pour ces sujets. Les autres sujets du dossier sont seulement
listés dans `not_requested`, sans lecture de leur contenu.

Ce contrôle relit les caches demandés un par un, avec les contraintes temporelles
du manifeste ; il ajoute donc une lecture finale des fichiers. Il ne les répare
pas et ne remplace pas le contrôle de provenance effectué avant le calcul.
Un bilan incomplet ou invalide arrête le CLI avant l'annonce de succès ou
l'entraînement des sondes. Le notebook affiche les catégories en cause avant
de proposer l'export. Les rejets ne sont valides qu'avec une raison lisible.

### Notebooks

Un notebook par usage, nommé `sleepfm_<rôle>_<données>.ipynb`, avec le même
titre en tête (« SleepFM — <rôle> <données> ») : sur Kaggle ou Colab, donner
ce titre au notebook importé pour s'y retrouver.

| Fichier | Titre | Rôle |
|---|---|---|
| `notebooks/sleepfm_embeddings_physionet2018.ipynb` | SleepFM — embeddings PhysioNet 2018 (GPU) | Calcule les embeddings SleepFM sur GPU (Kaggle ou Colab) ; sondes ensuite en local, ou ici avec `EMBED_ONLY = False` |
| `notebooks/sleepfm_raw_grid_physionet2018.ipynb` | SleepFM — prédiction sur PSG brute, grille fixe (PhysioNet 2018, GPU) | Embeddings des 100 nuits de test sur la grille fixe de 30 s, pour évaluer la prédiction sur PSG brute ; évaluation ensuite en local |
| `notebooks/sleepfm_osf_physionet2018.ipynb` | SleepFM — embeddings OSF PhysioNet 2018 (comparaison exploratoire, GPU) | Embeddings OSF figés des 500 sujets de développement, mêmes fenêtres que SleepFM (option A de `docs/OSF_COMPARISON.md`) |
| `notebooks/sleepfm_nsrr_embeddings.ipynb` | SleepFM NSRR embeddings MESA (GPU) | **Archive, ne plus lancer** (accord NSRR : calcul local seulement). Embeddings SleepFM et OSF de la liste figée NSRR, une partie de 400 nuits par session (`PART`), jeton dans le secret Kaggle `NSRR_TOKEN` ; sortie : un zip par partie |
| `notebooks/sleepfm_nsrr_shhs1_embeddings.ipynb` | SleepFM — SHHS-1 <échantillon> partie <N> | **Archive, ne plus lancer** (même raison). Même chaîne pour SHHS-1, sur un échantillon figé (`SAMPLE` : `sample1600` ou `eval800`) ; `SKIP` reprend une partie arrêtée en cours de route ; toujours avec `GPU T4 x2` (sans GPU, une session de 11 h ne fait qu'environ 120 nuits) |

### Cohortes externes : IAH ≥ 15 (NSRR, UCDDB, PSG-Audio)

La règle d'IAH figée sur PhysioNet 2018 est appliquée telle quelle à quatre cohortes, avec la même
chaîne : `scripts/embed_nsrr.py --cohort {mesa,shhs1,ucddb,psgaudio}` pour les embeddings, puis
`scripts/evaluate_nsrr_ahi.py` en un seul passage. UCDDB (25 nuits) est fait
([plan](plans/Plan%20contr%C3%B4le%20externe%20IAH%20UCDDB%20PSG-Audio%2013-11.md),
[résultats](RESULTATS.md)) ; PSG-Audio se télécharge sans le son avec
`scripts/download_psg_audio.py`, puis suit `scripts/after_extraction.py --cohort psgaudio`.
Droits et lieux de calcul : [DROITS_DONNEES.md](DROITS_DONNEES.md). Index des scripts :
[scripts/README.md](../scripts/README.md).

**NSRR sans cloud** : `scripts/run_nsrr_local.py` reprend la logique du notebook NSRR sur la machine
locale (lots de 10 nuits téléchargés depuis sleepdata.org, taille et MD5 vérifiés, embeddings puis EDF
supprimés ; environ 6 min par nuit MESA sur processeur, dont 2,5 min de calcul, mesuré le 20-11). C'est la seule voie
autorisée : l'accord NSRR, relu le 9 décembre 2026, ne couvre pas Kaggle. Jeton personnel dans `~/.nsrr_token` (jamais commité).
Essai : `--cohort mesa --limit 2` ; annotations XML : `--annotations`. Il s'arrête net si l'accès à la
cohorte n'est pas encore ouvert (page HTML au lieu du fichier).

**Confirmation NSRR, de bout en bout** (exemple MESA ; SHHS-1 : `shhs1`, `shhs1-dataset-0.21.0.csv`) :

```bash
python scripts/run_nsrr_local.py --cohort mesa --annotations          # XML dans data/nsrr/mesa/annotations-events-nsrr
python scripts/merge_embedding_parts.py --out embeddings/nsrr_mesa ~/Downloads/embeddings_nsrr_mesa_part1.zip   # une partie à la fois
python scripts/embed_nsrr.py --cohort mesa --edf-dir data/nsrr/mesa/vide --subjects configs/nsrr_mesa_subjects.json     --out embeddings/nsrr_mesa --checkpoint third_party/sleepfm/sleepfm/checkpoint/best.pt     --osf-checkpoint third_party/osf/osf_backbone.pth --respiratory-rule physionet_median_v2   # recalcule run_status.json
python scripts/evaluate_nsrr_ahi.py --cohort mesa --embeddings embeddings/nsrr_mesa     --annotations-dir data/nsrr/mesa/annotations-events-nsrr     --official-csv data/nsrr/mesa/datasets/mesa-sleep-dataset-0.8.0.csv --out prive/resultats/nsrr_ahi_mesa   # une seule fois
# Avant : même commande avec --precheck-only (aucun registre, aucune prédiction, aucune écriture).
# Les sorties contiennent des valeurs par sujet : l'évaluateur refuse tout chemin suivi par Git.
```

Une fois toutes les parties fusionnées, une seule commande enchaîne la couverture (refus s'il manque une
nuit), le recalcul de `run_status.json` et le précontrôle ; `--evaluate` lance ensuite l'évaluation (une
seule fois) et le rapport Markdown agrégé (`scripts/report_ahi.py`) :

```bash
python scripts/after_extraction.py --cohort mesa              # contrôles seuls
python scripts/after_extraction.py --cohort mesa --evaluate   # évaluation et rapport, dans prive/resultats/
```

Le CSV officiel (IAH `ahi_a0h3` et `ahi_a0h4`, référence secondaire) se télécharge comme les EDF,
MD5 vérifié ; contrôlé le 20-11 : les 2 056 nuits MESA et les 5 793 nuits SHHS-1 y ont une valeur.
Le certificat intermédiaire de sleepdata.org est joint (`configs/certs/`), car le serveur ne l'envoie pas.

**SHHS-1** : deux échantillons figés tirés de la même permutation (graine 42) de la liste des
5 793 nuits. Les 1 600 premières nuits (`configs/nsrr_shhs1_sample1600.json`, 4 parties) servent au
passage du 1er décembre (`scripts/evaluate_shhs1_rule.py`) puis de calibration. Les 800 suivantes
(`configs/nsrr_shhs1_eval800.json`, 2 parties) ne servent qu'au passage unique de
`scripts/evaluate_shhs1_recalibrated.py` (`--fit` une seule fois sur la calibration, puis
`--precheck-only`, puis le passage). Les zips de toutes les parties se fusionnent dans
`embeddings/nsrr_shhs1`, avec une ligne par zip (date, nom, SHA-256) dans
`embeddings/nsrr_shhs1_parts.log`. Partie arrêtée au budget : relancer la même partie avec `SKIP` égal
au nombre de nuits déjà fusionnées au début de la partie.

**Marqueur resté à `started`.** Le calcul a été interrompu brutalement, ou l'écriture finale du marqueur a échoué.
Le second passage reste bloqué, et c'est voulu : ne pas supprimer le marqueur et ne pas relancer.

1. Garder la sortie de la commande et le rapport, sans les modifier.
2. Vérifier que le rapport est complet : le JSON se lit, et son plan et son commit sont ceux du marqueur.
3. S'il est complet, noter son empreinte SHA-256 et la cause dans une section datée du plan. S'il manque ou
   s'il est tronqué, le passage est déclaré en échec, de la même façon.

### Google Colab (GPU gratuit)

[![Ouvrir dans Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/sumarc183-design/sleepfm-pipeline/blob/main/notebooks/sleepfm_embeddings_physionet2018.ipynb)

Sélectionner `GPU T4` dans le type d'exécution, puis `Tout exécuter`. Le
notebook utilise le mode par lots (500 sujets par défaut) avec les embeddings
sur Google Drive : une déconnexion ne fait rien perdre. Sorties :
`results_physionet2018_<N>.txt` (lisible) et `.json` (métriques, sujets de
train et de test, réglages et convergence, pour comparer deux runs).

### Kaggle (autre GPU gratuit)

[![Ouvrir dans Kaggle](https://kaggle.com/static/images/open-in-kaggle.svg)](https://kaggle.com/kernels/welcome?src=https://github.com/sumarc183-design/sleepfm-pipeline/blob/main/notebooks/sleepfm_embeddings_physionet2018.ipynb)

Même notebook, qui détecte Kaggle tout seul. Utile quand le quota GPU de Colab
est épuisé : Kaggle donne environ 30 h de GPU par semaine.
`Settings > Accelerator > GPU T4 x2` (pas P100, trop ancien pour PyTorch
récent) et `Settings > Internet > On`. Pour un long run (200 sujets,
~2 h 30), `Save Version > Save & Run All (Commit)` : le calcul continue
navigateur fermé (jusqu'à 12 h) et les sorties restent dans l'onglet `Output`
de la version. `Run All` en session interactive s'arrête si la session expire.

**Clonage du dépôt** : chaque notebook clone le dépôt sans compte. Si le clonage demande une
authentification, ajouter le secret `GITHUB_TOKEN` (Kaggle : `Add-ons > Secrets` ; Colab : icône clé), un jeton
*fine-grained* limité à `sleepfm-pipeline`, permission `Contents : Read-only`, expiration courte. Le jeton passe en
en-tête HTTP : il n'est ni affiché ni écrit dans `.git/config`. Si un appel Git échoue, la cellule s'arrête. La révision du code SleepFM tiers utilisée est affichée dans les sorties.

Le notebook calcule par défaut 500 sujets (100 nuits de test, comme
l'article ; ~1 h 15 de GPU par tranche de 100 sujets à calculer) dans
`embeddings/physionet2018_v2`
(prétraitement version 2, découpage figé), en mode **embeddings seulement**
(`EMBED_ONLY = True`, option `--embed-only`) : le GPU ne sert qu'à SleepFM,
et les sondes, qui n'en ont pas besoin, tournent ensuite en local. Cela
économise ~20 à 25 min de GPU par run. Le téléchargement des nuits PhysioNet
compte aussi dans le quota, puisque la session tourne pendant ce temps : ne
recalculer que les sujets manquants, en important les embeddings déjà faits. Kaggle n'a pas accès à Google
Drive : à la fin, les embeddings sont zippés dans `Output`
(`embeddings_physionet2018_v2.zip`, ~5 Mo par sujet), avec le découpage
étendu, avec les résultats et les
prédictions. Les dézipper dans `embeddings/physionet2018_v2/` permet de
relancer les sondes en local sans GPU. Pour ne pas recalculer sur Kaggle,
publier ce dossier comme Dataset Kaggle **privé** et l'ajouter au notebook
(`Add Input`) : il n'est copié que si son `manifest.json` correspond au
prétraitement actuel.

## Sondes et sélection de modèle

Toutes les sondes s'entraînent sur les mêmes embeddings figés et le même split
**par sujet** (20 % de test par défaut, `--test-fraction`), jamais par époque : les époques d'une
même nuit se ressemblent, les séparer gonflerait les scores.

| Sonde (`--probes`) | Levier testé |
|---|---|
| `logistic` | **Baseline** : protocole officiel SleepFM (`class_weight="balanced"`), seule comparable à la publication |
| `logistic_unweighted` | Même modèle sans pondération des classes (baseline des premiers résultats) |
| `xgboost` | Frontière non linéaire par arbres (GPU si disponible) |
| `mlp` | Frontière non linéaire par réseau (1 couche cachée de 256), plus rapide |
| `sequence` | Contexte temporel : BiGRU sur la suite des embeddings de la nuit (`src/models/sequence_probe.py`) |

Métriques pour chacune : accuracy, kappa de Cohen, F1 macro, ROC-AUC et
AUPRC un-contre-tous (macro et par stade), F1 par stade, le **gap** train − test (un gap élevé signale du
surapprentissage), l'**intervalle de confiance à 95 %** du kappa et du F1
macro (bootstrap sur les sujets de test : on tire des nuits entières, pas des
époques, qui ne sont pas indépendantes) et la **matrice de confusion** de la
baseline. Hyperparamètres fixes, jamais réglés sur le test.

**Comparaison appariée** : pour chaque sonde, l'écart de κ et de F1 macro à
la baseline, avec son IC à 95 %, par bootstrap sur les **mêmes** nuits de
test pour les deux sondes. Deux IC séparés se chevauchent presque toujours ;
l'écart apparié retire la variabilité commune (nuits faciles ou
difficiles). Un écart dont l'IC exclut 0 est significatif.

**Baseline officielle et convergence** : le dépôt officiel entraîne
`LogisticRegression(class_weight="balanced")` (`sleepfm/utils.py::train_model`).
Son option `--max_iter` n'est pas transmise au modèle, qui garde 100
itérations sans garantie de convergence. Ici, `--max-iter` vaut 1 000 et la
sortie affiche le nombre d'itérations utilisées, ou un avertissement explicite
si le modèle n'a pas convergé.

**Sondes exportées** (`--save-models DIR`, avec `--results-json`) : chaque
sonde entraînée est écrite dans `DIR/<sonde>.joblib`, avec un
`manifest.json` (contrat d'entrée et dimension des embeddings ; classes ;
paramètres effectifs, nuits de validation et meilleur passage de chaque sonde ;
commit et versions). `scripts/predict_night.py` les recharge et écrit
l'hypnogramme prédit d'une nuit en CSV (stade et probabilités par époque). Il
refuse tout cache au contrat absent, incomplet ou différent, sauf
`--allow-unverified-provenance`, réservé aux caches historiques. Les stades du
cache sont facultatifs pour prédire. Les `.joblib` sont des pickles : ne charger
que nos exports.

### Prédire sur une PSG brute sans annotations

Pour les fichiers PhysioNet 2018 `<sujet>.hea` et `<sujet>.mat`, sans
`-arousal.mat` :

```bash
python scripts/predict_raw_night.py tr03-0005 \
    --raw-data data/raw/physionet2018/training \
    --checkpoint third_party/sleepfm/sleepfm/checkpoint/best.pt \
    --models models/physionet2018_500 --out predictions/raw --batch-size 32
```

Le script ne télécharge rien et n'entraîne aucune sonde. Il exige les 13 canaux
du montage attendu, vérifie la forme et les valeurs du signal, remet les canaux
dans l'ordre, et applique le même traitement numérique du signal que l'extracteur
annoté. Le checkpoint, la fréquence, le montage et la version du traitement sont
contrôlés contre le manifeste des sondes avant l'inférence.

Les fenêtres sont fixées à 0, 30, 60… secondes depuis le début de l'enregistrement,
sans lecture des annotations. La fin de moins de 30 secondes est retirée, sans
rembourrage. Le CSV contient les stades et probabilités ; le JSON associé indique
la grille, la durée retirée, les empreintes du brut, des modèles et du CSV, ainsi
que l'environnement. Les embeddings de cette grille ne sont pas ajoutés aux
caches d'entraînement.

**Limites :** formats EDF et autres montages non pris en charge ; nuit
rééchantillonnée en mémoire, lots de tenseurs contrôlés par `--batch-size`, CPU
par défaut et aucun worker enfant. Le BiGRU lit la nuit entière, après
enregistrement. Les fenêtres diffèrent de celles de l'entraînement annoté :
les performances ont été mesurées le 10 novembre 2026 sur les fenêtres d'un seul
stade, pas sur les transitions ([résultat enregistré](../results/raw_grid_physionet2018.json)).
Les tests synthétiques valident le fonctionnement, pas la qualité clinique.

**Mesurer ses performances** : le notebook `sleepfm_raw_grid_physionet2018.ipynb`
calcule sur GPU les embeddings de la grille fixe pour les 100 nuits de test du
découpage figé (`scripts/embed_raw_grid.py`). Le stade de l'expert de chaque
fenêtre est lu à part (`src/data/raw_grid_labels.py`), seulement pour noter :
une fenêtre n'est notée que si elle porte un seul stade défini ; les fenêtres à
cheval sur deux stades ou non annotées sont comptées à part. Puis, en local :

```bash
python scripts/evaluate_raw_grid.py --embeddings-dir embeddings/physionet2018_raw_grid \
    --out results/raw_grid_physionet2018
```

Les modèles figés du run à 500 sujets prédisent toute la nuit (le BiGRU voit
aussi le début non annoté). La comparaison à la grille annotée des mêmes nuits
est descriptive : les fenêtres diffèrent, il n'y a pas d'écart apparié. Les
fenêtres mixtes étaient exclues de cette première mesure. Le complément du
12 novembre distingue les cas à un seul échantillon minoritaire des autres
fenêtres mixtes : leur exclusion rendait le score uniforme optimiste pour
l'ensemble élargi. Elle ne permet pas de conclure à des transitions cliniques
de plusieurs secondes. Voir la section sur l'évaluation complémentaire ci-dessous.

**Réutiliser les embeddings sur Kaggle** : publier le zip
`embeddings_physionet2018_v2.zip` comme Dataset Kaggle privé, puis l'ajouter
au notebook (`Add Input`) : seuls les sujets manquants sont recalculés. Pour
relancer les sondes sur les mêmes sujets, Kaggle n'est plus utile : le PC local
suffit.

**Lecture du JSON**. Une mesure non calculable vaut `null`. Avec une seule
nuit de test, les intervalles à 95 % du kappa et du F1 macro valent `null`,
y compris pour les écarts entre sondes. Si un intervalle a une borne
indéfinie, seul cet intervalle est écarté. La console ne donne aucun verdict
statistique sur le kappa sous dix nuits ou si son intervalle est invalide.

**Prédictions sauvegardées** : avec `--results-json run.json`, le script écrit
aussi `run.predictions.npz` : pour chaque époque de test, le sujet, le numéro
d'époque, le vrai stade, puis la prédiction et les probabilités de chaque
sonde. IC, comparaisons appariées et analyse d'erreurs se recalculent sans
réentraîner.

**BiGRU : longueurs réelles et ablation du contexte**. L'entraînement se fait
sur des fenêtres d'1 h (120 époques), complétées par des zéros dans un lot ;
le GRU reçoit la longueur réelle de chaque fenêtre (séquences compactées),
pour que le rembourrage n'influence pas les vraies époques. La prédiction lit
la nuit entière. `scripts/ablation_sequence.py` mesure d'où vient le gain :
contexte à la prédiction (nuit, 1 h, 5 min, 1 époque) et ordre des époques
mélangé dans chaque nuit. `scripts/analyse_errors.py` relit un
`.predictions.npz` et compare deux sondes : matrices de confusion, kappa par
nuit, précision selon la distance au changement de stade, et détail de N1.
Le BiGRU voit les époques futures : il convient à
une analyse après l'enregistrement, pas au temps réel.

**Arrêt précoce sans fuite** : le MLP et le BiGRU s'arrêtent sur ~10 % des
**nuits** du train mises à part. L'arrêt précoce intégré de scikit-learn
tirerait des époques au hasard, issues des mêmes nuits que l'entraînement.

### MLP ou XGBoost

Une seule sonde non linéaire est gardée. Le choix se fait **sur le train
uniquement**, par validation croisée à 5 plis groupée par sujet (`--cv-folds`,
mêmes plis pour les deux sondes) ; le test reste à part jusqu'au bout et la
sonde écartée n'y est jamais évaluée :

1. une sonde dont le gap F1 moyen (apprentissage − validation) dépasse 0,15
   (`--max-gap`) est éliminée quel que soit son score : elle apprend par cœur ;
2. si les deux restent, XGBoost seulement s'il bat le MLP de plus de 0,02 en
   F1 macro de validation en moyenne (`--min-gain`) **et** sur au moins 4 plis
   sur 5 (un gain qui ne tient que sur quelques plis dépend du tirage) ;
   sinon le MLP, plus rapide ;
3. si aucune ne reste, on s'en tient à la régression logistique.

La sortie affiche d'abord cette sélection (F1 de validation par pli), puis
l'évaluation finale sur le test des sondes retenues. Random Forest, testé, a
été retiré (plus lent que XGBoost et moins adapté aux embeddings denses).

## Consolider les résultats enregistrés

```bash
python scripts/consolidate_results.py \
    --out results/consolidated_physionet2018.csv \
    --markdown results/consolidated_physionet2018.md
```

Par défaut, cette commande lit uniquement les quatre JSON existants : runs de
référence à 100, 200 et 500 sujets et confirmation terminée sur les 494 sujets.
Pour d'autres fichiers, passer leurs chemins avant `--out`. Elle n'importe aucun
modèle et ne recalcule aucun score. Chaque ligne garde la source, son SHA-256,
la sonde, les effectifs disponibles, les métriques et les IC du kappa enregistrés.
Le CSV conserve la précision des valeurs ; le Markdown arrondit à trois décimales.

Une donnée historique absente reste non renseignée : ni la graine ni l'effectif
d'entraînement de la confirmation ne sont déduits d'un autre fichier. Une
confirmation incomplète, un chevauchement train/test, des effectifs incohérents
ou des métriques non finies sont refusés avant écriture. Les répétitions restent
identifiées comme telles. Le tableau ne classe pas les runs et ne démontre pas
leur comparabilité ; les différences de nuits et de prétraitement restent à
prendre en compte. MESA et OSF seront ajoutés seulement après évaluation autorisée.

## Tests

```bash
python -m pytest -q                 # unitaires + bout-en-bout
python -m pytest -q -m "not slow"    # unitaires seulement
ruff check . && ruff format --check .
```

Les tests de bout en bout tournent sur des données synthétiques au format
exact PhysioNet 2018 (`scripts/generate_synthetic_physionet2018.py` : bruit,
pas de vraie physiologie). La CI lance lint puis tests à chaque push.

**Couverture de l'application** (branches comprises) :

```bash
python -m coverage run --branch --source=src,scripts -m pytest -q tests/test_centre_*.py \
    tests/test_oximeter_*.py tests/test_oximetry.py tests/test_osf_input.py tests/test_app_log.py tests/test_desktop.py
python -m coverage report --include="src/centre_*.py,src/oximeter_*.py,src/app_log.py,src/data/centre_edf.py,src/data/osf_input.py,src/data/oximetry.py,scripts/*centre*.py,scripts/*oximeter*.py,scripts/sleepfm_desktop.py"
```

Mesurée le 29 décembre 2026 : 88 % pour la chaîne de l'application. 100 % pour le journal technique, le rapport PDF,
l'estimation par l'oxymètre, la préparation des voies pour OSF et l'oxymétrie ; 92 % pour la session, 86 % pour la
commande d'analyse, 71 % pour l'interface (choix de fichiers et boîtes de dialogue non testés). Les tests de
l'interface ouvrent une vraie fenêtre Tk et sont sautés sans affichage.

**Sur vraies données** :

```bash
python src/data/extract_physionet2018.py --data_path data/raw/physionet2018/training --save_path data/processed/train
pytest tests/test_real_data.py -v -s
```

Vérifie le format des époques extraites (845 époques de 30 s pour
`tr03-0005`, canaux identiques à `ALL_CHANNELS`) et fait tourner embeddings et
sonde avec des poids aléatoires : plomberie, pas performance. Sauté si
`data/processed/train` est absent (CI).

**Mac Intel avec Anaconda** (plus utilisé depuis le 16 novembre 2026) : XGBoost plante ou se bloque une fois que PyTorch a
calculé dans le même processus (deux runtimes OpenMP), même avec `n_jobs=1`.
`run_baseline.py` le retire donc des sondes sur Mac, avec un avertissement, et
ses tests y sont sautés. Lancer XGBoost sur Linux (Colab, Kaggle, CI).

**Environnement restreint** : si le DataLoader ne peut pas lancer de processus
(`torch_shm_manager: Operation not permitted`), ajouter `--num-workers 0`. Par
défaut, le nombre de workers des embeddings suit `--num-threads`.

**Réseau d'entreprise** : si le téléchargement Python de PhysioNet est bloqué
par un proxy, chaque sujet ne demande que 3 fichiers, téléchargeables au
navigateur (voir la docstring de `scripts/download_physionet2018.py`).

## Checkpoint officiel

`best.pt` (~84 Mo) est versionné dans le dépôt officiel SleepFM, récupéré par
`bash scripts/setup_sleepfm.sh` dans `third_party/sleepfm/sleepfm/checkpoint/best.pt`.

**Piège découvert en le chargeant** : le `best.pt` publié utilise les clés
`resp_state_dict` / `sleep_state_dict` / `ekg_state_dict`, alors que le propre
script d'inférence du dépôt officiel (`3_generate_embed_pretraining.py`)
attend `respiratory_state_dict` / `sleep_stages_state_dict` / `ekg_state_dict`.
Incohérence du dépôt amont (vérifié dans `2_pretrain.py` : les noms longs sont
ceux d'un réentraînement complet), pas une erreur introduite ici.
`src/models/embeddings.py` accepte les deux formes.

## Points d'attention connus

- **Double rééchantillonnage à l'extraction** : `raw.resample(256)` puis
  `scipy.signal.resample` vers `--target_sample_rate`. Sans effet avec la
  valeur par défaut (256) ; une autre valeur donnerait un double
  rééchantillonnage. Hérité du prétraitement officiel, gardé tel quel pour
  rester comparable.
- **Reprise de l'extraction en mode classique** : un sujet est considéré comme
  traité si ses fichiers `Y/` et `T/` se relisent et que ses fichiers d'époques
  existent. Le contenu de chaque fichier `X/` n'est pas relu : après une
  corruption, supprimer le dossier du sujet. Le mode par lots n'est pas concerné
  (dossiers temporaires).
- **Sous-ensemble de sujets** : `--physionet-subjects N` prend les N premiers
  sujets par identifiant, pas un tirage aléatoire.

## Comparaison aux outils existants : enchaînement et reprise

Plans : [réglage](plans/Plan%20r%C3%A9glage%20avant%20gel%20outils%20existants%2018-12.md),
[PSG-Audio](plans/Plan%20valeur%20ajout%C3%A9e%20stadification%20outils%20existants%2017-12.md) et
[HMC](plans/Plan%20r%C3%A9plication%20valeur%20ajout%C3%A9e%20HMC%2017-12.md). Ordre, chaque étape reprenant là où elle
s'est arrêtée :

1. Signaux des outils : `scripts/export_tool_signals.py` (PhysioNet), `scripts/prepare_hmc.py`, `scripts/prepare_dcsm.py`.
2. YASA, dans son environnement : `../outils-comparaison/yasa-env/Scripts/python.exe scripts/run_yasa.py --data <dossier>`.
   Cet environnement à part se recrée avec les versions exactes de [requirements-yasa.txt](../requirements-yasa.txt) (YASA 0.8.1).
3. SLEEPYLAND, dans Docker : `python scripts/run_sleepyland.py --data <dossier> --workers 4`.
4. Réglage : `python scripts/tune_tools_before_freeze.py` (présélection), puis le tour de choix ; confirmation unique :
   `python scripts/confirm_tuning_reserved.py --precheck-only`, puis sans l'option.
5. Après le gel : `python scripts/compare_tools_psgaudio.py --precheck-only` et `scripts/compare_tools_hmc.py`, puis le
   passage unique. Coût d'OSF : `python scripts/time_osf_per_night.py --nights 10`, sur le PC libre.

**Copies EDF des outils** : les EDF neutres lus par YASA et SLEEPYLAND (`data/outils/<cohorte>/edf/`) ont été
supprimés pour PhysioNet et DCSM, pour libérer de la place ; les prédictions des outils et `nuits.json` restent. Pour
relancer un outil, on régénère ces copies depuis les données brutes avec la commande de l'étape 1.

**Après un redémarrage du PC** :
- **Relancer Docker Desktop** avant SLEEPYLAND. Le script refuse de démarrer si Docker ne répond pas ; avant ce contrôle,
  toutes les nuits échouaient sans rien écrire.
- Relancer chaque étape interrompue avec la même commande. Les nuits faites sont gardées. Le réglage reprend les essais
  finis (`prive/reglage/`) seulement si le plan et les graines n'ont pas changé ; sinon il s'arrête, à examiner avant
  toute relance.
- `embed_osf_physionet2018.py` télécharge les nuits depuis PhysioNet : une erreur 502 l'arrête, il suffit de le relancer.
- Garder le PC allumé, sans veille, pendant les calculs longs.

## Code adapté du dépôt officiel

`src/models/effnet.py`, `src/data/extract_physionet2018.py` et
`src/models/embeddings.py` sont adaptés du dépôt officiel SleepFM (voir
[THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md)) pour rester strictement
compatibles avec les checkpoints publiés : mêmes noms de clés, même montage
de canaux, même architecture.

## Confirmation sur les sujets réservés

À lancer une seule fois, après validation de [`PROTOCOLE_CONFIRMATION.md`](PROTOCOLE_CONFIRMATION.md).

1. Embeddings seuls, sans sonde ni extension du découpage (Kaggle : `CONFIRMATION = True` dans le
   notebook, ou) :
   `python run_baseline.py --embed-only --subjects-file configs/reserved_physionet2018.json --embeddings-dir embeddings/physionet2018_reserved_v2 --checkpoint third_party/sleepfm/sleepfm/checkpoint/best.pt`
2. Évaluation des modèles figés, sans entraînement :
   `python scripts/confirm_frozen_models.py --embeddings-dir embeddings/physionet2018_reserved_v2 --out results/confirmation_physionet2018`

La commande vérifie d'abord les empreintes (modèles, liste, découpage), le contrat et la couverture
exacte des sujets, et ne calcule aucun score en cas d'écart. `--rehearsal <sujets déjà ouverts>` la teste
sans toucher aux sujets réservés.

## Baseline respiratoire et démonstration d'une nuit

Plan : [Plan SleepFM respiratoire 12-11.md](plans/Plan%20SleepFM%20respiratoire%2012-11.md). Cette tâche utilise
les apnées et hypopnées annotées de PhysioNet 2018, tous types confondus. Elle
ne change ni la demande NSRR, ni les modèles figés de stadification, ni leur
confirmation. Les 494 sujets de confirmation ne sont pas utilisés ici.

Installer le lecteur WFDB dans **un environnement séparé**, pour préserver
les versions de l'environnement des modèles figés :

```bash
python -m venv /chemin/vers/sleepfm-respiratory-env
source /chemin/vers/sleepfm-respiratory-env/bin/activate
python -m pip install -r requirements-respiratory.txt
```

Réutiliser les embeddings SleepFM v2 des 500 sujets, avec le manifeste et le
split versionné. Le téléchargement suivant ne récupère que `.hea` et `.arousal`
(environ 8 Mo pour les 500 sujets), aucun signal PSG et aucun calcul GPU :

```bash
python scripts/respiratory_baseline.py --download \
    --out results/respiratory_baseline_physionet2018
```

Les annotations sont conservées dans `data/respiratory_annotations/`, les
labels alignés dans `data/respiratory_labels/` (hors Git). Les sorties comprennent
JSON des métriques et exclusions, archive des probabilités de test, modèle
`.joblib` et inventaire `.labels.json` des sources et empreintes. Un résultat
existant n'est pas écrasé. Un run arrêté reste marqué « en cours » et ne doit
pas être cité comme un résultat terminé. Ne charger que nos propres `.joblib`.

Le seuil est choisi sur 40 sujets de validation pris parmi le train, après
ajustement sur les 360 autres ; le test conserve ses 100 sujets. Les fenêtres
partiellement couvertes (plus de 0 et moins de 10 secondes d'événement) sont
exclues et comptées. Cette exclusion peut rendre le score plus favorable que
sur toutes les fenêtres. Les probabilités de la logistique pondérée ne sont
pas calibrées comme un risque clinique.

Pour ouvrir une nuit sans serveur, à partir des résultats déjà enregistrés :

```bash
python scripts/demo_night.py \
    --respiratory results/respiratory_baseline_physionet2018.json \
    --labels data/respiratory_labels \
    --out results/demo_night.html
```

Sans `--subject`, la page prend le premier identifiant de l'archive de test,
sans sélectionner une réussite. Elle affiche les stades expert/logistique/BiGRU,
les scores, les désaccords et les événements respiratoires. Les fenêtres exclues
n'ont pas de score respiratoire. Les commandes n'effectuent aucune prédiction
clinique ni mesure d'IAH ; la page fonctionne entièrement hors ligne.

### Comparer OSF sur la même tâche respiratoire

Plan fixé avant les scores OSF : [Plan comparaison OSF SleepFM respiratoire 12-11.md](plans/Plan%20comparaison%20OSF%20SleepFM%20respiratoire%2012-11.md).
Réutiliser les embeddings OSF des 500 sujets déjà calculés et les labels de la
baseline ; aucun téléchargement, lecteur WFDB ni nouveau GPU n'est nécessaire.

```bash
python scripts/compare_respiratory_osf.py \
    --out results/respiratory_osf_vs_sleepfm_physionet2018
```

La commande vérifie l'inventaire des labels, les fichiers SleepFM, la couverture
OSF et l'identité des fenêtres, puis entraîne seulement la logistique OSF sur
les mêmes 360 sujets. Son seuil est choisi sur les mêmes 40 sujets de validation.
Les probabilités SleepFM publiées sont conservées. Le critère principal est
l'écart d'AP, avec 1 000 tirages appariés par sujet. Ce résultat reste exploratoire
et dépend des canaux disponibles et des prétraitements différents des modèles.

Sorties : JSON, probabilités des deux modèles, modèle OSF, inventaire des entrées
et archive des sources exécutées. Un fichier présent empêche l'écrasement du run.
Pour ajouter les scores OSF à une nouvelle page de démonstration :

```bash
python scripts/demo_night.py \
    --respiratory results/respiratory_baseline_physionet2018.json \
    --comparison results/respiratory_osf_vs_sleepfm_physionet2018.json \
    --labels data/respiratory_labels \
    --out results/demo_night_comparison.html
```

### Examiner les erreurs respiratoires

Dans l'environnement disposant du lecteur WFDB (`requirements-respiratory.txt`),
réutiliser les annotations déjà téléchargées et les prédictions sauvegardées :

```bash
python scripts/analyse_respiratory_errors.py \
    --out results/respiratory_errors_physionet2018
```

La commande vérifie les empreintes et reconstitue les labels comme contrôle.
Elle regroupe les erreurs par type exclusif, stade expert et nuit, sans entraîner
de modèle ni déplacer les seuils. Les IC de rappel sont appariés par sujet ; les
groupes absents ont des mesures non définies, pas des scores inventés.
Plan et compte rendu datés dans `docs/plans/` et `docs/resultats/` ; JSON, groupes par fenêtre et sources
exécutées dans `results/`. Aucune nouvelle donnée n'est téléchargée.

### Compléter l'évaluation de la grille brute sur les transitions

Plan daté dans `docs/plans/` : `Plan transitions PSG brute SleepFM 12-11 v2.md`.
La règle d'évaluation retient le stade couvrant strictement plus de 15 s,
seulement si la fenêtre est entièrement annotée. Les cas sans majorité et
avec indéfini restent exclus et comptés ; les fenêtres à un seul échantillon
minoritaire sont séparées des autres fenêtres mixtes.

```bash
python scripts/evaluate_grid_transitions.py --download-h5 \
    --out results/raw_grid_transitions_physionet2018
```

Cette commande utilise les embeddings de la grille brute déjà calculés. Elle
ne télécharge que les annotations HDF5 manquantes (`-arousal.mat`), pas les
signaux PSG. En-têtes et annotations WFDB doivent déjà être présents dans
`data/respiratory_annotations/`, comme pour la baseline respiratoire.
Le lecteur utilise h5py, sans dépendance WFDB supplémentaire.

Les labels uniformes doivent retrouver exactement ceux du premier run, puis
les scores uniformes doivent être reproduits avec les deux sondes figées.
En cas d'écart, aucun nouveau score n'est publié. JSON, probabilités, labels,
groupes et inventaire des sources sont conservés sous le nouveau préfixe.
Les résultats antérieurs ne sont pas écrasés. Ce complément reste exploratoire,
avec une référence majoritaire choisie pour l'évaluation, sans cotation clinique
nouvelle ni apprentissage sur les sujets de test.

### Examiner les fenêtres à un échantillon minoritaire

Après l'évaluation complémentaire, cette analyse reprend ses prédictions sans
charger ni entraîner les sondes :

```bash
python scripts/analyse_stage_boundaries.py --out results/stage_boundaries_physionet2018
```

Elle vérifie les annotations et la référence archivée, localise l'échantillon
minoritaire (premier, dernier ou intérieur), puis compte les prédictions du
stade majoritaire, du stade minoritaire et des autres stades. Les fréquences
par paire et par stade sont descriptives ; les proportions globales ont des
IC par nuit. Un désaccord n'établit ni sa cause clinique ni un retard du modèle.

Le plan et le compte rendu datés sont dans `docs/plans/` et `docs/resultats/`. Les fichiers JSON,
groupes et sources archivées restent dans `results/`, sans écrasement des
résultats existants. Le cache OSF annoté ne constitue pas une extraction OSF
sur grille brute ; une telle comparaison nécessite des embeddings distincts.

### Comparer des seuils respiratoires choisis sur validation

```bash
python scripts/evaluate_respiratory_thresholds.py \
    --out results/respiratory_thresholds_physionet2018
```

Cette commande recharge les régressions respiratoires existantes après contrôle
de leurs empreintes. Elle lit les embeddings des seules nuits de validation
et reprend les probabilités de test archivées, sans entraînement ni téléchargement.
Les seuils visent des sensibilités de 70 %, 80 % et 90 % sur la validation.
Tous sont fixés avant leurs métriques de test ; ces cibles peuvent ne pas y
être atteintes. Les seuils F1 initiaux restent conservés et leurs résultats
sont reproduits comme contrôle.

Les faux positifs sont des fenêtres, pas des événements respiratoires ni des
alertes cliniques validées. Le rappel des hypopnées est calculé sur le groupe
exclusif déjà défini. Les IC par nuit gardent les seuils fixes et ne couvrent
pas l'incertitude de leur sélection sur validation.

Le plan est dans `docs/plans/`, le compte rendu dans [`docs/resultats/`](resultats/respiratoire_seuils_2026-11-12.md) ;
`--plan` permet de fournir ce fichier depuis un autre emplacement. Les
probabilités de validation, empreintes des entrées et sources exécutées sont
archivées sous le nouveau préfixe. Aucun résultat existant n'est écrasé.

### Regrouper les fenêtres respiratoires dans le temps

```bash
python scripts/analyse_respiratory_runs.py --out results/respiratory_runs_physionet2018
```

Cette analyse reprend les scores archivés et les huit configurations de seuils
déjà évaluées. Elle remet tous les vecteurs dans l'ordre du sujet et de l'indice
d'époque entier ; la permutation vers les lignes d'origine est conservée.
Une séquence exige des fenêtres sélectionnées consécutives,
dans la même nuit, à indices consécutifs et espacées de 30 s (tolérance 0,01 s).
Une fenêtre non sélectionnée ou une lacune coupe la séquence ; aucune n'est comblée.

Deux décomptes restent distincts : les séquences prédites positives (entièrement
positives, entièrement négatives ou mixtes dans les annotations) et les
séquences des seules fenêtres faussement positives. Ces dernières peuvent
appartenir à une séquence prédite mixte. Les durées sont nominales, à 30 s
par fenêtre ; les bornes observées sont également archivées.

Le taux de séquences de faux positifs utilise uniquement les heures de fenêtres
évaluées, avec IC par rééchantillonnage des nuits. Il ne mesure pas des alertes
cliniques par heure de sommeil. Aucun appariement aux événements complets ni
aucune nouvelle règle d'alerte n'est évalué. Plan dans `docs/plans/`, [compte rendu](resultats/respiratoire_sequences_2026-11-12.md) dans `docs/resultats/` ;
intervalles, permutation, résultats et sources dans `results/`. Le plan v2
documente le contrôle de l'ordre de stockage, arrêté avant tout premier décompte.

### Estimer l'IAH ≥ 15 par nuit

Dans l'environnement respiratoire muni de WFDB (`requirements-respiratory.txt`) :

```bash
python scripts/estimate_respiratory_ahi.py --out results/respiratory_ahi_physionet2018
```

Le script relit les caches d'embeddings des 140 nuits (validation et test), recalcule les
probabilités avec les modèles figés et vérifie qu'elles sont identiques aux archives. Il
calcule l'IAH de référence comme l'étude de faisabilité, contrôlé par
`--reference-csv` (par défaut `prive/Faisabilite_apnee_donnees/iah_500_sujets_ouverts.csv`,
dossier `prive/` ignoré par Git ; avant le 20-11 : `../Faisabilite_apnee_donnees/`). La calibration est ajustée sur la validation seule. Plan dans `docs/plans/`
(lu par défaut), [compte rendu](resultats/respiratoire_iah_2026-11-12.md) dans `docs/resultats/`.

### Examiner les événements sur la validation

Dans l'environnement respiratoire muni de WFDB (`requirements-respiratory.txt`) :

```bash
python scripts/evaluate_respiratory_events.py \
    --out results/respiratory_events_validation_physionet2018
```

Cette commande reprend uniquement l'archive des probabilités de validation et
les annotations existantes de ces nuits. Les huit seuils sont conservés ; les
archives de prédictions de test ne sont pas lues. Les labels par fenêtre sont
reconstruits et les matrices de validation doivent être retrouvées.

Les événements de référence restent individuels. Le dénominateur des rappels
comprend uniquement ceux entièrement couverts par les fenêtres évaluées et
durant au moins 10 s, avec une tolérance de 0,01 s. Les autres sont comptés à part.
Deux mesures sont distinctes : au moins 10 s de recouvrement par fenêtres
positives et appariement un à un aux séquences (nombre maximal de paires, puis
somme des IoU). Les recouvrements des paires utilisent l'union des fenêtres
réelles de chaque séquence, sans combler les lacunes.

Les seuils ont déjà été choisis sur cette validation : ce diagnostic n'est pas
une confirmation indépendante. Il ne fournit ni précision événementielle,
faux événements par heure ou IAH. Les IC par nuit gardent les seuils fixes.

Plan dans `docs/plans/` (lu par défaut), compte rendu dans
[`docs/resultats/`](resultats/respiratoire_evenements_validation_2026-11-12.md) ;
le plan est aussi inclus dans `code.zip`. Événements, paires, permutation et
résultats restent dans `results/`.

### Quantifier la stabilité du choix des seuils

```bash
python scripts/analyse_threshold_stability.py \
    --out results/respiratory_threshold_stability_physionet2018
```

L'analyse utilise uniquement les probabilités de validation archivées. Elle
retrouve d'abord les huit seuils et matrices sur la validation entière. À chaque
tirage bootstrap de nuits, elle recalcule les seuils selon les multiplicités des
nuits tirées, puis les applique aux nuits absentes de ce tirage (OOB), une seule
fois chacune. Les deux modèles et les quatre règles partagent les mêmes tirages.
Les exclusions de tirages non évaluables sont conservées, sans remplacement.

Les percentiles des métriques OOB décrivent une distribution de rééchantillonnage,
avec sélection du seuil incluse. Ils ne constituent pas des IC cliniques de
généralisation ; les petits groupes OOB et les tirages dépendants doivent être
pris en compte. Un contrôle complémentaire choisit le seuil sur toutes les nuits
sauf une, puis prédit la nuit retirée, jusqu'à couvrir toute la validation.
Ce résultat agrégé correspond à des seuils variables selon les nuits.

Les modèles et seuils d'origine sont conservés ; aucun résultat de test n'est
recalculé. Multiplicités, seuils, matrices et prédictions laissées de côté sont
archivés dans `results/`. Plan dans `docs/plans/` (lu par défaut) et
[compte rendu](resultats/respiratoire_stabilite_seuils_2026-11-12.md) dans `docs/resultats/` ;
plan également inclus dans l'archive du code. Le transfert à une autre cohorte reste
à confirmer ; ce diagnostic ne suffit pas à clore le constat de l'audit.
