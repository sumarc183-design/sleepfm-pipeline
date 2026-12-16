# Stades du sommeil et rapport PDF sur EDF

Prototype de recherche prévu pour la version 1.2. L’exactitude de cette sonde n’a pas été mesurée sur des nuits
indépendantes, et les performances sur les exports d’un centre sont inconnues.
Aucun usage clinique. La sonde linéaire ridge diffère du BiGRU de la note J90.
Les scores publiés ne s’appliquent pas à cette chaîne.

## En local

Depuis la racine du dépôt, activer l’environnement avec les dépendances de requirements.txt.
Le fichier third_party/osf/osf_backbone.pth et la sonde privée sont nécessaires, y compris pour la démo.
Si la sonde manque, la préparer une seule fois avec `python scripts/fit_centre_osf.py`.
Il faut les embeddings des 400 sujets d’apprentissage PhysioNet 2018 dans embeddings/physionet2018_osf.
Le script vérifie le découpage et le manifeste puis écrit les poids et leur empreinte dans
prive/centre_osf_v1. Aucun téléchargement ni accès aux nuits de test.

```bash
python scripts/predict_centre_osf.py --demo --out prive/essai_01
```

La commande fabrique un EDF temporaire de dix minutes de signaux artificiels puis exécute la chaîne complète.
La classe prédite ne mesure aucune performance. Choisir un nouveau dossier sous prive/ à chaque essai.

## Essai technique sur un export autorisé

Confirmer les montages, polarités, unités et capteurs puis créer le [profil EDF](IMPORT_EDF.md).
Les huit entrées sont obligatoires. Adapter les noms au matériel, notamment la pression nasale NP,
associée à AIRFLOW lors de l’apprentissage. La correspondance physique reste à vérifier.

```bash
python scripts/check_centre_edf.py prive/nuit.edf --mapping prive/profil.json --require ECG EMG_Chin ABD THX NP EOG_E1_A2 EEG_C3_A2 EEG_C4_A1 --out prive/controle_01.json
python scripts/predict_centre_osf.py --edf prive/nuit.edf --mapping prive/profil.json --out prive/analyse_01
```

Un motif bloquant sur l’une des huit voies arrête le prototype. Un avertissement (bornes atteintes, unité absente)
demande l’option `--accept-warnings`, à utiliser seulement après avoir regardé les signaux. Les avertissements
acceptés sont inscrits dans la provenance. Les alertes des autres voies ne bloquent pas.
Limites techniques choisies pour le prototype : 24 heures, 1,5 Go et fréquences entières de 1 à 1 024 Hz.
Les signaux utiles sont chargés en mémoire. Les fenêtres constantes sont refusées.
Le contrôle ne certifie pas la bande passante du matériel.

Chaque fenêtre complète de 30 secondes depuis zéro passe à 64 Hz par filtre polyphase.
Normalisation sur la nuit par voie, bornage à six écarts types. Les deux voies de jambes,
le ronflement et le second EOG restent à zéro comme à l’apprentissage. OSF produit 768 valeurs
par fenêtre. La sonde choisit la classe de score maximal sans estimation de confiance.

## Fichiers à conserver localement

- **rapport.pdf** contient l’hypnogramme, les durées, les proportions et la fin écartée.
- **stades.csv** reprend les intervalles en secondes depuis le début et le stade estimé.
- **provenance.json** précise l’empreinte de l’EDF analysé, celles des modèles, le découpage et les voies.

Ces sorties individuelles restent confidentielles. Les annotations EDF+ ne sont pas lues.
Le profil d’électrodes et les fichiers sources restent à conserver séparément dans le cadre autorisé.
