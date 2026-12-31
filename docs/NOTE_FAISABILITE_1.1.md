# Note de faisabilité objet connecté — version 1.1

Rédigée et publiée dans la version 1.1.0 du 10 décembre 2026. Les chiffres sont ceux de [RESULTATS.md](RESULTATS.md), obtenus
chacun en un seul passage avec des paramètres figés et commités avant le calcul
([plan](plans/Plan%20%C3%A9tude%20de%20faisabilit%C3%A9%20objet%20connect%C3%A9%20apn%C3%A9e%2007-12.md)).
Suite de la [note J90](NOTE_SYNTHESE_J90.md), section 7.

## Question

Un objet connecté peut-il repérer un IAH ≥ 15 aussi bien que l'oxymétrie de laboratoire ? Deux voies :
la SpO2 d'une bague ou d'une montre (phase A, simulée), et l'accéléromètre du poignet seul, à la
manière de la fonction apnée d'Apple (scénario C, mesuré).

## Résultats

| Voie | Données | Sensibilité [IC 95 %] | Spécificité [IC 95 %] | AUC | Statut |
|---|---|---|---|---|---|
| Montre simulée (SpO2 dégradée) | SHHS-1, 679 nuits | 85 % [80 ; 89] | 66 % [61 ; 70] | 0,85 | Critère atteint |
| Montre simulée, même seuil | MESA, 499 nuits | 78 % [72 ; 82] | 82 % [77 ; 86] | 0,87 | Transfert exploratoire |
| Bague simulée | SHHS-1, 679 nuits | 90 % [85 ; 93] | 85 % [81 ; 88] | 0,95 | Descriptif |
| Accéléromètre du poignet (Empatica E4) | DREAMT, 80 nuits | 62 % [45 ; 76] | 59 % [44 ; 74] | 0,76 | Descriptif |

## Lecture

- **L'oxymétrie au poignet reste la piste principale.** Sous les hypothèses d'erreur publiées, l'ODI
  d'une montre simulée atteint le critère du projet. Ce verdict dépend de la simulation : la part
  d'erreur lente du capteur décide presque tout (avec 1 % ou moins, la montre rejoint la bague). Sur
  SHHS-1, il mesure la perte par rapport à l'ODI de laboratoire ; sur MESA, nuits déjà vues dans les
  analyses d'apnée, c'est un transfert exploratoire.
- **L'accéléromètre seul donne un signal faible.** Une règle simple de chutes d'amplitude respiratoire
  sépare mieux que le hasard, mais les classes se chevauchent largement. La résolution du capteur de
  DREAMT (1/64 g) est du même ordre que l'amplitude respiratoire au poignet : ce résultat ne dit pas que
  l'accéléromètre ne convient pas, seulement qu'il ne suffit pas avec ce capteur.
- **Aucune de ces mesures n'est un essai d'appareil.** La phase A simule un capteur ; le scénario C
  utilise un bracelet de recherche de 2015, pas une montre grand public.

## Ajout du 11 décembre 2026 : un vrai capteur au poignet fait moins bien

