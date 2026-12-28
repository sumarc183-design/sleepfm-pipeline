# Stades du sommeil sans EEG, avec les voies d'une polygraphie, à Athènes — plan du 26 décembre 2026

> **Statut : gelé le 28 décembre 2026 (section « Gel du plan »).** Aucun stade n'a été lu pour cette étude. Les nuits d'Athènes (PSG-Audio) ont
> déjà servi à la comparaison aux outils existants du 17 décembre (stades, polysomnographie complète) et à l'IAH du
> 26 novembre : leurs stades et leurs IAH sont connus pour ces usages. Les représentations OSF à voies réduites sont
> calculées avant le gel ; elles ne lisent aucun stade.

## Question

Le dépistage de l'apnée à domicile se fait souvent par **polygraphie** (enregistreur de type III : ECG ou pouls,
sangles thoraco-abdominales, débit d'air, SpO2), **sans EEG**. Faute de stades, l'IAH y est rapporté au **temps
d'enregistrement** et non au temps de sommeil, ce qui le sous-estime chez les patients qui dorment mal. Le tuteur
demande la robustesse avec des signaux moins riches qu'une polysomnographie, et un avantage net face à l'existant.

- **Question principale :** à Athènes, la durée de sommeil estimée par OSF avec les seules voies d'une polygraphie
  (ECG, sangles, débit), adapté sur 100 nuits du centre, est-elle **plus juste que le temps d'enregistrement**, ce que
  fait la polygraphie aujourd'hui ?
- **Descriptif :** ce que coûte l'absence d'EEG sur les stades (face à OSF sur la polysomnographie complète, mêmes
  nuits, même sonde) ; l'ECG seul ; le nombre de nuits du centre nécessaire ; l'effet sur l'IAH ; le temps de calcul.

## Données, fixées

- Les 284 nuits PSG-Audio de `embeddings/psgaudio_v2`, un patient par nuit, et **le même découpage que le
  17 décembre** : 184 nuits d'adaptation, 100 nuits de test (`split_subjects` de `scripts/compare_tools_psgaudio.py`,
  graine 42, empreinte `d21c093ce454bad0cfe3662fdd2f06f517baa842d2b1dc985fc82721b2e2b18a`).
- Stades des médecins du centre, lus comme le 17 décembre (`read_stages`, puis `night_labels`), cinq classes (W, N1,
  N2, N3, REM) ; seules les fenêtres notées comptent.
- IAH de référence du 26 novembre (`prive/resultats/psgaudio_ahi.nights.npz`, SHA-256
  `143719f44d7d96d488b713a94f28c1aacfc3413261527433fc05968296dfa9fa`) : événements cotés par le centre par heure de
  sommeil noté, avec les heures de sommeil (`sleep_h`).

## Méthode, fixée

- **Entrées, trois variantes d'OSF** (`scripts/embed_osf_reduced_psgaudio.py`) : même préparation que
  `psgaudio_v2` (`nsrr_night`, puis la conversion et l'encodeur d'OSF), voies non gardées mises à zéro avant la
  conversion, comme les voies absentes de HMC.
  - **polygraphie (candidat) :** ECG, sangle abdominale, sangle thoracique, débit (thermistance) ; EEG, EOG et EMG à
    zéro. La SpO2 n'est pas une entrée d'OSF.
  - **ecg (descriptif) :** ECG seul.
  - **complet (descriptif) :** les représentations publiées de `psgaudio_v2`, telles quelles. Contrôle fait le
    26 décembre sur 3 nuits : la même préparation, refaite, les redonne à un cosinus d'au moins 0,9999 par fenêtre
    (pas au bit près : version de torch et nombre de fils).
- **Sonde :** la sonde séquentielle BiGRU du 17 décembre (`fit_predict` de `scripts/compare_tools_psgaudio.py`,
  graine 42), apprise sur les nuits d'adaptation tirées, appliquée aux 100 nuits de test.
- **Nuits d'adaptation :** 25 (5 tirages), **100 (5 tirages, principal)** et 184 (1 tirage), tirées par
  `draw_nights` avec les graines 1 à 5, **les mêmes nuits pour les trois variantes**. À 100 nuits, la variante
  complète doit redonner le κ publié le 17 décembre : écart reporté.
- **Durée de sommeil d'une nuit :** fenêtres notées classées N1, N2, N3 ou REM, × 30 s. **Temps d'enregistrement :**
  toutes les fenêtres notées × 30 s (le sommeil qu'une polygraphie suppose, faute de stades).
- **Mesure principale :** à 100 nuits, erreur absolue de la durée de sommeil par nuit, en minutes, moyennée sur les
  100 nuits de test, pour la polygraphie (moyenne des 5 tirages par nuit) et pour le temps d'enregistrement. Écart
  polygraphie − temps d'enregistrement, intervalle à 95 % par rééchantillonnage apparié des 100 patients (1 000
  tirages, graine 42).
- **Marge pratique :** 15 minutes par nuit.

