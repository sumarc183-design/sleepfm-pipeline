# Stades du sommeil et rapport PDF sur EDF

Prototype de recherche de la version 1.2.0. L’exactitude de cette sonde n’a pas été mesurée sur des nuits
indépendantes, et les performances sur les exports d’un centre sont inconnues.
Aucun usage clinique. La sonde linéaire ridge diffère du BiGRU de la note de synthèse.
Les scores publiés ne s’appliquent pas à cette chaîne.

## En local

Depuis la racine du dépôt, activer l’environnement avec les dépendances de requirements.txt.
Le fichier third_party/osf/osf_backbone.pth et la sonde prive/centre_osf_v1/ridge.npz sont nécessaires, y compris
pour la démo. `python scripts/setup_models.py` les télécharge (poids OSF depuis Hugging Face, sonde jointe à la
version publiée) et vérifie leur SHA-256 avant de les garder.
Pour refaire la sonde soi-même : `python scripts/fit_centre_osf.py`, avec les embeddings des 400 sujets
d’apprentissage PhysioNet 2018 dans embeddings/physionet2018_osf. Le script vérifie le découpage et le manifeste puis
écrit les poids et leur empreinte dans prive/centre_osf_v1, sans accès aux nuits de test.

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

La commande et l'application passent par la même chaîne (`src/centre_session.py`, contrôle puis analyse) et
écrivent les mêmes fichiers, sauf `oxymetrie.json`, absent de la démo synthétique.

- **rapport.pdf** contient l’hypnogramme, les durées, les proportions et la fin écartée.
- **stades.csv** reprend les intervalles en secondes depuis le début et le stade estimé.
- **provenance.json** précise l’empreinte de l’EDF analysé, celles des modèles, le découpage et les voies.
- **controle.json** reprend le contrôle des voies (numéro, unité, fréquence, alertes), sans valeur de signal.
- **oxymetrie.json** : l’estimation par l’oxymètre seul décrite plus bas, aussi résumée dans le rapport PDF avec
  l’échelle utilisée (SHHS-1 ou celle du centre). La voie SpO2 est celle du profil du centre (clé `SpO2`, libellé ou
  numéro de voie), sinon la voie nommée SpO2 ou SaO2. Le champ `status` vaut `ok`, `non_interpretable` ou un refus :
  `absente`, `ambigue` (plusieurs voies possibles), `unite` (unité autre que %), `refusee` (voie refusée au contrôle,
  par exemple signal constant) ou `illisible`. Un refus donne son motif, sans aucun chiffre ni classe ; les stades
  restent calculés.

Le dossier est publié en une fois : tout est d'abord écrit dans `<dossier>.partiel`, puis l'empreinte de l'EDF est
vérifiée une dernière fois, après sa dernière lecture (oxymétrie comprise), et le dossier est renommé. Si l'EDF a
changé ou disparu pendant l'analyse, ou si une écriture échoue, rien n'est publié et le partiel est effacé : un
dossier présent contient toujours le PDF, le CSV, la provenance et les JSON d'une même lecture.

Ces sorties individuelles restent confidentielles. Les annotations EDF+ ne sont pas lues.
Le profil d’électrodes et les fichiers sources restent à conserver séparément dans le cadre autorisé.

## Paquet Python

Le dépôt s'installe aussi comme paquet (`pip install .`, Python 3.11 ou plus) : il garde les espaces de noms `src`
et `scripts` et déclare les dépendances de l'application, les mêmes que le paquet Windows. Il installe les
commandes `sleepfm-check`, `sleepfm-predict`, `sleepfm-oximeter`, `sleepfm-recalibrate` et `sleepfm-desktop`. Les
poids d'OSF et la sonde ne sont pas dans la roue : la prédiction des stades les lit à côté du code
(`third_party/osf/`, `prive/centre_osf_v1/`), où `scripts/setup_models.py` les place. Pour s'en servir depuis le dépôt, installer en mode modifiable
(`pip install -e .`) : le code reste celui du dépôt, avec ses modèles. Une roue installée ailleurs (`pip install .`)
sert à l'oxymètre seul, au contrôle EDF et au recalage, qui n'ont pas besoin des modèles ; sans eux, la prédiction des
stades s'arrête sur « Modèle absent », qui nomme les fichiers manquants.
`tests/test_packaging.py` construit la roue et l'importe depuis un autre dossier.

## IAH estimé par l'oxymètre seul

Prototype de recherche, pas un diagnostic. Il lit la seule voie SpO2 d'un EDF, compte les désaturations de 3 points
d'au moins 10 s par heure de signal valide (ODI), puis applique l'échelle apprise une fois sur 399 nuits SHHS-1 :

```bash
python scripts/estimate_ahi_oximeter.py nuit.edf                    # voie nommée SpO2 ou SaO2
python scripts/estimate_ahi_oximeter.py nuit.edf --channel "Pulse Ox"
python scripts/estimate_ahi_oximeter.py nuit.edf --channel 3         # numéro de voie, si deux voies ont le même nom
```

