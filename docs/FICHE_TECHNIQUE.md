# Fiche technique — SleepFM Recherche 2.0

Logiciel de recherche pour Windows, sans usage clinique ([statut réglementaire](REGLEMENTAIRE.md)). Il lit une
polysomnographie (PSG) exportée en EDF, propose un hypnogramme à relire et, si l'EDF a une voie SpO2, une estimation de
l'IAH par l'oxymètre seul. Tout se calcule sur le poste, sans connexion.

## Ce qu'il fait

| Fonction | Méthode | Ce qui est mesuré ([résultats](RESULTATS.md)) |
|---|---|---|
| Stades du sommeil (éveil, N1, N2, N3, paradoxal), par fenêtre de 30 s | OSF, modèle figé, et sonde linéaire apprise sur PhysioNet 2018 | Référence de recherche ; la valeur mesurée est l'adaptation à chaque centre (κ +0,19 à Athènes, +0,04 à La Haye, face aux outils tels quels) |
| Adaptation au centre | Sonde réapprise sur des nuits annotées du centre | Avec 100 nuits du centre ; SLEEPYLAND réappris sur les mêmes nuits fait mieux (−0,04 et −0,05 de κ pour OSF) |
| Sévérité de l'apnée, en quatre classes d'IAH (< 5, 5-15, 15-30, ≥ 30) | ODI de la SpO2 et échelle apprise sur SHHS-1, recalable sur le centre | κ 0,842 contre 0,787 pour l'ODI brut sur MESA ; recalée sur 50 nuits à Athènes, κ de 0,386 à 0,599 |
| Relecture | Hypnogramme corrigeable fenêtre par fenêtre, exports CSV et PDF | Aucune mesure : l'outil enregistre les corrections, il ne les juge pas |

## Entrées

- **Format** : EDF ou EDF+, 1,5 Go au plus, de 30 s à 24 h d'enregistrement, voies de 1 à 1 024 Hz.
- **Voies pour les stades** (8, désignées par un profil JSON quand les libellés diffèrent) : ECG, EMG du menton,
  sangles abdominale et thoracique, débit nasal, EOG (E1-M2), EEG C3-M2 et C4-M1.
- **Voie pour l'oxymètre** : SpO2, en %. Le calcul exige au moins 4 h où une désaturation peut être vue ; sinon le
  rapport donne le motif, sans chiffre.
- **Recalage de l'oxymètre** : au moins 10 nuits notées du centre, 50 recommandées.
- Contrôle avant tout calcul : voies absentes, en double ou plates, fréquences, saturation du signal (plus de 5 % des
  échantillons aux bornes) ; un motif bloquant arrête l'analyse ([messages](ERREURS.md)).

## Sorties

Un dossier par analyse, sous `%LOCALAPPDATA%\SleepFM-Recherche\sessions\`, hors du programme : contrôle des voies (`controle.json`), stades par fenêtre
(`stades.csv`), rapport PDF, provenance (versions, empreintes des modèles et de l'EDF), et un CSV par relecture
enregistrée. Aucun fichier n'est envoyé hors du poste ([confidentialité](CONFIDENTIALITE.md)).

## Poste

- Windows 11, 64 bits (seul système testé), compte standard (sans droits d'administrateur). Installation par utilisateur, sous
  `%LOCALAPPDATA%`.
- Processeur seul, sans carte graphique ; l'analyse utilise 3 cœurs.
- Installateur d'environ 520 Mo (Python 3.12 et modèles compris).
- **Temps de calcul** : 71 s par nuit en médiane pour OSF (60 à 82 s, 10 nuits PhysioNet, 4 cœurs, PC sans carte
  graphique, 22 décembre 2026) ; 0,1 s pour l'oxymètre.

## Ce qu'il ne fait pas

- Pas de diagnostic ni de compte rendu médical ; pas de lecture des événements respiratoires un par un.
- Pas d'autre format que l'EDF ; pas de lecture en temps réel.
- Pas de capteur porté seul pour les stades : sans EEG, seule la durée de sommeil reste juste (à 12 à 26 min près),
  les stades fins se dégradent.
- Pas de garantie sur un centre où il n'a pas été mesuré : l'adaptation locale est la méthode recommandée.

## Maintenance

Chaque version publie ses modèles avec leur empreinte SHA-256 ; l'application refuse un modèle dont l'empreinte ne
correspond pas. Journal technique sans donnée de patient (`journal\sleepfm.log` du même dossier) à joindre à tout
[signalement](../CONTRIBUTING.md).
