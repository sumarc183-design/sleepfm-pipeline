# Partner sheet

*English version of [PARTENAIRES.md](PARTENAIRES.md). The rest of the documentation is in French.*

This page is for a potential collaborator: a sleep clinic, a research lab or a wearable maker. It states
what the project offers, what it does not claim, and what a partnership would involve. All figures come
from [RESULTATS.md](RESULTATS.md) and the [J90 summary note](NOTE_SYNTHESE_J90.md), which give them with
their confidence intervals.

Status as of 7 December 2026. Research project, non-commercial.

## In one sentence

A **reproducible protocol for adapting sleep foundation models to a new clinic**, with the cost of that
adaptation measured, rather than a ready-to-use model.

## The problem

Sleep foundation models (SleepFM, OSF) are published with good scores, measured on their authors' data.
A clinic that wants to use them does not know how well they perform on its own recordings, or how many
scored nights it would need to adapt them.

## What we measured

| Finding | What it means for you |
|---|---|
| A probe trained at one site transfers poorly to another (sleep staging κ 0.30 to 0.57 instead of 0.77). | A model will not work as-is at your site: it has to be adapted locally. |
| On MESA, about **800 scored nights** recover, within 0.02, the staging performance obtained with 1,556 nights. With 400 nights, the gap is 0.01 to 0.02. | A rough entry cost. It is a descriptive benchmark from a single cohort: your site may need more or fewer. |
| Once adapted, SleepFM and OSF show no demonstrated difference in sleep staging on MESA (κ 0.772 and 0.766); on SHHS-1, OSF is ahead (κ 0.798 vs 0.768, +0.030 [+0.024 ; +0.036]). | Between the two, OSF is the recommended encoder: ahead on two cohorts out of three (including SHHS-1, partly seen during its pretraining), no demonstrated difference on the third, and twice as compact. Against existing tools (U-Sleep, YASA), comparison is ongoing: an exploratory rehearsal puts a re-learned SLEEPYLAND above OSF. |
| SleepFM fails for apnea when breathing is recorded at low sampling rates (8 to 32 Hz). | Sensors matter as much as the model. This is key for a wearable. |
| For apnea (AHI ≥ 15), the rule learned on PhysioNet **fails** on MESA (sensitivity 56 %, specificity 75 %). Re-learned on MESA, it reaches an AUC of 0.83 in internal cross-validation. | On SHHS-1 (1 December, 1,349 nights), the rule re-learned on MESA **fails** too (sensitivity 22 %, specificity 96 %). The estimated AHI cannot be used for diagnosis. |
| Recalibrated within SHHS-1 and tested on 679 nights held out for testing the rule, out of 800 drawn (2 December), the threshold passes (sensitivity 72 %, specificity 68 %). Adding oximetry (ODI) gives 93 % and 92 %, against 94 % and 90 % for the ODI alone. | For apnea, **no demonstrated gain from the embeddings over oximetry alone**. A recalibrated threshold holds within one cohort, not across sites. |

### Results by cohort