La sortie est un JSON (heures de SpO2 valide, heures évaluables, ODI, IAH estimé, classe de sévérité,
avertissements) ; rien n'est écrit sur le disque. Une heure est évaluable si une désaturation peut y être vue : SpO2 et
référence des 120 s précédentes présentes, sur au moins 10 s d'affilée. **Avec moins de 4 h évaluables, la nuit est
« non interprétable » : ni ODI, ni IAH, ni classe** (valeurs `null`), car une nuit trouée ou fragmentée donnerait un
ODI de 0 sans rien avoir mesuré. Seuil repris de la règle d'exclusion des passages ODI. La nuit est aussi non
interprétable si moins de 90 % de la SpO2 valide est évaluable : l'ODI divise par toutes les heures valides, et des
secondes isolées le dilueraient. Règle du produit fixée le 29 décembre sur 50 nuits MESA (au moins 97,2 % évaluables),
non validée sur un critère clinique ; les passages figés ne l'appliquent pas. Une SpO2 constante sur toute la nuit est
refusée (capteur à vérifier). Les durées sont données en heures et minutes, arrondies par défaut. Un EDF à plusieurs voies est
lu une fois, pour la seule voie SpO2. Sur MESA, cette échelle classe la sévérité mieux que l'ODI brut (κ +0,056 [0,034 ; 0,077]) ; à
Athènes, aucun gain n'est démontré sans recalage local
([résultats](https://github.com/sumarc183-design/sleepfm-pipeline/blob/main/docs/RESULTATS.md#odi-appris-sur-shhs-1-contre-odi-brut-des-oxymètres-24-décembre-2026--gain-net-sur-mesa)).
À recaler sur les nuits notées du centre avant tout usage.

### Recaler l'échelle sur les nuits notées du centre

À Athènes, réapprendre l'échelle sur 50 nuits déjà notées du centre porte le κ de la classe de sévérité de 0,386 à
0,599 (écart +0,214 [0,079 ; 0,323]) ; le gain est déjà là à 10 nuits (+0,135 [0,025 ; 0,225])
([résultats](https://github.com/sumarc183-design/sleepfm-pipeline/blob/main/docs/RESULTATS.md#odi-recalé-par-centre-à-athènes-et-oxymètre-grand-public-sur-mesa-24-décembre-2026--50-nuits-locales-suffisent-loxymètre-grand-public-non-concluant)).
L'outil reprend exactement la méthode de ce passage :

```bash
python scripts/recalibrate_oximeter.py nuits.csv --centre "Centre A" --profil profil.json --out prive/echelle_oxymetre.json
python scripts/estimate_ahi_oximeter.py nuit.edf --scale prive/echelle_oxymetre.json
```

`nuits.csv` a deux colonnes, `edf` (chemin, relatif au CSV ou absolu) et `iah` (IAH noté par le centre), et une
colonne `patient` facultative (identifiant interne). Garde-fous :

- au moins 10 nuits interprétables, et 10 patients distincts si la colonne `patient` est fournie ; en dessous de 50
  nuits, ou sans patients indiqués, le fichier d'échelle le signale ;
- un EDF cité deux fois, par le même chemin ou sous deux noms avec un contenu identique, refuse tout le tableau : deux
  nuits copiées dix fois restent deux nuits ;
- des IAH notés tous identiques sont refusés avant la régression ; une pente nulle (aux arrondis près) ou négative (IAH
  noté qui baisse quand l'ODI monte, signe d'un tableau inversé) ou un coefficient non fini est refusé, à l'écriture
  comme à la lecture ;
- chaque nuit passe par le même contrôle de la SpO2 que l'application (`src/oximetry_check.py`) : une voie refusée par
  l'application (signal constant, valeurs aux bornes, unité) l'est aussi au recalage ; ces nuits, les nuits non
  interprétables et les illisibles sont écartées et comptées à part ;
- sur les nuits du tableau, chaque nuit est estimée par l'échelle réapprise sans elle (sans aucune nuit de son
  patient si la colonne `patient` est fournie), puis comparée à l'échelle de SHHS-1 (κ quadratique des classes de sévérité, `cross_validation` dans l'échelle) ; si l'échelle recalée ne fait pas
  mieux, l'échelle le signale. C'est un contrôle descriptif sur les mêmes nuits, pas une validation.

Le recalage écrit à côté de l'échelle un sceau (`<échelle>.sha256`, son empreinte). Une échelle sans sceau, copiée
d'ailleurs ou modifiée à la main n'est jamais utilisée en silence : l'analyse s'arrête et demande de refaire le
recalage. Le fichier écrit (schéma 3) garde le nom du centre, l'empreinte du profil de voies, les deux coefficients, le
nombre de nuits et de patients et l'étendue des valeurs, sans chemin ni valeur par nuit ; une échelle des schémas 1 ou
2, sans nom de centre ou sans profil, est à refaire. Le profil est celui de `--profil` (le même fichier que pour les
analyses), ou `--channel` qui vaut le profil `{"SpO2": voie}`, ou le profil standard. L'application utilise
`echelle_oxymetre.json` du dossier des données (`prive/` depuis le dépôt, `%LOCALAPPDATA%\SleepFM-Recherche` une fois installée) s'il existe et si l'examen est lu avec ce même profil ; sinon elle garde l'échelle de
SHHS-1, et le rapport l'écrit (« Échelle de SHHS-1 (« Centre A » : autre profil de voies) »). Le rapport PDF donne le
centre, le nombre de nuits et le début de l'empreinte SHA-256 de l'échelle, `provenance.json` son empreinte entière.
Un ODI hors de l'étendue des nuits du recalage est signalé comme une extrapolation, en évidence dans le PDF et à
l'écran. De même, une échelle dont la validation croisée ne faisait pas mieux que l'échelle de SHHS-1 reste appliquée,
mais chaque rapport le redit (« Recalage sans gain sur l'échelle de SHHS-1 en validation croisée »). Domaine d'utilisation : nuits du
même centre, même type d'oxymètre et même règle de cotation que les nuits du recalage ; ailleurs, l'échelle n'est pas
validée.
