# Note de synthèse SleepFM — J90 (30 janvier 2027)

**Résultats J90 achevés en avance.** L'échéance J90 reste le 30 janvier 2027 ; le dernier calcul
prévu pour J90 (stadification SHHS-1) s'est terminé le 7 décembre 2026. **Version de la note :
9 décembre 2026**, publiée dans la version 1.0.0 du 10 décembre 2026 (squelette du 25 novembre). Les chiffres sont ceux publiés
dans [RESULTATS.md](RESULTATS.md). Un échec y figure comme les succès. L'étude de faisabilité objet
connecté n'entre pas dans cette note : elle ira dans une version 1.1 (section 7). **Ajout du 24 décembre 2026** :
comparaison aux outils existants et capteur porté (section 8). **Ajout du 29 décembre 2026** : recalage de l'oxymètre
par centre et stades sans EEG (section 9). Résumé d'une page en
anglais : [SUMMARY_J90.en.md](SUMMARY_J90.en.md).

## 1. Question

Un modèle de fondation du sommeil, dont l'encodeur reste gelé (ni réentraînement ni ajustement fin)
et sur lequel on apprend seulement des sondes légères pour chaque cohorte, permet-il, sur des
polysomnographies d'autres centres, de stadifier le sommeil et de repérer l'apnée du sommeil
(IAH ≥ 15) ? Et SleepFM est-il le meilleur choix face à OSF, un modèle concurrent ?

- **J30, reproduction** : SleepFM sur PhysioNet 2018, comparé à l'article.
- **J60, comparaison** : SleepFM contre OSF, sur PhysioNet 2018 puis sur MESA.
- **J90, différenciation** : l'apnée, la tâche retenue avec le tuteur le 12 novembre. Depuis le verdict
  du 2 décembre (aucun gain démontré des embeddings sur l'oxymétrie), J90 porte sur la stadification, comparée sur trois
  cohortes : PhysioNet 2018, MESA et SHHS-1.

## 2. Données

| Cohorte | Nuits | Rôle | Statut |
|---|---|---|---|
| PhysioNet 2018 (500 sujets) | 400 apprentissage, 100 test | Reproduction, sondes, règles figées | Fait |
| PhysioNet 2018 (494 sujets jamais ouverts) | 494 | Confirmation de la stadification | Fait (9 nov.) |
| UCDDB (Dublin) | 25 | Contrôle externe de l'IAH, descriptif | Fait (13 nov.) |
| MESA (NSRR) | 2 056 | Confirmation de l'IAH, puis apprentissage de la règle réapprise ; stadification | IAH fait (24 nov.) ; stadification faite (26 nov.) |
| SHHS-1 (NSRR) | 1 600 tirées au sort sur 5 793 | Confirmation de la règle réapprise | Fait (1er déc.), 1 349 évaluées ; 251 exclues (250 refusées pour qualité du signal), jamais remplacées |
| SHHS-1 (NSRR), stadification | 1 350 apprentissage (échantillon de 1 600), 679 test (échantillon de 800) | Comparaison SleepFM / OSF, transfert des sondes MESA | Fait (passage unique du 3 au 7 déc.) : OSF au-dessus ; nuits vues au préentraînement d'OSF (externe exposé) |
| PSG-Audio (ScienceDB) | 287 | Contrôle externe de l'IAH | Fait (26 nov.), 284 évaluées, 3 exclues |

Les données NSRR ne sont jamais republiées. Seuls les résultats agrégés sont publics, comme le permet
l'accord NSRR (relu le 9 décembre 2026) ; remerciements et références exigés :
[ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md).

## 3. Méthode commune

- Embeddings figés, sans réentraînement des modèles de fondation : sondes linéaires ou BiGRU par-dessus.
- Ce n'est pas une prédiction zéro-shot : les sondes sont apprises sur des nuits annotées de chaque
  cohorte.
- Chaque analyse confirmatoire présentée ici a un plan écrit et validé **avant** le calcul, dans `docs/plans/`, avec leur empreinte.
- Cohortes de confirmation évaluées **en un seul passage**, avec un marqueur qui interdit un
  second passage. Aucun seuil n'est réajusté après avoir vu un résultat.
- Critère pour l'IAH ≥ 15 : bornes basses des IC 95 % de la sensibilité et de la spécificité
  au-dessus de 60 %. Il faut au moins 80 nuits par classe, sinon le verdict est « non concluant ».

## 4. Résultats

### 4.1 Reproduction (J30, atteint le 9 novembre)

- PhysioNet 2018, 100 nuits de test : κ 0,599 [0,570 ; 0,627] avec la logistique pondérée
  (baseline officielle), et 0,664 [0,634 ; 0,694] avec le BiGRU.
- Même ordre de grandeur que l'article : ROC-AUC 0,921, AUPRC 0,750, F1 0,686, contre 0,924 / 0,759 /
  0,700. Une reproduction stricte n'est pas démontrée (sujets, découpage et sonde de l'article
  inconnus).