Figures already published in [RESULTATS.md](RESULTATS.md#vue-densemble-par-cohorte-3-décembre-2026), with
their status: confirmation (single pass, criterion fixed beforehand), exploratory or descriptive.

**Sleep staging** (5-class κ, BiGRU probe trained on the same cohort)

| Cohort | Test nights | SleepFM | OSF | Status |
|---|---|---|---|---|
| PhysioNet 2018 | 100 | 0.664 | 0.717 | exploratory: OSF ahead, +0.052 [+0.032 ; +0.073] |
| MESA | 500 | 0.772 | 0.766 | confirmation: no demonstrated difference |
| SHHS-1 | 679 | 0.768 | 0.798 | confirmation: OSF ahead, +0.030 [+0.024 ; +0.036]; nights seen in OSF pretraining, same gap on the 91 unseen nights |

**Apnea** (AHI ≥ 15 per night, OSF; sensitivity / specificity)

| Cohort | Nights | Rule | Sensitivity | Specificity | Status |
|---|---|---|---|---|---|
| UCDDB | 25 | PhysioNet rule | 50 % | 100 % | descriptive |
| PSG-Audio | 284 | PhysioNet rule | 73 % | 100 % | inconclusive (10 negative nights) |
| MESA | 2,053 | PhysioNet rule | 56 % | 75 % | failed |
| SHHS-1 | 1,349 | rule re-learned on MESA | 22 % | 96 % | failed |
| SHHS-1 | 679 | recalibrated threshold | 72 % | 68 % | passed |
| SHHS-1 | 679 | embeddings + oximetry | 93 % | 92 % | passed, no gain over oximetry alone (94 % / 90 %) |

## What we offer

- **A method**: analysis plans frozen before each computation, confirmation cohorts evaluated in a single
  pass, no threshold readjusted after seeing a result. Failures are reported alongside successes.
- **A pipeline**: embedding extraction from EDF files, probes, metrics with confidence intervals, quality
  checks. It runs on a free Kaggle GPU or on a CPU-only PC.
- **Results on five cohorts**: PhysioNet 2018, UCDDB, MESA, PSG-Audio, SHHS-1.

## What we do not claim

- **This is not a medical device.** No result should be used for diagnosis. Diagnostic software would
  fall under the EU Medical Device Regulation (2017/745), at least class IIa. No such process has been
  started.
- **No clinical validation**: no prospective study, no ethics committee review.
- **No strict reproduction** of the SleepFM paper: its subjects, data split and probe are not public. We
  obtain the same order of magnitude.
- **No guaranteed generalisation**: the 800 nights are a benchmark measured on MESA, not a law.

## What a partnership would involve

| On your side | Why |
|---|---|
| Scored polysomnographies (sleep stages and respiratory events), ideally several hundred nights | To adapt the probes and measure performance at your site |
| A sleep physician available for occasional reviews | To judge difficult cases, especially hypopneas |
| The regulatory framework for your data (agreement, consent, hosting) | To decide where the computation runs |

Your data does not need to leave your infrastructure: the pipeline can run on site, and only aggregate
results are shared. Since 2 December 2026, NSRR computations in this project run locally; for the pilot, only
aggregate results will be shared. Quantities, time and compute
are detailed (in French) in [ADAPTATION_CENTRE.md](ADAPTATION_CENTRE.md): roughly 2.5 minutes of compute
per night on a CPU-only PC, 36 minutes to train the OSF staging probe on 800 nights, and about 9 GB of
storage.

## Ways to work together

Each option starts small and is defined in writing before any computation: an analysis plan frozen in
advance, one evaluation pass, and only aggregate results shared.

| Option | What it is | What you provide | What you get |
|---|---|---|---|
| 1. Export check | Run the pipeline on 10 to 20 of your recordings, to confirm that your EDF exports, channels and annotations are readable | 10 to 20 de-identified recordings, on your infrastructure | A short report: which channels are used, which recordings fail and why |
| 2. Sleep staging study | Adapt the staging probe to your site and measure agreement with your scorers (retrospective) | Several hundred scored nights, a contact person, your data framework | Agreement (κ) with confidence intervals at your site, and the number of nights it took |
| 3. Apnea and oximetry | Measure how far oximetry, from your sensors, goes for AHI ≥ 15, before any model | Recordings with SpO2 and scored respiratory events | Sensitivity and specificity of a frozen rule on your data, with a pre-registered criterion |

What stays the same in every option: your data stays at your site; we publish failures as well as
successes; no result is a diagnosis; the framework for reuse of the code and of the results (licence,
authorship, publication) is agreed in writing before the study starts.

## Frequently asked questions

**Why not a single ready-to-use model?** Because our measurements show it does not transfer from one site
to another without re-learning. Promising otherwise would be inaccurate.

**Why OSF rather than SleepFM?** In staging, OSF is ahead on PhysioNet and SHHS-1, with no demonstrated difference on
MESA; its representation is twice as compact (768 dimensions vs 1,536) and its probes transfer less
poorly across sites. It is also the only one usable for apnea on recordings with low-rate breathing
channels. Recommendation agreed on 26 November 2026, confirmed by the SHHS-1 result of 7 December.

**What about a wearable or a phone?** That is the intended next step. A feasibility study (which sensors,
what signal quality) comes before any model. Our results show that SpO2 carries most of the apnea signal
and that the breathing sampling rate matters. Note that our oximetry results use an ODI scored by a
technician, which is more reliable than a wrist-worn sensor: they are an upper bound for a product.

**Can I reuse the code?** Not without written permission for now: the repository is private and "all
rights reserved" (see [LICENSE](../LICENSE)). The framework for a collaboration is still to be defined.
Third-party code (SleepFM, OSF) is under the MIT licence, see [DROITS_DONNEES.md](DROITS_DONNEES.md).

**Can I get the data?** No. The NSRR cohorts (MESA, SHHS) are obtained directly from the NSRR under a
data use agreement. PhysioNet, UCDDB and PSG-Audio are publicly available under their own terms.

**What is the apnea conclusion?** Available since 2 December 2026. Rules learned at one site failed
at the next (PhysioNet to MESA, MESA to SHHS-1). Recalibrated within SHHS-1, the threshold passes on 800
unseen nights, and oximetry alone reaches 94 % sensitivity and 90 % specificity, with no demonstrated
gain from the embeddings. Apnea work now goes through oximetry and the wearable feasibility study; the
J90 review (30 January 2027) focuses on sleep staging.

## Further reading (in French unless noted)

- [Detailed results](RESULTATS.md) · [J90 summary note](NOTE_SYNTHESE_J90.md)
- [Model card](MODEL_CARD.md) (English: [MODEL_CARD.en.md](MODEL_CARD.en.md)) · [Roadmap](ROADMAP.md)
- [Adapting the pipeline to your site](ADAPTATION_CENTRE.md) · [Context: need, existing players, regulation](CONTEXTE.md)
- [Glossary](GLOSSAIRE.md) · [Data rights and inventory](DROITS_DONNEES.md)
