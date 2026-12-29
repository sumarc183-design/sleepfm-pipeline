# SleepFM — ce qui est vendable, face à l'existant

23 décembre 2026, mis à jour le 24 et le 29 · Document de travail interne · Chiffres tirés de nos passages uniques et des documents publiés
des fabricants. Aucun chiffre n'a été arrangé ; les résultats défavorables sont gardés.

## En bref

- **Stadification d'une polysomnographie.** Sur 100 nuits d'Athènes jamais lues, notre méthode adaptée au centre bat
  nettement les outils libres tels quels (κ 0,51 contre 0,33 au mieux), dès 10 nuits annotées. Mais un outil libre
  réappris sur les mêmes nuits fait aussi bien ou mieux : ce qui se vend, c'est l'adaptation mesurée au centre, pas
  notre modèle. La Haye (151 nuits) donne la même lecture, avec un écart plus petit (κ 0,73 contre 0,69).
- **Apnée sur un objet porté.** Au poignet, aucun avantage démontré aujourd'hui. Les montres du commerce publient, pour un IAH ≥ 15,
  une sensibilité de 66 % pour une spécificité de 98,5 % (Apple) et de 83 % pour 88 % (Samsung). Sur un vrai bracelet
  (DREAMT), notre meilleur score à l'accéléromètre est une AUC de 0,76 ; le pouls optique, lu par PaPaGei, fait moins
  bien (AUC 0,55). Sans oxymétrie, le poignet s'arrête là. Avec un oxymètre de doigt (MESA, 447 nuits), la montre
  actimètre portée la même nuit n'apporte aucun gain démontré.
- **Premier avantage mesuré : l'échelle apprise de l'ODI.** Apprise une fois sur SHHS-1, elle classe la sévérité de
  l'apnée mieux que l'ODI brut des oxymètres sur MESA, une autre cohorte (κ 0,84 contre 0,79, +0,056 [0,034 ; 0,077],
  sensibilité 79 % contre 69 %), mesure principale d'un plan gelé. Elle ne se transporte pas telle quelle à un hôpital
  d'Athènes (aucun gain démontré) : elle se recale dans chaque centre, comme la stadification.
- **Deuxième avantage mesuré : le recalage de l'oxymètre par centre.** À Athènes, l'échelle réapprise sur 50 nuits
  notées du centre porte le κ des classes de sévérité de 0,39 à 0,60 (+0,21 [0,08 ; 0,32]), avec un gain dès 10 nuits.
- **Pour les polygraphes, la durée de sommeil.** Sans EEG, nos stades estiment la durée de sommeil mieux que le temps
  d'enregistrement qu'utilisent les polygraphes : 11 min d'erreur contre 23 à Athènes (gain sous la marge de 15 min
  fixée d'avance), 53 contre 78 à La Haye à l'ECG seul (gain net). Les stades fins, eux, demandent l'EEG.
- **Ce qui nous distingue déjà**, et qui se mesure : calcul sur un simple PC sans carte graphique, adaptation à un
  nouveau centre avec un coût mesuré, méthode indépendante du capteur et du logiciel du centre, protocole gelé avant
  chaque calcul, résultats négatifs publiés.

## 1. Stadification : un audit et une adaptation par centre

**L'existant.** Les logiciels d'analyse des polysomnographies intègrent déjà une stadification automatique, par
exemple DOMINO-AI (SOMNOmedics) et EnsoSleep (EnsoData, autorisé par la FDA en 2017 puis en 2021, avec vérification
obligatoire par un clinicien). En accès libre, YASA et SLEEPYLAND (U-Sleep) font la même tâche.

**Ce qu'on a mesuré.**

