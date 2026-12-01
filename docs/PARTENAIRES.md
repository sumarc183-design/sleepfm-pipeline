# Fiche partenaire

*English version: [PARTNERS.md](PARTNERS.md).*

Ce document s'adresse à un futur collaborateur : un service de sommeil, un laboratoire ou un fabricant
d'objets connectés. Il dit ce que le projet apporte, ce qu'il ne prétend pas, et ce qu'un partenariat
demanderait. Les chiffres viennent de [RESULTATS.md](RESULTATS.md) et de la
[note de synthèse J90](NOTE_SYNTHESE_J90.md), qui les détaillent avec leurs intervalles de confiance.

État au 27 novembre 2026. Projet de recherche, non commercial.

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
| Une fois adaptés, SleepFM et OSF ne montrent pas de différence démontrée en stadification (κ 0,772 et 0,766). | Le choix de l'encodeur peut se faire sur d'autres critères : licence, canaux disponibles, coût de calcul. |
| SleepFM échoue pour l'apnée quand la respiration est enregistrée à basse fréquence (8 à 32 Hz). | Les capteurs comptent autant que le modèle. C'est un point clé pour un objet connecté. |
| Pour l'apnée (IAH ≥ 15), la règle apprise sur PhysioNet **échoue** sur MESA (sensibilité 56 %, spécificité 75 %). Réapprise sur MESA, elle atteint une AUC de 0,83 en validation interne. | Sur SHHS-1 (1er décembre, 1 349 nuits), la règle réapprise sur MESA **échoue** aussi (sensibilité 22 %, spécificité 96 %). L'IAH estimé n'est pas utilisable comme diagnostic. |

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
seuls des résultats agrégés sont échangés. C'est déjà la règle appliquée aux données NSRR. Le détail
des quantités, du temps et du calcul est dans [ADAPTATION_CENTRE.md](ADAPTATION_CENTRE.md).

## Questions fréquentes

**Pourquoi pas un seul modèle prêt à l'emploi ?** Parce que nos mesures montrent qu'il ne se transfère
pas d'un centre à l'autre sans réapprentissage. Le promettre serait inexact.

**Pourquoi OSF plutôt que SleepFM ?** Les deux se valent en stadification une fois adaptés, mais seul
OSF reste exploitable pour l'apnée sur des enregistrements à respiration basse fréquence. C'est la
recommandation retenue avec le tuteur le 26 novembre 2026.

**Et un objet connecté ou un téléphone ?** C'est la suite envisagée. Une étude de faisabilité
(quels capteurs, quelle qualité de signal) passe avant tout modèle. Nos résultats indiquent déjà que
la fréquence d'échantillonnage de la respiration et la présence de la SpO2 pèsent lourd.

**Puis-je réutiliser le code ?** Pas pour l'instant sans accord écrit : le dépôt est sous « tous droits
réservés » (voir [LICENSE](../LICENSE)). Le cadre d'une collaboration reste à définir. Le code tiers
(SleepFM, OSF) est sous licence MIT, voir [DROITS_DONNEES.md](DROITS_DONNEES.md).

**Puis-je obtenir les données ?** Non. Les cohortes NSRR (MESA, SHHS) s'obtiennent directement auprès
de la NSRR, avec un accord d'utilisation. PhysioNet, UCDDB et PSG-Audio sont accessibles publiquement
sous leurs propres conditions.

**Quand aurez-vous la conclusion sur l'apnée ?** La confirmation sur SHHS-1 est terminée : elle a
échoué le 1er décembre 2026. Une nouvelle étude, distincte, recale le seuil dans SHHS-1 et mesure ce que
les embeddings apportent au-delà de l'oxymétrie. Elle sera jugée sur 800 nuits jamais vues, avant le
bilan J90 du 30 janvier 2027. Son verdict sera publié quel qu'il soit.

## Pour aller plus loin

- [Résultats détaillés](RESULTATS.md) · [Note de synthèse J90](NOTE_SYNTHESE_J90.md)
- [Carte du modèle](MODEL_CARD.md) · [Feuille de route](ROADMAP.md)
- [Droits et inventaire des données](DROITS_DONNEES.md)
- [Adapter le pipeline à votre centre](ADAPTATION_CENTRE.md) : données à fournir, temps et calcul
- [Contexte](CONTEXTE.md) : besoin, acteurs existants, cadre réglementaire
- [Glossaire](GLOSSAIRE.md) : les termes techniques expliqués
