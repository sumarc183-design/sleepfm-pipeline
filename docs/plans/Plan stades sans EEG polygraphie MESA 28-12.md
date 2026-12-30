# Stades du sommeil sans EEG, avec les voies d'une polygraphie, sur MESA — plan du 28 décembre 2026

> **Statut : gelé le 30 décembre 2026 (section « Gel du plan »).** Réplique, sur une cohorte américaine, la question posée à Athènes et à La
> Haye (plans du 26 décembre), avant d'en connaître les résultats. Les stades de MESA ont déjà servi à la comparaison
> SleepFM contre OSF (plan du 25 novembre) sur la polysomnographie complète. Les représentations à voies réduites
> sont calculées avant le gel ; elles ne lisent aucun stade.

## Question

Même question qu'à Athènes, sur une autre cohorte et d'autres appareils (MESA, Compumedics Somte, sujets de la
population générale et non d'une consultation d'apnée) :

- **Question principale :** sur MESA, la durée de sommeil estimée par OSF avec les seules voies d'une polygraphie
  (ECG, sangles, débit), adapté sur 100 nuits de la cohorte, est-elle **plus juste que le temps d'enregistrement** ?
- **Descriptif :** l'écart aux stades obtenus avec la polysomnographie complète (mêmes nuits, même sonde) ; l'ECG
  seul ; le nombre de nuits d'adaptation ; l'effet sur l'IAH ; le temps de calcul.

## Données, fixées

- **300 nuits MESA tirées le 28 décembre 2026, avant toute lecture d'étiquette** : `numpy.random.default_rng(42)`,
  100 nuits choisies sans remise parmi les 500 nuits de test triées de `configs/mesa_staging_split.json`, puis 200
  parmi les 1 556 nuits d'apprentissage triées. Liste enregistrée dans `configs/mesa_staging_reduced.json`, son
  empreinte est citée au gel.
- **Test :** les 100 nuits tirées dans le test. **Adaptation :** les 200 nuits tirées dans l'apprentissage. Un
  sujet par nuit, aucun sujet commun.
- EDF de NSRR (`polysomnography/edfs`), téléchargés le 28 décembre, tailles et MD5 vérifiés ; jamais republiés.
- Stades des XML NSRR (`annotations-events-nsrr`), lus par `epoch_stages` de `src/data/nsrr_annotations.py`,
  cinq classes (W, N1, N2, N3, REM) ; seules les fenêtres notées comptent. Une nuit sans fenêtre notée est exclue
  et comptée.
- IAH officiel `ahi_a0h3` de `mesa-sleep-dataset-0.8.0.csv` (descriptif seulement).

## Méthode, fixée

- **Entrées, trois variantes d'OSF**, même préparation que `embeddings/nsrr_mesa` (`nsrr_night` de la cohorte
  `mesa`, puis la conversion et l'encodeur d'OSF), voies non gardées mises à zéro avant la conversion, comme à
  Athènes :
  - **polygraphie (candidat) :** ECG, sangle abdominale, sangle thoracique, débit (thermistance) ; EEG, EOG et EMG à
    zéro. La SpO2 n'est pas une entrée d'OSF.
  - **ecg (descriptif) :** ECG seul.
  - **complet (descriptif) :** les représentations `X_osf` publiées de `embeddings/nsrr_mesa`, telles quelles.
    Contrôle avant le gel sur 3 nuits : la même préparation, refaite sur ce PC, doit les redonner à un cosinus d'au
    moins 0,9999 par fenêtre, comme à Athènes ; sinon le plan s'arrête avant tout stade lu.
- **Sonde :** la sonde séquentielle BiGRU d'Athènes (`fit_predict` de `scripts/compare_tools_psgaudio.py`, graine
  42), apprise sur les nuits d'adaptation tirées, appliquée aux 100 nuits de test.
- **Nuits d'adaptation :** 25 (5 tirages), **100 (5 tirages, principal)** et 200 (1 tirage), tirées par
  `draw_nights` avec les graines 1 à 5, **les mêmes nuits pour les trois variantes**.
- **Durée de sommeil d'une nuit :** fenêtres notées classées N1, N2, N3 ou REM, × 30 s. **Temps d'enregistrement :**
  toutes les fenêtres notées × 30 s.
- **Mesure principale :** à 100 nuits, erreur absolue de la durée de sommeil par nuit, en minutes, moyennée sur les
  100 nuits de test, pour la polygraphie (moyenne des 5 tirages par nuit) et pour le temps d'enregistrement. Écart
  polygraphie − temps d'enregistrement, intervalle à 95 % par rééchantillonnage apparié des 100 sujets (1 000
  tirages, graine 42).