| Mesure | Résultat | Source |
|---|---|---|
| OSF face à SleepFM, MESA | κ 0,766 contre 0,772, aucune différence | passage unique du 26 nov. |
| OSF face à SleepFM, SHHS-1 | OSF au-dessus de 0,030 [0,024 ; 0,036] | passage unique du 7 déc. |
| Outil existant adapté au centre, 50 nuits annotées (PhysioNet, Copenhague) | SLEEPYLAND réappris fait mieux qu'OSF, d'environ 0,04 à 0,05 de κ | réglage du 22 déc. |
| Temps de calcul par nuit, PC sans carte graphique | OSF 71 s ; YASA 17 s ; SLEEPYLAND 419 s | mesure du 22 déc. |
| Athènes (PSG-Audio), 100 nuits de test jamais lues : OSF adapté avec 100 nuits face aux outils tels quels | κ 0,51 contre 0,33 (U-Sleep), 0,32 (ensemble SLEEPYLAND), 0,24 (YASA) ; écart +0,19 [0,14 ; 0,23] face au meilleur ; au-dessus dès 10 nuits annotées | passage unique du 23 déc. |
| Athènes, mêmes outils réappris sur les mêmes 100 nuits | SLEEPYLAND réappris au-dessus d'OSF de 0,04 [0,01 ; 0,06] ; YASA réappris à égalité | passage unique du 23 déc. |
| La Haye (HMC), 151 nuits en trois plis : OSF adapté avec 100 nuits face aux outils tels quels | κ 0,73 contre 0,69 (ensemble SLEEPYLAND), 0,69 (U-Sleep), 0,65 (YASA) ; écart +0,04 [0,02 ; 0,06] face au meilleur ; au-dessus dès 25 nuits | passage unique du 23 déc. |
| La Haye, mêmes outils réappris | SLEEPYLAND réappris au-dessus d'OSF de 0,05 [0,04 ; 0,07] ; OSF au-dessus de YASA réappris | passage unique du 23 déc. |

**Ce que cela veut dire pour une offre.** Le modèle seul n'est pas un avantage : dans les deux centres, un outil libre
adapté au centre fait au moins aussi bien. Conséquence fixée d'avance par le plan : la valeur est dans l'adaptation
locale, et le produit peut être plus simple et moins coûteux, en s'appuyant sur l'outil qui marche le mieux. La valeur vendable est la **méthode** : mesurer, sur les données d'un centre et avant tout
déploiement, quel outil marche, combien de nuits annotées il faut pour l'adapter, et à quel coût de calcul. Elle reste
vraie quel que soit l'outil retenu. C'est l'offre du [plan produit](PLAN_PRODUIT_PARTENARIATS_2026-11-30.md), avec un
coût complet indicatif de 5 280 € par pilote (hypothèses internes, sans devis).

## 2. Apnée sur objet porté : un avantage pour l'oxymètre seul, pas encore pour le poignet

| | Capteur | Référence | Sensibilité | Spécificité |
|---|---|---|---|---|
| Apple, notification d'apnée (FDA K240929, 1 499 personnes) | accéléromètre de la montre | polygraphie Nox T3s | 66 % | 98,5 % |
| Samsung (FDA DEN230041, 620 personnes) | pouls optique et oxymétrie de la montre | polysomnographie | 83 % | 88 % |
| Nous, montre simulée (SpO2 dégradée), SHHS-1 | simulation | polysomnographie | 85 % | 66 % |
| Nous, vrai bracelet, accéléromètre, DREAMT (80 nuits) | Empatica E4 | polysomnographie | 62 % | 59 % (AUC 0,76) |
| Nous, vrai bracelet, pouls optique lu par PaPaGei, DREAMT (80 nuits) | Empatica E4 | polysomnographie | 54 % | 49 % (AUC 0,55) |
| Nous, oxymètre de doigt seul, ODI brut, MESA (447 nuits) | oxymètre de la polysomnographie | polysomnographie | 70 % | 97 % |
| Nous, oxymètre de doigt + montre actimètre, appris, MESA (447 nuits) | oxymètre + Actiwatch Spectrum | polysomnographie | 87 % | 91 % |
| Nous, oxymètre de doigt, ODI brut, MESA (499 nuits) | oxymètre de la polysomnographie | polysomnographie | 69 % | 98 % |
| Nous, oxymètre de doigt, ODI appris sur SHHS-1, MESA (499 nuits) | oxymètre de la polysomnographie | polysomnographie | 79 % | 95 % |
| Nous, oxymètre de doigt, ODI appris sur SHHS-1, Athènes (212 nuits) | oxymètre de la polysomnographie | polysomnographie | 75 % | 90 % |

Ces chiffres viennent de patients, de capteurs et de références différents : ils situent nos résultats, ils ne les
comparent pas. Nos résultats au poignet restent loin des montres du commerce, qui disposent de capteurs et de données
que nous n'avons pas.

**Le pouls optique n'apporte rien ici.** L'encodeur préentraîné PaPaGei (5,8 millions de paramètres, 7 s de calcul
par nuit sur ce PC), lu sur le pouls optique du même bracelet, fait moins bien que la règle simple de l'accéléromètre :
écart d'AUC −0,22 [−0,39 ; −0,05], mesure principale fixée dans le
[plan gelé du 23 décembre](plans/Plan%20pouls%20optique%20PaPaGei%20DREAMT%2023-12.md). Pour les stades de sommeil
non plus (κ 0,09 contre 0,30 pour l'accéléromètre). Essai exploratoire, 80 nuits déjà lues.

**Aucun gain démontré de la montre sur MESA.** Sur MESA, une montre actimètre et un oxymètre de doigt portés la même nuit
que la polysomnographie : avec la montre, l'accord des classes de sévérité ne change pas (écart de κ +0,007
[−0,009 ; 0,024], mesure principale du [plan gelé du 24 décembre](plans/Plan%20montre%20et%20oxym%C3%A8tre%20MESA%2024-12.md)).
La montre compte l'éveil calme comme du sommeil (450 min contre 361).

