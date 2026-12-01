# Seuil recalibré et ODI pour l'IAH, confirmés sur 800 nuits SHHS-1 jamais vues — plan du 1er décembre 2026

Statut : **validé par le tuteur le 1er décembre 2026** (section datée en fin de plan). Aucun calcul de ce
plan n'a eu lieu avant cette validation, hormis le tirage de la liste et l'extraction autorisés plus bas.

## Pourquoi ce plan

Le 1er décembre 2026, la règle réapprise sur MESA a **échoué** au critère sur SHHS-1 (plan du 24 novembre,
1 349 nuits évaluées). La sensibilité est de 0,215 [0,175-0,251] et la spécificité de 0,956 [0,942-0,969] à
IAH ≥ 15. L'AUC est de 0,747. Âge, sexe et IMC seuls donnent 0,754, et l'ODI 3 % de SHHS-1 donne 0,976.

Ce verdict **ne change pas**. Ce plan pose deux nouvelles questions :
1. **Seuil** : l'échec vient-il surtout du seuil calé sur MESA ? Recalé sur SHHS-1, le seuil passe-t-il
   le critère sur des nuits jamais vues ?
2. **Paramètre ajouté** : les embeddings OSF apportent-ils quelque chose de plus que l'ODI seul ?

Les 1 349 nuits déjà évaluées servent à la calibration. Le verdict se fait sur 800 nouvelles nuits
SHHS-1. Leurs embeddings ne sont pas encore extraits. Leurs annotations et covariables n'ont servi ni
à la calibration ni à aucune décision : le premier passage lit le CSV officiel entier en mémoire, mais
n'utilise que les nuits de l'échantillon de 1 600.

## Données

- **Calibration** : les 1 349 nuits évaluées le 1er décembre (échantillon
  `configs/nsrr_shhs1_sample1600.json`, mêmes exclusions).
- **Évaluation** : la liste figée `configs/nsrr_shhs1_subjects.json` (5 793 sujets), permutée par
  `numpy default_rng(42).permutation`, comme l'échantillon de 1 600. On prend les positions 1 601 à
  2 400. Elles sont disjointes des 1 600 déjà tirées, et le tirage ne lit aucun label. La liste est
  écrite dans `configs/nsrr_shhs1_eval800.json` avec son empreinte.
- **Nuits refusées** : même règle que le 25 novembre. Une nuit refusée à l'extraction ou exclue
  (sommeil < 1 h, voie respiratoire plate) est comptée et rapportée, jamais remplacée. Environ 15 %
  de refus sont attendus, soit environ 680 nuits évaluables, dont environ 235 positives.
- **Référence** : la même que le 24 novembre (`ahi_a0h3`, IAH ≥ 15).
- **ODI** : `ndes3ph / (slpprdp / 60)`, comme la comparaison de référence du 24 novembre (fonction
  `shhs_odi`). Une nuit sans ODI est exclue des candidats qui l'utilisent, et comptée.

## Candidats, ajustés sur les 1 349 nuits de calibration seulement

- **C, seuil recalé** : l'IAH estimé par la règle OSF du 24 novembre (`a`, `b` inchangés), avec un
  seuil recalé.
