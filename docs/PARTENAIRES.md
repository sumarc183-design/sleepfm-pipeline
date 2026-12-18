# Fiche partenaire

*English version: [PARTNERS.md](PARTNERS.md).*

Ce document s'adresse à un futur collaborateur : un service de sommeil, un laboratoire ou un fabricant
d'objets connectés. Il dit ce que le projet apporte, ce qu'il ne prétend pas, et ce qu'un partenariat
demanderait. Les chiffres viennent de [RESULTATS.md](RESULTATS.md) et de la
[note de synthèse J90](NOTE_SYNTHESE_J90.md), qui les détaillent avec leurs intervalles de confiance.

État au 7 décembre 2026. Projet de recherche, non commercial.

## En une phrase

Un **protocole reproductible pour adapter des modèles de fondation du sommeil à un nouveau centre**,
avec le coût de cette adaptation mesuré, et non un modèle prêt à l'emploi.

## Le problème

Les modèles de fondation du sommeil (SleepFM, OSF) sont publiés avec de bons scores, mesurés sur les
données de leurs auteurs. Un centre qui veut s'en servir ne sait pas ce qu'ils valent sur ses propres
enregistrements, ni combien de nuits annotées il lui faudrait pour les adapter.

## Ce que nous avons mesuré

| Constat | Ce que cela veut dire pour vous |
|---|---|
| Une sonde apprise sur un centre se transfère mal à un autre (κ 0,30 à 0,57 au lieu de 0,77 en stadification). | Un modèle ne marche pas tel quel chez vous : il faut l'adapter localement. |
| Sur MESA, environ **800 nuits annotées** suffisent pour retrouver, à 0,02 près, la stadification obtenue avec 1 556 nuits. Avec 400 nuits, l'écart est de 0,01 à 0,02. | Ordre de grandeur du coût d'entrée. C'est un repère descriptif mesuré sur un seul centre : le vôtre peut demander plus ou moins. |
| Une fois adaptés, SleepFM et OSF ne montrent pas de différence démontrée en stadification sur MESA (κ 0,772 et 0,766) ; sur SHHS-1, OSF est au-dessus (κ 0,798 contre 0,768, +0,030 [+0,024 ; +0,036]). | Entre les deux, OSF est l'encodeur recommandé : au-dessus sur deux cohortes sur trois (dont SHHS-1, en partie vue à son préentraînement), sans différence démontrée sur la troisième, et deux fois plus compact. Face aux outils existants (U-Sleep, YASA), comparaison en cours : une répétition exploratoire place SLEEPYLAND réappris au-dessus d'OSF. |
| SleepFM échoue pour l'apnée quand la respiration est enregistrée à basse fréquence (8 à 32 Hz). | Les capteurs comptent autant que le modèle. C'est un point clé pour un objet connecté. |
| Pour l'apnée (IAH ≥ 15), la règle apprise sur PhysioNet **échoue** sur MESA (sensibilité 56 %, spécificité 75 %). Réapprise sur MESA, elle atteint une AUC de 0,83 en validation interne. | Sur SHHS-1 (1er décembre, 1 349 nuits), la règle réapprise sur MESA **échoue** aussi (sensibilité 22 %, spécificité 96 %). L'IAH estimé n'est pas utilisable comme diagnostic. |
| Recalé dans SHHS-1 et testé sur 679 nuits réservées au test de la règle, sur 800 tirées (2 décembre), le seuil passe le critère (sensibilité 72 %, spécificité 68 %). Avec l'oxymétrie (ODI), on atteint 93 % et 92 %, contre 94 % et 90 % pour l'ODI seul. | Pour l'apnée, **aucun gain démontré des embeddings par rapport à l'oxymétrie seule**. Un seuil recalé tient dans une cohorte, pas d'un centre à l'autre. |

### Résultats par cohorte

