# Partner sheet

*English version of [PARTENAIRES.md](PARTENAIRES.md). The rest of the documentation is in French.*

This page is for a potential collaborator: a sleep clinic, a research lab or a wearable maker. It states
what the project offers, what it does not claim, and what a partnership would involve. All figures come
from [RESULTATS.md](RESULTATS.md) and the [J90 summary note](NOTE_SYNTHESE_J90.md), which give them with
their confidence intervals.

Status as of 30 November 2026. Research project, non-commercial.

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
| Once adapted, SleepFM and OSF show no demonstrated difference in sleep staging (κ 0.772 and 0.766). | The encoder can be chosen on other grounds: licence, available channels, compute cost. |
| SleepFM fails for apnea when breathing is recorded at low sampling rates (8 to 32 Hz). | Sensors matter as much as the model. This is key for a wearable. |
| For apnea (AHI ≥ 15), the rule learned on PhysioNet **fails** on MESA (sensitivity 56 %, specificity 75 %). Re-learned on MESA, it reaches an AUC of 0.83 in internal cross-validation. | On SHHS-1 (1 December, 1,349 nights), the rule re-learned on MESA **fails** too (sensitivity 22 %, specificity 96 %). The estimated AHI cannot be used for diagnosis. |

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
results are shared. This is already the rule for NSRR data in this project. Quantities, time and compute
are detailed (in French) in [ADAPTATION_CENTRE.md](ADAPTATION_CENTRE.md): roughly 2.5 minutes of compute
per night on a CPU-only PC, 36 minutes to train the OSF staging probe on 800 nights, and about 9 GB of
storage.

## Frequently asked questions

**Why not a single ready-to-use model?** Because our measurements show it does not transfer from one site
to another without re-learning. Promising otherwise would be inaccurate.

**Why OSF rather than SleepFM?** Both perform alike in staging once adapted, but only OSF remains usable
for apnea on recordings with low-rate breathing channels. This recommendation was agreed with the
supervisor on 26 November 2026.

**What about a wearable or a phone?** That is the intended next step. A feasibility study (which sensors,
what signal quality) comes before any model. Our results already show that the breathing sampling rate
and the presence of SpO2 weigh heavily.

**Can I reuse the code?** Not without written permission for now: the repository is private and "all
rights reserved" (see [LICENSE](../LICENSE)). The framework for a collaboration is still to be defined.
Third-party code (SleepFM, OSF) is under the MIT licence, see [DROITS_DONNEES.md](DROITS_DONNEES.md).

**Can I get the data?** No. The NSRR cohorts (MESA, SHHS) are obtained directly from the NSRR under a
data use agreement. PhysioNet, UCDDB and PSG-Audio are publicly available under their own terms.

**When will the apnea conclusion be available?** The SHHS-1 confirmation is complete: it failed on
1 December 2026. A new, separate study recalibrates the threshold within SHHS-1 and measures what the
embeddings add beyond oximetry. It will be judged on 800 unseen nights before the J90 review on
30 January 2027. Its verdict will be published whatever it is.

## Further reading (in French)

- [Detailed results](RESULTATS.md) · [J90 summary note](NOTE_SYNTHESE_J90.md)
- [Model card](MODEL_CARD.md) · [Roadmap](ROADMAP.md)
- [Adapting the pipeline to your site](ADAPTATION_CENTRE.md) · [Context: need, existing players, regulation](CONTEXTE.md)
- [Glossary](GLOSSAIRE.md) · [Data rights and inventory](DROITS_DONNEES.md)
