# ODI appris contre ODI brut des oxymètres, d'une cohorte à l'autre — plan du 24 décembre 2026

> **Statut : gelé le 24 décembre 2026**, avec son code et ses tests, avant tout calcul de score.
> Les nuits et leur IAH sont déjà connus (étude de faisabilité du 7 décembre, montre et oxymètre du 24 décembre).

## Question

Le tuteur demande un avantage net sur l'existant. Pour l'apnée sur objet porté, l'existant le plus courant est
l'oxymètre seul (bague, pince au doigt), dont l'indice de désaturation (ODI) est lu tel quel comme estimation de
l'IAH. Le 24 décembre, sur MESA, un ODI dont l'échelle est apprise sur des nuits notées a mieux classé la sévérité que
l'ODI brut (κ 0,838 contre 0,790), mais sans intervalle prévu et en apprenant sur MESA même.

Question : **un ODI dont l'échelle est apprise sur une cohorte (SHHS-1) classe-t-il nettement mieux la sévérité que
l'ODI brut, sur une autre cohorte (MESA), avec un autre oxymètre et d'autres centres ?**

## Données, fixées

- **Nuits :** `configs/faisabilite_spo2_nights.json` (SHA-256 `20834898…07bf74`), listes `shhs1_train` (apprentissage),
  `mesa_test` (test principal) et `shhs1_test` (test secondaire), SpO2 déjà extraite. Exclusions du 7 décembre,
  recalculées par le script : voie SpO2 illisible, IAH officiel absent, moins de 4 h de SpO2 valide.
- **Référence :** IAH officiel `ahi_a0h3`, comme le 7 et le 24 décembre.
- Aucune autre nuit : les 494 nuits réservées ne sont pas dans ces listes.

## Méthode, fixée

- **ODI :** celui du 7 décembre (`src/data/oximetry.py`, désaturations de 3 points pendant au moins 10 s, par heure de
  SpO2 valide), sur la SpO2 telle quelle (A0) et dégradée comme une montre (A2, mêmes tirages par nuit que le
  7 décembre).
- **E, existant :** l'ODI brut, lu comme estimation de l'IAH.
- **A, appris :** régression linéaire de log(1 + IAH) sur log(1 + ODI), apprise **sur les seules nuits SHHS-1
  d'apprentissage**, puis appliquée telle quelle aux nuits de test ; IAH estimé = exp(prédiction) − 1, plancher à 0.
  Une régression par scénario (A0, A2), chacune apprise sur le même scénario.
- Aucune autre grandeur, aucun réglage, aucun apprentissage sur les nuits de test.

## Mesures

- **Principale :** sur MESA, A0, écart de κ pondéré quadratique (quatre classes de sévérité : moins de 5, 5 à 15, 15 à
  30, 30 et plus ; estimation contre IAH officiel) entre A et E, avec IC à 95 % par bootstrap apparié sur les nuits
  (2 000 tirages, graine 42).
- **Secondaires :** même écart sur SHHS-1 test (A0) ; même écart avec la SpO2 dégradée (A2) sur MESA et sur SHHS-1 test.
- **Descriptives :** pour E et A, AUC pour IAH ≥ 15, sensibilité et spécificité de « estimation ≥ 15 », erreur absolue
  médiane, part de nuits bien classées par classe ; ODI du technicien de la polysomnographie (`ndes3ph`, `ndes3ph5`)
  lu comme estimation, pour situer ; coefficients des deux régressions.

## Lecture fixée avant le calcul

| IC à 95 % de l'écart de κ, A − E, MESA, A0 | Ce qu'on écrit | Suite |
|---|---|---|
| Entièrement au-dessus de 0 | Apprendre l'échelle de l'ODI sur une cohorte notée classe nettement mieux la sévérité que l'ODI brut des oxymètres, sur une autre cohorte | Ce réglage devient la sortie apnée du produit pour un oxymètre ; à mesurer sur un vrai capteur grand public (phase B) |
| Contient 0 | Aucun gain démontré sur l'ODI brut | L'ODI brut reste la sortie ; pas d'avantage à revendiquer |
| Entièrement sous 0 | L'échelle apprise sur SHHS-1 ne se transporte pas | Même suite, et apprendre sur les nuits du centre si un partenaire en fournit |

Le résultat est publié dans les trois cas, avec les secondaires, quels qu'ils soient.

## Ce que cet essai ne dira pas

- Ce n'est **pas une validation indépendante** : les nuits et leur IAH sont déjà connus, et l'écart observé le
  24 décembre sur MESA a suggéré cet essai. Le test reste sur une autre cohorte que l'apprentissage.
- L'oxymètre est celui de la polysomnographie, au doigt ; une bague grand public est moins précise, d'où A2, qui
  reste une simulation.
- L'ODI brut n'est pas celui d'un appareil du commerce précis : chaque fabricant a sa règle. C'est la règle courante
  à 3 %, la même pour E et A.
- Aucun essai avec d'autres réglages sur ces nuits, quel que soit le résultat.

## Passage

`scripts/evaluate_odi_calibration.py` : `--precheck-only` contrôle les listes, les fichiers et les exclusions sans
calculer d'ODI, puis **un seul passage avec l'accord de Marc**, après le commit du plan et du code. Valeurs par nuit
dans `prive/`, agrégats dans `results/odi_appris_shhs1_mesa.json`, sans aucun identifiant de nuit.

## Gel du plan

Gelé le 24 décembre 2026, avant tout calcul avec l'ODI appris. Rien d'autre ne change dans ce plan.

- Nuits : `configs/faisabilite_spo2_nights.json` (SHA-256 `20834898ff8d3060fda5bfa5e63d64e5eda67f65060c4366bb7af658eb07bf74`), SpO2 extraite le 7 décembre.
- Script : SHA-256 `fa0158c534ff130e3ad2f721a4442ddb09006ed87f2aef16394269895cb0d914` (`scripts/evaluate_odi_calibration.py`, fins de ligne LF, tel que commité), tests dans
  `tests/test_odi_calibration.py`.
- Bootstrap : graine 42 ; κ et description repris de `scripts/evaluate_mesa_watch_oximeter.py`, commit `c25b993`.

## Sources

- SHHS : Quan et al., *Sleep* 1997, 20(12):1077-1085 ; MESA Sleep : Chen et al., *Sleep* 2015, 38(6):877-888 ; NSRR :
  Zhang et al., *JAMIA* 2018, 25(10):1351-1358.