- **Confirmation sur 494 sujets jamais ouverts** (passage unique) : κ 0,672 contre 0,578, gain du
  BiGRU +0,094 [+0,086 ; +0,103].

### 4.2 Comparaison SleepFM / OSF (J60)

- **PhysioNet 2018** (critère fixé avant) : OSF au-dessus, κ 0,717 contre 0,664 avec le BiGRU, écart
  +0,052 [+0,032 ; +0,073], alors que 4 des 12 canaux d'OSF y manquent.
- **MESA** (passage unique, 500 nuits de test, sondes apprises sur MESA) : κ 0,772 pour SleepFM contre
  0,766 pour OSF avec le BiGRU, écart −0,005 [−0,014 ; +0,003] : **aucune différence démontrée**.
  L'avantage d'OSF sur PhysioNet ne se confirme pas. Les sondes apprises sur PhysioNet se transfèrent
  mal à MESA (κ 0,30 pour SleepFM, 0,57 pour OSF avec le BiGRU) : il faut les réapprendre par centre.
- **SHHS-1** (passage unique du 3 au 7 décembre,
  [plan](plans/Plan%20stadification%20SleepFM%20OSF%20SHHS-1%2003-12.md)) : sondes apprises sur
  1 350 nuits, testées sur 679 nuits : κ 0,768 pour SleepFM contre 0,798 pour OSF avec le BiGRU, écart
  +0,030 [+0,024 ; +0,036] : **OSF au-dessus**. OSF est aussi au-dessus en F1 macro (0,777 contre 0,740),
  surtout sur N1 et REM, et dans toutes les classes d'IAH.
  - **Exposition** : 588 des 679 nuits de test ont servi au préentraînement auto-supervisé d'OSF
    (constat du 7 décembre, consigné dans le plan avant le résultat). Le résultat est donc « externe
    exposé » pour OSF ; MESA reste la comparaison externe indépendante pour les deux modèles. Sur les
    91 nuits qu'OSF n'a jamais vues, l'écart est le même (+0,029 [+0,008 ; +0,049], lecture
    exploratoire) : l'exposition ne semble pas l'expliquer.
  - **Transfert** : les sondes BiGRU apprises sur MESA retrouvent exactement leur κ MESA, mais perdent
    0,395 de κ sur SHHS-1 avec SleepFM et 0,060 avec OSF : **non transférables** au seuil de 0,02 fixé
    avant (lecture descriptive). La sonde se réapprend sur chaque centre, quel que soit le modèle ;
    celles d'OSF se dégradent beaucoup moins.

### 4.3 Apnée du sommeil (J90)

**Sur PhysioNet 2018 (exploratoire)**

- Fenêtres respiratoires : AP 0,661 pour OSF contre 0,593 pour SleepFM, écart +0,068 [+0,023 ; +0,116]
  (sensible au tirage des nuits de validation : IC exclut 0 sur 4 tirages sur 5).
  Les hypopnées concentrent les fenêtres manquées.
- IAH ≥ 15 par nuit (100 nuits de test) : SleepFM 83 % de sensibilité et 74 % de spécificité ; OSF
  69 % et 83 %. AUC 0,81 contre 0,84, sans différence établie.

**Robustesse** : la respiration enregistrée à basse fréquence (8 à 32 Hz) éteint SleepFM pour
l'apnée, alors que la perte d'EEG pèse peu. Décision du tuteur (18 novembre) : sur NSRR et
PSG-Audio, seul OSF est jugé.

**Cohortes externes**

| Cohorte | Nuits | OSF : sensibilité / spécificité | AUC | Verdict |
|---|---|---|---|---|
| UCDDB | 25 | 50 % / 100 % | 0,88 | Descriptif |
| MESA, règle PhysioNet | 2 053 | 56 % [54 ; 59] / 75 % [72 ; 79] | 0,72 | **Échoué** |
| SHHS-1, règle réapprise sur MESA | 1 349 (465 positives) | 22 % [17 ; 25] / 96 % [94 ; 97] | 0,75 | **Échoué** |
| SHHS-1, seuil recalé dans SHHS-1 (nuits jamais vues ; 800 tirées) | 679 (248 positives) | 72 % [66 ; 77] / 68 % [64 ; 72] | 0,75 | Réussi (validation interne à SHHS-1) |
| SHHS-1, embeddings et ODI (mêmes nuits) | 679 | 93 % [90 ; 96] / 92 % [89 ; 94] | 0,98 | Réussi, sans gain sur l'ODI seul |
| PSG-Audio | 284 (274 positives) | 73 % [68 ; 78] / 100 % [69 ; 100] sur 10 nuits | 0,93 | Non concluant (10 négatives) |

