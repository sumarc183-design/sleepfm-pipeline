# Réglage avant le gel de la comparaison aux outils existants — plan du 18 décembre 2026

> **Proposé, non figé.** Écrit avant tout essai. Exploratoire : il choisit la méthode qui sera figée dans les plans
> [PSG-Audio](Plan%20valeur%20ajout%C3%A9e%20stadification%20outils%20existants%2017-12.md) et
> [HMC](Plan%20r%C3%A9plication%20valeur%20ajout%C3%A9e%20HMC%2017-12.md). Aucune nuit de PSG-Audio ni de HMC n'est lue
> avec ses stades avant ce gel.

## En bref

La [répétition sur PhysioNet](../RESULTATS.md#outils-existants--répétition-sur-physionet-18-décembre-2026-exploratoire)
montre que le témoin SLEEPYLAND réappris fait mieux qu'OSF à toutes les tailles (de 0,036 à 0,059 de κ). Le passage
unique n'a pas eu lieu : on peut encore chercher à faire mieux. On le fait sur d'autres nuits que celles du test, sur
plusieurs centres, avec le même traitement pour notre méthode et pour le témoin, et un nombre d'essais fixé d'avance.

## Données de réglage

Aucune de ces nuits n'appartient à PSG-Audio ni à HMC. Aucune n'a servi à l'entraînement d'OSF (cohortes NSRR seules,
d'après `third_party/osf/osf/splits`), de YASA (NSRR) ni des modèles SLEEPYLAND (dix-sept cohortes, NSRR et autres
centres américains ; PhysioNet et DCSM y sont des cohortes de test hors domaine, tableau 1 de l'article).

| Rôle | Données | Nuits | État sur ce PC |
|---|---|---|---|
| Réglage | PhysioNet 2018, nuits d'apprentissage habituelles | 400 | Embeddings OSF présents ; signaux à retélécharger (~55 Go) pour SLEEPYLAND et YASA |
| Réglage, second centre | DCSM (Copenhague, 255 nuits publiées) | 100, tirées au hasard (graine 42) | En téléchargement : signal EDF et hypnogramme seuls, lus dans le zip de 392 Go ; site séparé |
| Indice, troisième centre | UCDDB (Dublin) | 25 | Signaux présents ; trop peu de nuits pour décider seul |
| Confirmation, un seul regard | PhysioNet 2018, nuits réservées | 494 | Embeddings SleepFM seulement ; OSF, SLEEPYLAND et YASA à calculer |

Les 100 nuits de la répétition ne servent plus à choisir : elles ont déjà été lues plusieurs fois. Les 494 nuits
réservées ne servent qu'une fois, pour confirmer le choix final face à la référence (la décision du 12 novembre les
écartait du respiratoire seulement).

## Essais

Trois essais au plus, plus la référence. Chacun est appliqué **à l'identique** à OSF et au témoin SLEEPYLAND réappris :
une amélioration réservée à notre méthode fabriquerait une supériorité.

| Essai | Ce qui change |
|---|---|
| E0, référence | Sonde BiGRU actuelle : 128 unités, dropout 0,3, 25 passes, fenêtres de 120 époques |
| E1, combinaison | Entrée de la sonde : embeddings OSF **et** log-probabilités des neuf modèles SLEEPYLAND, côte à côte. Méthode nouvelle, comparée à SLEEPYLAND réappris seul et à OSF seul |
| E2, petite sonde | 64 unités, dropout 0,5 : plus régularisée, pour peu de nuits |
| E3, plus de passes | 50 passes au lieu de 25 : avec 50 nuits, 25 passes font peu de mises à jour |

## Mesure et choix

- Cinq plis par patient (graine 42) sur chaque jeu de réglage ; κ à **50 nuits d'adaptation**, un tirage (graine 1).
  Les deux meilleurs essais sont repris avec trois tirages.
- Un essai remplace E0 s'il gagne **au moins 0,01 de κ en moyenne sur PhysioNet et sur le second centre**, sans perdre
  plus de 0,005 sur l'un des deux. Sinon, E0 reste. Pas de choix sur un seul centre.
- E1 n'est retenu comme méthode candidate que s'il dépasse aussi SLEEPYLAND réappris seul, dans les mêmes conditions.
- Confirmation unique sur les 494 nuits réservées : configuration retenue face à E0, à 50 nuits, trois tirages.
  Publiée telle quelle, même défavorable. Pas de nouvel essai après ce regard.

## Après le réglage

1. Tous les essais publiés, avec leur nombre, y compris ceux qui n'ont rien donné.
2. La configuration retenue est inscrite par ajout daté dans les deux plans de comparaison, avant leur gel.
3. Critère principal inchangé : écart de κ à 100 nuits, marge 0,02, témoins inchangés. Si E1 est retenu, il devient la
   méthode candidate ; la lecture face au témoin SLEEPYLAND réappris reste publiée.
4. Gel avec l'accord de Marc, puis passage unique sur PSG-Audio et sur HMC.

## Calcul et calendrier

- PhysioNet, 400 nuits : téléchargement, puis SLEEPYLAND (~1 min par nuit) et YASA. DCSM : téléchargement,
  OSF (~2,5 min par nuit), SLEEPYLAND et YASA. Nuits réservées : OSF, SLEEPYLAND et YASA (~1 j).
- Un essai à 50 nuits et un tirage : quelques heures. Fin visée : **23 décembre 2026**, à confirmer ; au-delà, E0 reste.

## Ajout du 18 décembre 2026, avant tout essai

- **UCDDB écarté.** Ses voies EEG, EOG et EMG ne sont pas calibrées (valeurs de 0 à 1, unité « NV », déjà relevé dans
  `src/data/nsrr_channels.py`) et sont échantillonnées à 64 ou 128 Hz. YASA dépend de l'amplitude en µV : l'indice
  serait faussé. Le choix repose donc sur PhysioNet et DCSM seuls, comme prévu par la règle.
- **DCSM** : 100 nuits tirées (graine 42) parmi 255, signal EDF et hypnogramme seuls ; voies en µV à 256 Hz (amplitudes
  vérifiées), mêmes entrées d'OSF que HMC (sangles et débit à zéro). Script `scripts/prepare_dcsm.py`.
- Script des essais : `scripts/tune_tools_before_freeze.py` (règle de choix codée et testée).
- Précision après le contre-audit du 18, avant tout essai : deux tours distincts. **Présélection** : les quatre essais,
  graine 1, sur les deux centres ; on publie les mesures et les deux finalistes (plus grand gain moyen sur E0), sans
  choix. **Choix** : E0 et les deux finalistes, graines 1 à 3, mêmes tirages pour tous ; la règle s'applique sur ces
  moyennes. À égalité exacte, l'ordre E1, E2, E3 départage ; si aucun finaliste ne passe la règle, E0 reste. Le script
  refuse toute autre demande (un seul centre, centre répété, essai ou graine répétés).

## Ajout du 22 décembre 2026, avant le résultat du choix

Précision sur la confirmation, écrite pendant le tour de choix et avant toute lecture des nuits réservées :
- **Règle** : la même qu'au choix, sur le seul jeu réservé. La configuration retenue doit gagner au moins 0,01 de κ sur
  E0 (moyenne des trois tirages) ; si c'est E1, elle doit aussi dépasser SLEEPYLAND réappris. Sinon, E0 reste.
- **Si le choix garde E0**, il n'y a rien à confirmer : aucune nuit réservée n'est ouverte, elles restent disponibles.
- Script `scripts/confirm_tuning_reserved.py` : précontrôle sans score, passage unique avec marqueur, choix, plan et
  code commités exigés.

## Limites

- Choisir parmi quatre configurations favorise un peu celle retenue ; la confirmation sur les 494 nuits et le passage
  unique sur deux centres jamais lus le corrigent.
- La sonde reste réglée sur des cohortes de recherche ; PSG-Audio (nuits courtes, apnée sévère) peut se comporter autrement.
- Les poids SLEEPYLAND n'ont pas de licence connue : si E1 est retenu, une offre commerciale dépendra de l'accord des auteurs.
