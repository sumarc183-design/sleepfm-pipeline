# ODI recalé dans un centre et oxymètre grand public — plan du 24 décembre 2026

> **Statut : gelé le 24 décembre 2026**, avec son code et ses tests, avant tout calcul. Les nuits d'Athènes et de MESA ont déjà servi aux deux
> passages ODI du même jour ; leurs ODI et leurs IAH sont connus. Aucun recalage local, aucune SpO2 dégradée et aucun
> chronométrage n'ont encore été calculés.

## Question

Les deux passages ODI du 24 décembre disent qu'une échelle apprise sur SHHS-1 classe la sévérité mieux que l'ODI brut
sur MESA, mais pas à Athènes. Le tuteur demande un avantage net en précision, en coût ou en facilité de déploiement,
et la robustesse avec des signaux moins riches qu'une polysomnographie. Deux questions, chacune avec sa mesure
principale :

- **A. Déploiement :** à Athènes, **recaler l'échelle sur 50 nuits notées du centre** classe-t-il mieux la sévérité que
  l'échelle de SHHS-1 appliquée telle quelle ? Et combien de nuits faut-il ?
- **B. Signal moins riche :** sur MESA, l'ODI appris **garde-t-il son accord avec la SpO2 d'un oxymètre grand public**,
  lissée sur 16 s et arrondie au point, au lieu de celle de la polysomnographie ?
- **C. Coût, descriptif :** temps de calcul par nuit de l'estimation par l'oxymètre seul, sur ce PC sans carte
  graphique.

## Données, fixées

- **A :** les 212 nuits d'Athènes retenues au passage du 24 décembre, avec leur IAH de référence, leur ODI brut et leur
  estimation par l'échelle SHHS-1 (`prive/resultats/odi_appris_athenes_dublin_nuits.npz`, SHA-256
  `dd2a593f9d983cc0a5d879c50e262c86fc3afe56a8a96e24a64709c235dc4d6d`, revérifiée par le script). Rien n'est recalculé
  sur les signaux. Un patient a une seule nuit.
- **B :** les nuits SHHS-1 d'apprentissage et les nuits MESA de test de `configs/faisabilite_spo2_nights.json`
  (SHA-256 `20834898…07bf74`), mêmes exclusions et même IAH de référence (`ahi_a0h3`) que le passage SHHS-1 → MESA du
  24 décembre (399 et 499 nuits attendues).
- **C :** les 20 premières nuits MESA retenues, dans l'ordre de la liste figée.

## Méthode, fixée

- **Échelle :** régression de log(1 + IAH) sur log(1 + ODI), estimation expm1, bornée à 0, comme le 24 décembre
  (`fit` et `apply` de `scripts/evaluate_odi_calibration.py`). L'ODI est celui de `src/data/oximetry.py`.
- **A, recalage local :** 20 tirages (graines 42 à 61). À chaque tirage, les 212 nuits sont coupées en deux moitiés au
  hasard ; l'échelle est réapprise sur *n* nuits tirées dans une moitié, puis appliquée à l'autre, et inversement.
  Chaque nuit est donc estimée une fois par tirage, par une échelle qui ne l'a jamais vue. *n* = 10, 25, 50 et 100 ;
  principal : *n* = 50. Comparateur : l'échelle SHHS-1 telle quelle, sur les mêmes nuits. Variante descriptive : seule
  la constante est réapprise, la pente de SHHS-1 est gardée.
- **B, oxymètre grand public :** la SpO2 à 1 Hz passe par une moyenne glissante sur les 16 dernières secondes (au
  moins 8 valides, sinon la seconde est perdue), puis est arrondie au point. L'échelle est réapprise sur les nuits
  SHHS-1 dégradées de la même façon, puis appliquée telle quelle à MESA dégradée. Comparateur : l'échelle SHHS-1 sur la
  SpO2 telle quelle (κ 0,842 publié le 24 décembre, recalculé et contrôlé au coefficient près). Variantes
  descriptives : arrondi seul, lissage 8 s seul, lissage 16 s seul, une valeur toutes les 4 s maintenue.
- **C :** lecture de la SpO2, ODI et échelle, chronométrés nuit par nuit, sans autre calcul du projet en cours.

## Mesures

- **Principale A :** écart de κ pondéré quadratique des quatre classes de sévérité (< 5, 5-15, 15-30, ≥ 30), recalage
  sur 50 nuits − échelle SHHS-1, moyenne des 20 tirages ; IC à 95 % par bootstrap apparié sur les nuits (2 000 tirages,
  graine 42), la moyenne des 20 tirages étant recalculée à chaque tirage du bootstrap.
