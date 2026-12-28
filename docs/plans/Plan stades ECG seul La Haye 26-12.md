# Stades du sommeil avec l'ECG seul, à La Haye — plan du 26 décembre 2026

> **Statut : gelé le 28 décembre 2026 (section « Gel du plan »).** Aucun stade n'a été lu pour cette étude. Les nuits de La Haye (HMC) ont déjà
> servi à la comparaison aux outils existants du 17 décembre : leurs stades sont connus pour cet usage. Les
> représentations OSF « ECG seul » sont calculées avant le gel ; elles ne lisent aucun stade.

## Question

Réplication, sur un second centre, de la variante ECG seul du plan d'Athènes du même jour
([Plan stades sans EEG polygraphie Athènes 26-12](Plan%20stades%20sans%20EEG%20polygraphie%20Ath%C3%A8nes%2026-12.md)).
HMC n'a ni sangles ni débit : la polygraphie complète ne s'y teste pas, l'ECG seul oui (ceinture ou patch cardiaque,
Holter). **Question principale :** à La Haye, la durée de sommeil estimée par OSF avec l'ECG seul, adapté sur environ
100 nuits du centre, est-elle **plus juste que le temps d'enregistrement** ?

## Données, fixées

- Les 151 nuits HMC de `embeddings/hmc` (un patient par nuit) et **les mêmes trois plis par patient que le
  17 décembre** (`folds` de `scripts/compare_tools_hmc.py`, graine 42, empreinte
  `022059eae21ef3277cf01dbc19f604c84f9336e82e86080b41f89afcfb8f581e`) : chaque nuit est prédite par une sonde apprise
  sans elle, sur des nuits des deux autres plis (100 ou 101 nuits par pli).
- Stades des techniciens du centre, lus comme le 17 décembre (`read_stages` de `compare_tools_hmc.py`), cinq classes ;
  seules les fenêtres notées comptent.

## Méthode, fixée

- **Entrées** (`scripts/embed_osf_ecg_hmc.py`) : même préparation que `embeddings/hmc` (`hmc_signals`, `osf_epochs`,
  puis l'encodeur d'OSF), toutes les voies sauf l'ECG mises à zéro avant la conversion.
  - **ecg (candidat) :** ECG seul.
  - **complet (descriptif) :** les représentations publiées de `embeddings/hmc` (EEG C3 et C4, EOG E1, menton, ECG).
    Contrôle fait le 26 décembre sur 2 nuits : la même préparation, refaite, les redonne à un cosinus d'au moins
    0,9999999 par fenêtre.
- **Sonde :** la sonde séquentielle BiGRU du 17 décembre (`cross_predictions` de `compare_tools_hmc.py`, graine 42).
- **Nuits d'adaptation par pli :** 25 (5 tirages), 50 (5 tirages) et **100 (1 tirage, principal)**, graines 1 à 5,
  les mêmes nuits pour les deux variantes.
- **Durée de sommeil, temps d'enregistrement, mesure principale, marge et lecture :** exactement ceux du plan
  d'Athènes (fenêtres notées N1 à REM, toutes les fenêtres notées, erreur absolue moyenne par nuit en minutes, écart
  ECG − temps d'enregistrement, rééchantillonnage apparié des 151 nuits, 1 000 tirages, graine 42, marge de 15 min).

## Lecture, fixée avant tout calcul

- Intervalle entièrement sous 0 et gain moyen d'au moins 15 min : **« la durée de sommeil estimée avec l'ECG seul est
  nettement plus juste que le temps d'enregistrement »**.
- Intervalle entièrement sous 0, gain de moins de 15 min : **« plus juste, mais gain trop faible pour compter en
  pratique »**.
- Sinon : **« aucun gain démontré sur le temps d'enregistrement »**.

## Descriptif, sans verdict

κ à cinq classes, F1 macro et par stade, κ sommeil/éveil, erreur des minutes de REM, biais médian de la durée de
sommeil, pour les deux variantes et les trois tailles ; écart de κ ECG − complet (`paired_draws_diff`, 1 000 tirages,
graine 42) ; secondes par nuit des représentations et de la sonde, sur ce PC sans carte graphique. Pas d'IAH : HMC ne
fournit pas d'événements respiratoires.

## Limites, écrites avant

- L'ECG d'une polysomnographie n'est pas celui d'une ceinture ou d'un patch ; mettre les autres voies à zéro simule
  leur absence.
- Un seul tirage à 100 nuits : la variabilité entre tirages n'est vue qu'à 25 et 50 nuits.
- Le temps d'enregistrement est approché par les fenêtres notées, comme à Athènes.
- Les stades de ces nuits sont déjà connus du projet ; aucun réglage n'a été fait sur la variante ECG seul.

## Sorties et passage unique

`scripts/evaluate_staging_ecg_hmc.py` : `--precheck-only` contrôle les plis, le manifeste du calcul « ECG seul »
(variante, code, chaque nuit présente et intacte), les mêmes fenêtres que `embeddings/hmc` et le gel, sans lire aucun
stade ; puis un seul passage, avec l'accord de Marc. Marqueur `results/nsrr_runs/stades_ecg_la_haye_26-12.json`,
rapport `results/staging_ecg_hmc.json` sans identifiant de nuit, valeurs par nuit dans
`prive/resultats/staging_ecg_hmc.npz`.

## Gel du plan

Gelé le 28 décembre 2026, avant toute lecture d'un stade de ces représentations. Rien d'autre ne change dans ce plan.

- Plis du 17 décembre (SHA-256) : `022059eae21ef3277cf01dbc19f604c84f9336e82e86080b41f89afcfb8f581e`.
- Représentations ECG seul, 151 nuits, manifeste `embeddings/hmc_ecg/nuits.json` : `97e9292f9f7f2dd4be00cdb00ce667725815452fd0c4a1a3f1549126dd4a263e`, aucune refusée.
- Poids d'OSF : `c51190b1942556969af3c3d63c2e59430ddb1ea0377c50ea87df83712fc31857`.
- Scripts : calcul `scripts/embed_osf_ecg_hmc.py` `7f914860f20111fb5177985e6998b27c24682be5f9f1eb4240680b769d82f401` ;
  évaluation `scripts/evaluate_staging_ecg_hmc.py` `37fbdc73f2ce5cd282eaed08cf40c6de3218facc6caec822500189c3b39b6b04`.
- Code : les scripts ci-dessus, commités avec ce plan ; le rapport du passage enregistre le commit qui a tourné.
