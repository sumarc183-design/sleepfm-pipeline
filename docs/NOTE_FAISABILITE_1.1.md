# Note de faisabilité objet connecté — version 1.1 (projet)

**Projet de note, non publié.** Rédigé le 10 décembre 2026 ; il deviendra la note de la version 1.1
quand Marc décidera de la publier. Les chiffres sont ceux de [RESULTATS.md](RESULTATS.md), obtenus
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

## Suite

- **Phase B** : vérifier l'erreur lente sur de vrais enregistrements au poignet. Aucune base publique ne
  l'offre ; un mail aux auteurs de deux études de SpO2 au poignet est prêt, en attente de Marc.
- **Accéléromètre avec un capteur récent** : deux cohortes de Stanford (bracelets Amazfit, environ
  67 nuits avec apnée annotée) sont accessibles sur demande ; une demande est prête, en attente de Marc.
- Aucune de ces suites ne change la conclusion J90 : la stadification recommande OSF, l'apnée passe
  par l'oxymétrie.

Données : SHHS-1 et MESA (NSRR), DREAMT 2.2.0 (PhysioNet) ; seuls des agrégats sont publiés.
Remerciements et citations : [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md).