**L'échelle apprise de l'ODI : un gain net d'une cohorte à l'autre, pas encore d'un pays à l'autre.** Un oxymètre
compte des désaturations ; lu tel quel, cet ODI sous-estime l'IAH et rate une nuit sur trois au-dessus de 15. Apprise
une fois sur 399 nuits SHHS-1 et appliquée telle quelle à 499 nuits MESA, avec un autre oxymètre, l'échelle apprise
classe mieux la sévérité : écart de κ +0,056 [0,034 ; 0,077], mesure principale du
[plan gelé du 24 décembre](plans/Plan%20ODI%20appris%20contre%20ODI%20brut%20SHHS-1%20MESA%2024-12.md) ; 70 % des nuits
sévères bien classées contre 44 %. À Athènes (212 nuits), même échelle, aucun gain démontré (+0,024 [−0,011 ; 0,059],
[plan](plans/Plan%20ODI%20appris%20Ath%C3%A8nes%20Dublin%2024-12.md)) : l'IAH de ce centre y est bien plus haut que l'ODI,
et l'échelle de SHHS-1 n'en corrige qu'une partie. Sur ces mêmes nuits, l'oxymètre seul classe toutefois la sévérité
au moins aussi bien qu'OSF sur toute la polysomnographie (κ 0,36 à 0,39 contre 0,30, descriptif).

**Où un avantage reste possible, et comment le vérifier.**
1. **L'oxymétrie d'un vrai capteur**, au doigt ou au bras ([phase B](plans/Plan%20phase%20B%20capteur%20r%C3%A9el%20apn%C3%A9e%2011-12.md),
   protocole figé le 17 décembre) : c'est le signal qui sépare le mieux les patients (indice de désaturation, AUC 0,98
   sur SHHS-1). Il faut les nuits d'une équipe partenaire.
2. **Une échelle d'ODI recalée par centre**, sur quelques dizaines de nuits notées : c'est la même offre d'adaptation
   locale que pour la stadification, appliquée à l'oxymètre seul, moins cher qu'une polysomnographie. Mesuré depuis à
   Athènes ([plan gelé du 24 décembre](plans/Plan%20ODI%20recal%C3%A9%20par%20centre%20et%20oxym%C3%A8tre%20grand%20public%2024-12.md)) :
   50 nuits notées du centre portent le κ de 0,386 à 0,599, +0,214 [0,079 ; 0,323], gain dès 10 nuits. Un seul centre :
   le résultat ne vaut pas garantie ailleurs. L'application fait ce recalage (`scripts/recalibrate_oximeter.py`).
   Avec un oxymètre grand public simulé, une perte de plus de 0,05 de κ n'est pas exclue (non concluant).
3. **Un logiciel indépendant du capteur** : les montres du commerce ne lisent que leur propre matériel. Une méthode qui
   lit l'oxymètre ou le bracelet déjà utilisé par un centre, avec un coût de calcul mesuré, se vend aux centres et aux
   fabricants de capteurs plutôt qu'aux particuliers.

## 3. Polygraphie : estimer le sommeil plutôt que le temps d'enregistrement

