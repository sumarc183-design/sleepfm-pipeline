# Scripts

Points d'entrée en ligne de commande, classés par thème. Chaque script décrit son usage dans sa
docstring (`python scripts/<nom>.py --help`). Le mode d'emploi pas à pas est dans
[docs/GUIDE.md](../docs/GUIDE.md) ; la baseline de stadification se lance depuis
[run_baseline.py](../run_baseline.py) à la racine.

## Données

| Script | Rôle |
|---|---|
| `download_physionet2018.py` | Télécharge un sous-ensemble de PhysioNet/CinC 2018 (PSG et stades) |
| `generate_synthetic_physionet2018.py` | Jeu synthétique au format PhysioNet 2018, pour les tests |
| `download_psg_audio.py` | PSG-Audio (ScienceDB) sans le son : EDF allégée et annotations `.rml` |
| `check_psg_audio_headers.py` | Qualifie les EDF PSG-Audio assemblées d'après les en-têtes source |
| `reject_psg_audio_nights.py` | Exclusions PSG-Audio fixées au plan du 19-11 (`<sujet>.skipped`) |
| `freeze_nsrr_subjects.py` | Listes figées des nuits NSRR (MESA, SHHS-1) |
| `inspect_night_signals.py` | Contrôle visuel des signaux bruts de quelques nuits |

## Import d'un centre

| Script | Rôle |
|---|---|
| `check_centre_edf.py` | Contrôle local d'un EDF ou d'un dossier : voies, unités, bornes |
| `fit_centre_osf.py` | Sonde ridge apprise sur les 400 nuits d'apprentissage PhysioNet 2018, gardée sous `prive/` |
| `predict_centre_osf.py` | Stades estimés et rapport PDF d'un EDF contrôlé, exactitude non mesurée |
| `sleepfm_desktop.py` | Application Windows : contrôle, analyse, relecture d'une nuit et adaptation à un centre |
| `build_windows.py` | Construit l'installateur Windows x64 sous `prive/windows/` (avec `sleepfm.nsi`) |

## Embeddings

| Script | Rôle |
|---|---|
| `embed_osf_physionet2018.py` | Embeddings OSF sur PhysioNet 2018, mêmes fenêtres que SleepFM |
| `embed_raw_grid.py` | Embeddings SleepFM sur une grille fixe de 30 s (PSG brute) |
| `embed_nsrr.py` | Embeddings SleepFM et OSF des cohortes externes (MESA, SHHS-1, UCDDB, PSG-Audio) |
| `run_nsrr_local.py` | Variante locale (ce PC) du notebook Kaggle NSRR |
| `extract_spo2_nsrr.py` | Voie SpO2 seule des nuits de l'étude de faisabilité (EDF supprimés après lecture) |
| `merge_embedding_parts.py` | Fusion des parties Kaggle, contrôles et liste de rattrapage |
| `compare_embedding_caches.py` | Compare deux dossiers d'embeddings sur leurs sujets communs |
| `check_osf_checkpoint.py`, `check_osf_input.py` | Contrôles du checkpoint et des entrées OSF |

## Stadification (PhysioNet 2018, MESA, SHHS-1)

