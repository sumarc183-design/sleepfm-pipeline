# SleepFM for Windows — interface guide

*English version of [INTERFACE.md](INTERFACE.md). The application itself is in French; button names are given as
they appear on screen, with a translation.*

Prototype of release 1.2.0, for research only. The results have not been validated for patient care.
The interface tests use synthetic EDF files.

## First try

![Channel check on the demo](images/interface_controle.png)

![Hypnogram review on the demo (artificial signal: a flat hypnogram is expected)](images/interface_relecture.png)

1. Open **SleepFM Recherche** from the Start menu, or run `sleepfm-desktop` (or **SleepFM.cmd**) from the repository.
2. Choose **Essayer la démo** (try the demo). The check generates ten minutes of synthetic signals.
3. Check the eight channels, then select **Analyser avec PhysioNet** (analyse with the PhysioNet probe).
4. Click on the chart or use the arrow buttons to select a 30-second window.
5. To try a correction, change the stage in the list. **Rétablir** (restore) brings back the prediction of the
   selected window.
6. Choose **Enregistrer la relecture** (save the review), then **Dossier** (folder) to find the new CSV.

The ten demo minutes may all receive the same stage: they are there to test the software. Orange dots mark the
changes and the green band the selected window. The PDF and the initial CSV are never modified. Each saved review
creates another CSV with both stages, the change flag and the synthetic or real origin.
An unchanged window is not necessarily a reviewed window.

## A site's own recordings

Use only authorised data, on a suitable computer. **Réinitialiser** (reset) clears the selection and the profile
held in memory; files already saved stay on disk.
If needed, load a [JSON profile](IMPORT_EDF.md) (French), then choose **Ouvrir un EDF** (open an EDF).
The profile stays active for the next imports until a reset or the demo. Loading it after opening the EDF reruns the
check. Double-click a row to read the full alerts. Blocking reasons and warnings are described in the
[import guide](IMPORT_EDF.md#lire-le-rapport) (French). A warning asks for confirmation before the analysis, to be
given after looking at the signals. Also check electrode references and sensors: the automatic check does not
certify them.

**Dossier** opens the session folder under `sessions/` in the data folder (`%LOCALAPPDATA%\SleepFM-Recherche`, or `prive/` from the repository). It holds the check, the PDF report, the stages, the
provenance and the saved reviews. Keep these individual outputs on the authorised computer. **Sessions
précédentes** (previous sessions) asks for the folder of a past session in that same `sessions/` and reopens its review:
the original predictions and the last saved review, which can be continued and saved again (a new CSV; earlier ones
are kept). A folder that is incomplete, or whose review no longer matches the predictions, is refused.
Above the hypnogram, the screen shows the software version, the probe used (PhysioNet 2018 reference or the site's
probe, with the start of its digest) and the oximeter-only result: its figures, or the reason it gives none
(channel missing, ambiguous or refused, night too short or too fragmented).
The chart shows the estimated stages, without raw physiological traces.

## Site adaptation

**Adapter au centre** (adapt to the site) opens a manifest of scored nights. The
[adaptation guide](ADAPTATION_LOCALE.md) (French) describes the CSV files, the comparison and the reuse of the
local probe.

## Installation

The [Windows installer](INSTALLATION_WINDOWS.en.md) includes its own environment and the models.
From the repository, on Windows, Linux or macOS: `python -m pip install -e .`, then `python scripts/setup_models.py`
for the OSF weights and the ridge probe with its digest file, then `sleepfm-desktop` (or SleepFM.cmd on Windows,
which uses the repository's `.venv`). No server to start; the interface itself downloads nothing.
