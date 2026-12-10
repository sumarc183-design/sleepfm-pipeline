# Étude de faisabilité objet connecté pour l'apnée — plan du 7 décembre 2026

> **Calendrier en vigueur (rappel ajouté le 9 décembre 2026, sans modifier le texte figé)** : la règle
> « aucun calcul avant J90 » de l'introduction, du tableau d'options et du calendrier ci-dessous a été
> levée le 7 décembre (section « Décisions du 7 décembre ») : calcul autorisé dès décembre, une fois les
> paramètres figés, la note J90 restant prioritaire. La phase A a été calculée le 9 décembre avec la
> version de ce plan d'empreinte SHA-256 `507c1bf9…` (commit `b5c5421`).

**Proposé et validé le 7 décembre 2026**, avant tout calcul ; les trois choix « à trancher » sont
discutés au point du 9 décembre. On a décidé le 2 décembre que l'apnée passe par l'oxymétrie, avec une
étude de faisabilité (téléphone et objet connecté) avant tout nouveau modèle, et le 7 décembre que ce
plan est rédigé dès décembre. **Aucune collecte, aucun calcul et aucun modèle avant J90
(30 janvier 2027).** Avant J90, seule la phase 0 (documentaire) est faite. Une fois ces choix
tranchés, le plan est figé et tout ajout va dans une section datée en fin de plan.

## Pourquoi ce plan

Sur 679 nuits SHHS-1 jamais vues (passage du 2 décembre), l'ODI seul atteint 94 % de sensibilité et
90 % de spécificité pour un IAH ≥ 15 ; les embeddings n'apportent rien de démontré au-delà
(écart +0,004 [−0,007 ; +0,014]). L'essentiel du signal de l'apnée est donc dans la SpO2.

Ce chiffre est un **plafond** pour un produit, pour trois raisons :

1. L'ODI (`ndes3ph`) est **coté par un technicien**, pas calculé automatiquement.
2. La SpO2 vient d'un **oxymètre au doigt** en laboratoire, pas d'un capteur au poignet ou au doigt
   porté à la maison.
3. La référence `ahi_a0h3` compte les hypopnées avec une désaturation ≥ 3 % : l'ODI entre en partie
   dans la définition de ce qu'il prédit.

L'étude doit dire **combien on perd** à chaque étape entre ce plafond et un objet connecté, et si ce
qui reste suffit à un dépistage.

## Questions

1. **Principale.** Un ODI calculé automatiquement sur une SpO2 dégradée comme celle d'un objet
   connecté passe-t-il encore le critère apnée du projet (bornes basses de l'IC 95 % de la
   sensibilité et de la spécificité ≥ 60 %, IAH ≥ 15) ?
2. **Décomposition.** Quelle part de la perte vient du calcul automatique de l'ODI, et quelle part de
   la dégradation du signal (résolution, échantillonnage, moyennage, pertes) ?
3. **Données réelles.** Existe-t-il des enregistrements publics où un capteur grand public (poignet,
   bague) et une polysomnographie sont enregistrés la même nuit, avec la SpO2 du capteur ?
4. **Téléphone (secondaire).** Sans capteur de SpO2, que peut apporter un téléphone (micro,
   accéléromètre) ? Question documentaire seulement dans ce plan.

## Phase 0 — documentaire (décembre 2026, avant J90, sans calcul)

Livrable : une section datée ajoutée à ce plan, avec les sources.

- **Capteurs.** Pour chaque famille (montre, bague, oxymètre au doigt de type polygraphie à domicile,
  téléphone) : mesure de SpO2 ou non, en continu ou par prises ponctuelles, fréquence, résolution,
  accès aux données brutes, statut (bien-être ou dispositif médical).