Chiffres déjà publiés dans [RESULTATS.md](RESULTATS.md#vue-densemble-par-cohorte-3-décembre-2026),
avec leur statut : confirmation (passage unique, critère fixé avant), exploratoire ou descriptif.

**Stadification** (κ 5 classes, sonde BiGRU apprise sur la même cohorte)

| Cohorte | Nuits de test | SleepFM | OSF | Statut |
|---|---|---|---|---|
| PhysioNet 2018 | 100 | 0,664 | 0,717 | exploratoire : OSF au-dessus, +0,052 [+0,032 ; +0,073] |
| MESA | 500 | 0,772 | 0,766 | confirmation : aucune différence démontrée |
| SHHS-1 | 679 | 0,768 | 0,798 | confirmation : OSF au-dessus, +0,030 [+0,024 ; +0,036] ; nuits vues au préentraînement d'OSF, même écart sur les 91 nuits non vues |

**Apnée** (IAH ≥ 15 par nuit, OSF ; sensibilité / spécificité)

| Cohorte | Nuits | Règle | Sensibilité | Spécificité | Statut |
|---|---|---|---|---|---|
| UCDDB | 25 | règle PhysioNet | 50 % | 100 % | descriptif |
| PSG-Audio | 284 | règle PhysioNet | 73 % | 100 % | non concluant (10 nuits négatives) |
| MESA | 2 053 | règle PhysioNet | 56 % | 75 % | échoué |
| SHHS-1 | 1 349 | règle réapprise sur MESA | 22 % | 96 % | échoué |
| SHHS-1 | 679 | seuil recalé | 72 % | 68 % | réussi |
| SHHS-1 | 679 | embeddings + oxymétrie | 93 % | 92 % | réussi, sans gain sur l'oxymétrie seule (94 % / 90 %) |

## Ce que nous apportons

- **Une méthode** : plans figés avant chaque calcul, évaluations de confirmation en un seul passage,
  aucun seuil réajusté après avoir vu un résultat. Les échecs sont publiés au même titre que les succès.
- **Un pipeline** : extraction des embeddings à partir de fichiers EDF, sondes, métriques avec
  intervalles de confiance, contrôles de qualité. Il tourne sur un GPU Kaggle ou sur un PC sans GPU.
- **Des résultats sur cinq cohortes** : PhysioNet 2018, UCDDB, MESA, PSG-Audio, SHHS-1.

## Ce que nous ne prétendons pas

- **Ce n'est pas un dispositif médical.** Aucun résultat ne doit servir à un diagnostic. Un logiciel
  destiné au diagnostic relèverait du règlement (UE) 2017/745 sur les dispositifs médicaux. Aucune
  démarche n'est engagée dans ce sens.
- **Pas de validation clinique** : pas d'étude prospective, pas d'avis de comité d'éthique.
- **Pas de reproduction stricte** de l'article SleepFM : les sujets, le découpage et la sonde de
  l'article ne sont pas connus. Nous obtenons le même ordre de grandeur.
- **Pas de généralisation garantie** : les 800 nuits sont un repère mesuré sur MESA, pas une loi.

## Ce qu'un partenariat demanderait

| De votre côté | Pourquoi |
|---|---|
| Des polysomnographies annotées (stades et événements respiratoires), idéalement plusieurs centaines de nuits | Adapter les sondes et mesurer la performance chez vous |
| Un médecin du sommeil disponible pour des relectures ponctuelles | Juger les cas difficiles, notamment les hypopnées |
| Le cadre réglementaire de vos données (accord, consentement, hébergement) | Définir où tourne le calcul |

Les données n'ont pas besoin de quitter votre infrastructure : le pipeline peut tourner chez vous, et
seuls des résultats agrégés sont échangés. Depuis le 2 décembre 2026, les calculs NSRR de ce projet sont faits
en local ; pour le pilote, seuls des résultats agrégés seront partagés. Le détail
des quantités, du temps et du calcul est dans [ADAPTATION_CENTRE.md](ADAPTATION_CENTRE.md).

## Comment travailler ensemble

Chaque option commence petit et se définit par écrit avant tout calcul : un plan d'analyse figé à
l'avance, un seul passage d'évaluation, et seuls des résultats agrégés échangés.

| Option | En quoi elle consiste | Ce que vous fournissez | Ce que vous obtenez |
|---|---|---|---|
| 1. Vérification des exports | Faire tourner le pipeline sur 10 à 20 de vos enregistrements, pour vérifier que vos exports EDF, vos voies et vos annotations sont lisibles | 10 à 20 enregistrements désidentifiés, sur votre infrastructure | Un court rapport : voies utilisées, enregistrements refusés et pourquoi |
| 2. Étude de stadification | Adapter la sonde de stadification à votre centre et mesurer l'accord avec vos techniciens (rétrospectif) | Plusieurs centaines de nuits annotées, un interlocuteur, votre cadre réglementaire | L'accord (κ) avec intervalles de confiance chez vous, et le nombre de nuits qu'il a fallu |
| 3. Apnée et oxymétrie | Mesurer jusqu'où va l'oxymétrie de vos capteurs pour l'IAH ≥ 15, avant tout modèle | Des enregistrements avec SpO2 et événements respiratoires annotés | La sensibilité et la spécificité d'une règle figée sur vos données, avec un critère fixé à l'avance |

Ce qui ne change pas d'une option à l'autre : vos données restent chez vous ; nous publions les échecs
comme les succès ; aucun résultat ne vaut diagnostic ; le cadre de réutilisation du code et des
résultats (licence, auteurs, publication) est convenu par écrit avant le début de l'étude.

## Questions fréquentes

**Pourquoi pas un seul modèle prêt à l'emploi ?** Parce que nos mesures montrent qu'il ne se transfère
pas d'un centre à l'autre sans réapprentissage. Le promettre serait inexact.

**Pourquoi OSF plutôt que SleepFM ?** En stadification, OSF est au-dessus sur PhysioNet et sur SHHS-1
et sans différence démontrée sur MESA ; sa représentation est deux fois plus compacte (768 dimensions contre 1 536) et
ses sondes se transfèrent moins mal d'un centre à l'autre. Il est aussi le seul exploitable pour
l'apnée sur des enregistrements à respiration basse fréquence. Recommandation retenue le 26 novembre
2026, confirmée par le résultat SHHS-1 du 7 décembre.

**Et un objet connecté ou un téléphone ?** C'est la suite envisagée. Une étude de faisabilité
(quels capteurs, quelle qualité de signal) passe avant tout modèle. Nos résultats montrent que la SpO2
porte l'essentiel du signal de l'apnée et que la fréquence d'échantillonnage de la respiration compte.
Nos chiffres d'oxymétrie reposent sur un ODI coté par un technicien, plus fiable qu'un capteur au
poignet : ils sont un plafond pour un produit.

**Puis-je réutiliser le code ?** Pas pour l'instant sans accord écrit : le dépôt est sous « tous droits
réservés » (voir [LICENSE](../LICENSE)). Le cadre d'une collaboration reste à définir. Le code tiers
(SleepFM, OSF) est sous licence MIT, voir [DROITS_DONNEES.md](DROITS_DONNEES.md).

**Puis-je obtenir les données ?** Non. Les cohortes NSRR (MESA, SHHS) s'obtiennent directement auprès
de la NSRR, avec un accord d'utilisation. PhysioNet, UCDDB et PSG-Audio sont accessibles publiquement
sous leurs propres conditions.

**Quelle est la conclusion sur l'apnée ?** Disponible depuis le 2 décembre 2026. Les règles apprises
sur un centre ont échoué sur le suivant (PhysioNet vers MESA, MESA vers SHHS-1). Recalé dans SHHS-1, le
seuil passe le critère sur 679 nuits réservées au test de la règle (800 tirées), et l'oxymétrie seule atteint 94 % de sensibilité et
90 % de spécificité, sans gain démontré des embeddings. L'apnée passe désormais par l'oxymétrie et
l'étude de faisabilité objet connecté ; le bilan J90 (30 janvier 2027) porte sur la stadification.

## Pour aller plus loin

- [Résultats détaillés](RESULTATS.md) · [Note de synthèse J90](NOTE_SYNTHESE_J90.md)
- [Carte du modèle](MODEL_CARD.md) (en anglais : [MODEL_CARD.en.md](MODEL_CARD.en.md)) · [Feuille de route](ROADMAP.md)
- [Droits et inventaire des données](DROITS_DONNEES.md)
- [Adapter le pipeline à votre centre](ADAPTATION_CENTRE.md) : données à fournir, temps et calcul
- [Contexte](CONTEXTE.md) : besoin, acteurs existants, cadre réglementaire
- [Glossaire](GLOSSAIRE.md) : les termes techniques expliqués