Un polygraphe de dépistage n'a pas d'EEG : il divise les événements respiratoires par le temps d'enregistrement, qui
compte aussi l'éveil. Avec les seules voies d'une polygraphie, sur des polysomnographies dont on a retiré les autres
voies ([résultats](RESULTATS.md#stades-sans-eeg--polygraphie-et-ecg-seul-28-décembre-2026)) :

| Centre et voies | Erreur sur la durée de sommeil | Temps d'enregistrement | Lecture fixée d'avance |
|---|---|---|---|
| Athènes, ECG, sangles et débit (100 nuits) | 11,3 min | 23,3 min | plus juste, gain sous la marge de 15 min |
| La Haye, ECG seul (151 nuits) | 52,9 min | 78,4 min | nettement plus juste |

À Athènes, l'IAH divisé par ce sommeil estimé tombe dans la bonne classe pour 97 % des nuits, contre 95 % (descriptif).
C'est un argument pour les fabricants et les utilisateurs de polygraphes, à vérifier sur un vrai polygraphe porté ;
MESA (300 nuits) est en calcul.

## 4. Ce qui manque avant de vendre

- **Des données indépendantes d'un vrai capteur**, avec un partenaire clinique : rien n'est reçu à ce jour.
- **Le statut réglementaire** : un logiciel qui aide au dépistage de l'apnée est un dispositif médical ; la classe se
  décide selon la règle 11 du règlement (UE) 2017/745, à confirmer avec un spécialiste. L'offre d'audit de la
  section 1 reste une étude de recherche, hors parcours de soin.
- **L'avis d'un médecin sur la règle de cotation** à retenir pour un centre : la relecture à l'aveugle de 40 fenêtres
  est faite (25 novembre) ; la règle des hypopnées, qui change l'IAH de référence, reste à fixer avec le centre.

## 5. L'offre retenue

| | Choix, et pourquoi |
|---|---|
| Produit principal | **Audit et adaptation par centre** : sur les nuits notées d'un centre, mesurer quel outil marche, combien de nuits il faut pour l'adapter, puis livrer l'outil adapté (stades, échelle de l'oxymètre) sur un PC du centre. C'est le seul avantage mesuré face à l'existant (sections 1 et 2). |
| Clients | Centres du sommeil et services hospitaliers qui ont des archives notées ; fabricants d'oxymètres et de polygraphes qui veulent une lecture indépendante de leur matériel. |
| Utilisateurs | Techniciens et médecins du sommeil, équipes de recherche du centre. |
| Inclus | Contrôle des EDF, stades par OSF adapté, IAH estimé par l'oxymètre recalé, rapport PDF et provenance, relecture des stades, application Windows locale sur processeur, sans envoi de données ([confidentialité](CONFIDENTIALITE.md)). |
| Exclu | Diagnostic, décision de soin, montre ou bracelet sans oxymétrie (aucun avantage démontré), stades fins sans EEG. |
| Arguments démontrés | Adaptation locale au-dessus des outils tels quels ; ODI appris au-dessus de l'ODI brut entre cohortes ; recalage local de l'oxymètre (un centre) ; durée de sommeil sans EEG plus juste que le temps d'enregistrement ; calcul sur un PC sans carte graphique (71 s par nuit). |
| Mesuré dans la recherche ou dans l'application | Ces arguments viennent des passages uniques de recherche (scripts du dépôt, plans gelés), pas de l'application telle que livrée. L'application 1.2.0 reprend le même encodeur et la même échelle de l'oxymètre, mais l'exactitude de ses stades n'a pas été mesurée telle quelle sur des nuits indépendantes ; ses tests sont techniques (EDF synthétiques, démonstration, cas limites). Elle demande les huit voies d'une PSG : les stades sans EEG ne sont pas encore dedans. Le premier pilote mesure l'application elle-même. |
| Arguments à ne pas avancer | Supériorité d'OSF sur les outils réappris (fausse) ; validation clinique ; performance au poignet ; oxymètre grand public (non concluant). |
| Pilote | Coût complet indicatif de 5 280 € (hypothèses internes, sans devis, [plan produit](PLAN_PRODUIT_PARTENARIATS_2026-11-30.md)) ; prix à fixer après un entretien de cadrage, aucun prix de marché n'étant connu. |
| Indicateurs de réussite d'un pilote | Part des EDF acceptés et causes de refus ; κ et classes de sévérité face à la cotation du centre ; nuits annotées nécessaires ; temps de calcul et de relecture par nuit ; aucun dossier incohérent ni donnée sortie du poste. |
| Support et mises à jour | Version et empreintes des modèles dans chaque rapport ; sessions et échelles du centre conservées sur le poste à la désinstallation (mise à jour sur place encore à vérifier) ; correctifs livrés avec leur journal (`CHANGELOG.md`). |

Statut : outil de recherche. Avant toute offre de dépistage, la qualification réglementaire (section 4) est un
préalable, pas une formalité.

## Sources

[Apple, validation de la notification d'apnée](https://apple.com/health/pdf/sleep-apnea/Sleep_Apnea_Notifications_on_Apple_Watch_September_2024.pdf) ·
[FDA K240929](https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfPMN/pmn.cfm?ID=K240929) ·
[FDA DEN230041, Samsung](https://www.accessdata.fda.gov/cdrh_docs/reviews/DEN230041.pdf) ·
[EnsoSleep, FDA K162627](https://www.accessdata.fda.gov/cdrh_docs/pdf16/k162627.pdf) ·
[DOMINO-AI](https://somnomedics.de/en/solutions/sleep_diagnostics/diagnostic_software/domino-ai/) ·
[nos résultats](RESULTATS.md)