- OSF classe les nuits mieux que le hasard, mais **sous-estime l'IAH** sur UCDDB, MESA et PSG-Audio.
- La définition de la référence pèse lourd : sur MESA, 1 377 nuits positives selon la référence du
  plan, contre 998 avec l'IAH officiel à 3 % (`ahi_a0h3`).
- **Règle réapprise sur MESA** (validation croisée, cohorte d'apprentissage) : 84 % de sensibilité et
  67 % de spécificité contre `ahi_a0h3`, AUC 0,83. L'oxymétrie seule (ODI) atteint 0,98, en partie
  par construction, alors qu'OSF ne reçoit pas la SpO2.
- **Sur SHHS-1**, la règle réapprise échoue : son seuil, calé sur MESA, laisse passer près de 4 nuits
  positives sur 5. Son AUC (0,75) égale celle de l'âge, du sexe et de l'IMC seuls (0,75, écart
  [−0,04 ; +0,03]), loin de l'ODI (0,98).
- **Seuil recalé et ODI** (2 décembre, 679 nuits SHHS-1 jamais vues sur 800 tirées) : recalé dans SHHS-1, le seuil
  passe le critère ; l'échec venait surtout du seuil. Avec l'ODI, la règle atteint 93 % et 92 %, mais
  l'ODI seul donne 94 % et 90 % : écart de la moyenne +0,004 [−0,007 ; +0,014], **aucun
  gain démontré des embeddings sur l'oxymétrie**.

**Hypopnées** : relecture à l'aveugle de 40 fenêtres PhysioNet par un médecin (25 novembre),
descriptive.

| Groupe | Fenêtres | Hypopnée nette (critères AASM) | Signal de mauvaise qualité |
|---|---|---|---|
| Hypopnées manquées par OSF | 20 | 3 | 9 |
| Hypopnées détectées par OSF | 10 | 1 | 8 |
| Fausses alertes d'OSF | 10 | 1 (événement vu) | 7 |

- La plupart des réponses sont « incertain ». La relecture ne dit pas si les hypopnées manquées sont
  de vraies hypopnées. Elle montre surtout que le signal respiratoire de ces fenêtres est souvent
  difficile à lire, y compris pour un médecin.
- Le tirage des fenêtres ne peut pas être vérifié par empreinte (page antérieure au 19 novembre).

## 5. Limites

- Une seule graine pour les sondes respiratoires, mais ce sont des logistiques, dont l'apprentissage
  ne dépend pas de la graine. La sensibilité au choix des nuits de calibration est déjà décrite :
  stabilité des seuils, 12 novembre. Selon les 40 nuits de validation tirées (5 tirages, 26 novembre),
  l'écart d'AP reste en faveur d'OSF (+0,042 à +0,070), mais son IC n'exclut 0 que sur 4 tirages :
  conclusion **sensible à la partition**. Le seuil d'OSF bouge aussi d'une machine à l'autre
  (0,764 sur le Mac, 0,804 sur le PC), alors que l'AP ne bouge pas.
- Définitions des hypopnées différentes selon les cohortes (3 % ou 4 % de désaturation,
  micro-réveils).
- OSF n'utilise pas la SpO2, qui porte une grande partie du signal de l'apnée.
- Calcul sur Kaggle et sur CPU local : les embeddings Kaggle sont vérifiés identiques au calcul local
  sur MESA.

## 6. Conclusions

- Stadification : SleepFM reproduit l'ordre de grandeur de l'article. OSF fait mieux sur PhysioNet
  2018 et sur SHHS-1 (écart +0,030 [+0,024 ; +0,036]) ; sur MESA, aucune différence n'est démontrée
  (κ 0,772 pour SleepFM, 0,766 pour OSF, écart −0,005 [−0,014 ; +0,003]).
- **Stadification sur SHHS-1 : OSF au-dessus.** Conséquence fixée avant le calcul pour cette issue : OSF,
  au-dessus sur deux cohortes sur trois et sans différence démontrée sur MESA, devient la
  représentation recommandée (768 dimensions contre 1 536), SleepFM reste décrit. Réserve : SHHS-1 a
  servi au préentraînement d'OSF, mais l'écart est le même sur les nuits qu'il n'a jamais vues.
- Apnée : SleepFM n'est pas utilisable sur les enregistrements à respiration basse fréquence. OSF
  ne passe pas le critère sur MESA avec la règle PhysioNet, ni sur SHHS-1 avec la règle réapprise sur
  MESA (1er décembre). Ses embeddings ne classent pas mieux les nuits que la démographie seule. Un seuil
  recalé dans la cohorte passe le critère (validation interne à SHHS-1, 2 décembre), mais pas de transfert
  démontré d'un centre à l'autre.
- **Recommandation** (orientation du 26 novembre, confirmée par SHHS-1 le 7 décembre) : OSF comme
  modèle unique. En stadification, il est au-dessus de SleepFM sur deux cohortes sur trois, sans
  différence démontrée sur MESA, et il est le seul exploitable pour l'apnée. Deux conditions :
  - réapprendre la sonde sur chaque centre, avec de l'ordre de **800 nuits annotées**. C'est un repère
    descriptif mesuré sur MESA : la plus petite taille testée qui retrouve le κ obtenu avec 1 556 nuits
    à 0,02 près, sur un seul tirage ; avec 400 nuits, on en est à 0,01–0,02 (courbe d'apprentissage du
    27 novembre). Un autre centre (autres capteurs, autre population) peut demander plus ou moins ;
  - ne pas utiliser l'IAH estimé par OSF comme diagnostic : aucune règle n'a été confirmée hors de sa
    cohorte d'apprentissage.
- **Apnée : l'oxymétrie est la piste** (décision du tuteur, 2 décembre). Sur 679 nuits SHHS-1 jamais
  vues, l'apport des embeddings au-delà de l'ODI n'est pas démontré. La suite passe par l'étude de
  faisabilité objet connecté (SpO2 d'une montre), avant tout nouveau modèle. Le résultat de l'ODI est
  optimiste pour un produit : il est coté par un technicien et entre en partie dans la définition de
  l'IAH de référence.
- **J90 se concentre sur la stadification** (décision du tuteur, 2 décembre) : aucune nouvelle règle
  d'apnée n'est cherchée sur les embeddings.

## 7. Suite : étude de faisabilité objet connecté (version 1.1)

Question : l'ODI garde-t-il ses performances quand la SpO2 vient d'une bague ou d'une montre ?
[Plan](plans/Plan%20%C3%A9tude%20de%20faisabilit%C3%A9%20objet%20connect%C3%A9%20apn%C3%A9e%2007-12.md)
validé le 7 décembre, paramètres figés et commités le 8, avant toute lecture de nuit. Calendrier en
vigueur : calcul autorisé dès décembre (décision du 7 décembre, rappelée en tête du plan), la note J90
restant prioritaire ; la règle initiale « aucun calcul avant J90 » est levée.

- **Phase A** : la SpO2 de la polysomnographie est dégradée selon les erreurs publiées des capteurs
  (bague : erreur 2 %, 4 % de la nuit perdue ; montre, critère principal : erreur 3,5 %, 32 % de la nuit
  perdue), puis un ODI automatique est comparé à l'IAH ≥ 15. Seuil appris sur 400 nuits SHHS-1, verdict
  sur 679 nuits SHHS-1, confirmation sur 500 nuits MESA, même critère que le reste du projet.
- **Statut des nuits** : les nuits SHHS-1 de test sont celles du passage ODI du 2 décembre (la phase A
  mesure la perte par rapport à ce passage) ; les nuits MESA ont servi aux analyses d'apnée du
  24 novembre (volet MESA lu comme un transfert exploratoire).
- **Réserve écrite avant le calcul** : sur une nuit synthétique sans désaturation, l'erreur supposée de
  la montre crée à elle seule un ODI d'environ 30 par heure. Un échec se lira « échec sous cette
  hypothèse d'erreur », avec une analyse de sensibilité (erreur lente de 0 à 2 %).
- **Scénario C** : accéléromètre au poignet, sans SpO2, à la manière de la fonction d'Apple, mesuré sur
  DREAMT (100 patients) ; description seulement.
- **Phase B** : aucune base publique n'associe la SpO2 d'une montre grand public à une polysomnographie
  de la même nuit. Elle attend un partenaire ou des données demandées à des auteurs.

## 8. Face aux outils existants et avec un capteur porté (23 et 24 décembre 2026)

Ajout du 24 décembre 2026, après la version 1.2.0. Chaque test a son plan gelé avant le calcul et un seul passage ;
chiffres et intervalles dans [RESULTATS.md](RESULTATS.md).

- **Stadification, deux centres jamais lus** (Athènes, PSG-Audio, 100 nuits de test ; La Haye, HMC, 151 nuits) : OSF
  adapté avec 100 nuits du centre bat U-Sleep, SLEEPYLAND et YASA tels quels (κ 0,515 contre 0,328 au mieux à
  Athènes ; 0,726 contre 0,688 à La Haye). Mais SLEEPYLAND réappris sur les mêmes nuits fait mieux qu'OSF (−0,036 et
  −0,051). Conséquence fixée d'avance : **la valeur est dans l'adaptation locale, pas dans OSF.**
- **Poignet sans oxymétrie** (DREAMT, 80 nuits) : le pouls optique lu par PaPaGei fait moins bien que l'accéléromètre
  (AUC 0,547 contre 0,766). Le poignet sans oxymétrie s'arrête là.
- **Montre actimètre et oxymètre de doigt** (MESA, 447 nuits, même nuit que la polysomnographie) : aucun gain démontré
  de la montre sur l'oxymètre (écart de κ des classes de sévérité +0,007 [−0,009 ; 0,024]) ; elle compte l'éveil calme comme du
  sommeil.
- **ODI appris** : une échelle apprise une fois sur 399 nuits SHHS-1 classe la sévérité mieux que l'ODI brut des
  oxymètres sur 499 nuits MESA (κ 0,842 contre 0,787, +0,056 [0,034 ; 0,077]). Appliquée telle quelle à Athènes
  (212 nuits), aucun gain démontré (+0,024 [−0,011 ; 0,059]) ; Dublin (25 nuits) va dans le même sens, sans conclure.

**Conclusion pour J90.** Le seul avantage net mesuré face à l'existant est le recalage local : pour la stadification
(sonde réapprise par centre) comme pour l'apnée (échelle de l'ODI apprise sur des nuits notées). Le modèle de
fondation seul n'en apporte pas. Pour l'apnée sur objet porté, l'oxymètre seul avec une échelle apprise est la voie
retenue ; la validation sur un vrai capteur grand public (phase B) attend toujours des enregistrements.