- **Marge pratique :** 15 minutes par nuit, la même qu'à Athènes et à La Haye.

## Lecture, fixée avant tout calcul

- Intervalle entièrement sous 0 et gain moyen d'au moins 15 min : **« la durée de sommeil estimée sans EEG est
  nettement plus juste que le temps d'enregistrement, sur MESA »**.
- Intervalle entièrement sous 0, gain de moins de 15 min : **« plus juste, mais gain trop faible pour compter en
  pratique »**.
- Sinon : **« aucun gain démontré sur le temps d'enregistrement, sur MESA »**.

## Descriptif, sans verdict

- **Stades :** κ de Cohen à cinq classes, F1 macro et par stade, κ sommeil/éveil, erreur absolue moyenne des minutes
  de REM, pour les trois variantes et les trois tailles. Écart de κ polygraphie − complet et ecg − complet à 100 nuits
  (`paired_draws_diff`, 1 000 tirages, graine 42).
- **Durée de sommeil :** la même erreur pour l'ECG seul et la polysomnographie complète ; biais médian.
- **IAH :** événements de la nuit = `ahi_a0h3` × heures de sommeil notées. IAH par heure d'enregistrement et par
  heure de sommeil estimée, face à `ahi_a0h3` : erreur absolue médiane, biais médian, part de nuits dans la bonne
  classe (< 5, 5-15, 15-30, ≥ 30), κ pondéré quadratique. Nuits sans `ahi_a0h3` exclues et comptées.
- **Coût :** secondes par nuit des représentations à voies réduites et de la sonde, sur ce PC sans carte graphique.

## Limites, écrites avant

- Mettre une voie à zéro simule son absence ; un vrai enregistreur de polygraphie reste à mesurer.
- L'adaptation se fait sur des nuits de la même cohorte, notées par le même centre de lecture.
- Le temps d'enregistrement est approché par les fenêtres notées ; l'heure d'extinction des lumières n'est pas
  utilisée.
- Les stades de MESA sont déjà connus du projet (plan du 25 novembre) ; aucun réglage n'est fait sur les variantes à
  voies réduites, et la sonde, les tailles, la mesure et la marge sont reprises d'Athènes sans changement.

## Sorties et passage unique

Script d'évaluation à écrire avant le gel, sur le modèle d'Athènes : `--precheck-only` contrôle la liste des
nuits, les représentations des trois variantes (mêmes fenêtres que `embeddings/nsrr_mesa`, manifestes complets,
empreintes du code) et le gel, sans lire aucun stade ; puis un seul passage, avec l'accord de Marc. Rapport dans
`results/` sans identifiant de nuit, valeurs par nuit dans `prive/resultats/`.

## Gel du plan

Gelé le 30 décembre 2026, avant toute lecture d'un stade de ces représentations. Rien d'autre ne change dans ce plan.

- Liste des 300 nuits tirées le 28 décembre 2026 (`configs/mesa_staging_reduced.json`, privée), 100 de test et 200
  d'adaptation : `9d3ed5d78665b3bfb36dfc1b69ff125bce11d005038c7ba42e91923e6d8ef9de`.
- Représentations à voies réduites, 300 nuits par variante, aucune refusée :
  - polygraphie (ECG, ABD, CHEST, AIRFLOW), manifeste `embeddings/mesa_polygraphie/nuits.json` : `d37f6b84304bff27186097fe23143fcea8f8c5fed510c073a80eb09af6b46100` ;
  - ECG seul, manifeste `embeddings/mesa_ecg/nuits.json` : `dcadfdada688d17acfaa9e483613991f583b029efdd32b3deb83e313e67794d8`.
- Contrôle de la préparation sur 3 nuits (variante complète refaite sur ce PC, `embeddings/mesa_complet/nuits.json`) :
  cosinus par fenêtre d'au moins 0,99999990 face à `embeddings/nsrr_mesa`, au-dessus du seuil de 0,9999.
- Poids d'OSF : `c51190b1942556969af3c3d63c2e59430ddb1ea0377c50ea87df83712fc31857`.
- IAH de référence, `mesa-sleep-dataset-0.8.0.csv` : `7e2df76c613cae9838919d49feeea85cdd32f697b72cb3415bc0d364c8d33799`.
- Scripts : calcul `scripts/embed_osf_reduced_mesa.py` `a1afeca3c814f0e0382eff753c2eb67980a9ba36002136604822e461e96d2c6a` ;
  évaluation `scripts/evaluate_staging_polygraphy_mesa.py` `95368435a491f4a11d7dc67ef78ad3ed6f08b0feb63fd20de58b43945ef5d445`.
- Code : les scripts ci-dessus, commités (`ec44a54`) ; le rapport du passage enregistre le commit qui a tourné.
