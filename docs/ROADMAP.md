# Roadmap SleepFM

## Étape 1 — Reproduction (novembre 2026)
- [x] Pipeline officiel SleepFM opérationnel sur PhysioNet Challenge 2018
- [x] Premier κ de stadification au protocole officiel (régression pondérée) : 0,607 [IC 95 % 0,545 ; 0,669] sur 100 sujets PhysioNet 2018, 20 sujets de test (2026-11-04) ; BiGRU sur la nuit 0,685 (0,666 à 0,684 sur 3 graines). Premiers essais (non pondérés) : 0,584 puis 0,622
- [x] 200 sujets (160 / 40, découpage figé étendu, 2026-11-05) : baseline κ 0,587 [0,533 ; 0,643], BiGRU 0,656 ; sur les 20 anciennes nuits de test, 0,620 et 0,706 (mieux qu'à 100 sujets)
- [x] 500 sujets (400 / 100, 2026-11-05) : baseline κ 0,599 [0,570 ; 0,627], BiGRU 0,664 [0,634 ; 0,694] ; évaluation élargie, 40 des 100 nuits de test déjà examinées
- [x] Comparaison chiffrée à l'article SleepFM 2024, même ordre de grandeur (reproduction stricte non démontrée) (tableau 8, PhysioNet 2018 : ROC-AUC 0,924, AUPRC 0,759, F1 0,700, 100 participants en test ; pas de κ publié)
  - [x] Premier ordre de grandeur : ROC-AUC 0,925 et F1 0,683 avec la baseline officielle
  - [x] AUPRC (0,770 contre 0,759) et comparaison stade par stade : le profil du F1 de la logistique non pondérée colle à celui de l'article (hypothèse à vérifier)
  - [x] Même effectif de test (100 nuits), listes de sujets enregistrées (2026-11-05). Baseline ROC-AUC 0,921, AUPRC 0,750, F1 0,686 contre 0,924 / 0,759 / 0,700 ; BiGRU 0,940 / 0,800 / 0,731. Restent différents ou inconnus : sujets, découpage, sonde et poids exacts de l'article
  - [x] Confirmation sur les 494 sujets jamais ouverts (2026-11-09) : protocole validé le 6 novembre, passage unique, gain du BiGRU confirmé (écart de κ +0,094 [+0,086 ; +0,103]) ; [résultat](PROTOCOLE_CONFIRMATION.md#résultat-2026-11-09-passage-unique). Les 994 sujets annotés de PhysioNet 2018 sont désormais tous utilisés
- [x] Demande d'accès NSRR (MESA, SHHS) déposée le 2026-11-04, accès ouvert le 2026-11-20 (voir DATA_ACCESS.md) : évaluation supplémentaire, pas un préalable à la comparaison à l'article

## Étape 2 — Comparaison SleepFM / OSF (novembre et décembre 2026)
- [x] Embeddings + sonde linéaire sur MESA (cohorte supplémentaire ; accès NSRR ouvert le 20 novembre) : 2 056 nuits extraites ; stadification en passage unique le 26 novembre (BiGRU κ 0,772 pour SleepFM, 0,766 pour OSF, aucune différence démontrée) ; [résultat](RESULTATS.md#confirmation-sur-mesa-26-novembre-2026--aucune-différence-démontrée)
- [x] Comparaison SleepFM vs OSF, même protocole et mêmes données, sur PhysioNet 2018, MESA et SHHS-1 (7 décembre 2026) ; conformité au prétraitement de SleepBench non vérifiable (non publié) ; [note de comparaison](NOTE_J60.md)
  - [x] Comparaison validée le 17 décembre 2026, avec deux réserves : conformité à SleepBench non vérifiable, et OSF préentraîné sur une partie de SHHS-1 (588 des 679 nuits de test)
  - [x] Comparaison exploratoire sur PhysioNet 2018 (option A, critère fixé avant) : OSF au-dessus, BiGRU κ 0,717 contre 0,664, écart +0,052 [+0,032 ; +0,073], avec 4 canaux OSF absents (`results/osf_vs_sleepfm_physionet2018.json`). À confirmer sur MESA ou SHHS
  - [x] Confirmation sur MESA (26 novembre) : aucune différence démontrée ; sur SHHS-1 (passage unique fini le 7 décembre) : OSF au-dessus, BiGRU κ 0,798 contre 0,768, écart +0,030 [+0,024 ; +0,036] ; SHHS-1 vue au préentraînement d'OSF (externe exposé), même écart sur les 91 nuits non vues ; [résultat](RESULTATS.md#confirmation-sur-shhs-1-3-décembre-2026--osf-au-dessus)
  - [x] Compatibilité du backbone avec le code officiel : noms de poids, deux modes de découpage, vérification indépendante sur tenseurs synthétiques. Checkpoint préentraîné et comparaison sur patients non exécutés (`results/osf_backbone_compatibility.json`)
  - [x] Checkpoint préentraîné OSF chargé en mode strict (0 clé manquante ou inattendue), passage avant synthétique fini (`results/osf_checkpoint_check.json`), sorties identiques au code officiel avec ces poids (`results/osf_real_weights_equivalence.json`). Mapping des canaux PhysioNet 2018 et protocole de comparaison restent à faire
  - [x] Contrôle du format des entrées OSF : canaux, ordre explicite, 64 Hz, fenêtres de 30 s et valeurs finies ; tests synthétiques (`scripts/check_osf_input.py`). Unités, références d'électrodes et mapping de cohorte restent à valider
- [x] Tableau de résultats consolidé pour la comparaison multi-cohortes (3 décembre 2026) : stadification et apnée par cohorte, avec le statut de chaque chiffre ; [vue d'ensemble](RESULTATS.md#vue-densemble-par-cohorte-3-décembre-2026)
  - [x] Consolidation des résultats PhysioNet 2018 déjà enregistrés (100, 200, 500 sujets et confirmation) en CSV et Markdown, avec sources et empreintes ; aucune nouvelle évaluation (`scripts/consolidate_results.py`)
- [x] Prédiction sur une polysomnographie brute non annotée au format PhysioNet 2018 : fenêtres fixes de 30 s indépendantes des annotations, contrat du signal vérifié, traitement après enregistrement (`scripts/predict_raw_night.py`). Première évaluation uniforme le 10 novembre (`scripts/evaluate_raw_grid.py`), complétée le 12 novembre par majorité stricte (`scripts/evaluate_grid_transitions.py`) : cas à un seul échantillon minoritaire séparés, indéfini exclu, anciens scores retrouvés. Résultats et limites dans [RESULTATS.md](RESULTATS.md#prédiction-sur-psg-brute-grille-fixe).

## Étape 3 — Différenciation : apnée, puis stadification
- [x] Incertitude du choix des seuils sur validation : bootstrap avec sélection
  et évaluation des nuits absentes, puis validation croisée par nuit ; compte
  rendu dans `Journal`. Confirmation externe et stabilité du transfert ouvertes.
- [x] Premier diagnostic par événements sur les seules nuits de validation :
  couverture des annotations, recouvrement positif et appariement un à un
  aux seuils existants ; compte rendu daté dans `Journal`. Règle d'alerte,
  évaluation complète et confirmation indépendante restent à définir.
- [x] Regroupement descriptif des fenêtres respiratoires : séquences, lacunes,
  durées et charge par heure évaluée, aux seuils déjà fixés ; [compte rendu
  du 12 novembre](resultats/respiratoire_sequences_2026-11-12.md). Évaluation événementielle encore distincte.
- [x] Compromis sensibilité/fausses fenêtres positives respiratoires : seuils
  choisis uniquement sur validation, modèles inchangés, rappel des hypopnées
  et IC par nuit ; [compte rendu du 12 novembre](resultats/respiratoire_seuils_2026-11-12.md).
- [x] Analyse descriptive des frontières de stade sur la grille brute : position
  de l'échantillon minoritaire, stades voisins et erreurs des sondes figées ;
  annotations et prédictions contrôlées, [compte rendu du 12 novembre](resultats/frontieres_stade_2026-11-12.md).
- [x] Première exploration apnées/hypopnées sur PhysioNet 2018 (12 novembre) :
  logistique sur embeddings figés et démo d'une nuit. [Compte rendu](resultats/respiratoire_baseline_osf_2026-11-12.md). La cible produit reste à choisir.
- [x] Comparaison respiratoire exploratoire, mêmes fenêtres et partition 360/40/100 :
  réalisée le 12 novembre ; démo comparative et [compte rendu](resultats/respiratoire_baseline_osf_2026-11-12.md).
- [x] Des fenêtres aux événements et à l'IAH (IAH ≥ 15 par nuit, [résultat](resultats/respiratoire_iah_2026-11-12.md)) : [plan du 12 novembre](plans/Plan%20%C3%A9v%C3%A9nements%20et%20IAH%20SleepFM%20OSF%2012-11.md),
  validé le 12 novembre ; confirmation sur NSRR, pas sur les 494 sujets
- [x] Choix de la tâche différenciante : apnée, les 3 cibles de l'étude de faisabilité (décidé le 12 novembre)
- [x] Chaîne NSRR prête avant l'accès (lecture MESA/SHHS, annotations XML, IAH), pour appliquer
  la règle IAH figée dès l'ouverture des données (décidé le 12 novembre) ;
  [plan validé le 13 novembre](plans/Plan%20confirmation%20IAH%20NSRR%20SleepFM%20OSF%2013-11.md),
  testée sur EDF synthétiques seulement
- [x] Listes MESA (2 056 nuits) et SHHS-1 (5 793) figées depuis l'index public NSRR (13 novembre)
- [x] Contrôles de l'audit du 13 novembre : liste et contrat vérifiés, caches empreintés, précontrôle et marqueur de passage unique, concepts XML inconnus bloquants, IAH officiel 3 % et 4 % complet
- [x] Confirmation NSRR : vérifier les premiers EDF et XML, extraire, évaluer une fois
  - [x] Accès ouvert et vérifié (20 novembre) ; annotations MESA complètes, sans concept inconnu
  - [x] MESA, partie 0 extraite (400 nuits sur 2 056, Kaggle, 20 novembre) ; embeddings Kaggle identiques au calcul local
  - [x] MESA, parties 1 à 3 extraites et fusionnées (1 600 nuits sur 2 056, 23 novembre), aucune nuit manquante ni rejetée
  - [x] Commande unique après l'extraction (`scripts/after_extraction.py`) : couverture, statut, précontrôle, puis évaluation et rapport agrégé sur demande (23 novembre)
  - [x] MESA complète : parties 4 et 5 et rattrapage de la partie 4, 2 056 nuits sur 2 056, aucune rejetée ; précontrôle réussi (23 novembre)
  - [x] Évaluation MESA en un seul passage (24 novembre) : OSF échoue au critère (sensibilité 56 %, spécificité 75 %), verdict définitif
  - [x] Plan du 24 novembre validé : règle réapprise sur MESA (candidat B, figée le 24 novembre), confirmation sur un échantillon SHHS-1 de 1 600 nuits
  - [x] Lecture des EDF SHHS-1 corrigée (deux voies de débit, SaO2 sans unité ; 24 novembre)
  - [x] SHHS-1 : 4 parties de 400 nuits fusionnées (1 600/1 600 ; 1 350 extraites, 250 refusées pour qualité du signal), précontrôle réussi (30 novembre)
  - [x] Passage unique SHHS-1 (1er décembre) : la règle réapprise **échoue** au critère (sensibilité 22 %, spécificité 96 % sur 1 349 nuits ; AUC 0,75, au niveau de la démographie), verdict définitif
  - [x] Seuil recalé et ODI (2 décembre, 679 nuits SHHS-1 jamais vues sur 800) : seuil recalé réussi (72 %, 68 %) ; embeddings et ODI réussi (93 %, 92 %), sans gain démontré sur l'ODI seul (+0,004 [−0,007 ; +0,014]) ; décidé ensuite : l'oxymétrie est la piste pour l'apnée, la suite porte sur la stadification
- [x] Contrôle externe PSG-Audio (26 novembre) : 284 nuits évaluées en un seul passage, 3 exclues pour défaut du fichier source ; OSF **non concluant** (10 nuits négatives pour 80 requises)
- [x] Stadification SleepFM contre OSF sur MESA (26 novembre) : aucune différence démontrée avec les sondes apprises sur la cohorte ; courbe d'apprentissage (27 novembre) : repère descriptif de 800 nuits annotées
- [x] Baseline mesurée sur cette tâche : ODI seul sur 679 nuits SHHS-1 jamais vues (2 décembre 2026) ; [résultat](RESULTATS.md#seuil-recalé-et-odi-sur-800-nuits-shhs-1-jamais-vues-2-décembre-2026)
- [x] Faisabilité objet connecté : phase A (SpO2 simulée, 9 décembre 2026) et scénario C (accéléromètre du poignet sur DREAMT, 10 décembre 2026) ; [note 1.1](NOTE_FAISABILITE_1.1.md)
- [ ] Phase B, vrai capteur de SpO2 : [protocole figé le 17 décembre 2026](plans/Plan%20phase%20B%20capteur%20r%C3%A9el%20apn%C3%A9e%2011-12.md#gel-du-17-décembre-2026), avant toute donnée. Sans nouvelles données au 30 janvier 2027, la phase se termine avec la note 1.1 et reste prête à reprendre
- [x] Note de synthèse pour décision sur la phase 2 : [note de synthèse](NOTE_SYNTHESE_J90.md), version 1.0.0 du 10 décembre 2026

## Étape 4 — Valeur ajoutée face aux outils existants

Objectif fixé le 17 décembre 2026 : mesurer, sur des données indépendantes, ce qu'OSF adapté au centre apporte face
à U-Sleep, SLEEPYLAND et YASA, sans forcer une supériorité.

- [x] Répétition sur PhysioNet (18 décembre 2026, exploratoire) : SLEEPYLAND réappris au-dessus d'OSF ; [résultat](RESULTATS.md#outils-existants--répétition-sur-physionet-18-décembre-2026-exploratoire)
- [x] Réglage avant le gel sur PhysioNet et DCSM (22 décembre 2026) : aucune configuration ne remplit la règle, la sonde actuelle reste ; les 494 nuits réservées ne sont pas ouvertes ; [résultat](RESULTATS.md#réglage-avant-le-gel--choix-22-décembre-2026--e0-reste)
- [x] Gel des plans d'Athènes (PSG-Audio) et de La Haye (HMC), puis un passage unique sur chacun, publié tel quel (23 décembre 2026) : OSF adapté au-dessus des outils tels quels, SLEEPYLAND réappris au-dessus d'OSF ; [résultat](RESULTATS.md#athènes-psg-audio-23-décembre-2026--au-dessus-des-outils-tels-quels-pas-des-outils-réappris)
- [x] Version 1.2.0 (23 décembre 2026)

## Capteur porté et oxymètre seul

- [x] Pouls optique d'un bracelet lu par PaPaGei, DREAMT (23 décembre 2026) : moins bien que l'accéléromètre ; le poignet sans oxymétrie s'arrête
- [x] Montre actimètre et oxymètre de doigt, MESA (24 décembre 2026) : aucun gain démontré de la montre
- [x] ODI appris sur SHHS-1 contre ODI brut, MESA (24 décembre 2026) : gain net ; [résultat](RESULTATS.md#odi-appris-sur-shhs-1-contre-odi-brut-des-oxymètres-24-décembre-2026--gain-net-sur-mesa)
- [x] Même échelle à Athènes et à Dublin (24 décembre 2026) : aucun gain démontré à Athènes, Dublin descriptif
- [x] ODI recalé par centre à Athènes et oxymètre grand public simulé sur MESA (24 décembre 2026) : 50 nuits locales suffisent ; grand public non concluant ; [résultat](RESULTATS.md#odi-recalé-par-centre-à-athènes-et-oxymètre-grand-public-sur-mesa-24-décembre-2026--50-nuits-locales-suffisent-loxymètre-grand-public-non-concluant)
- [ ] Phase B : vrais enregistrements d'un capteur porté, protocole figé le 17 décembre
- [ ] Vrai capteur porté sur données publiques : accès NSRR à demander pour HCHS/SOL (enregistreur ARES à domicile), HomePAP (Embletta) et STAGES ; plan HomePAP rédigé, à geler après l'accès

## Stades avec moins de voies qu'une polysomnographie

- [x] Athènes, polygraphie (ECG, sangles, débit) et ECG seul (28 décembre 2026) : durée de sommeil plus juste que le temps d'enregistrement, gain sous la marge de 15 min ; [résultat](RESULTATS.md#stades-sans-eeg--polygraphie-et-ecg-seul-28-décembre-2026)
- [x] La Haye, ECG seul (28 décembre 2026) : nettement plus juste que le temps d'enregistrement
- [ ] MESA, polygraphie et ECG seul (300 nuits) : représentations en calcul, puis gel, précontrôle et passage unique

## Étape 5 — Finition et mise en production (avant le 30 janvier 2027)

Décidé le 24 décembre 2026 : tout finir avant le 30 janvier 2027, mise en production comprise.

- [x] Note de synthèse avec les résultats du 23 au 28 décembre (sections 8 et 9) ; la version finale suivra MESA
- [x] Estimation de l'apnée par l'ODI appris dans l'application : section du rapport PDF et `oxymetrie.json` si l'EDF a une voie SpO2 ; recalage sur les nuits notées du centre (`scripts/recalibrate_oximeter.py`, méthode du passage du 24 décembre), l'échelle utilisée est écrite dans le rapport ([guide](PREDICTION_EDF.md#recaler-léchelle-sur-les-nuits-notées-du-centre))
- [ ] Application : installateur Windows vérifié de bout en bout
- [x] Paquet Python installable : espaces de noms, dépendances et commandes déclarées, roue testée hors du dépôt (29 décembre 2026)
- [ ] Code : fonctions communes dans `src/`, sans `sys.path.insert` dans le code de l'application (scripts des passages figés inchangés)
- [x] Tests : le bout-en-bout réel (481 s) est déjà marqué `slow`, lancé à part en CI ; passe locale rapide avec `-m "not slow"` ([guide](GUIDE.md))
- [x] Application : torch chargé en arrière-plan à l'ouverture (premier clic 8 s après l'ouverture : 10,3 s → 0,1 s, mesuré le 24 décembre) ; un clic plus tôt attend la fin du chargement, affichée « Initialisation » dans le pied de page
- [x] Défauts bloquants de l'audit du 28 décembre corrigés (29 décembre 2026) : oxymétrie sur voie refusée, rapports de deux EDF, recalage avec doublons ou pente inversée, couverture partielle ; commande et application sur une seule chaîne ; [confidentialité](CONFIDENTIALITE.md)
- [ ] Version 2.0.0 avec son manifeste

