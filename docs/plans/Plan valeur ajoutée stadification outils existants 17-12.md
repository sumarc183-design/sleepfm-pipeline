# Valeur ajoutée de SleepFM face aux outils existants — plan du 17 décembre 2026

> **Statut : proposé, à discuter avant le gel.** Aucun score n'a été calculé sur PSG-Audio. Seuls les en-têtes, les durées et le
> nombre de fenêtres par stade ont été lus. Les outils existants notent ces nuits à l'aveugle, sans accès aux annotations.

## L'essentiel en une page

**But.** Savoir, chiffres à l'appui, si notre solution apporte plus que ce qui existe déjà, et le dire aussi si la réponse est non.

**Question.** Un centre du sommeil annote quelques dizaines de nuits. Notre méthode adaptée à ce centre fait-elle mieux que les
meilleurs outils gratuits utilisés tels quels ? À partir de combien de nuits ?

| Axe | Ce qu'on mesure | Face à quoi |
|---|---|---|
| **Précision** | Écart d'accord avec les médecins (κ), sur les mêmes nuits | U-Sleep, l'ensemble SLEEPYLAND, YASA |
| **Coût** | Nombre de nuits à annoter pour égaler, puis dépasser, ces outils ; temps de calcul par nuit | Les mêmes, sans annotation |
| **Accessibilité** | Dépistage de l'apnée avec un capteur porté au lieu d'une nuit complète au laboratoire | Phase B, quand on aura de vraies données |

**Pourquoi cet angle.**
- Sur la précision brute, rien ne permet d'annoncer un avantage : les outils récents publient des accords au moins aussi bons sur MESA
  et SHHS, des cohortes qui ont servi à les entraîner.
- Pour l'apnée, nos modèles n'ont montré aucun gain sur l'oxymétrie simple.
- Tourner sur un ordinateur ordinaire, sans envoyer les données, n'est pas un avantage propre : SLEEPYLAND et YASA le font aussi.
- L'adaptation à un centre avec peu de nuits est donc le point où un gain reste plausible, et il se mesure.

**Données.** 284 patients d'un hôpital d'Athènes (PSG-Audio), déjà sur le PC, jamais utilisés ici pour évaluer les stades.

**Règle d'honnêteté.** Plan figé avant le calcul, un seul passage, résultat publié quel qu'il soit. On n'écrit « supérieur » que si
notre méthode dépasse **tous** les outils comparés.

## 1. Solutions comparées

| Solution | Adaptée au centre ? | Entrées | Rôle |
|---|---|---|---|
| **OSF + sonde BiGRU** (notre méthode) | Oui, avec N nuits | 8 voies | Candidat |
| **U-Sleep**, version SLEEPYLAND | Non | EEG + EOG | Outil existant |
| **Ensemble SLEEPYLAND** (trois réseaux, chacun en trois versions : neuf modèles) | Non | EEG + EOG, EEG seule, EOG seule | Meilleur outil ouvert connu de nous |
| **YASA** | Non | EEG + EOG + EMG | Outil existant, très léger |
| **Témoin 1** : caractéristiques de YASA, son classifieur réappris avec ses réglages publiés | Oui, mêmes N nuits | EEG + EOG + EMG | D'où vient le gain ? |
| **Témoin 2** : sorties des neuf modèles SLEEPYLAND, notre sonde réapprise | Oui, mêmes N nuits | EEG + EOG | D'où vient le gain ? |

**Les témoins sont essentiels.** Sans eux, on comparerait une méthode qui a vu le centre à des outils qui ne l'ont pas vu. Le gain
pourrait venir des annotations seules, et non de notre architecture. Les témoins répondent à la question : l'association OSF, sonde
et contrôle qualité vaut-elle plus que la même adaptation faite avec un outil existant ?

**Comparateur commercial, si possible.** Les 284 fichiers contiennent aussi une notation automatique, sans doute celle du logiciel
d'acquisition. Elle est publiée à part, en description : on ne sait pas si les médecins en sont partis, ce qui l'avantagerait. Si
elle est identique à la notation des médecins sur plus de 10 % des nuits, elle est écartée.

## 2. Données

