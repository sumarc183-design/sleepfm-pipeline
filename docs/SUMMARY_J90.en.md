# SleepFM project — one-page summary (J90, 30 January 2027)

English summary of the French synthesis note [NOTE_SYNTHESE_J90.md](NOTE_SYNTHESE_J90.md). **J90
results completed ahead of schedule**: the J90 deadline remains 30 January 2027, and the last planned
J90 computation finished on 7 December 2026. Version of this summary: 9 December 2026, published in
release 1.0.0 of 10 December 2026; last section updated on 11 December 2026; section on existing tools and worn sensors added on 24 December 2026. Detailed figures: [RESULTATS.md](RESULTATS.md).

## Question

Can a sleep foundation model with a **frozen encoder** (no retraining, no fine-tuning), with only
lightweight probes trained on each cohort, stage sleep and flag sleep apnea (AHI ≥ 15) on
polysomnography from other centres? This is not zero-shot prediction: the probes are trained on
labelled nights from each cohort. Is SleepFM the right choice against OSF, a competing model?

## Method

- Frozen embeddings; only linear or BiGRU probes are trained on top.
- Every confirmatory analysis presented here has a written plan, committed with its hash **before**
  computation.
- Confirmation cohorts are evaluated in a **single pass**; no threshold is tuned after seeing a result.
- Apnea criterion: lower bounds of the 95 % CIs of sensitivity and specificity ≥ 60 %, with at least
  80 nights per class.
- Cohorts: PhysioNet 2018 (994 subjects), UCDDB (25), PSG-Audio (287), MESA (2,056) and SHHS-1 (up to
  1,600 + 800 nights). NSRR data are never redistributed; only aggregate results are public.

## Results

| Task | Result |
|---|---|
| Reproduction (PhysioNet 2018) | Same order of magnitude as the SleepFM paper: κ 0.664 with a BiGRU probe; confirmed on 494 unseen subjects (κ 0.672) |
| Staging, PhysioNet 2018 | OSF better: κ 0.717 vs 0.664, difference +0.052 [+0.032; +0.073] |
| Staging, MESA (500 test nights) | No difference shown: κ 0.772 (SleepFM) vs 0.766 (OSF), −0.005 [−0.014; +0.003] |
| Staging, SHHS-1 (679 test nights) | OSF better: κ 0.798 vs 0.768, +0.030 [+0.024; +0.036]; same gap on the 91 nights OSF never saw during pretraining (exploratory) |
| Probe transfer between centres | Not transferable: probes must be retrained per centre (about 800 labelled nights, descriptive) |
| Apnea, OSF embeddings, rule learned elsewhere | **Failed** on MESA and on SHHS-1 |
| Apnea, threshold recalibrated within SHHS-1 | Passed (72 % / 68 %), internal validation only |
| Apnea, embeddings + oximetry (ODI) | 93 % / 92 %, against 94 % / 90 % for the ODI alone: **no gain from embeddings shown** |

## Conclusions

- **Recommended representation: OSF.** Better than SleepFM for staging on two cohorts out of three, no
  difference shown on MESA, half the size (768 vs 1,536 dimensions), and SleepFM is unusable for apnea on low-rate respiratory
  channels. SleepFM remains documented.
- **Conditions of use:** retrain the probe on each new centre; do not use the AHI estimated from
  embeddings as a diagnosis.
- **Apnea: oximetry is the way forward.** No gain from the embeddings over the oxygen
  desaturation index was shown on 679 unseen SHHS-1 nights. Caveat: the ODI is technician-scored and partly defines the
  reference AHI.

## Limits

Different hypopnea definitions across cohorts; one seed for respiratory probes (logistic, so seed-free
fitting); SHHS-1 was part of OSF's self-supervised pretraining; NSRR data are used under a signed data
access and use agreement, read on 9 December 2026, which allows publication of results but not of the
data or any part of it; NSRR record identifiers were therefore removed from the current version on
9 December 2026 (earlier versions contained them). Required
acknowledgements: [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md).

## Next: connected-device feasibility study (release 1.1)