## Lecture, fixée avant tout calcul

- Intervalle entièrement sous 0 et gain moyen d'au moins 15 min : **« la durée de sommeil estimée sans EEG est
  nettement plus juste que le temps d'enregistrement »**.
- Intervalle entièrement sous 0, gain de moins de 15 min : **« plus juste, mais gain trop faible pour compter en
  pratique »**.
- Sinon : **« aucun gain démontré sur le temps d'enregistrement »**.

## Descriptif, sans verdict

- **Stades :** κ de Cohen à cinq classes, F1 macro et par stade, κ sommeil/éveil, erreur absolue moyenne des minutes
  de REM, pour les trois variantes et les trois tailles. Écart de κ polygraphie − complet et ecg − complet à 100 nuits
  (`paired_draws_diff`, 1 000 tirages, graine 42).
- **Durée de sommeil :** la même erreur pour l'ECG seul et pour la polysomnographie complète ; biais médian
  (estimation − référence).
- **IAH :** événements de la nuit = IAH de référence × heures de sommeil de référence. IAH par heure d'enregistrement
  (polygraphie actuelle) et par heure de sommeil estimée (polygraphie avec stades d'OSF), face à l'IAH de référence :
  erreur absolue médiane, biais médian, part de nuits dans la bonne classe (< 5, 5-15, 15-30, ≥ 30), κ pondéré
  quadratique. Nuits sans IAH de référence exclues et comptées. Écart entre `sleep_h` et la durée des fenêtres notées
  reporté.
- **Coût :** secondes par nuit des représentations à voies réduites (manifeste du calcul) et de la sonde par
  apprentissage, sur ce PC sans carte graphique.

## Limites, écrites avant

- Mettre une voie à zéro simule son absence ; un vrai enregistreur de polygraphie (autres capteurs, autre
  fréquence, autre bruit) reste à mesurer.
- Un seul centre, une consultation d'apnée : 274 des 284 nuits ont un IAH ≥ 15 (26 novembre). Le κ de l'IAH y dit
  peu ; l'erreur de durée de sommeil est la mesure utile.
- Le temps d'enregistrement est approché par les fenêtres notées ; l'heure d'extinction des lumières n'est pas
  connue.
- La sonde est adaptée sur 100 nuits notées par polysomnographie dans le même centre : un déploiement demande ces
  nuits, ou l'adaptation d'un autre centre, non mesurée ici.
- Les stades et l'IAH de ces nuits sont déjà connus du projet ; aucun réglage n'a été fait sur les variantes à voies
  réduites.

## Sorties et passage unique

`scripts/evaluate_staging_polygraphy_psgaudio.py` : `--precheck-only` contrôle le découpage, les représentations des
trois variantes (mêmes fenêtres que `psgaudio_v2`, manifestes complets, empreintes du code de calcul), l'IAH de
référence et le gel, sans lire aucun stade ; puis un seul passage, avec l'accord de Marc. Marqueur
`results/nsrr_runs/stades_polygraphie_athenes_26-12.json`, rapport `results/staging_polygraphy_psgaudio.json` sans
identifiant de nuit, valeurs par nuit dans `prive/resultats/staging_polygraphy_psgaudio.npz`.

## Gel du plan

Gelé le 28 décembre 2026, avant toute lecture d'un stade de ces représentations. Rien d'autre ne change dans ce plan.

- Découpage du 23 décembre (SHA-256), 184 patients d'adaptation et 100 de test : `d21c093ce454bad0cfe3662fdd2f06f517baa842d2b1dc985fc82721b2e2b18a`.
- Représentations à voies réduites, 284 nuits par variante, aucune refusée :
  - polygraphie (ECG, ABD, CHEST, AIRFLOW), manifeste `embeddings/psgaudio_polygraphie/nuits.json` : `609afc438c7ec25e5fcfb8a349a9c9dfc67464874ee470ce6bf3553d444f0304` ;
  - ECG seul, manifeste `embeddings/psgaudio_ecg/nuits.json` : `d08338a31a220723ab060c523a02f9d1a50afe864353a22ad4d177e6a852a1b9`.
- Poids d'OSF : `c51190b1942556969af3c3d63c2e59430ddb1ea0377c50ea87df83712fc31857`.
- IAH de référence par nuit (`prive/resultats/psgaudio_ahi.nights.npz`) : `143719f44d7d96d488b713a94f28c1aacfc3413261527433fc05968296dfa9fa`.
- Scripts : calcul `scripts/embed_osf_reduced_psgaudio.py` `07c35331a6ee72d14d2704c8655cf42e618605ba7a048157b8da0536e734e3dd` ;
  évaluation `scripts/evaluate_staging_polygraphy_psgaudio.py` `c1a537368d29cd9168ba14df042f136ca5d4c558df3d3a5a8a0e09e39baa7dae`.
- Code : les scripts ci-dessus, commités avec ce plan ; le rapport du passage enregistre le commit qui a tourné.