## 9. Recalage de l'oxymètre par centre et stades sans EEG (24 au 28 décembre 2026)

Ajout du 29 décembre 2026. Même règle : plan gelé avec son code avant le calcul, un seul passage ; chiffres et
intervalles dans [RESULTATS.md](RESULTATS.md).

- **ODI recalé par centre** (Athènes, 212 nuits) : réapprendre l'échelle sur 50 nuits notées du centre porte le κ des
  classes de sévérité de 0,386 (échelle SHHS-1 telle quelle) à 0,599, +0,214 [0,079 ; 0,323] ; le gain apparaît dès
  10 nuits (+0,135 [0,025 ; 0,225]). Résultat d'un seul centre, sans garantie ailleurs.
- **Oxymètre grand public simulé** (MESA, 499 nuits, SpO2 lissée sur 16 s et arrondie) : non concluant, une perte de
  plus de 0,05 de κ n'est pas exclue (−0,054 [−0,078 ; −0,030]). Le signal reste simulé à partir d'un oxymètre
  médical.
- **Stades sans EEG, polygraphie** (Athènes, 100 nuits de test ; ECG, sangles et débit) : la durée de sommeil estimée
  se trompe de 11,3 min en moyenne, contre 23,3 min pour le temps d'enregistrement qu'utilisent les polygraphes,
  −12,0 min [−15,0 ; −8,6]. Plus juste, mais sous la marge de 15 min fixée d'avance. L'IAH divisé par ce sommeil
  estimé tombe dans la bonne classe pour 97 % des nuits, contre 95 % (descriptif).
- **Stades à l'ECG seul** (La Haye, 151 nuits) : 52,9 min d'erreur contre 78,4 min pour le temps d'enregistrement,
  −25,5 min [−38,2 ; −10,1] : nettement plus juste, lecture fixée d'avance ; le bas de l'intervalle reste sous la
  marge.
- **Les stades fins se dégradent sans EEG** : κ 0,334 en polygraphie et 0,083 à l'ECG seul à Athènes, contre 0,515
  avec la polysomnographie complète ; 0,317 contre 0,726 à La Haye.
- **MESA** (300 nuits, polygraphie et ECG seul) : représentations en calcul le 29 décembre, plan à geler ensuite.

**Lecture.** Avec moins de voies qu'une polysomnographie, deux usages ressortent : estimer la durée de sommeil mieux
que le temps d'enregistrement, et recaler l'échelle de l'oxymètre sur les nuits d'un centre. Les stades fins, eux,
demandent l'EEG. Les voies retirées l'ont été sur des polysomnographies : un vrai polygraphe porté reste à mesurer.
