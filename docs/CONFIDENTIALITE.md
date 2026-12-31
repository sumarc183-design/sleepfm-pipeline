# Confidentialité des données dans l'application

Version du 29 décembre 2026. S'applique au prototype Windows (`SleepFM-Recherche`) et aux commandes de
[PREDICTION_EDF.md](PREDICTION_EDF.md). Outil de recherche : ni diagnostic, ni soin.

## Ce qui reste sur le poste

Tout le calcul est local, sur le processeur : aucun EDF, résultat ou identifiant ne quitte le poste, et
l'application ne se connecte à aucun service. Les données d'un centre sont écrites hors du programme, dans `%LOCALAPPDATA%\SleepFM-Recherche\` (sous `prive/` quand on lance l'application depuis le dépôt ; `SLEEPFM_DONNEES` impose un autre dossier) :

| Dossier ou fichier | Contenu | Créé par |
|---|---|---|
| `sessions\<date>-<code>\` | rapport PDF, stades CSV, `provenance.json`, `controle.json`, `oxymetrie.json`, relectures CSV | chaque analyse |
| `adaptations\` | sondes réapprises sur les nuits du centre | adaptation locale |
| `journal\sleepfm.log` | journal technique : version, étapes, durées, type d'erreur et lignes de code en cause ; ni chemin, ni nom de voie, ni valeur de signal, ni message d'erreur ; 3 × 1 Mo au plus, les plus anciens remplacés | chaque contrôle et chaque analyse |
| `echelle_oxymetre.json` | échelle de l'oxymètre recalée (coefficients, nom du centre, nombre de nuits, étendue des valeurs) | `scripts/recalibrate_oximeter.py` |

Aucun de ces fichiers ne contient le nom du fichier EDF ni son chemin. `provenance.json` garde l'empreinte SHA-256 de
l'EDF, pour relier un rapport à un examen sans le nommer. `controle.json` décrit les voies (numéro, unité,
fréquence, alertes), sans valeur de signal. Les annotations EDF+ ne sont pas lues, et le champ patient de l'en-tête EDF n'est ni copié ni écrit. Les
EDF eux-mêmes ne sont jamais copiés : ils restent là où le centre les range.

## Accès

L'application s'installe pour l'utilisateur courant, sans droits d'administrateur, dans
`%LOCALAPPDATA%\Programs\SleepFM-Recherche`, et ses données dans `%LOCALAPPDATA%\SleepFM-Recherche`. Ces dossiers héritent des droits du profil Windows : l'utilisateur, le
système et les administrateurs du poste. Un autre compte standard du même poste n'y a pas accès. Le centre choisit
un poste et un compte réservés à l'usage autorisé, avec chiffrement du disque (BitLocker par exemple).

## Conservation et effacement

- Les sessions restent jusqu'à leur suppression par le centre : rien n'est effacé automatiquement.
- Une analyse interrompue ne laisse aucun dossier : tout est écrit dans `<session>.partiel`, effacé en cas d'erreur.
- **La désinstallation retire le programme, pas `%LOCALAPPDATA%\SleepFM-Recherche`** : les sessions, adaptations et échelles du centre sont
  conservées, pour ne jamais perdre une relecture. Pour tout effacer, supprimer ensuite ce dossier
  entier.
- Durée de conservation : celle que fixe le centre pour ses examens, dans le cadre de son autorisation.

## Responsabilités

| Qui | Quoi |
|---|---|
| Centre | base légale et information des patients pour l'usage des EDF ; choix du poste et du compte ; conservation et effacement des sessions ; règle de cotation des nuits utilisées pour l'adaptation et le recalage |
| Éditeur (Marc Su) | logiciel sans envoi de données ; contenu du paquet vérifié à la construction (liste fermée de fichiers, aucune donnée patient) ; documentation des sorties et de leurs limites |

## Ce que contient le paquet distribué

La construction (`scripts/build_windows.py`) n'accepte qu'une liste fermée de fichiers : code de l'application,
Python embarqué et bibliothèques aux versions verrouillées, poids d'OSF, sonde de référence (apprise sur PhysioNet
2018) et son empreinte, documents d'utilisation. Elle refuse tout fichier imprévu. Le paquet ne contient ni EDF, ni
annotation, ni embedding, ni résultat par sujet.

## Données de recherche du dépôt

Les données NSRR, PhysioNet, PSG-Audio, DREAMT et DCSM utilisées pour les évaluations ne sont jamais republiées : elles
restent hors du dépôt (`data/`, `prive/`, `embeddings/`, ignorés par Git). Les droits et attributions sont dans
[DROITS_DONNEES.md](DROITS_DONNEES.md).
