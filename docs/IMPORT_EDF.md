# Contrôler les exports EDF d’un centre

Fonction expérimentale prévue pour la version 1.2. Contrôle technique de recherche en local.
Le script lit les signaux sans les modifier. Il ne lance aucun modèle et ne donne aucun avis médical.

## Premier essai

Depuis la racine du dépôt, environnement Python activé, utiliser un fichier ou un dossier autorisé.
Conserver les exports et les rapports dans un espace protégé. Le dossier `prive/` est ignoré par Git.

```bash
python scripts/check_centre_edf.py prive/exports --out prive/controle.json
```

Le script parcourt les fichiers .edf du premier niveau, sans liens symboliques, triés par nom
sans tenir compte de la casse, puis par nom exact en cas d’égalité. Le numéro commence à 1.
Conserver le dossier inchangé pour retrouver la correspondance. Le rapport ne reproduit ni chemins,
ni libellés libres, ni champs patient, ni annotations, ni échantillons. Le garder confidentiel.

Par défaut, le contrôle recherche trois libellés exacts, EEG_C3_A2, EOG_E1_A2 et EMG_Chin.
Ce choix est un exemple technique à adapter au montage du centre. Le rapport indique aussi les
autres voies absentes parmi les 12 entrées OSF et SpO2. Seules les absences demandées déclenchent
une alerte. Pour une vérification limitée à l’oxymétrie, ajouter `--require SpO2`.

## Adapter les noms au matériel

Après vérification des références et polarités avec le centre, créer par exemple
`prive/profil.json` avec les noms du logiciel d’export.

```json
{
  "EEG_C3_A2": "EEG C3-A2",
  "EOG_E1_A2": "EOG E1-A2",
  "EMG_Chin": "EMG Chin"
}
```

```bash
python scripts/check_centre_edf.py prive/exports --mapping prive/profil.json --out prive/controle2.json
```

Si plusieurs voies portent le même libellé, indiquer à la place le numéro de la voie dans le fichier,
à partir de 1, par exemple `"NP": 12`. Ce numéro est celui du champ `index` du rapport.

Les cibles sont listées par `--help`. Une voie source ne peut servir à deux cibles.
Les autres libellés restent à leur index EDF (à partir de 1), avec `channel: null`.
Les noms sont sensibles à la casse. Ne jamais déduire une référence d’électrode d’un nom incomplet.

## Lire le rapport

| Statut | Interprétation |
|---|---|
| ok | Aucun contrôle déclenché. La qualité clinique et la compatibilité modèle restent à établir. |
| review | Examiner les motifs dans issues et flags. Une borne atteinte peut être légitime. |
| rejected | Fichier illisible ou non pris en charge. La lecture continue sur les autres fichiers. |

Deux listes disent ce qui compte pour les voies demandées avec `--require` :

| Liste | Motifs | Suite |
|---|---|---|
| blocking | Voie absente, libellé ambigu, signal constant, unité incompatible, plus de 5 % du signal aux bornes ou hors plage, moins de 30 s | Analyse refusée |
| warnings | Bornes atteintes ou valeurs hors plage jusqu’à 5 %, unité absente ou inconnue | À vérifier sur les signaux, puis à accepter |

Les alertes des autres voies restent dans le rapport, sans bloquer. Le seuil de 5 % est un choix technique,
pas une mesure de qualité clinique.

Le rapport indique la durée, la fréquence native par voie, les unités reconnues, les nombres
d’échantillons aux bornes et hors plage numérique. Sont aussi signalés les noms ambigus,
les unités à vérifier, les signaux constants sur tout le fichier et les durées sous 30 secondes.
Il ne détecte pas les pertes partielles de signal, ne juge pas les fréquences adaptées au modèle
et ne vérifie pas l’alignement des annotations. Code de sortie 0 si tout est sans alerte, 1 si
une revue ou un rejet est signalé, 2 si la commande échoue. Aucun rapport existant n’est écrasé.

## Import en Python

Après revue du contrôle, lire les voies choisies par blocs dans les unités physiques déclarées.
Chaque bloc fournit par cible un triplet (fréquence en Hz, unité, échantillons).
Les voies demandées absentes ou ambiguës interrompent l’import.

```python
from pathlib import Path
from src.data.centre_edf import physical_blocks

for bloc in physical_blocks(Path("prive/exports/exemple.edf"), {}, ["SpO2"]):
    hz, unite, valeurs = bloc["SpO2"]
    print(hz, unite, len(valeurs))
```

Périmètre testé sur fichiers synthétiques EDF 16 bits et EDF+C. Les annotations EDF+ sont ignorées.
EDF+D discontinu, nombre de blocs inconnu, taille incohérente, plus de 1 024 voies ou bloc supérieur
à 16 Mio sont refusés. Aucun rééchantillonnage, correction ou remplissage automatique.
Essayé aussi, en local, sur 15 fichiers réels de la base publique PSG-Audio : tous sont lus. Sur les sept voies
utiles qu’ils nomment sans ambiguïté, dix passent avec avertissements et cinq sont refusés, car une voie dépasse 5 %
de valeurs aux bornes. La pression nasale y demande un numéro de voie.
Avant un pilote, vérifier le profil sur les exports autorisés du centre et comparer les valeurs
physiques et les fréquences à son logiciel de référence.