| Cohorte | Rôle | État |
|---|---|---|
| **PSG-Audio** (Athènes) | Verdict | 284 nuits, une par patient, stades notés par un technicien puis un médecin ; représentations OSF déjà calculées |
| **PhysioNet 2018** | Vérifier que les outils sont bien installés | 100 nuits de test déjà lues : aucun verdict |
| **HMC** (La Haye) | Reproduire le résultat ailleurs | 151 nuits complètes, une par patient, CC BY 4.0 ; plan à part |

**Indépendance.** Lu dans les articles le 17 décembre : les modèles de SLEEPYLAND, YASA et OSF sont entraînés sur des cohortes NSRR,
américaines. Ni PSG-Audio ni HMC n'y figurent.

**Trois limites de PSG-Audio, connues avant le calcul :**
- des nuits courtes (médiane 4 h 30), car seule la partie diagnostique est publiée ;
- presque tous les patients ont une apnée, souvent sévère ;
- des stades très déséquilibrés : N2 73 %, N1 9 %, éveil 8 %, N3 5 %, REM 5 %. Seules 80 nuits sur 284 contiennent les cinq stades.

C'est un cas difficile, proche d'une consultation d'apnée. Le résultat ne vaudra pas pour des dormeurs sains. YASA a été entraîné sur
des nuits complètes : ces nuits courtes peuvent le désavantager, ce qui sera écrit à côté de son résultat.

## 3. Déroulement du calcul

- **Découpage par patient** (graine 42) : 100 patients de test, 184 pour l'adaptation. Le test n'est ouvert qu'une fois.
- **Tailles d'adaptation** : 10, 25, 50, 100 et 184 nuits. Cinq tirages par taille jusqu'à 100, un seul à 184. Les mêmes tirages
  servent à notre méthode et aux témoins.
- **Réglages** : ceux déjà utilisés sur MESA et SHHS-1, sans recherche nouvelle. Un témoin peut utiliser les réglages par défaut
  de son outil.
- **Mêmes signaux, à l'aveugle** : les outils reçoivent des fichiers EEG, EOG et EMG sans aucun stade. Les annotations ne sont lues
  qu'au moment de la comparaison.
- **Mêmes fenêtres pour tous** : 30 secondes, sur la même grille. Un outil qui ne note pas toute la nuit arrête le contrôle préalable.
- **Pas de handicap pour les concurrents** : dérivations et unités recommandées par leurs auteurs, version et empreinte notées. Avant
  l'ouverture du test, l'ensemble SLEEPYLAND doit retrouver, sur les 100 nuits PhysioNet, le F1 macro moyen par nuit publié
  (69,4 ± 9,7 % sur 994 nuits) à 5 points près.
  Sinon, on corrige l'installation d'abord. **Fait le 17 décembre** : 68,0 ± 9,9 %, installation conforme
  ([résultat](../../results/tools_check_physionet2018.json)).

## 4. Mesures et critère

**Mesure principale** : écart de κ de Cohen à cinq stades entre notre méthode adaptée avec **100 nuits** et chaque outil existant, sur
les 100 patients de test. Moyenne des cinq tirages, IC 95 % par bootstrap apparié des patients (1 000 tirages, graine 42).

| Résultat à 100 nuits | Ce qu'on écrit |
|---|---|
| Borne basse au-dessus de 0 face aux **trois** outils, et écart d'au moins 0,02 | « Supérieur aux outils ouverts testés, après adaptation, dans ce centre » |
| Borne basse au-dessus de 0, mais écart inférieur à 0,02 avec l'un d'eux | « Supérieur, mais gain trop faible pour compter en pratique » |
| Borne basse entre −0,02 et 0 face au meilleur | « Aussi précis, à 0,02 près » |
| Autre cas | « Aucune supériorité démontrée » |

Sur PhysioNet, 100 nuits de test donnaient un intervalle d'environ ± 0,02 pour ce type d'écart. Un gain de 0,03 à 0,05 serait donc
visible ; un gain de 0,01 ne le serait pas.

**Mesures secondaires, descriptives**
- F1 macro et F1 par stade : avec 73 % de N2, l'accord global ne suffit pas.
- **Coût d'annotation** : plus petite taille où notre méthode égale le meilleur outil à 0,02 près, puis taille où elle le dépasse.
- **Écart avec les deux témoins**, à chaque taille.
- Temps de calcul par nuit, sur le même PC et sans carte graphique.
- Part des nuits refusées par le contrôle qualité, et erreur sur la durée totale de sommeil.

