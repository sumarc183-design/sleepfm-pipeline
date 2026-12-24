# Montre actimètre et oxymètre de doigt sur MESA : ce que la montre ajoute — plan du 24 décembre 2026

> **Statut : gelé le 24 décembre 2026**, avec son code et ses tests, avant tout calcul de score.
> Les 499 nuits de test MESA et leur IAH sont déjà connus (étude de faisabilité du 7 décembre). **La montre n'a jamais
> été lue** : aucune donnée d'actigraphie n'a été téléchargée avant ce plan.

## Question

Le tuteur demande, le 23 décembre, un vrai capteur porté, des signaux moins riches qu'une polysomnographie et un avantage
net sur l'existant. Dans MESA, chaque personne a porté la même nuit, chez elle, une montre actimètre au poignet
(Actiwatch Spectrum) et la polysomnographie, dont un oxymètre de doigt (Nonin). Ces deux capteurs sont ceux d'un objet
connecté : une montre et une bague ou une pince au doigt.

L'existant est l'oxymètre seul : on compte les désaturations (ODI) et on les rapporte au temps d'enregistrement, éveil
compris. Cela sous-estime l'IAH, que la polysomnographie rapporte au temps de **sommeil**. La montre estime ce temps de
sommeil. Question : **la montre améliore-t-elle nettement la classe de sévérité estimée** (moins de 5, 5 à 15, 15 à 30,
30 et plus) par rapport à l'oxymètre seul ?

## Données, fixées

- **Nuits :** les 499 nuits de test MESA de l'étude de faisabilité du 7 décembre (`configs/faisabilite_spo2_nights.json`,
  liste `mesa_test`, SHA-256 `20834898…07bf74`), avec leur SpO2 déjà extraite (`data/nsrr/mesa/spo2/`).
- **Montre :** fichiers `actigraphy/mesa-sleep-XXXX.csv` de NSRR (époques de 30 s : `wake`, `offwrist`, `interval`,
  `activity`), alignés sur la polysomnographie par `overlap/mesa-actigraphy-psg-overlap.csv` (ligne de l'actimètre au
  début de la polysomnographie).
- **Référence :** IAH officiel `ahi_a0h3` (apnées et hypopnées à 3 %, par heure de sommeil de la polysomnographie), comme
  le 7 décembre.
- **Exclusions, avant tout score :** nuit sans ligne d'alignement ou sans fichier de montre ; moins de 4 h où la SpO2 est
  valide **et** la montre portée avec un état veille/sommeil (`offwrist` = 0, `wake` renseigné) ; moins de 1 h de
  sommeil selon la montre. Le nombre d'exclusions est publié par motif.
- Les 494 nuits réservées ne sont pas concernées : elles ne sont pas dans MESA.

## Méthode, fixée

Pour chaque nuit, on ne garde que les secondes où la SpO2 est valide et la montre portée avec un état renseigné. Les
désaturations sont celles du 7 décembre (`src/data/oximetry.py` : 3 points sous la référence pendant au moins 10 s).

Grandeurs par nuit :

| Nom | Définition |
|---|---|
| `odi_enreg` | désaturations par heure d'enregistrement (l'oxymètre seul) |
| `odi_sommeil` | désaturations qui commencent dans une époque de sommeil selon la montre, par heure de sommeil selon la montre |
| `part_sommeil` | heures de sommeil selon la montre / heures d'enregistrement |

Le sommeil selon la montre est la colonne `wake` = 0, c'est-à-dire l'algorithme du fabricant (Actiware), sans
réglage de notre part.

Estimations de l'IAH, toutes sur la même échelle :

| Méthode | Ce qu'elle utilise | Estimation |
|---|---|---|
| **E1, existant brut** | oxymètre seul | `odi_enreg` tel quel |
| **E2, existant combiné** | oxymètre + algorithme de la montre | `odi_sommeil` tel quel |
| **C, témoin appris** | oxymètre seul | régression linéaire de log(1 + IAH) sur log(1 + `odi_enreg`) |
| **M, montre + oxymètre** | oxymètre + montre | régression linéaire de log(1 + IAH) sur log(1 + `odi_enreg`), log(1 + `odi_sommeil`) et `part_sommeil` |

C et M sont appris en **validation croisée à 5 blocs** sur les 499 nuits (blocs tirés avec `numpy.random.default_rng(42)`,
mêmes blocs pour C et M) : chaque nuit est estimée par un modèle qui ne l'a pas vue. C et M ne diffèrent que par les
grandeurs de la montre : leur écart mesure ce que la montre ajoute.

