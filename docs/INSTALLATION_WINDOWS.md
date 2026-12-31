# SleepFM Recherche pour Windows x64

*English: [INSTALLATION_WINDOWS.en.md](INSTALLATION_WINDOWS.en.md).*

Logiciel de recherche, sans signature numérique : Windows peut afficher un avertissement SmartScreen au premier lancement.
Ce n'est pas un dispositif médical : aucun usage clinique.
Lancer SleepFM-Setup-x64.exe avec un compte standard. L’application et Python 3.12 sont installés
sous %LOCALAPPDATA%\Programs\SleepFM-Recherche\app. Les calculs CPU et les deux modèles sont locaux.
Utiliser le raccourci SleepFM Recherche du menu Démarrer. Pour le premier essai, choisir Essayer la démo.

Les sessions, les modèles adaptés et le journal restent sur le poste, hors du programme, dans %LOCALAPPDATA%\SleepFM-Recherche (sessions, adaptations, journal). La désinstallation
les conserve ; voir [CONFIDENTIALITE.md](CONFIDENTIALITE.md) pour les effacer.
Ne pas supprimer ce dossier sans examiner ces données. Fermer l’application avant la désinstallation ou la mise à jour.
Si l’EDF a une voie SpO2, le rapport ajoute l’IAH estimé par l’oxymètre seul. Pour le recaler sur les nuits
notées du centre, depuis le dossier app : `runtime\python.exe -I scripts\recalibrate_oximeter.py nuits.csv --centre
"Centre A" --profil profil.json --out "%LOCALAPPDATA%\SleepFM-Recherche\echelle_oxymetre.json"` (voir PREDICTION_EDF.md) ; l’application l’utilise ensuite et le rapport l’indique.
En cas de refus ou d’arrêt, le message et la marche à suivre sont dans [ERREURS.md](ERREURS.md) ; le journal
technique %LOCALAPPDATA%\SleepFM-Recherche\journal\sleepfm.log (sans donnée de patient) est à joindre à tout signalement.
Désinstaller la version précédente avant de réinstaller. Le mode silencieux est destiné au test isolé
et ne crée ni raccourci ni inscription dans les paramètres Windows.

## Construction

Dans le dépôt de développement avec les dépendances Windows figées, les poids vérifiés, les DLL x64 de Visual Studio 2022 Build Tools et NSIS 3
accessible via le PATH ou le cache local Tauri, exécuter `.venv\Scripts\python.exe scripts\build_windows.py`.
Chaque construction crée un dossier privé sous prive/windows avec le programme d’installation,
son empreinte SHA-256 et les fichiers assemblés. Ne distribuer aucun dossier de travail.

## Origine des modèles

OSF-Base, yang-ai-lab, https://huggingface.co/yang-ai-lab/OSF-Base (MIT).
Sonde ridge entraînée sur les 400 nuits d’apprentissage PhysioNet/CinC Challenge 2018, version 1.0.0,
ODC-BY 1.0, https://doi.org/10.13026/6phb-r450. Ghassemi MM et al., You Snooze, You Win,
Computing in Cardiology 2018, https://doi.org/10.22489/CinC.2018.049.
Voir LICENSE, THIRD_PARTY_NOTICES.md, third_party/osf/LICENSE, runtime/LICENSE.txt et les licences
des distributions sous runtime/Lib/site-packages. Les versions sont consignées dans versions.json.
Vérifier l’ensemble des droits de diffusion et les prérequis matériels sur les postes cibles avant un pilote.