## 5. Conséquences fixées avant le calcul

| Résultat | Conséquence |
|---|---|
| Meilleur que les trois outils **et** que les témoins | Valeur ajoutée propre démontrée dans un centre. Argument commercial seulement si HMC donne la même lecture |
| Meilleur que les outils, pas que les témoins | La valeur est dans l'adaptation locale, pas dans OSF. Le produit peut être plus simple et moins coûteux |
| Aussi précis, pas meilleur | Pas d'argument de précision. Restent le contrôle qualité et l'application, dont l'utilité se mesure auprès d'utilisateurs |
| Moins bon | On le publie et on recommande l'outil existant pour les stades. L'effort va à l'apnée sur capteur porté |

Un seul centre ne suffit pas à une affirmation générale. Le mot « supérieur » sera toujours suivi des outils testés et du centre.

## 6. Ce qui nous appartiendrait, et les droits à vérifier

OSF, U-Sleep et YASA viennent d'autres équipes. Notre apport possible est la méthode d'adaptation avec peu de nuits, le contrôle des
signaux et l'outil qui les réunit. C'est cet ensemble que les témoins mettent à l'épreuve.

| Élément | Ce qu'on sait | À faire avant un usage commercial |
|---|---|---|
| Code d'OSF, de SleepFM (version utilisée ici), de SLEEPYLAND | MIT | Garder les mentions |
| Nouvelle version de SleepFM (`sleepfm-clinical`) | CC BY-NC 4.0, usage commercial interdit | Ne pas la mettre dans un produit ; OSF est préférable |
| YASA | BSD-3 | Garder les mentions |
| Poids des modèles SLEEPYLAND | Aucune licence propre trouvée | Écrire aux auteurs ; ici, comparaison de recherche seulement |
| Poids d'OSF, préentraînés sur des cohortes NSRR | MIT | Vérifier les conditions des cohortes d'origine |
| Nos sondes apprises sur MESA ou SHHS | Conditions NSRR ; MESA limite l'usage commercial aux patients qui y ont consenti | Ne pas les mettre dans un produit sans réponse écrite de NSRR |
| PSG-Audio | Accès ouvert, licence des données non trouvée | Vérifier la fiche ScienceDB ; seuls des agrégats sont publiés |

Une sonde apprise seulement sur les nuits du centre évite une partie de ces questions.

## 7. Étapes

1. Accord sur la question, les outils et le seuil de 0,02.
2. Installation des outils et essai sur les 100 nuits PhysioNet.
3. Script, tests sur données synthétiques, puis **gel** de ce plan par une section datée : versions, empreintes, liste des patients.
4. Passage unique, puis publication des agrégats.
5. Reproduction sur HMC, quel que soit le résultat ; les deux sont publiés.

## 8. Décisions à prendre

1. **L'angle** : est-ce qu'on retient l'adaptation à un centre comme premier argument à démontrer ?
2. **Le gain minimal utile** : 0,02 de κ est notre tolérance depuis novembre. Est-ce assez pour convaincre un partenaire ?
3. **La suite si le résultat est négatif** : est-ce qu'on accepte d'arrêter l'argument de précision et de concentrer l'effort sur l'apnée ?

## Ajout du 18 décembre 2026

Droits de PSG-Audio : la licence était déjà connue au moment d'écrire ce plan. Le dépôt ScienceDB est sous **CC BY 4.0**
(relevé du 23 novembre 2026 dans [DROITS_DONNEES.md](../DROITS_DONNEES.md)). « Licence des données non trouvée » est donc
inexact. Le reste du plan ne change pas ; seuls des agrégats sont publiés.

Lecture secondaire ajoutée avant le gel et avant toute lecture des stades de ce centre : **gain de l'adaptation**, c'est-à-dire
chaque témoin réappris avec les nuits du centre contre le même outil tel quel (SLEEPYLAND réappris contre l'ensemble
SLEEPYLAND, YASA réappris contre YASA), à chaque taille, IC 95 % par bootstrap apparié des patients. Descriptive : elle ne
change ni le critère principal, ni la marge, ni les conséquences. Raison : la répétition sur PhysioNet place le témoin
SLEEPYLAND réappris au-dessus d'OSF ; si la valeur est dans l'adaptation, il faut la chiffrer. Code : `adaptation_gain`
dans `scripts/compare_tools_psgaudio.py`, repris par la comparaison HMC.

