# Model card — SleepFM Pipeline

*English version of [MODEL_CARD.md](MODEL_CARD.md), as of 29 December 2026. The linked documents are in
French.* Format inspired by *Model Cards* (Mitchell et al., 2019).

## Description

- **Base models**: SleepFM, official checkpoint `best.pt`
  ([rthapa84/sleepfm-codebase](https://github.com/rthapa84/sleepfm-codebase)), three 1D EffNet encoders
  (respiratory, staging, ECG) pretrained with self-supervised contrastive learning on polysomnography;
  and OSF ([yang-ai-lab/OSF-Open-Sleep-FM](https://github.com/yang-ai-lab/OSF-Open-Sleep-FM)), compared
  on the same nights. **Frozen**: no weight of either model is changed here.
- **What is trained**: light supervised probes on the frozen embeddings (1,536 dimensions for SleepFM,
  768 for OSF): weighted logistic regression (baseline, official protocol), unweighted logistic
  regression, MLP or XGBoost (only one kept), and a BiGRU over the sequence of epochs in a night.
- **Task**: sleep staging per 30 s epoch, 5 classes (Wake, N1, N2, N3, REM). Apnea is covered in its own
  section below.
- **Inference without annotations**: `scripts/predict_raw_night.py`, for PhysioNet 2018 `.hea`/`.mat`
  files, uses a fixed grid from the start of the night. Signal processing and checkpoint are checked.
  Measured on 10 November 2026 on the 100 test nights: on single-stage windows (83 % of windows), no
  drop compared with the annotated grid (κ 0.711 [0.678 ; 0.742] for the BiGRU, 0.634 [0.603 ; 0.664]
  for the baseline). A complement on 12 November adds back mixed windows by strict majority when fully
  annotated; the uniform score alone is optimistic for that wider set.

## Intended use

- Research and internal evaluation: check that the published behaviour of SleepFM is reproduced, and
  measure what other probes and OSF bring.
- **Out of scope**: any clinical use, diagnosis or medical decision support. This is not a medical
  device; it has not been clinically validated or reviewed by an ethics committee.

## Evaluation data

- **PhysioNet/CinC Challenge 2018** (open access): adult polysomnography scored by experts (AASM
  stages), 13 channels resampled to 256 Hz. The first 500 training subjects of the challenge **by
  identifier** (not a random draw among the 994) were used for development.
- **Subject-level split** (never by epoch), frozen: 400 training nights and 100 test nights (89,132
  epochs), as in the paper. Non-linear probes were compared by subject-level cross-validation on the
  training set; the test set was used for no choice, but its first 20 nights were evaluated by several
  runs.
- **NSRR MESA**: 2,056 nights; sleep staging compared between SleepFM and OSF on 500 test nights drawn at
  random (single pass, 26 November 2026).
- **NSRR SHHS-1**: 2,029 nights extracted; sleep staging single pass of 3 December 2026, completed on
  7 December (1,350 training nights, 679 test nights). 588 of the 679 test nights were part of OSF's
  self-supervised pretraining (external, exposed); MESA and PhysioNet 2018 were not (external,
  independent). SleepFM was most likely pretrained on Stanford's internal data only.
- **Apnea only**: UCDDB (25 nights), PSG-Audio (284 nights), MESA and SHHS-1 (see below).

## Metrics

Accuracy, Cohen's kappa (chance-corrected agreement, the reference metric for sleep staging), macro F1,
per-stage F1, one-vs-rest ROC-AUC and AUPRC, train − test gap. 95 % confidence intervals by bootstrap
over nights. Up-to-date results: [README](../README.md#résultats-en-bref) and the
[overview by cohort](RESULTATS.md#vue-densemble-par-cohorte-3-décembre-2026).

## Sleep staging results

| Cohort | Test nights | SleepFM, BiGRU κ | OSF, BiGRU κ | Status |
|---|---|---|---|---|
| PhysioNet 2018 | 100 | 0.664 [0.634 ; 0.694] | 0.717 | exploratory: OSF ahead, +0.052 [+0.032 ; +0.073] |
| PhysioNet 2018 | 494 never opened | 0.672 (baseline 0.578) | not measured | confirmation of the BiGRU gain |
| MESA | 500 | 0.772 | 0.766 | confirmation: no demonstrated difference, −0.005 [−0.014 ; +0.003] |
| SHHS-1 | 679 | 0.768 | 0.798 | confirmation: OSF ahead, +0.030 [+0.024 ; +0.036]; exposed to OSF pretraining, same gap on the 91 unseen nights (+0.029 [+0.008 ; +0.049], exploratory) |

Probes do not transfer across sites: trained on PhysioNet and applied to MESA, κ drops to 0.298
(SleepFM) and 0.568 (OSF); trained on MESA and applied to SHHS-1, κ drops by 0.395 (SleepFM) and 0.060
(OSF). On MESA, about 800 scored nights recover the staging performance within 0.02.

## Known limitations

- **Not a strict reproduction of the paper**: the SleepFM 2024 paper (section 4.6, table 8) evaluates
  PhysioNet 2018 with 100 test participants (ROC-AUC 0.924, AUPRC 0.759, F1 0.700). The baseline here
  reaches 0.921, 0.750 and 0.686 on 100 nights: same size and order of magnitude, but subjects, split
  and probe may differ, and 40 of these nights had already been examined. Confirmation run on
  9 November 2026: [protocol and result](PROTOCOLE_CONFIRMATION.md#résultat-2026-11-09-passage-unique).
- **Subjects not drawn at random**: the first 500 by identifier for development; single confirmation on
  the other 494, without retraining: κ 0.672 for the BiGRU and 0.578 for the baseline. This
  confirmation stays within the same cohort. Any later analysis on these subjects is exploratory.
- **N1 poorly recognised** (F1 0.50 with the baseline and the BiGRU, 0.45 unweighted, 500-subject run),
  mostly confused with Wake: a rare transition stage, with low agreement even between experts.
- **Population**: adults only. No paediatric evaluation (CHAT, phase 2).
- **Channels**: the 13-channel PhysioNet montage is required; a recording missing a channel is rejected
  at extraction.
- **Constant channel at the OSF input** (`night_to_osf`, known defect, not fixed): resampling is done
  epoch by epoch, so a constant but non-zero source channel gets edge effects at every epoch. Its
  standard deviation becomes positive, it is not flagged as flat, and normalisation turns it into a
  spurious periodic signal. Exposure measured on 1 December 2026: no affected night on MESA (2,056),
  SHHS-1 (1,350), PSG-Audio (284), UCDDB (25) or the 41 raw PhysioNet nights available locally; the 500
  and 494 PhysioNet nights extracted on Kaggle cannot be checked without the raw signals. The pre-checks
  refuse any exposed night. The fix changes the cache contract, so it is postponed to a new
  preprocessing version, after J90 (30 January 2027).
- **Against existing tools** (single passes of 23 December 2026, Athens and The Hague): OSF adapted with 100 local
  nights beats U-Sleep, SLEEPYLAND and YASA used as they are (κ +0.19 in Athens, +0.04 in The Hague), but SLEEPYLAND
  re-learned on the same nights does better than OSF (−0.04 and −0.05): the advantage comes from local adaptation,
  not from OSF ([result](RESULTATS.md#athènes-psg-audio-23-décembre-2026--au-dessus-des-outils-tels-quels-pas-des-outils-réappris), in French).
- **Worn sensor** (23 and 24 December 2026): for apnea, the oximeter alone with an ODI scale learned on SHHS-1
  classifies severity better than the raw ODI on MESA (κ +0.056 [0.034; 0.077]), with no gain shown in Athens
  without local recalibration; a wrist actigraph shows no gain over the oximeter on MESA, and a wristband's optical pulse does
  worse than its accelerometer ([results](RESULTATS.md#odi-appris-sur-shhs-1-contre-odi-brut-des-oxymètres-24-décembre-2026--gain-net-sur-mesa), in French).
- **Without EEG** (single passes of 28 December 2026): with only a polygraph's channels (ECG, belts, airflow) or
  ECG alone, the OSF probe re-learned on 100 local nights estimates sleep time better than recording time:
  −12.0 min [−15.0; −8.6] of error in Athens (under the 15-min margin set in advance), −25.5 min [−38.2; −10.1] with
  ECG alone in The Hague. Fine stages degrade markedly (κ 0.334 with polygraphy against 0.515 with full PSG in Athens,
  0.317 against 0.726 with ECG alone in The Hague). Channels removed from a PSG, not a real worn polygraph
  ([results](RESULTATS.md#stades-sans-eeg--polygraphie-et-ecg-seul-28-décembre-2026), in French).
- **Variability**: with 20 to 100 test subjects, figures can move by a few hundredths depending on the
  draw, hence the bootstrap confidence intervals.
- **PhysioNet reference results** (5 November 2026, official protocol, 500 subjects): κ 0.599
  [0.570 ; 0.627] for the baseline, 0.664 [0.634 ; 0.694] for the BiGRU; ROC-AUC 0.921, AUPRC 0.750,
  F1 0.686 for the baseline, against 0.924 / 0.759 / 0.700 in the paper. Paired BiGRU gain: κ +0.065
  [+0.047 ; +0.083], seed 42; over 3 seeds, BiGRU from 0.664 to 0.682. 5 nights out of 100 are below
  κ 0.3 with the baseline.

## Sleep apnea: estimated AHI per night

- **What is estimated**: the apnea-hypopnea index (AHI) of a night, from 30 s windows classified by a
  logistic probe on the frozen SleepFM or OSF embeddings. The rate of positive windows is converted to
  an AHI by a line fitted on 40 PhysioNet 2018 validation nights. Thresholds, probes and line are frozen
  since 12 November 2026.
- **Decision evaluated**: AHI ≥ 15 /h (moderate to severe apnea). External criterion: lower bounds of
  the 95 % CIs of sensitivity and specificity ≥ 60 %, with at least 80 nights per class.

| Cohort | Nights | Rule | Sensitivity | Specificity | Verdict |
|---|---|---|---|---|---|
| MESA (24 Nov.) | 2,053 | OSF, PhysioNet rule | 56 % [54 ; 59] | 75 % [72 ; 79] | failed |
| SHHS-1 (1 Dec.) | 1,349 | OSF, rule re-learned on MESA | 22 % [17 ; 25] | 96 % [94 ; 97] | failed |
| SHHS-1 (2 Dec.) | 679 held out for the rule | threshold recalibrated within SHHS-1 | 72 % [66 ; 77] | 68 % [64 ; 72] | passed |
| SHHS-1 (2 Dec.) | 679 held out for the rule | OSF embeddings + oximetry (ODI) | 93 % [90 ; 96] | 92 % [89 ; 94] | passed |
| SHHS-1 (2 Dec.) | 679 held out for the rule | ODI alone (reference) | 94 % | 90 % | — |

- **Conclusion**: no gain of the embeddings over oximetry is demonstrated (+0.004 [−0.007 ; +0.014]).
  For apnea, the embeddings show no demonstrated gain over oximetry alone (SHHS-1); the J90 review focuses on sleep staging.
- **Known limitations**:
  - SleepFM becomes unusable when breathing is recorded at low sampling rates (8 to 32 Hz), as in NSRR,
    UCDDB and PSG-Audio: on these cohorts, only OSF is judged.
  - Severe AHIs are underestimated (PhysioNet: about 36 /h estimated for 46 /h reference above 30 /h);
    on UCDDB, OSF underestimates the AHI by about 11 /h and misses half the positive nights.
  - The reference AHI counts events over the whole night, including wake, relative to sleep time.
    Hypopneas, OSF's weak point, were blindly reviewed by a physician on 40 PhysioNet windows
    (25 November, descriptive, mostly "uncertain" answers).
  - A simple desaturation index (ODI 3 %) ranks MESA nights much better than OSF (AUC 0.98), partly
    because the `ahi_a0h3` reference relies on those desaturations; OSF does not see SpO2.
  - The two wearable studies ([note 1.1, in French](NOTE_FAISABILITE_1.1.md)) use neither SleepFM nor OSF:
    ODI from a simulated watch SpO2 (criterion met on SHHS-1) and wrist accelerometer (DREAMT, weak,
    descriptive signal). Neither is a device test.
  - No rule is confirmed from one cohort to another; the recalibrated threshold only holds within
    SHHS-1. No clinical use.

## Application model (version 1.2.0)

- **Chain**: frozen OSF-Base encoder ([yang-ai-lab](https://huggingface.co/yang-ai-lab/OSF-Base), MIT) and a linear
  ridge probe trained on the 400 PhysioNet 2018 training nights; stages per 30-s window from the eight required PSG
  channels. This is not the SleepFM BiGRU of the previous sections: their scores do not apply to this chain, whose
  accuracy on independent nights is not measured as shipped.
- **Local adaptation**: the probe can be re-learned on scored nights of the centre; the Athens and The Hague
  comparisons used this form (see Known limitations).
- **Oximetry**: AHI estimated from the ODI (3-point desaturations of at least 10 s) with a scale learned on SHHS-1,
  to be recalibrated on at least 10 scored local nights (`scripts/recalibrate_oximeter.py`); a stated abstention
  when SpO2 is missing, ambiguous, constant, too fragmented or in another unit.
- **Outputs**: PDF report, stage CSV, provenance (hashes of the EDF and models, versions), channel check. Version and
  models are written in every report; errors and what to do in [ERREURS.md](ERREURS.md) (in French).

## Compute resources

The foundation models are not retrained: the cost is embedding extraction; probes train in minutes on
CPU.

| Step | Hardware | Measure |
|---|---|---|
| SleepFM + OSF extraction, one MESA night | CPU-only PC (Windows 11) | about 6 min per night, of which 2.5 min of compute, the rest downloading (measured on 20 November) |
| Extraction, one part of 400 MESA nights | Kaggle GPU, 4 parallel downloads | about 6 to 7 h per part (estimate from zip arrival times); EDF download dominates |
| Embedding storage | — | about 11 MB per MESA night (17.8 GB for 1,600 nights) |

Memory and inference time per model were not measured separately.

## Ethical considerations

De-identified data. For MESA, SHHS and CHAT (NSRR), the Data Use Agreement applies: no
re-identification attempt, no redistribution, and check that the agreement allows any cloud computation
beforehand. NSRR-derived per-night values are never published; only aggregates are.
