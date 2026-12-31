# SleepFM pour Windows

*English: [INTERFACE.en.md](INTERFACE.en.md).*

Prototype de la version 1.2.0, réservé à la recherche. Les résultats n’ont pas été validés pour les soins.
Les essais de l’interface utilisent des EDF synthétiques.

## Premier essai

![Contrôle des voies sur la démo](images/interface_controle.png)

![Relecture de l'hypnogramme sur la démo (signal artificiel : hypnogramme plat, attendu)](images/interface_relecture.png)

1. Ouvrir **SleepFM Recherche** dans le menu Démarrer ou **SleepFM.cmd** depuis le dépôt.
2. Choisir **Essayer la démo**. Le contrôle génère dix minutes de signaux synthétiques.
3. Vérifier les huit voies puis sélectionner **Analyser avec PhysioNet**.
4. Cliquer sur le graphique ou utiliser les boutons fléchés pour sélectionner une fenêtre de 30 secondes.
5. Pour tester une correction, changer le stade dans la liste. **Rétablir** restaure la prédiction de la fenêtre sélectionnée.
6. Choisir **Enregistrer la relecture**, puis **Dossier** pour retrouver le nouveau CSV.

Les dix minutes de démonstration peuvent toutes recevoir la même classe. Elles servent à tester
le logiciel. Les points orange repèrent les modifications et la bande verte la fenêtre sélectionnée.
Le PDF et le CSV initial restent inchangés. Chaque enregistrement de la relecture crée un autre CSV
avec les deux stades, l’indicateur de modification et l’origine synthétique ou réelle.
Une fenêtre inchangée n’est pas nécessairement une fenêtre relue.

## Export d’un centre

Utiliser seulement des données autorisées sur un poste adapté. **Réinitialiser** efface la sélection
et le profil en mémoire. Les fichiers déjà enregistrés restent sur disque.
Charger si nécessaire un [profil JSON](IMPORT_EDF.md) puis choisir **Ouvrir un EDF**.
Le profil reste actif pour les imports suivants jusqu’à la réinitialisation ou à la démo.
Le charger après ouverture de l’EDF relance le contrôle. Double-cliquer sur une ligne pour lire
les alertes complètes. Les motifs bloquants et les avertissements sont décrits dans le
[guide d’import](IMPORT_EDF.md#lire-le-rapport). Un avertissement demande une confirmation avant l’analyse,
à donner après avoir regardé les signaux. Vérifier aussi les références des électrodes
et les capteurs. Le contrôle automatique ne les certifie pas.

**Dossier** ouvre le répertoire de la session sous `sessions/` du dossier des données (`%LOCALAPPDATA%\SleepFM-Recherche`, ou `prive/` depuis le dépôt). Il contient le contrôle,
le rapport PDF, les stades, la provenance et les relectures enregistrées. Conserver ces sorties
individuelles sur le poste autorisé. **Sessions précédentes** demande le dossier d'une session
passée, dans ce même `sessions/`, et rouvre sa relecture : les prédictions d'origine et la dernière relecture
enregistrée, que l'on peut poursuivre puis enregistrer à nouveau (un nouveau CSV, les précédents restent). Un dossier
incomplet, ou dont la relecture ne reprend plus les prédictions, est refusé. Au-dessus de l'hypnogramme, l'écran rappelle la version du logiciel, la sonde
utilisée (référence PhysioNet 2018 ou sonde du centre, avec le début de son empreinte) et le résultat de l'oxymètre
seul : ses chiffres, ou le motif pour lequel il n'en donne pas (voie absente, ambiguë, refusée, nuit trop courte ou
trop hachée).
Le graphique montre les stades estimés, sans tracés physiologiques bruts.

## Adaptation au centre

**Adapter au centre** ouvre un manifeste de nuits annotées. Le [guide d’adaptation](ADAPTATION_LOCALE.md)
décrit les CSV, la comparaison et la réutilisation de la sonde locale.

## Installation

L’[installateur Windows](INSTALLATION_WINDOWS.md) inclut son propre environnement et les modèles.
Pour utiliser directement le dépôt, le lanceur SleepFM.cmd s’appuie sur l’environnement local `.venv` du dépôt Windows, Python avec Tkinter,
les dépendances de requirements.txt et les [modèles de prédiction](PREDICTION_EDF.md).
Aucun serveur à démarrer. Depuis le dépôt : `python -m pip install -e .`, puis `python scripts/setup_models.py`
pour les poids OSF et la sonde ridge avec son fichier d’empreinte, puis `sleepfm-desktop` ou SleepFM.cmd.
L’interface elle-même ne télécharge rien.