## Ajout du 21 décembre 2026

Précision avant le gel sur deux mesures de coût annoncées, sans changer le critère, la marge ni les conséquences.

- **Nuits refusées** : le rapport publie, même s'il n'y en a aucune, les nuits exportées, refusées avec leur motif, avec
  représentations OSF et réellement utilisées (`night_counts`).
- **Temps de calcul par nuit** : YASA et SLEEPYLAND, durées enregistrées par leurs scripts sur ce PC sans carte graphique
  (médiane, minimum, maximum) ; sonde, durée de chaque apprentissage avec prédiction, par méthode et par taille
  (`compute_seconds`). Ces durées ont été prises pendant que d'autres calculs tournaient : elles sont indicatives et
  plutôt pessimistes. Les représentations OSF ont été calculées avant le passage sans enregistrer leur durée ; elles seront
  chronométrées à part, sur un échantillon de nuits et sur le PC libre, avant le passage unique.

## Ajout du 22 décembre 2026, réglage terminé

Le réglage prévu avant le gel est fait ([présélection et choix](../RESULTATS.md#réglage-avant-le-gel--choix-22-décembre-2026--e0-reste)) :
**aucun essai ne remplit la règle, la sonde actuelle (E0) reste**. Rien ne change dans ce plan : même sonde, mêmes témoins,
même critère et même marge. Les 494 nuits réservées PhysioNet n'ont pas été ouvertes. Ce plan est prêt à être gelé.

## Sources

[SLEEPYLAND, article](https://arxiv.org/abs/2506.08574) · [SLEEPYLAND, code](https://github.com/biomedical-signal-processing/sleepyland) ·
[U-Sleep](https://pmc.ncbi.nlm.nih.gov/articles/PMC8050216) · [YASA, code](https://github.com/raphaelvallat/yasa) ·
[YASA, documentation](https://yasa-sleep.org/generated/yasa.SleepStaging.html) ·
[PSG-Audio](https://pmc.ncbi.nlm.nih.gov/articles/PMC8333307/) · [MESA, usage commercial](https://sleepdata.org/replies/1208) ·
[nos résultats](../RESULTATS.md)

## Gel du plan

Gelé le 23 décembre 2026, avant toute lecture des stades de ce centre. Rien d'autre ne change dans ce plan.

- Empreinte du découpage (SHA-256), 184 patients d'adaptation et 100 de test, graine 42 : `d21c093ce454bad0cfe3662fdd2f06f517baa842d2b1dc985fc82721b2e2b18a`.
- Réglage : E0, la sonde BiGRU déjà utilisée sur MESA et SHHS-1, gardée par le tour de choix du 22 décembre 2026.
- Poids d'OSF : SHA-256 `c51190b1942556969af3c3d63c2e59430ddb1ea0377c50ea87df83712fc31857` (`third_party/osf/osf_backbone.pth`).
- SLEEPYLAND : image `bspsupsi/sleepyland@sha256:2c2b523d1237f8ec3640535ee5a031c1c4edcb9b8b954a739745868f0a801217`.
- YASA 0.8.1, environnement à part décrit par `requirements-yasa.txt` (SHA-256 `678025001c53f6772c579eb5d3b7e5dacec791b33a456a58abc5ebf02e52996b`).
- Code : commit `b7d6c9304d5602d6521ed915772230ce31cd1916` ; le rapport du passage enregistre aussi le commit avec lequel il a tourné.

## Ajout du 23 décembre 2026, après le gel : dernière époque incomplète

Le précontrôle, après le gel, refusait 270 des 284 nuits : leur dernier stade s'arrête avec la session, au milieu d'une
époque (1 à 29 s de trop). Aucun autre stade n'est décalé. Seule la lecture du fichier change : **la dernière époque
incomplète est retirée**, comme une époque non notée ; tout autre décalage reste refusé. Seule la structure des
fichiers a été lue, aucun stade n'a été comparé à une prédiction. Découpage, sonde, témoins, critère et marge ne
changent pas ; le rapport du passage enregistre le commit du code qui a tourné.