- **Validations publiées** contre la polysomnographie. Points de départ : l'autorisation De Novo de la
  fonction apnée de Samsung (février 2024) et l'autorisation 510(k) K240929 d'Apple (sensibilité
  66,3 %, spécificité 98,5 % pour l'apnée modérée à sévère), déjà citées dans `docs/CONTEXTE.md`.
  Les études publiées sont petites (de l'ordre de 50 à 100 sujets) : les noter avec leurs effectifs.
- **Jeux de données** avec capteur porté et polysomnographie simultanés :
  - DREAMT (PhysioNet, accès restreint, 100 participants, bracelet Empatica E4) : **à vérifier**
    si une SpO2 du bracelet est disponible ; l'E4 fournit un signal de pouls (PPG), pas une SpO2
    à notre connaissance. Il servirait alors au pouls, pas à l'ODI ;
  - les autres jeux à inventorier, avec leurs conditions d'accès.
- **Biais connus** : précision de la SpO2 selon la pigmentation de la peau (projet de recommandation
  de la FDA de janvier 2025 sur les oxymètres, qui ne couvre pas les produits de bien-être),
  mouvements, mauvais contact, mesure au poignet contre au doigt.
- **Cadre** : dispositif médical en Europe (règlement 2017/745), et toute collecte sur des personnes
  relevant de la recherche impliquant la personne humaine (avis d'un comité de protection des
  personnes). **Aucune collecte n'est envisagée dans ce plan.**

## Phase A — simulation sur des oxymétries de laboratoire (après J90)

Aucun nouveau capteur : on part de la SpO2 brute des polysomnographies et on la dégrade.

- **Données.** SHHS-1, avec les mêmes listes figées et sans nouveau tirage : seuils appris sur les
  nuits de l'échantillon de 1 600 (`configs/nsrr_shhs1_sample1600.json`), évaluation sur les nuits
  de l'échantillon de 800 (`configs/nsrr_shhs1_eval800.json`). Ces nuits de test ont déjà servi au
  passage ODI du 2 décembre ; la phase A est donc une **mesure de perte par rapport à ce passage**,
  pas une nouvelle validation. L'exposition de SHHS-1 au préentraînement d'OSF (constat du
  7 décembre) ne joue pas ici : la phase A n'utilise ni OSF ni SleepFM, seulement la SpO2. **À trancher** : une confirmation sur MESA (autre centre) dans le même
  passage.
- **Coût.** Les EDF bruts de SHHS-1 ont été supprimés après l'extraction des embeddings : il faut les
  retélécharger pour la voie SpO2 (volume à chiffrer en phase 0, par lots, archives supprimées après
  lecture). PSG-Audio (284 nuits, SpO2 présente, déjà sur le disque) ne compte que 10 nuits
  négatives : utilisable pour vérifier le code, pas pour la spécificité.
- **Étapes, chacune mesurée contre l'ODI du technicien :**
  1. **ODI automatique** : désaturations ≥ 3 % détectées par un algorithme décrit et testé, sur la
     SpO2 brute ;
  2. **Scénarios de dégradation**, appliqués à l'ODI automatique. Paramètres **à trancher** d'après
     la phase 0 et figés avant tout calcul : résolution de 1 %, moyennage plus long, échantillonnage
     plus lent ou prises ponctuelles, pertes de signal (proportion de la nuit), décalage de la
     mesure.
- **Critère principal** (question 1) : pour le scénario « montre » retenu en phase 0, seuil d'ODI
  appris sur les nuits d'apprentissage seules, puis bornes basses de l'IC 95 % de la sensibilité et
  de la spécificité ≥ 60 % sur les nuits de test (bootstrap des nuits, 1 000 tirages, graine 42),
  comme le critère apnée du projet.
- **Secondaires** (descriptifs) : AUC et écart de sensibilité et de spécificité par étape ; résultats
  par sévérité (`ahi_a0h3` < 5, 5–15, 15–30, ≥ 30).
- **Passage unique** après un précontrôle (listes, fichiers, voies, code commité), comme pour les
  passages précédents.

## Phase B — capteur réel (après la phase A, seulement si des données existent)

Seulement si la phase 0 trouve un jeu public avec la SpO2 d'un capteur grand public et une
polysomnographie la même nuit. Le seuil appris en phase A y est appliqué tel quel, sans
réapprentissage. Sinon, la phase B attend un partenaire : elle n'est pas lancée dans ce plan.

## Conséquences fixées avant le calcul

| Issue de la phase A | Conséquence |
|---|---|
| Critère réussi pour le scénario « montre » | La piste objet connecté est jugée faisable sur le signal ; la phase B ou un partenaire doit le confirmer sur un vrai capteur |
| Critère réussi pour l'ODI automatique, échoué pour le scénario « montre » | Le capteur est le point faible : la piste passe par un oxymètre au doigt à domicile plutôt que par une montre |
| Critère échoué dès l'ODI automatique | Le résultat du 2 décembre dépendait de la cotation du technicien ; la piste oxymétrie grand public n'est pas soutenue en l'état |

## Ce que ce plan ne fait pas

- Aucune collecte de données sur des personnes, aucun objet acheté.
- Aucun nouveau modèle sur les embeddings pour l'apnée (décision du 2 décembre).
- Aucun calcul avant J90 : J90 porte sur la stadification.
- Le téléphone reste documentaire : PSG-Audio contient une voie « Snore » dans les EDF, mais les
  enregistrements audio séparés du jeu n'ont pas été téléchargés.

## Calendrier

| Période | Étape |
|---|---|
| Décembre 2026 | Phase 0 documentaire ; plan discuté à un point de décembre, puis figé |
| Jusqu'au 30 janvier 2027 (J90) | Rien d'autre ; priorité à la stadification |
| Février 2027 | Phase A : téléchargement de la voie SpO2, précontrôle, passage unique |
| Ensuite | Phase B selon les données trouvées |

## Décisions du 7 décembre 2026 (après relecture, avant tout calcul)

- **Calcul autorisé dès décembre.** La règle « aucun calcul avant J90 » visait à garder le temps pour
  la stadification, conclue le 7 décembre. La phase 0 est faite d'abord ; la phase A peut suivre dès
  que ses paramètres sont figés et commités. La note J90 reste prioritaire en cas de conflit.
- **Confirmation sur MESA retenue**, dans le même passage que SHHS-1 : seuil d'ODI appris sur les
  nuits d'apprentissage de SHHS-1, appliqué tel quel aux nuits MESA, sans réapprentissage. La liste
  des nuits MESA et leur critère sont fixés avec les paramètres, avant tout calcul. MESA n'a été vue
  au préentraînement ni par OSF ni par SleepFM, sans effet ici puisque la phase A n'utilise que la SpO2.
- **Paramètres de dégradation et scénario « montre »** : tirés de la phase 0 (fiches techniques et
  validations publiées), puis figés dans une section datée de ce plan et commités avant tout calcul.
- Le calendrier ci-dessus est remplacé : phase 0 en décembre, puis phase A dès les paramètres figés.

## Phase 0 — résultats documentaires et paramètres de la phase A (7 décembre 2026)

**Validé le 7 décembre 2026, avant tout calcul** : scénarios A0, A1, A2 (critère principal) et C,
nuits retenues et modèle d'erreur ci-dessous sont figés ; pour le scénario C, la bande de fréquence et
les seuils de la règle sont figés après le contrôle de la structure de DREAMT, avant tout calcul. Tout changement ira dans une section datée.

Recherche documentaire, sans calcul sur des données de patients. Les sources sont listées en fin de
section ; les chiffres viennent des fabricants ou de petites études, sauf mention.

### Capteurs

| Famille | SpO2 mesurée ? | Ce qu'on sait | Statut |
|---|---|---|---|
| Montre Samsung Galaxy (fonction apnée) | Oui, PPG en réflexion au poignet, avec l'actimétrie | Compte les « baisses relatives » de SpO2 ; deux nuits d'au moins 4 à 5 h. Fréquence d'échantillonnage non publiée | Autorisation De Novo de la FDA (DEN230041) |
| Montre Apple (fonction apnée) | **Non** : accéléromètre seul (« perturbations respiratoires ») | Fenêtre de 30 jours, au moins 10 nuits | Autorisation 510(k) K240929 |
| Montre Withings ScanWatch | Oui, PPG en réflexion | Précision de la SpO2 jugée clinique dans une étude dédiée ; ODI contre polysomnographie encore peu étudié | Dispositif médical (SpO2) |
| Montre réflexion au poignet ou au bras (prototype de recherche) | Oui | Erreur quadratique 3,2 à 3,5 % au poignet, 1,9 à 2,0 % au bras ; 68 % de la nuit acceptée au poignet, 96 % au bras | Recherche |
| Bague, oxymètre au doigt de polygraphie à domicile | Oui, en transmission ou réflexion au doigt | Proche de l'oxymètre de laboratoire ; spécifications de bagues grand public non vérifiées ici | Variable |
| Téléphone | Non (micro, accéléromètre) | Pas d'ODI possible ; seulement le ronflement ou le mouvement | Hors critère de ce plan |

**Conséquence** : une montre qui compte l'apnée par la SpO2 existe (Samsung), mais le capteur au
poignet est nettement moins précis et perd environ un tiers de la nuit. La fonction d'Apple ne mesure
pas la SpO2 et ne peut pas servir de modèle au scénario.

### Validations publiées contre la polysomnographie

| Étude | Effectif | Résultat (apnée modérée à sévère) | Remarque |
|---|---|---|---|
| Samsung, dossier De Novo | 620 (202 pour la sensibilité, 268 pour la spécificité) | Sensibilité 82,7 % [76,7 ; 87,6], spécificité 87,7 % [83,1 ; 91,4] | Critère de spécificité non atteint au départ (91,1 % après une analyse a posteriori) |
| Apple, dossier 510(k) | — | Sensibilité 66,3 %, spécificité 98,5 % | Accéléromètre, pas de SpO2 |
| Prototype réflexion, ODI | 170 | Au bras : sensibilité 96 %, spécificité 70 % ; au poignet : moins fiable | Données du fabricant du prototype |
| Montres en chambre hypoxique (Apple, Samsung, Withings) | 18 sujets jeunes et sains | Erreur quadratique ≤ 4 % pour les trois | Pas de sommeil, pas d'apnée |

Ordre de grandeur : un dépistage par montre atteint 80 à 90 % de sensibilité et de spécificité dans les
dossiers des fabricants, contre 94 % et 90 % pour l'ODI du technicien sur nos 679 nuits SHHS-1.

### Jeux de données avec capteur porté et polysomnographie

- **DREAMT** (PhysioNet, accès restreint, 100 participants, bracelet Empatica E4) : le bracelet
  fournit le pouls (PPG, 64 Hz) et l'accélération, **pas de SpO2** ; la SpO2 n'existe que dans la
  polysomnographie. Inutilisable pour un ODI au poignet ; utilisable plus tard pour le pouls.
- **Prototype réflexion poignet et bras** (134 et 170 patients) : données non publiées à notre
  connaissance ; à demander aux auteurs si la phase B est envisagée.
- Aucun jeu public avec la SpO2 d'une montre grand public et une polysomnographie la même nuit n'a été
  trouvé. **La phase B attend donc un partenaire ou une demande aux auteurs.**

### Biais connus

- Précision de la SpO2 selon la pigmentation de la peau : projet de recommandation de la FDA de
  janvier 2025 pour les oxymètres médicaux (non applicable aux produits de bien-être).
- Mouvement et contact : principale cause des pertes au poignet (32 % de la nuit rejetés dans l'étude
  du prototype).
- Résolution : les oxymètres rapportent la SpO2 en pourcentage entier.

### Coût de la phase A

- Les caches d'embeddings ne contiennent pas la SpO2 brute : il faut retélécharger les EDF.
- Taille moyenne mesurée sur l'index NSRR : **39 Mo par nuit SHHS-1**, **196 Mo par nuit MESA**.
- Proposition : SHHS-1, 400 nuits d'apprentissage (les 400 premières extraites de la liste de 1 600,
  dans l'ordre du tirage) et les 679 nuits de test ; MESA, les 500 nuits de test de stadification
  (`configs/mesa_staging_split.json`). Environ **140 Go** à télécharger par lots, chaque EDF supprimé
  après lecture de sa voie SpO2 ; quelques dizaines d'heures de téléchargement.

### Scénarios de la phase A (figés)

Tous partent de la SpO2 brute de la polysomnographie (1 Hz ou plus, à vérifier au précontrôle).

| Scénario | Dégradation | Source |
|---|---|---|
| A0, ODI automatique | Aucune : désaturations ≥ 3 % détectées par l'algorithme | Référence de la décomposition |
| A1, bague ou bras | Résolution 1 % ; erreur quadratique 2 % ; 4 % de la nuit perdue | Prototype au bras (1,9 à 2,0 %, 96 % acceptés) |
| **A2, montre (critère principal)** | Résolution 1 % ; erreur quadratique 3,5 % ; **32 % de la nuit perdue** par segments | Prototype au poignet (3,2 à 3,5 %, 68 % acceptés) |

- **Modèle d'erreur proposé** : un décalage propre à chaque nuit (écart-type 2 %) plus une erreur lente
  (corrélée sur 60 s), réglée pour que l'erreur quadratique totale vaille la valeur du scénario. Le
  décalage ne change pas un ODI, qui compte des baisses relatives ; l'erreur lente crée de fausses
  désaturations ou en masque de vraies. **C'est une hypothèse de modélisation, pas une mesure** : à
  dire comme telle.
- **Pertes** : segments de 1 à 5 min tirés au hasard (graine 42) jusqu'à la proportion du scénario ;
  l'ODI est rapporté aux heures de signal restant.
- Seuil d'ODI appris sur les 400 nuits d'apprentissage SHHS-1 pour chaque scénario, puis appliqué tel
  quel aux 679 nuits de test SHHS-1 et aux 500 nuits MESA.

### Scénario C : accéléromètre au poignet, type Apple (décidé le 7 décembre)

La fonction apnée d'Apple n'utilise pas la SpO2 mais l'accéléromètre du poignet (« perturbations
respiratoires »). Nos polysomnographies n'ont pas d'accéléromètre au poignet : ce scénario ne se
simule pas, il se mesure sur **DREAMT**, où un bracelet (accéléromètre 32 Hz, pouls) et une
polysomnographie complète sont enregistrés la même nuit, avec les événements d'apnée annotés.

- **Indice** : règle simple, sans nouveau modèle. Composante respiratoire du signal du poignet
  (filtre passe-bande autour de la fréquence respiratoire, bande exacte figée avant calcul), puis
  nombre de chutes d'amplitude par heure de sommeil, comme un ODI. Paramètres figés avant tout calcul.
- **Découpage** : patients répartis en deux moitiés par tirage (graine 42) ; seuil appris sur la
  première, appliqué tel quel à la seconde. Référence : IAH ≥ 15 de la polysomnographie de DREAMT.
- **Lecture** : 100 patients, donc moins de 80 nuits par classe : **description, pas confirmation**
  (règle du projet). Comparaison aux chiffres déclarés par Apple (sensibilité 66,3 %, spécificité
  98,5 %), sans conclure sur le produit : un bracelet de recherche n'est pas une Apple Watch.
- **Accès** : DREAMT est en accès restreint sur PhysioNet (version 2.2.0, « PhysioNet Restricted
  Health Data Use Agreement 1.5.0 » à signer, compte PhysioNet requis). Les données restent sur le PC,
  jamais republiées ; seuls des agrégats sont publiés. L'accord demande de partager dans un dépôt
  ouvert le code lié à toute publication tirée de ces données. Le projet reste privé et collaboratif
  (accord écrit reçu le 7 décembre) : sans publication, cette clause ne s'applique pas ; elle sera
  revue avant toute publication. Chaque collaborateur qui voudrait les données brutes signe son propre
  accord.
- **À vérifier au téléchargement** : la page décrit les signaux (accéléromètre `ACC_X/Y/Z` à 32 Hz,
  `BVP`, `SAO2` de la polysomnographie) mais pas le détail des annotations d'apnée ni de l'IAH par
  patient (`participant_info.csv`), ni la taille totale.

### Sources

- Samsung : [dossier De Novo DEN230041](https://www.accessdata.fda.gov/cdrh_docs/reviews/DEN230041.pdf), [mode d'emploi](https://images.samsung.com/samsung-health/ifu/IFU_SLEEP-APNEA_US.pdf), [revue AAFP](https://www.aafp.org/afp/2025/1200/diagnostic-tests-health-monitor-app-obstructive-sleep-apnea).
- Apple : [livre blanc, septembre 2024](https://apple.com/health/pdf/sleep-apnea/Sleep_Apnea_Notifications_on_Apple_Watch_September_2024.pdf), [aide Apple](https://support.apple.com/en-gb/120031), [510(k) K240929](https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfPMN/pmn.cfm?ID=K240929).
- Prototype réflexion : [SpO2 poignet et bras, arXiv 2505.20846](https://arxiv.org/pdf/2505.20846), [ODI, arXiv 2507.08399](https://arxiv.org/pdf/2507.08399).
- Withings : [validation ScanWatch, JMIR 2021](https://www.jmir.org/2021/4/e27503) ; [comparaison en chambre hypoxique](https://dx.doi.org/10.3390/s23229164).
- DREAMT : [PhysioNet](https://physionet.org/content/dreamt/).
- FDA : [projet de recommandation sur les oxymètres](https://www.fda.gov/news-events/press-announcements/fda-proposes-updated-recommendations-help-improve-performance-pulse-oximeters-across-skin-tones).
- Index NSRR (tailles des EDF) : API publique de sleepdata.org, consultée le 7 décembre 2026.

## Précisions de calcul de la phase A (7 décembre 2026, avant toute lecture de nuit)

Validées le 7 décembre, après un essai sur signal synthétique seulement. Cette section complète les
scénarios ci-dessus et remplace le modèle d'erreur d'A1.

**Ce que l'essai a montré.** Sur une nuit synthétique sans aucune désaturation, le modèle d'erreur d'A2
donne à lui seul un ODI d'environ 30 par heure : le résultat dépendra beaucoup de la part d'erreur lente,
que les sources ne chiffrent pas. Pour A1, le décalage de 2 % consomme toute l'erreur quadratique de 2 %,
et il ne reste aucune erreur lente.

- **A2 inchangé, critère principal** : décalage 2 %, erreur lente 2,87 %, 32 % de pertes. L'adoucir sans
  source reviendrait à faciliter la réussite.
- **A1 corrigé** : même partage de l'erreur que pour A2, soit décalage 1,14 %, erreur lente 1,64 %
  (total 2 %), 4 % de pertes.
- **Sensibilité à l'erreur lente (descriptif, sans verdict)** : A2 avec une erreur lente de 0, 0,5, 1 et
  2 %, décalage et pertes inchangés.
- **Lecture d'un échec d'A2** : « échec sous cette hypothèse d'erreur », pas « les montres ne
  conviennent pas ». La conséquence « le capteur est le point faible » se lit avec cette réserve.
- **Règle ODI** : SpO2 arrondie à 0,1 point (erreur de conversion des EDF), valeurs hors de 50 à 100 %
  écartées, puis ramenée à 1 Hz ; référence = 90e centile des 120 s précédentes (au moins 60 s valides) ; une désaturation = au moins 10 s d'affilée à 3 points ou
  plus sous la référence ; une perte de signal coupe l'événement. ODI = désaturations par heure de signal
  valide, et non de sommeil : un oxymètre seul ne connaît pas le sommeil.
- **Erreur lente** : bruit gaussien d'ordre 1, autocorrélation exp(−t / 60 s). Ordre : décalage et erreur
  lente, arrondi à 1 %, puis pertes. Pas de plafond à 100 %, pour que le décalage reste sans effet.
- **Nuits** : liste figée `configs/faisabilite_spo2_nights.json` (400 + 679 SHHS-1, 500 MESA). Une nuit
  est gardée avec au moins 4 h de SpO2 valide avant dégradation et un `ahi_a0h3` officiel ; les mêmes
  nuits servent à tous les scénarios, et les exclusions sont comptées et publiées.
- **Seuil** : maximise la moyenne de la sensibilité et de la spécificité sur l'apprentissage SHHS-1 (à
  égalité, le plus bas), comme le 1er décembre. Au moins 80 nuits par classe pour un verdict.
- **Verdicts** : A2 sur SHHS-1 (critère principal), puis A2 sur MESA avec le même seuil et le même
  critère, lu comme confirmation dans un autre centre. Tout le reste est descriptif.
- **ODI du technicien** (`ndes3ph` / `ndes3ph5` par heure de sommeil) sur les mêmes nuits, avec un seuil
  appris de la même façon : point de départ de la décomposition.

## Scénario C : proposition de paramètres (9 décembre 2026, avant tout téléchargement complet)

**Proposition, pas encore figée.** Rédigée à partir de la page publique de DREAMT 2.2.0 (2 juin 2026),
sans aucune donnée lue. Elle sera figée, avec les corrections qu'imposera la structure réelle des
fichiers, dans une section datée commitée avant tout calcul d'indice. Le contrôle de structure ne lit
que les noms de colonnes, les fréquences, les durées et le nombre de patients par classe d'IAH, jamais
un indice.

- **Version** : DREAMT 2.2.0, qui corrige un décalage entre l'accéléromètre et la polysomnographie
  présent dans les versions antérieures.
- **Signal** : accéléromètre du bracelet (`ACC_X`, `ACC_Y`, `ACC_Z`, 32 Hz, unité 1/64 g) des fichiers
  `data_64Hz`, pour garder la fréquence d'origine ; norme euclidienne, moyenne glissante de 30 s retirée.
- **Composante respiratoire** : filtre de Butterworth passe-bande 0,1 à 0,5 Hz (6 à 30 respirations par
  minute), ordre 2, appliqué dans les deux sens.
- **Amplitude** : écart-type sur des fenêtres glissantes de 10 s, calculé chaque seconde.
- **Mouvement** : une seconde est écartée si l'écart-type de la norme brute (fenêtre de 10 s) dépasse
  0,05 g ; une période de mouvement coupe l'événement en cours. Valeur à confirmer au contrôle de
  structure sur l'ordre de grandeur du signal au repos, sans regarder l'IAH.
- **Événement** : amplitude à moins de 70 % de la référence (médiane des 120 s précédentes, au moins
  60 s valides) pendant au moins 10 s d'affilée, à l'image de la baisse de 30 % du débit dans la
  définition de l'hypopnée.
- **Indice** : événements par heure de sommeil, d'après la colonne `Sleep_Stage` de la
  polysomnographie (N1, N2, N3, R) : c'est un indice optimiste, puisqu'un bracelet seul estime mal le
  sommeil ; un indice par heure d'enregistrement est rapporté à côté, en lecture descriptive.
- **Nuits** : patients avec au moins 4 h de sommeil et d'accéléromètre valide, et un IAH de référence
  dans `participant_info.csv` (nom de colonne à confirmer). Exclusions comptées et publiées.
- **Seuil et lecture** : inchangés par rapport au scénario C du 7 décembre (deux moitiés par tirage,
  graine 42, seuil qui maximise la moyenne de la sensibilité et de la spécificité sur la première
  moitié, à égalité le plus bas ; description, pas confirmation).
- **Exposition** : aucune, la règle n'utilise ni SleepFM ni OSF.

## Scénario C : paramètres figés (10 décembre 2026, avant tout calcul d'indice)

Ces paramètres reprennent la proposition du 9 décembre, corrigée d'après le contrôle de structure de
DREAMT 2.2.0 fait le 10 décembre. L'archive a été vérifiée fichier par fichier contre `SHA256SUMS.txt`
(103 conformes), et seul `data_64Hz` a été extrait. Le contrôle n'a lu ni l'IAH nuit par nuit ni les
colonnes d'événements, et aucun indice n'a été calculé.

**Constats du contrôle de structure**

- 100 fichiers, 100 participants, mêmes colonnes partout, temps régulier à 64 Hz, aucune valeur
  d'accéléromètre manquante, enregistrements de 7,3 à 10,3 h.
- Unité confirmée : la norme médiane vaut 64,4 unités, soit 1 g au repos ; les valeurs sont plafonnées
  entre −128 et 127 (±2 g).
- L'accéléromètre est du 32 Hz doublé : les paires d'échantillons (0, 1), (2, 3)… sont identiques dans
  100 % des cas.
- Stades : `W`, `N1`, `N2`, `N3`, `R`, plus `P` (préparation) et `Missing` (6 nuits, au plus 0,26 h).
- IAH renseigné pour les 100 participants : 26 sous 5, 25 de 5 à 15, 24 de 15 à 30, 25 à 30 et plus.
- Au repos (secondes de sommeil), l'écart-type de l'axe le plus agité sur 10 s vaut 0,007 g en
  médiane ; le seuil de 0,05 g écarte en médiane 1,5 % des secondes de sommeil (au plus 21 % sur une
  nuit). Une unité brute vaut 0,016 g : l'amplitude respiratoire au poignet sera proche de la résolution
  du capteur. C'est un risque connu pour le scénario, pas une raison de changer les paramètres.

**Paramètres figés**

- **Signal** : `ACC_X`, `ACC_Y`, `ACC_Z` des fichiers `data_64Hz`, ramenés à 32 Hz en gardant un
  échantillon sur deux à partir du premier (`from_dreamt_64hz`, qui refuse un fichier non doublé), puis
  multipliés par 1/64 pour passer en g. Norme euclidienne, moyenne glissante de 30 s retirée.
- **Composante respiratoire** : Butterworth passe-bande 0,1 à 0,5 Hz, ordre 2, appliqué dans les deux
  sens.
- **Amplitude** : écart-type sur des fenêtres de 10 s, une valeur par seconde.
- **Mouvement (correction)** : une seconde est écartée si l'écart-type d'**au moins un axe brut** sur
  10 s dépasse 0,05 g. La proposition parlait de la norme, mais une rotation du poignet ne change pas la
  norme : le test synthétique l'a montré le 9 décembre. Le seuil de 0,05 g est confirmé par la mesure au
  repos. Une période de mouvement coupe l'événement en cours.
- **Événement** : amplitude sous 70 % de la référence (médiane des 120 s précédentes, au moins 60 s
  valides) pendant au moins 10 s d'affilée.
- **Indice principal** : événements par heure de sommeil PSG (`N1`, `N2`, `N3`, `R` ; `W`, `P` et
  `Missing` comptent hors sommeil). Indice par heure de signal valide (sommeil et éveil confondus),
  comme un bracelet seul le calculerait, rapporté à côté avec les mêmes plis.
- **Nuits** : au moins 4 h de sommeil PSG, dont au moins 4 h de secondes d'amplitude valide. D'après le
  contrôle, la première condition garde 82 nuits (41 d'IAH ≥ 15, 41 sous 15). La seconde n'est connue
  qu'au calcul ; ses exclusions sont comptées et publiées.
- **Référence** : colonne `AHI` de `participant_info.csv` ; classe positive à IAH ≥ 15, comme le reste
  du projet.
- **Seuil et lecture (changement décidé au gel, avant tout calcul)** : la proposition apprenait le
  seuil sur une moitié et ne lisait que l'autre, soit une quarantaine de nuits. Pour lire toutes les
  nuits retenues, on fait **deux plis croisés** : deux moitiés tirées au hasard (graine 42), stratifiées
  par classe ; le seuil appris sur la moitié A (celui qui maximise la moyenne de la sensibilité et de
  la spécificité, à égalité le plus bas) s'applique à la moitié B, et inversement. Chaque nuit est donc
  lue une fois, avec un seuil appris sans elle. Sensibilité et spécificité sont calculées sur toutes
  les nuits retenues (au plus 82), avec IC à 95 % par bootstrap (1 000 tirages, graine 42) ; ces IC tiennent les deux seuils pour
  fixés, ils sous-estiment donc un peu l'incertitude. L'AUC de l'indice est
  rapportée sur les mêmes nuits, sans seuil. Avec moins de 80 nuits par classe (DREAMT n'a que
  49 participants d'IAH ≥ 15), **aucun verdict** : le scénario C est descriptif.
- **Lecture secondaire, descriptive** : mêmes calculs sur les nuits d'au moins 2 h de sommeil PSG,
  dont 2 h d'amplitude valide pendant le sommeil (97 nuits au plus d'après le contrôle, 48 d'IAH ≥ 15), pour voir si le résultat tient quand on garde presque
  tout le monde. La lecture principale reste celle des nuits d'au moins 4 h, car un indice par heure
  de sommeil n'est pas stable sur moins de 4 h.
- **Passage unique** : `scripts/evaluate_wrist_dreamt.py`, d'abord `--precheck-only` (fichiers, IAH,
  heures de sommeil, sans amplitude ni indice), puis un seul passage lancé avec l'accord de Marc, après
  le commit de cette section. Les colonnes d'événements de la PSG ne sont pas lues : la référence est
  l'IAH de `participant_info.csv`. Valeurs par nuit dans `prive/`, agrégats dans
  `results/faisabilite_dreamt.json`.
- **Exposition** : aucune, la règle n'utilise ni SleepFM ni OSF.
