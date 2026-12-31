# SleepFM Recherche for Windows x64

*English version of [INSTALLATION_WINDOWS.md](INSTALLATION_WINDOWS.md). The application itself is in French; button
names are given as they appear on screen.*

Research software without a digital signature: Windows may show a SmartScreen warning on first launch.
It is not a medical device: no clinical use.
Run SleepFM-Setup-x64.exe from a standard account. The application and Python 3.12 are installed under
%LOCALAPPDATA%\Programs\SleepFM-Recherche\app. Computation runs on the CPU and both models are local.
Use the **SleepFM Recherche** shortcut in the Start menu. For a first try, choose **Essayer la démo** (try the demo).

Sessions, adapted models and the log stay on the computer, outside the program, in %LOCALAPPDATA%\SleepFM-Recherche (sessions, adaptations, journal). Uninstalling
keeps them; see [CONFIDENTIALITE.md](CONFIDENTIALITE.md) (French) to erase them.
Do not delete that folder without checking these data first. Close the application before uninstalling or
updating.
If the EDF has an SpO2 channel, the report adds the AHI estimated from the oximeter alone. To recalibrate it on the
site's scored nights, from the app folder: `runtime\python.exe -I scripts\recalibrate_oximeter.py nuits.csv --centre
"Centre A" --profil profil.json --out "%LOCALAPPDATA%\SleepFM-Recherche\echelle_oxymetre.json"` (see PREDICTION_EDF.md); the application then
uses it and the report says so.
When an analysis is refused or stops, the message and what to do are listed in [ERREURS.md](ERREURS.md) (French);
attach the technical log %LOCALAPPDATA%\SleepFM-Recherche\journal\sleepfm.log (no patient data) to any report.
Uninstall the previous version before reinstalling. Silent mode is meant for isolated testing and creates neither a
shortcut nor an entry in Windows settings.

## Building

In the development repository, with the pinned Windows dependencies, verified weights, the x64 DLLs of Visual
Studio 2022 Build Tools and NSIS 3 on the PATH or in the local Tauri cache, run
`.venv\Scripts\python.exe scripts\build_windows.py`.
Each build creates a private folder under prive/windows with the installer, its SHA-256 digest and the assembled
files. Never distribute a working folder.

## Model provenance

OSF-Base, yang-ai-lab, https://huggingface.co/yang-ai-lab/OSF-Base (MIT).
Ridge probe trained on the 400 training nights of the PhysioNet/CinC Challenge 2018, version 1.0.0,
ODC-BY 1.0, https://doi.org/10.13026/6phb-r450. Ghassemi MM et al., You Snooze, You Win,
Computing in Cardiology 2018, https://doi.org/10.22489/CinC.2018.049.
See LICENSE, THIRD_PARTY_NOTICES.md, third_party/osf/LICENSE, runtime/LICENSE.txt and the licences of the
distributions under runtime/Lib/site-packages. Versions are recorded in versions.json.
Check distribution rights and hardware requirements on the target computers before a pilot.