## Mesures

- **Principale :** écart de κ pondéré quadratique (quatre classes de sévérité, estimation contre IAH officiel) entre M et
  C, avec IC à 95 % par bootstrap apparié sur les nuits (2 000 tirages, graine 42).
- **Secondaires, descriptives :** le même κ pour E1 et E2 ; AUC pour IAH ≥ 15 ; sensibilité et spécificité de
  « estimation ≥ 15 » ; erreur absolue médiane sur l'IAH ; part de nuits bien classées dans les classes 5 à 15 et 15 à
  30 ; même comparaison M contre C avec la SpO2 dégradée comme une montre (scénario A2 du 7 décembre, mêmes tirages par
  nuit).
- **Description de la montre :** temps de sommeil médian selon la montre et selon la polysomnographie (`slpprdp5`),
  part de nuits exclues.

## Lecture fixée avant le calcul

| IC à 95 % de l'écart de κ, M − C | Ce qu'on écrit | Suite |
|---|---|---|
| Entièrement au-dessus de 0 | La montre améliore nettement la classe de sévérité estimée par l'oxymètre seul, sur un vrai capteur porté la même nuit que la polysomnographie | Demander aux partenaires des nuits montre + oxymètre d'un objet connecté, avec un nouveau plan |
| Contient 0 | Aucun gain démontré de la montre | L'oxymètre seul reste la référence ; la phase B garde l'oxymétrie comme voie |
| Entièrement sous 0 | La montre dégrade l'estimation | Même suite |

Le résultat est publié dans les trois cas, avec E1 et E2 à côté.

## Ce que cet essai ne dira pas

- Ce n'est **pas une validation indépendante** : les nuits et leur IAH sont déjà connus, et C et M sont appris sur ces
  mêmes nuits, en validation croisée.
- L'oxymètre est celui de la polysomnographie, posé au doigt ; une bague grand public est moins précise, d'où le
  scénario A2, qui reste une simulation.
- MESA est une cohorte d'adultes de 45 à 84 ans aux États-Unis ; rien n'est dit sur d'autres populations.
- Aucun essai avec d'autres réglages ou d'autres grandeurs sur ces nuits, quel que soit le résultat.

## Passage

`scripts/evaluate_mesa_watch_oximeter.py` : `--precheck-only` contrôle les fichiers, l'alignement et les exclusions sans
calculer d'ODI ni lire l'IAH, puis **un seul passage avec l'accord de Marc**, après le commit du plan et du code. Valeurs
par nuit dans `prive/`, agrégats dans `results/montre_oxymetre_mesa.json`, sans aucun identifiant de nuit.

## Gel du plan

Gelé le 24 décembre 2026, avant tout calcul d'ODI ou de score avec la montre. Rien d'autre ne change dans ce plan.

- Nuits : `configs/faisabilite_spo2_nights.json`, liste `mesa_test` (SHA-256 `20834898ff8d3060fda5bfa5e63d64e5eda67f65060c4366bb7af658eb07bf74`), SpO2 extraite le 7 décembre.
- Montre : fichiers d'actigraphie et d'alignement téléchargés de NSRR le 24 décembre ; un seul fichier ouvert, pour lire
  le nom et le codage des colonnes (`wake`, `offwrist`, `interval`), sans le rapprocher de la SpO2 ni de l'IAH.
- Script : SHA-256 `0258a93ffe2fa6626ba2eb99d1488c3a9ff8c0168e21c2b2c71cc43871d0b1ca` (`scripts/evaluate_mesa_watch_oximeter.py`), tests dans `tests/test_mesa_watch_oximeter.py`.
- Blocs de validation croisée et bootstrap : graine 42, fixés par le script.

- **Ajout du 24 décembre 2026, après le passage :** l'empreinte du script ci-dessus est celle de la copie de travail
  Windows (fins de ligne CRLF). Le fichier commité (fins de ligne LF, même contenu) a pour SHA-256
  `0283cad1ab85f945cd2ac62a786b537a94a67dfc7bc3f8a4f4bc70334680411e` ; le code du passage est identifié par son commit, `c25b993`, inscrit dans le marqueur. Résultat
  dans [RESULTATS.md](../RESULTATS.md).

## Sources

- MESA Sleep : Chen et al., *Sleep* 2015, 38(6):877-888 ; NSRR : Zhang et al., *JAMIA* 2018, 25(10):1351-1358.
- Actiwatch Spectrum et Actiware : Philips Respironics.