L'étude d'où viennent les paramètres de la montre simulée ([ODI, arXiv 2507.08399](https://arxiv.org/abs/2507.08399), 170 patients)
mesure aussi l'ODI du prototype réel contre la polysomnographie. La version 1.1.0 ne le citait pas.

| IAH > 15 | AUC | Sensibilité | Spécificité |
|---|---|---|---|
| Vrai capteur, poignet | 0,76 | 82 % | 58 % |
| Vrai capteur, bras | 0,92 | 96 % | 70 % |
| Montre simulée (SHHS-1, IAH ≥ 15) | 0,85 | 85 % | 66 % |

Les patients diffèrent (près de la moitié ont une apnée sévère dans cette étude) et ses seuils sont choisis
sur les mêmes patients : la comparaison est indicative, et l'écart ne mesure pas l'erreur de la simulation. Elle suggère que **la simulation est trop optimiste
pour le poignet**. L'oxymétrie reste la piste, mais le bras ou le doigt paraît plus sûr que le poignet. Les
chiffres et le verdict de la phase A, fixés avant calcul, ne changent pas.

## Précision du 15 décembre 2026 : un seul tirage du bruit

Dans la phase A, chaque nuit est dégradée une seule fois par scénario. Les intervalles ne comptent ni ce hasard,
ni l'incertitude du seuil appris sur 399 nuits. Sur SHHS-1, la borne basse de la spécificité est à 0,613 pour un
minimum de 0,60 : **un autre tirage pourrait changer le verdict**, ce qui n'a pas été mesuré. Chiffres et verdict
inchangés.

## Ajout du 16 décembre 2026 : le verdict dépend en partie du tirage

La montre simulée a été refaite avec 500 autres tirages du bruit, en réapprenant le seuil à chaque fois
([plan](plans/Plan%20montre%20simul%C3%A9e%20plusieurs%20tirages%2016-12.md) fixé avant le calcul, analyse exploratoire sur les mêmes nuits).
**Le critère est atteint dans 87,8 % des tirages sur SHHS-1**, et dans 61,4 % sur MESA. La réussite est donc
probable, pas acquise, même en acceptant les hypothèses de la simulation.

Sur SHHS-1, la sensibilité médiane est de 75 % et la spécificité médiane de 77 %, contre 85 % et 66 % dans le
tirage publié. L'AUC ne change presque pas (0,85) : c'est surtout le seuil qui se déplace. Le verdict de la
phase A reste affiché comme il a été obtenu. [Détail](RESULTATS.md#faisabilité-objet-connecté-phase-a--odi-dune-spo2-de-bague-ou-de-montre-9-décembre-2026).

## Ajout du 16 décembre 2026 : un modèle préentraîné ne fait pas mieux à l'accéléromètre

La règle simple a été comparée à [AcceleRest](https://doi.org/10.1038/s44323-026-00116-x), un encodeur préentraîné sur
l'accéléromètre de UK Biobank, sur les mêmes 80 nuits DREAMT ([plan](plans/Plan%20acc%C3%A9l%C3%A9rom%C3%A8tre%20AcceleRest%20DREAMT%2016-12.md) fixé avant le calcul, essai exploratoire). **Aucun gain
démontré** : AUC 0,774 contre 0,766, écart +0,007 [−0,109 ; +0,116]. L'intervalle est large : ce n'est pas une preuve
d'égalité.

**L'accéléromètre seul s'arrête donc là sur DREAMT.** Il ne serait repris qu'avec un capteur plus récent et un nouveau plan.
[Détail](RESULTATS.md#essai-exploratoire-du-16-décembre-2026--encodeur-accelerest-aucun-gain-démontré).

## Suite

- **Phase B** : vérifier l'erreur lente et le dépistage sur de vrais enregistrements, au bras ou au doigt en priorité,
  sans écarter le poignet. Aucune base publique ne l'offre ; il faut le demander aux équipes qui en ont.
  [Plan figé le 17 décembre](plans/Plan%20phase%20B%20capteur%20r%C3%A9el%20apn%C3%A9e%2011-12.md), avant toute donnée. Sans nouvelles données au 30 janvier 2027, la phase
  se termine avec cette note et reste prête à reprendre.
- **Accéléromètre avec un capteur récent** : deux cohortes de Stanford (bracelets Amazfit, environ
  67 nuits avec apnée annotée) sont accessibles sur demande.
- Aucune de ces suites ne change la conclusion de la note de synthèse : la stadification recommande OSF, l'apnée passe
  par l'oxymétrie.

Données : SHHS-1 et MESA (NSRR), DREAMT 2.2.0 (PhysioNet) ; seuls des agrégats sont publiés.
Remerciements et citations : [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md).