Does the ODI keep its performance when SpO2 comes from a ring or a watch? Polysomnography SpO2 is
degraded according to published sensor errors (watch, primary criterion: 3.5 % RMS error, 32 % of the
night lost), with a threshold learned on 400 SHHS-1 nights, a verdict on 679 SHHS-1 nights and an
exploratory transfer to 500 MESA nights (SHHS-1 test nights reused from the 2 December ODI analysis;
MESA nights already used in earlier apnea analyses). Phase A was run on 9 December 2026 and
published in release 1.1.0 ([note in French](NOTE_FAISABILITE_1.1.md)): the simulated watch meets the
criterion on SHHS-1 (sensitivity 85 %, specificity 66 %) and reaches 78 % and 82 % on MESA
(exploratory); the result depends on the simulation assumptions, which are probably optimistic: a published
real wrist prototype reached an AUC of 0.76, against 0.85 here (different patients, so this gap does not measure the simulation error). The verdict also rests on a single noise draw
per night. A wrist accelerometer alone (DREAMT,
80 nights, no SpO2) gives a weak, descriptive signal (62 %, 59 %, AUC 0.76). No
public dataset pairs consumer-watch SpO2 with same-night polysomnography: real-device validation needs
a partner.

## Against existing tools and with a worn sensor (23 and 24 December 2026)

Added on 24 December 2026, after release 1.2.0; each test has a plan frozen before computing and a single pass.

- **Sleep staging, two unseen sites** (Athens, PSG-Audio, 100 test nights; The Hague, HMC, 151 nights): OSF adapted
  with 100 local nights beats U-Sleep, SLEEPYLAND and YASA used as they are (κ 0.515 against 0.328 at best in Athens;
  0.726 against 0.688 in The Hague), but SLEEPYLAND re-learned on the same nights beats OSF (−0.036 and −0.051): the
  value lies in local adaptation, not in OSF.
- **Wrist without oximetry** (DREAMT, 80 nights): the optical pulse read by PaPaGei does worse than the accelerometer
  (AUC 0.547 against 0.766).
- **Wrist actigraph and finger oximeter** (MESA, 447 nights): no gain shown from the watch over the oximeter (κ gap of the
  severity classes +0.007 [−0.009; 0.024]).
- **Learned ODI**: a scale learned once on 399 SHHS-1 nights classifies severity better than the raw oximeter ODI on
  499 MESA nights (κ 0.842 against 0.787, +0.056 [0.034; 0.077]); applied as it is in Athens (212 nights), no gain is
  shown (+0.024 [−0.011; 0.059]).

The only net advantage measured against existing solutions is local recalibration, for staging and for the oximeter
ODI; real consumer-sensor validation (phase B) still awaits recordings.

## Local oximeter recalibration and staging without EEG (24 to 28 December 2026)

Added on 29 December 2026; same rule, plan frozen with its code before computing, single pass.

- **ODI recalibrated per site** (Athens, 212 nights): re-learning the scale on 50 scored local nights raises the κ of
  the severity classes from 0.386 (SHHS-1 scale as it is) to 0.599, +0.214 [0.079; 0.323]; the gain appears from
  10 nights. One site only.
- **Simulated consumer oximeter** (MESA, 499 nights): inconclusive, a loss of more than 0.05 κ is not excluded
  (−0.054 [−0.078; −0.030]).
- **Staging without EEG, polygraphy** (Athens, 100 test nights; ECG, belts, airflow): sleep duration error 11.3 min
  on average, against 23.3 min for the recording time used by polygraphs, −12.0 min [−15.0; −8.6]: more accurate,
  but below the 15-min margin fixed in advance.
- **ECG only** (The Hague, 151 nights): 52.9 min against 78.4 min, −25.5 min [−38.2; −10.1]: clearly more accurate,
  as read in advance; the lower end of the interval stays below the margin.
- **Fine stages degrade without EEG**: κ 0.334 (polygraphy) and 0.083 (ECG only) in Athens against 0.515 with full
  polysomnography; 0.317 against 0.726 in The Hague. MESA (300 nights) is being computed.

With fewer channels than a polysomnography, two uses stand out: estimating sleep duration better than recording time,
and recalibrating the oximeter scale on a site's nights. Channels were removed from polysomnographies: a real worn
polygraph remains to be measured.