| Script | Rôle |
|---|---|
| `confirm_frozen_models.py` | Confirmation sur les 494 sujets réservés (passage unique) |
| `ablation_modalites.py`, `ablation_sequence.py` | Ablation des capteurs et du contexte temporel |
| `compare_weighted_sequence.py`, `compare_test_nights.py` | Variantes de sonde, nuits de test difficiles |
| `analyse_errors.py`, `eeg_spectra_by_group.py`, `embedding_block_variance.py` | Analyses d'erreurs et descriptives |
| `compare_osf_sleepfm.py` | Comparaison exploratoire SleepFM / OSF |
| `compare_staging_mesa.py`, `compare_staging_shhs1.py` | Comparaison SleepFM / OSF sur MESA et SHHS-1, un seul passage chacune |
| `staging_learning_curve_mesa.py` | Nombre de nuits annotées pour réapprendre la sonde (MESA) |
| `export_tool_signals.py`, `run_yasa.py`, `run_sleepyland.py` | Outils existants (YASA, SLEEPYLAND) sur les mêmes signaux, sans annotation |
| `check_tools_physionet2018.py` | Contrôle d'installation de ces outils, sur des nuits déjà lues |
| `compare_tools_psgaudio.py` | Valeur ajoutée face à ces outils sur PSG-Audio, un seul passage après le gel du plan |
| `prepare_hmc.py` | Prépare HMC (La Haye) pour les outils existants et OSF, sans lire les stades |
| `compare_tools_hmc.py` | Même comparaison dans un second centre, HMC ; un seul passage, après le gel du plan |
| `rehearse_tools_physionet2018.py` | Répétition exploratoire de la comparaison sur 100 nuits PhysioNet déjà lues, aucun verdict |
| `predict_night.py`, `predict_raw_night.py` | Prédiction d'une nuit (annotée ou brute) avec des sondes exportées |
| `evaluate_raw_grid.py`, `evaluate_grid_transitions.py`, `analyse_stage_boundaries.py` | Évaluation sur PSG brute |
| `consolidate_results.py` | Tableau consolidé des métriques déjà enregistrées |
| `export_strict_json.py` | Copies des archives JSON lisibles par un lecteur strict |
| `demo_night.py` | Page HTML d'une nuit de test |

## Respiration et apnée

| Script | Rôle |
|---|---|
| `evaluate_phase_b.py` | Phase B : erreur et dépistage d'un vrai capteur de SpO2, un seul passage par source |
| `simulate_phase_b_sample_size.py` | Phase B : chance d'atteindre le critère selon l'effectif, sur scores fictifs |
| `respiratory_baseline.py`, `compare_respiratory_osf.py` | Sondes respiratoires SleepFM et OSF |
| `evaluate_respiratory_thresholds.py`, `analyse_threshold_stability.py` | Seuils choisis sur validation, stabilité |
| `respiratory_partition_variability.py` | Variabilité de l'écart OSF / SleepFM selon les nuits de validation |
| `evaluate_respiratory_events.py`, `analyse_respiratory_runs.py`, `analyse_respiratory_errors.py` | Événements, séquences, erreurs |
| `respiratory_amplitude_physionet2018.py`, `robustness_sleepfm_channels.py` | Amplitude des voies, robustesse aux canaux |
| `estimate_respiratory_ahi.py` | IAH ≥ 15 par nuit sur PhysioNet (règle figée) |
| `secondary_reading_ahi.py` | Seconde lecture (hors plan) depuis les nuits archivées |
| `select_hypopnea_review.py`, `build_hypopnea_review.py`, `analyze_hypopnea_review.py` | Relecture des hypopnées par le médecin |

## Cohortes externes : évaluation

| Script | Rôle |
|---|---|
| `evaluate_nsrr_ahi.py` | Confirmation de l'IAH ≥ 15 (MESA, SHHS-1, UCDDB, PSG-Audio), un seul passage |
| `fit_mesa_ahi_rule.py`, `evaluate_shhs1_rule.py` | Règle d'IAH réapprise sur MESA, puis confirmée sur SHHS-1 (un seul passage) |
| `evaluate_shhs1_recalibrated.py` | Seuil recalé et ODI sur 800 nuits SHHS-1 jamais vues, un seul passage |
| `evaluate_wearable_odi.py` | ODI automatique et SpO2 dégradée type objet connecté contre l'IAH ≥ 15, un seul passage |
| `evaluate_wearable_draws.py` | Montre simulée refaite avec 500 tirages du bruit, exploratoire, un seul passage |
| `evaluate_wrist_dreamt.py` | Accéléromètre du poignet (DREAMT) contre l'IAH ≥ 15, un seul passage, descriptif |
| `evaluate_wrist_accelerest.py` | Encodeur AcceleRest contre la règle simple sur DREAMT, exploratoire, un seul passage |
| `after_extraction.py` | Une commande : couverture, statut, précontrôle, puis évaluation et rapport sur demande |
| `report_ahi.py` | Rapport Markdown agrégé d'une évaluation |