- **A, ODI seul** : un seuil sur l'ODI.
- **B, embeddings et ODI** : régression logistique sur deux variables, `log1p(max(IAH estimé, 0))`
  (l'IAH estimé par la règle OSF peut être négatif) et `log1p(ODI)`. Les variables sont centrées et
  réduites sur la calibration.
- **Choix des seuils** : pour chaque candidat, le seuil maximise la moyenne de la sensibilité et de la
  spécificité (décision `score ≥ seuil` ; à égalité, le seuil le plus bas). Pour C et A, il est choisi
  sur les 1 349 nuits (sur celles qui ont un ODI, pour A). Pour B, cette moyenne est calculée sur les prédictions hors pli d'une validation croisée
  à 5 plis (graine 42). Le modèle est ensuite réajusté sur les 1 349 nuits.
- **Gel** : modèle, coefficients et seuils de A, B et C sont écrits dans
  `prive/regle_shhs1_recalibree/regle.json`, figés par une empreinte SHA-256 avant toute lecture des
  800 nuits.

## Verdicts sur les 800 nuits (un seul passage)

Trois questions, rapportées toutes les trois quel que soit le résultat :
1. **C, seuil recalé** : bornes basses de l'IC 95 % de la sensibilité et de la spécificité ≥ 60 %.
   - Au moins 80 nuits par classe, sinon « non concluant ».
   - IC par bootstrap des participants (1 000 tirages, graine 42), Clopper-Pearson en complément.
2. **B, embeddings et ODI** : même critère.
3. **Apport des embeddings, B contre A** : différence de la moyenne sensibilité-spécificité, aux
   seuils figés, sur les mêmes nuits.
   - IC 95 % par bootstrap apparié.
   - Les embeddings « apportent » seulement si la borne basse de la différence dépasse 0.
   - Sinon, la conclusion est « aucun gain démontré », et non une équivalence : aucune marge
     d'équivalence n'est fixée.

L'AUC des trois scores continus (IAH estimé pour C, ODI pour A, probabilité de B) est une seconde
lecture, hors verdict. Elle est calculée dans le même rapport, sur les mêmes nuits que chaque candidat.
Les scores par nuit restent dans les sorties privées.

## Mise en œuvre

- **Extraction** des 800 nuits sur Kaggle en 2 parties de 400, avec le même contrat de cache que les
  1 600 (`embed_nsrr.py`, même manifeste).
- **Fusion** par `merge_embedding_parts.py`, puis précontrôle.
- **Calibration relue par empreinte** : marqueur du 1er décembre, puis rapport privé, puis nuits
  (`prive/resultats/shhs1_regle_mesa.nights.npz`), sans relire aucune annotation.
- **Nouveau script** `scripts/evaluate_shhs1_recalibrated.py` en deux temps :
  - `--fit` : calibration et gel de la règle, sur les 1 349 nuits seulement ;
  - passage unique : lecture des 800 nuits, verdicts, marqueur à création exclusive dans
    `results/nsrr_runs/`. Avant le marqueur, le précontrôle vérifie aussi que la règle figée cite
    l'empreinte du plan courant, et convertit les covariables : une valeur malformée arrête le
    précontrôle, pas le passage. Un sous-ensemble à une seule classe donne « non concluant ».
- **Rapport complet** dans `prive/resultats/`. Seuls les agrégats sont publiés.

## Ce qui est autorisé avant la validation

- **Autorisé** : tirer la liste des 800 nuits et extraire leurs embeddings sur Kaggle. Ni l'un ni
  l'autre ne lit de label.
- **Interdit** : lire les annotations ou les covariables des 800 nuits, ou ajuster quoi que ce soit
  sur les 1 349 nuits avant la validation.

## Limites connues

- **ODI et référence liés** : `ndes3ph` compte les désaturations ≥ 3 % cotées par un technicien. Or la
  référence `ahi_a0h3` compte les hypopnées avec désaturation ≥ 3 %. L'ODI est donc en partie dans la
  définition de l'IAH, ce qui explique son AUC de 0,976.
  - Le verdict de B mesure surtout l'ODI.
  - La question utile pour les modèles est la comparaison B contre A.
- **ODI d'un capteur porté** : un ODI calculé automatiquement par une montre serait plus bruité que
  l'ODI coté. Le résultat de A est donc optimiste pour un produit.
- **Une seule cohorte** : la calibration et l'évaluation viennent de SHHS-1. Un succès de C montrerait
  qu'un seuil recalé dans une cohorte s'y tient, pas qu'il se transfère à un autre centre.
- **SleepFM** : il reste non jugé pour l'IAH, comme le 24 novembre (respiration à basse fréquence).

## Décision du tuteur (1er décembre 2026)

Plan validé tel quel, avant tout ajustement sur les 1 349 nuits et avant toute lecture des 800 nuits.
