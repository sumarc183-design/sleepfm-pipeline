# Carte du modèle — SleepFM Pipeline

Format inspiré des *Model Cards* (Mitchell et al., 2019). English version:
[MODEL_CARD.en.md](MODEL_CARD.en.md).

## Description

- **Modèle de base** : SleepFM, checkpoint officiel `best.pt`
  ([rthapa84/sleepfm-codebase](https://github.com/rthapa84/sleepfm-codebase)),
  trois encodeurs EffNet 1D (respiratoire, stades, ECG) préentraînés de façon
  auto-supervisée (contrastive) sur des polysomnographies. **Figé** : aucun
  poids de SleepFM n'est modifié ici.
- **Ce qui est entraîné** : des sondes supervisées légères sur les embeddings
  concaténés (1 536 dimensions) : régression logistique pondérée (baseline,
  protocole officiel), régression logistique non pondérée, MLP ou XGBoost (un
  seul retenu), BiGRU sur la suite des époques d'une nuit.
- **Tâche** : stadification du sommeil par époque de 30 s, 5 classes
  (Wake, N1, N2, N3, REM).
- **Inférence sans annotations** : `scripts/predict_raw_night.py`, pour les fichiers
  PhysioNet 2018 `.hea`/`.mat`, utilise une grille fixe depuis le début de la nuit.
  Le traitement du signal et le checkpoint sont contrôlés. Mesuré le 10 novembre 2026
  sur les 100 nuits de test : sur les fenêtres d'un seul stade (83 % des fenêtres),
  pas de baisse par rapport à la grille annotée (κ 0,711 [0,678 ; 0,742] pour le BiGRU, 0,634 [0,603 ; 0,664] pour la baseline).
  Cette première mesure excluait les fenêtres mixtes. Le complément du 12 novembre
  les réintègre par majorité stricte lorsqu'elles sont entièrement annotées :
  il distingue les cas à un seul échantillon minoritaire, sans les interpréter
  comme des transitions cliniques. Le score uniforme seul est optimiste pour
  l'ensemble ainsi élargi. Voir les [résultats initiaux](../results/raw_grid_physionet2018.json)
  et le [complément enregistré](../results/raw_grid_transitions_physionet2018.json) ;
  [compte rendu](resultats/grille_brute_transitions_2026-11-12.md).

## Usage prévu

- Recherche et évaluation interne : vérifier qu'on reproduit le comportement
  publié de SleepFM et mesurer ce qu'apportent d'autres sondes.
- **Hors périmètre** : tout usage clinique, diagnostic ou aide à la décision
  médicale. Ce n'est pas un dispositif médical et il n'a été ni validé
  cliniquement ni évalué par un comité.

## Données d'évaluation

- **PhysioNet/CinC Challenge 2018** (accès libre) : polysomnographies adultes
  annotées par des experts (stades AASM), 13 canaux rééchantillonnés à 256 Hz.
  Les 500 premiers sujets d'entraînement du challenge **par identifiant**
  (pas un tirage aléatoire parmi les 994) ont été utilisés.
- **Split par sujet** (jamais par époque), figé : 400 nuits d'entraînement
  et 100 de test (89 132 époques), comme l'article. Les nuits des runs à 100
  et 200 sujets gardent leur rôle. Sélection non refaite à 500 sujets (`selection: null` dans le JSON) ; aux runs précédents, les sondes non linéaires sont départagées
  par validation croisée par sujet sur le train ; le test ne sert à aucun
  choix, mais les 20 premières nuits de test ont été évaluées par plusieurs
  runs.
- **NSRR MESA** : 2 056 nuits ; stadification SleepFM contre OSF sur 500 nuits de test tirées au sort
  (passage unique, 26 novembre 2026) : aucune différence démontrée. Ni SleepFM ni OSF n'ont vu MESA en
  préentraînement (externe indépendant).
- **NSRR SHHS-1** (passage unique du 3 décembre 2026, fini le 7, 1 350 nuits d'apprentissage, 679 de
  test) : κ 0,768 pour SleepFM, 0,798 pour OSF avec le BiGRU, écart +0,030 [+0,024 ; +0,036] : **OSF
  au-dessus**. 588 des 679 nuits de test ont servi au préentraînement d'OSF (externe exposé) ; même
  écart sur les 91 nuits non vues (+0,029 [+0,008 ; +0,049], exploratoire).

## Métriques

Accuracy, kappa de Cohen (accord corrigé du hasard, métrique de référence en
stadification), F1 macro, F1 par stade, ROC-AUC et AUPRC un-contre-tous, gap
train − test. Résultats à jour : [README](../README.md#résultats-en-bref).

## Limites connues

- **Pas une reproduction stricte de l'article** : l'article SleepFM 2024
  (section 4.6, tableau 8) évalue PhysioNet 2018 avec 100 participants en test
  (ROC-AUC 0,924, AUPRC 0,759, F1 0,700). La baseline obtient 0,921, 0,750 et
  0,686 sur 100 nuits : même effectif et même ordre de grandeur, mais sujets,
  découpage et sonde peuvent différer, et 40 de ces nuits avaient déjà été
  examinées. Confirmation réalisée le 9 novembre 2026 :
  [protocole et résultat](PROTOCOLE_CONFIRMATION.md#résultat-2026-11-09-passage-unique).
- **Sujets non tirés au hasard** : les 500 premiers par identifiant pour le
  développement ; confirmation unique sur les 494 autres, sans réentraînement :
  κ 0,672 pour le BiGRU et 0,578 pour la baseline. Cette confirmation reste
  dans la même cohorte. Toute analyse ultérieure est exploratoire ; ces sujets
  ne servent ni à choisir ni à régler une variante de stadification.
- **N1 mal reconnu** (F1 0,50 avec la baseline et le BiGRU, 0,45 sans
  pondération, run à 500 sujets), confondu surtout avec l'éveil : stade de transition, rare et peu
  concordant même entre experts.
- **Population** : adultes d'un seul centre (PhysioNet 2018). Aucune
  évaluation en pédiatrie (CHAT, phase 2), ni sur d'autres appareils ou
  montages.
- **Canaux** : le montage 13 canaux est requis ; un enregistrement auquel il
  manque un canal est rejeté à l'extraction.
- **Voie constante en entrée OSF** (`night_to_osf`, défaut connu, non corrigé) :
  le rééchantillonnage se fait époque par époque ; une voie source constante
  mais non nulle reçoit des effets de bord à chaque époque, son écart-type
  devient positif, elle n'est pas signalée comme plate et la normalisation en
  fait un faux signal périodique. Exposition mesurée le 1er décembre 2026 :
  aucune nuit concernée sur MESA (2 056), SHHS-1 (1 350), PSG-Audio (284),
  UCDDB (25) ni sur les 41 nuits PhysioNet brutes disponibles en local ; les
  500 et 494 nuits PhysioNet extraites sur Kaggle ne sont pas vérifiables sans
  les signaux bruts. Le précontrôle IAH refuse toute nuit exposée. La
  correction modifie le contrat des caches : elle est reportée à une nouvelle
  version du prétraitement, après J90 (décision du tuteur, 2 décembre 2026).
- **Face aux outils existants** (passages uniques du 23 décembre 2026, Athènes et La Haye) : OSF adapté avec
  100 nuits du centre bat U-Sleep, SLEEPYLAND et YASA tels quels (κ +0,19 à Athènes, +0,04 à La Haye), mais
  SLEEPYLAND réappris sur les mêmes nuits fait mieux qu'OSF (−0,04 et −0,05) : l'avantage vient de l'adaptation
  locale, pas d'OSF ([résultat](RESULTATS.md#athènes-psg-audio-23-décembre-2026--au-dessus-des-outils-tels-quels-pas-des-outils-réappris)).
- **Capteur porté** (23 et 24 décembre 2026) : pour l'apnée, l'oxymètre seul avec une échelle d'ODI apprise sur
  SHHS-1 classe la sévérité mieux que l'ODI brut sur MESA (κ +0,056 [0,034 ; 0,077]), sans gain démontré à Athènes
  sans recalage local ; une montre actimètre n'apporte aucun gain démontré à l'oxymètre sur MESA, et le pouls optique d'un bracelet fait
  moins bien que son accéléromètre ([résultats](RESULTATS.md#odi-appris-sur-shhs-1-contre-odi-brut-des-oxymètres-24-décembre-2026--gain-net-sur-mesa)).
- **Sans EEG** (passages uniques du 28 décembre 2026) : avec seulement les voies d'un polygraphe (ECG, sangles,
  débit) ou l'ECG seul, la sonde d'OSF réapprise sur 100 nuits du centre estime la durée de sommeil mieux que le
  temps d'enregistrement : −12,0 min [−15,0 ; −8,6] d'erreur à Athènes (sous la marge de 15 min fixée d'avance),
  −25,5 min [−38,2 ; −10,1] à l'ECG seul à La Haye. Les stades fins se dégradent nettement (κ 0,334 en polygraphie
  contre 0,515 en PSG complète à Athènes, 0,317 contre 0,726 à l'ECG seul à La Haye). Voies retirées d'une PSG, pas
  un vrai polygraphe porté ([résultats](RESULTATS.md#stades-sans-eeg--polygraphie-et-ecg-seul-28-décembre-2026)).
- **Variabilité** : avec 20 à 100 sujets de test, les chiffres peuvent varier
  de quelques centièmes selon le tirage des sujets ; d'où les intervalles de
  confiance par bootstrap sur les sujets.
- **Résultats** (2026-11-05, protocole officiel, run de référence à 500
  sujets) : κ 0,599 [0,570 ; 0,627] pour la baseline, 0,664 [0,634 ; 0,694]
  pour le BiGRU ; ROC-AUC 0,921, AUPRC 0,750, F1 0,686 pour la baseline,
  contre 0,924 / 0,759 / 0,700 dans l'article. Écart apparié du BiGRU : κ
  +0,065 [+0,047 ; +0,083], graine 42 ; sur 3 graines à 500 sujets, BiGRU de 0,664 à 0,682 et gain de +0,065 à +0,083. 5 nuits sur 100 sont
  sous κ 0,3 avec la baseline. Historique : à 200 sujets (2026-11-05), 0,587 et
  0,656 ; à 100 sujets en prétraitement version 1 (2026-11-04), 0,607 et 0,685
  (BiGRU de 0,666 à 0,684 sur 3 graines d'entraînement). Les résultats du
  2026-11-02/03 (κ 0,584 et 0,622) utilisaient une régression non pondérée.

## Apnée du sommeil : IAH estimé par nuit

- **Ce qui est estimé** : l'indice d'apnées-hypopnées (IAH) d'une nuit, à partir de fenêtres de 30 s
  classées par une sonde logistique sur les embeddings figés de SleepFM ou d'OSF ; le taux de fenêtres
  positives est converti en IAH par une droite ajustée sur 40 nuits de validation PhysioNet 2018. Seuils,
  sondes et droite sont figés depuis le 12 novembre 2026 (`FROZEN_AHI_SHA256` dans `scripts/evaluate_nsrr_ahi.py`).
- **Décision évaluée** : IAH ≥ 15 /h (apnée modérée à sévère). Critère externe du plan NSRR : bornes
  basses des IC à 95 % de la sensibilité et de la spécificité ≥ 60 %, avec au moins 80 nuits par classe.
- **Données** : PhysioNet 2018 (40 nuits de calibration, 100 de test) ; contrôles externes UCDDB (25 nuits,
  fait), NSRR MESA (fait), PSG-Audio (fait : non concluant, 284 nuits dont 10 négatives). Résultats : [RESULTATS.md](RESULTATS.md#exploration-apnéeshypopnées-12-novembre-2026).
- **Confirmation MESA (24 novembre 2026, passage unique) : échec au critère.** OSF : sensibilité 56 %
  [54 ; 59], spécificité 75 % [72 ; 79] sur 2 053 nuits. La règle figée sur PhysioNet se transfère mal.
- **Suite (plan du 24 novembre)** : règle réapprise sur MESA (sonde OSF réentraînée, référence `ahi_a0h3`),
  confirmée en un seul passage sur SHHS-1.
- **Confirmation SHHS-1 (1er décembre 2026, passage unique) : échec au critère.** Sensibilité 22 %
  [17 ; 25], spécificité 96 % [94 ; 97] sur 1 349 nuits ; AUC 0,75, au niveau de l'âge, du sexe et de
  l'IMC seuls.
- **Seuil recalé et ODI (2 décembre 2026, 679 nuits SHHS-1 réservées au test de la règle)** : recalé dans SHHS-1, le seuil
  passe le critère (72 % / 68 %) ; avec l'ODI, 93 % / 92 %, contre 94 % / 90 % pour l'ODI seul :
  aucun gain démontré des embeddings sur l'oxymétrie.
- **Limites connues** :
  - SleepFM devient inutilisable quand la respiration est enregistrée à basse fréquence (8 à 32 Hz),
    ce qui est le cas de NSRR, d'UCDDB et de PSG-Audio : sur ces cohortes, seul OSF est jugé.
  - Les IAH sévères sont sous-estimés (PhysioNet : environ 36 /h estimés pour 46 /h de référence au-delà
    de 30 /h) ; sur UCDDB, OSF sous-estime l'IAH d'environ 11 /h et manque la moitié des nuits positives.
  - L'IAH de référence compte les événements de toute la nuit, y compris en éveil, rapportés au temps
    de sommeil ; les hypopnées, point faible d'OSF, ont été relues à l'aveugle par un médecin sur 40 fenêtres
    PhysioNet (25 novembre, descriptif, réponses surtout « incertain »).
  - Un simple index de désaturation (ODI 3 %) classe les nuits MESA bien mieux qu'OSF (AUC 0,98), en
    partie parce que la référence `ahi_a0h3` repose sur ces désaturations ; OSF ne voit pas la SpO2.
  - Les deux études d'objet connecté ([note 1.1](NOTE_FAISABILITE_1.1.md)) n'utilisent ni SleepFM ni OSF :
    ODI d'une SpO2 de montre simulée (critère atteint sur SHHS-1, et dans 88 % de 500 autres tirages du
    bruit) et accéléromètre du poignet (DREAMT,
    signal faible, descriptif). Aucune n'est un essai d'appareil.
  - Aucune règle n'est confirmée d'une cohorte à l'autre ; le seuil recalé ne vaut que dans SHHS-1. Pas
    d'usage clinique.

## Modèle de l'application (version 1.2.0)

- **Chaîne** : encodeur OSF-Base figé ([yang-ai-lab](https://huggingface.co/yang-ai-lab/OSF-Base), MIT) et sonde
  linéaire ridge entraînée sur les 400 nuits d'apprentissage de PhysioNet 2018 ; stades par fenêtre de 30 s sur les
  huit voies requises d'une PSG. Ce n'est pas le BiGRU sur SleepFM des sections précédentes : leurs scores ne
  s'appliquent pas à cette chaîne, dont l'exactitude sur des nuits indépendantes n'est pas mesurée telle quelle.
- **Adaptation locale** : la sonde peut être réapprise sur des nuits notées du centre ; c'est sous cette forme que
  les comparaisons d'Athènes et de La Haye ont été faites (voir Limites connues).
- **Oxymétrie** : IAH estimé par l'ODI (désaturations de 3 points d'au moins 10 s) avec une échelle apprise sur
  SHHS-1, à recaler sur au moins 10 nuits notées du centre (`scripts/recalibrate_oximeter.py`) ; abstention motivée
  quand la SpO2 est absente, ambiguë, constante, trop hachée ou dans une autre unité.
- **Sorties** : rapport PDF, stades CSV, provenance (empreintes de l'EDF et des modèles, versions), contrôle des voies.
  Version et modèles écrits dans chaque rapport ; erreurs et marche à suivre dans [ERREURS.md](ERREURS.md).

## Ressources de calcul

Les modèles fondamentaux ne sont pas réentraînés : le coût est celui de l'extraction des embeddings,
les sondes s'entraînent en quelques minutes sur processeur.

| Étape | Matériel | Mesure |
|---|---|---|
| Extraction SleepFM + OSF, une nuit MESA | processeur du PC (Windows 11, sans GPU) | environ 6 min par nuit, dont 2,5 min de calcul et le reste en téléchargement (mesuré le 20-11, `scripts/run_nsrr_local.py`) |
| Extraction, une partie de 400 nuits MESA | GPU Kaggle, 4 téléchargements simultanés | environ 6 à 7 h par partie, d'après l'heure d'arrivée des zips (estimation, pas une mesure chronométrée) ; le téléchargement des EDF domine |
| Stockage des embeddings | — | environ 11 Mo par nuit MESA (17,8 Go pour 1 600 nuits) |

Mémoire vive et temps d'inférence par modèle non mesurés séparément.

## Considérations éthiques

Données dé-identifiées en accès public. Pour MESA, SHHS et CHAT (NSRR),
respecter le Data Use Agreement : pas de tentative de ré-identification, pas
de redistribution, et vérifier avant tout calcul dans le cloud que l'accord
l'autorise.