- **Principale B :** écart de κ, SpO2 grand public − SpO2 telle quelle, sur MESA ; IC à 95 % par le même bootstrap.
  **Marge : 0,05 de κ**, fixée d'avance.
- **Descriptives :** pour chaque *n* et chaque variante, κ moyen et extrêmes des tirages, sensibilité à 15, biais
  médian, ODI médian ; pour B, sensibilité et spécificité à 15, erreur absolue médiane, part de nuits bien classées ;
  pour C, médiane et maximum en secondes.

## Lecture fixée avant le calcul

| A : IC de l'écart, recalage 50 nuits − SHHS-1, Athènes | Ce qu'on écrit | Suite |
|---|---|---|
| Entièrement au-dessus de 0 | Recaler l'échelle sur 50 nuits notées du centre améliore nettement la classe de sévérité à Athènes | L'offre « oxymètre recalé par centre » a un coût mesuré : 50 nuits notées ; le plus petit *n* utile est lu sur la courbe, sans nouveau test |
| Contient 0 | Aucun gain démontré du recalage sur 50 nuits à Athènes | Le recalage n'est pas l'explication du résultat d'Athènes ; rien d'autre n'est essayé sur ces nuits |
| Entièrement sous 0 | Le recalage sur 50 nuits du centre dégrade l'estimation à Athènes | Même suite |

| B : IC de l'écart, grand public − telle quelle, MESA | Ce qu'on écrit | Suite |
|---|---|---|
| Borne basse au-dessus de −0,05 | L'ODI appris résiste à un oxymètre grand public : perte de κ inférieure à 0,05 sur MESA | L'estimation par l'oxymètre seul est proposée pour un oxymètre du commerce ; à vérifier sur un vrai appareil (phase B) |
| Borne haute sous −0,05 | Un oxymètre grand public fait perdre plus de 0,05 de κ à l'ODI appris sur MESA | Un oxymètre grand public n'est pas suffisant tel quel ; un oxymètre médical reste conseillé |
| Sinon | Non concluant : une perte de plus de 0,05 de κ n'est pas exclue avec un oxymètre grand public | Même suite que la ligne précédente, avec cette réserve |

Les deux résultats sont publiés dans tous les cas.

## Ce que cet essai ne dira pas

- Ce n'est pas une validation indépendante : les nuits d'Athènes et de MESA ont servi aux passages du même jour. A
  mesure une **adaptation au centre** en plis croisés, B une **robustesse simulée**.
- Athènes vient d'une consultation d'apnée (174 nuits sur 212 à 30 ou plus) : le κ y mesure surtout la séparation
  entre 15-30 et 30 et plus.
- La dégradation de B imite le lissage et l'arrondi d'un oxymètre du commerce, pas son erreur de mesure ni sa perte de
  signal au poignet ; l'oxymètre reste au doigt.
- Aucun autre réglage n'est essayé sur ces nuits, quel que soit le résultat.

## Passage

`scripts/evaluate_odi_local_consumer.py` : `--precheck-only` contrôle les fichiers, les empreintes et les exclusions
sans calculer d'ODI, puis **un seul passage avec l'accord de Marc**, après le commit du plan et du code. Valeurs par nuit
dans `prive/`, agrégats dans `results/odi_recale_grand_public.json`, sans aucun identifiant de nuit. Tests dans
`tests/test_odi_local_consumer.py`, dont un passage à blanc de bout en bout.

## Gel du plan

Gelé le 24 décembre 2026, avant tout recalage local, toute SpO2 dégradée et tout chronométrage. Rien d'autre ne change
dans ce plan.

- Précontrôle à blanc des effectifs, sans ODI : 399 nuits SHHS-1 d'apprentissage et 499 nuits MESA retenues (une
  exclue de chaque côté, moins de 4 h de SpO2 valide), 212 nuits d'Athènes ; empreintes de la liste et des nuits
  d'Athènes conformes.
- Script : SHA-256 `5123b06b54fff4cfe0d13f4d58664e35bd368bc0cd687e88bd0196a49b049d55` (`scripts/evaluate_odi_local_consumer.py`, fins de ligne LF, tel que commité), tests
  dans `tests/test_odi_local_consumer.py`.

## Sources

- PSG-Audio : Korompili et al., *Scientific Data* 2021, 8:197 ; SHHS : Quan et al., *Sleep* 1997, 20(12):1077-1085 ;
  MESA : Chen et al., *Sleep* 2015, 38(6):877-888 ; NSRR : Zhang et al., *JAMIA* 2018, 25(10):1351-1358.
