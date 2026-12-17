# Phase B : SpO2 d'un vrai capteur porté — plan du 11 décembre 2026

> **Statut : proposé le 11 décembre 2026, figé le 17 décembre 2026**, avant toute donnée reçue. La
> [section du 17 décembre](#gel-du-17-décembre-2026) l'emporte en cas de différence avec le texte du 11.
> Ensuite, on ne fait qu'ajouter des sections datées.

Suite du [plan du 7 décembre](Plan%20%C3%A9tude%20de%20faisabilit%C3%A9%20objet%20connect%C3%A9%20apn%C3%A9e%2007-12.md)
(section « Phase B ») et de la [note de faisabilité](../NOTE_FAISABILITE_1.1.md).

**Changement proposé par rapport au 7 décembre**, à confirmer au point du 16 décembre : le seuil de la
phase A, appliqué tel quel, devient une comparaison. Le critère principal utilise un seuil appris sur le
vrai capteur, en deux moitiés croisées, et se lit au bras ou au doigt quand l'équipe l'a mesuré. Raisons
dans la question 2.

## Questions

1. **Erreur du capteur.** L'erreur réelle ressemble-t-elle à celle simulée en phase A (3,5 % au total,
   dont 2,87 % d'erreur lente corrélée sur 60 s, 32 % de pertes) ?
2. **Dépistage.** L'ODI du capteur repère-t-il un IAH ≥ 15, avec le critère du projet (bornes basses des
   IC 95 % de la sensibilité et de la spécificité strictement au-dessus de 60 %) ?

La question 1 peut être traitée avec une cinquantaine de nuits ; la question 2 en demande bien plus.

## Ce que l'effectif permet de dire

Fixé d'avance, d'après le nombre de nuits retenues dans la classe la moins nombreuse (IAH ≥ 15 ou < 15) :

| Nuits dans la plus petite classe | Ce qu'on publie |
|---|---|
| Moins de 20 | Erreur du capteur seulement (question 1) |
| 20 à 79 | Questions 1 et 2, en **description, sans verdict** |
| 80 ou plus | Questions 1 et 2, **avec verdict** |

Le minimum de 80 est la règle du projet. Il ne garantit pas une conclusion : la chance qu'une classe
passe le critère, selon la valeur réelle de sa sensibilité ou de sa spécificité, est la suivante
(calcul binomial, approché).

| Nuits dans la classe | Proportion minimale à observer | Valeur réelle 66 % | 70 % | 75 % | 78 % | 85 % |
|---|---|---|---|---|---|---|
| 80 | 71 % | 19 % | 46 % | 82 % | 94 % | > 99 % |
| 200 | 67 % | 41 % | 84 % | > 99 % | > 99 % | > 99 % |
| 300 | 66 % | 57 % | 95 % | > 99 % | > 99 % | > 99 % |

Au poignet, viser au moins 200 nuits par classe. Avec la spécificité simulée de la montre (66 %), **même
300 nuits par classe échoueraient près d'une fois sur deux** : un échec ne voudrait pas dire que le capteur
fait moins bien que la simulation. Au bras, la spécificité publiée par le CSEM est de 70 % au seuil qu'il a
choisi : à cette valeur, 80 nuits ne suffiraient qu'une fois sur deux environ. Un seuil plus équilibré
ferait mieux, mais on ne le connaît pas d'avance : viser aussi 200 nuits par classe.

## Données possibles

| Source | Effectif publié | Capteur | Attendu |
|---|---|---|---|
| Samsung Medical Center ([Nat Sci Sleep 2025](https://www.dovepress.com/aienhanced-smartwatch-ahi-estimation-and-aiscored-polysomnography-for--peer-reviewed-fulltext-article-NSS)) | 90 enregistrés, 53 analysés | Montre, poignet | Description |
| CSEM ([arXiv 2507.08399](https://arxiv.org/abs/2507.08399)) | 170 | Prototype, poignet et bras | **Description** : 57 patients seulement ont un IAH ≤ 15 |

Demander **les 90 nuits** de la première : les 53 analysées ont au moins 3 h de signal de montre
valide, et ne garder qu'elles cacherait les échecs de mesure.

Les 170 patients du CSEM font partie d'une campagne de 700 (même article). Un verdict n'est envisageable que
sur cette campagne : demander d'abord le nombre de nuits par classe et par emplacement, sans aucune mesure.

**Ce qu'on sait déjà.** Ces articles ont été lus avant d'écrire ce plan. CSEM : au poignet, AUC 0,76,
sensibilité 82 %, spécificité 58 % ; au bras, 0,92, 96 % et 70 %. Montre : sensibilité 92 %, spécificité
93 % face à un IAH coté par IA, avec un algorithme propre. Le choix du bras ou du doigt comme emplacement
principal vient en partie de l'étude du CSEM : chez elle, ce choix **n'est donc pas à l'aveugle**, et un
résultat réussi au bras y serait une reproduction de son propre résultat avec notre ODI, pas une confirmation
indépendante.

## Trois voies, selon la réponse

| Voie | L'équipe accepte de… | On fait |
|---|---|---|
| 1 | transmettre les données | Tout le plan |
| 2 | lancer notre code chez elle | Tout le plan ; elle ne renvoie que des agrégats |
| 3 | donner des statistiques d'erreur | Phase A relancée avec ces valeurs (question 1 seulement), descriptif |

Avant toute réception (voie 1) ou tout envoi de code (voie 2, code sous « tous droits réservés ») :
accord écrit, confirmé avec le tuteur. Les données restent sur le PC, hors du dépôt, jamais
republiées ; on ne demande ni nom, ni date de naissance, ni date d'enregistrement.

**Signaux demandés** : SpO2 du capteur et son indicateur de qualité, SpO2 de la polysomnographie,
horodatage, temps de sommeil, IAH et règle de cotation des hypopnées. Si possible : âge, sexe,
pigmentation de la peau.

## Nuits

- Une nuit par patient, la première. IAH de polysomnographie coté par un humain obligatoire.
- Au moins **4 h de SpO2 valide du capteur** après ses propres rejets. En phase A, les 4 h se comptaient
  avant les pertes simulées : la règle est plus sévère ici.
- Une seconde est valide si une valeur a été mesurée ou maintenue (10 s au plus, voir question 1) ; une perte
  plus longue coupe la désaturation en cours, comme en phase A.
- Les nuits écartées sont comptées par raison et par classe d'IAH. On publie aussi la part des nuits
  mesurables : une montre qui échoue sur une nuit sur trois est un résultat.
- Secondaire : mêmes calculs avec au moins 2 h.

**Référence** : IAH ≥ 15. Si plusieurs cotations existent, la première disponible dans cet ordre :
hypopnée avec désaturation ≥ 3 % seule (celle de la phase A) ; ≥ 3 % ou micro-éveil ; ≥ 4 %.

## Question 1 : erreur du capteur

- **Signal** : SpO2 à 1 Hz, règle de la phase A (`src/data/oximetry.py`, plage 50 à 100 %). Si le capteur
  donne une valeur toutes les 2 à 10 s, elle est maintenue jusqu'à la suivante, 10 s au plus. Au-delà de
  10 s, l'ODI (événements d'au moins 10 s) n'est pas calculable : question 1 seulement, sur les instants
  mesurés.
- **Alignement** : un décalage par nuit, entre −60 et +60 s, qui maximise la corrélation entre les deux
  SpO2. Une nuit dont le maximum tombe à un bord est écartée de la question 1, pas de la question 2 :
  l'ODI n'a pas besoin de l'alignement. Les mesures sans alignement sont publiées à côté.
- **Erreur** : capteur moins polysomnographie, sur les secondes valides des deux côtés.

| Mesure | Calcul | Valeur simulée (A2) |
|---|---|---|
| Erreur totale | Racine de la moyenne des carrés, par nuit | 3,5 % |
| Décalage de nuit | Écart-type entre nuits de la médiane de l'erreur | 2 % |
| **Erreur lente** | Par nuit, après retrait de la médiane : √(C(30 s) × e^0,5), où C est l'autocovariance ; 0 si C(30 s) ≤ 0 | 2,87 % |
| Durée de corrélation | Autocorrélation à 10, 30, 60, 120 et 300 s | 60 s |
| Pertes | Part du signal rejetée, durée des segments perdus | 32 %, 1 à 5 min |

La formule de l'erreur lente retrouve la valeur simulée si l'erreur suit le modèle de la phase A. On
publie la médiane entre nuits, avec un IC 95 % par bootstrap des nuits (1 000 tirages, graine 42).

- **Pendant et hors des désaturations** : l'erreur est aussi donnée séparément pendant les désaturations
  de la polysomnographie (élargies de 30 s) et en dehors. La phase A les suppose identiques ; un capteur
  qui lisse les baisses les rate précisément là où elles comptent.
- **Limite** : l'oxymètre de laboratoire a sa propre erreur ; celle du capteur est donc plutôt surestimée.
- **Contre-épreuve** (descriptive) : la simulation est relancée sur la SpO2 de polysomnographie des mêmes
  nuits, avec l'erreur lente, le décalage et les pertes mesurés (tirages de la phase A, graine 42). On
  compare son AUC à celle du vrai capteur (écart apparié, IC par bootstrap).

## Question 2 : dépistage

- **Indice** : ODI automatique de la phase A, inchangé (baisse d'au moins 3 points pendant au moins 10 s,
  par heure de signal valide).
- **Emplacement principal** : bras ou doigt si l'équipe l'a mesuré (le bras d'abord s'il y a les deux), sinon
  poignet. Le doigt ne compte que pour un capteur porté (bague) : l'oxymètre au doigt de la
  polysomnographie, comme chez le CSEM, est la référence. Le poignet est **toujours publié** à côté, même mauvais. Un verdict par source, sans regrouper
  les équipes.
- **Seuil principal : appris sur ce capteur, en deux plis croisés** (méthode du scénario C). Deux moitiés
  tirées au hasard (graine 42), stratifiées par classe ; le seuil appris sur l'une (celui qui maximise la
  moyenne de la sensibilité et de la spécificité, à égalité le plus bas) s'applique à l'autre, et
  inversement. Chaque nuit est lue une fois, avec un seuil appris sans elle.
- **Verdict** : fonction `judge` de `src/evaluation.py` (bootstrap des nuits, 1 000 tirages, graine 42),
  selon l'effectif ci-dessus. Les IC tiennent les deux seuils pour fixés : ils sont conditionnels à ces
  seuils et sous-estiment un peu l'incertitude. Si une moitié n'a pas les deux classes, le résultat est
  « non calculable ».
- **Comparaison, descriptive : seuil de la phase A sans réapprentissage**, repris de
  `results/faisabilite_odi.json` : poignet 33,58631024314787 (A2) ; bague ou bras 29,334216628022524 (A1).
  C'était le critère du 7 décembre ; il est publié dans tous les cas.
- **Autres lectures, descriptives** : AUC ; ODI de la polysomnographie des mêmes nuits au seuil A0
  (8,98892668451907) ; résultats par sévérité, et par pigmentation si elle est fournie.

**Pourquoi changer de seuil.** Les seuils A1 et A2 contiennent le bruit simulé : sans erreur lente, celui de
la montre serait de 10,7 au lieu de 33,6. Sur un capteur moins bruité, le seuil figé serait trop haut et
la sensibilité basse, sans que le signal soit en cause.

**Ce que ce changement coûte.** Un résultat réussi dira que la méthode marche **après réglage sur ce
capteur**, pas qu'elle marche sans réglage sur un capteur neuf. Seul le seuil de la phase A répond à cette
seconde question, c'est pourquoi il reste publié.

## Conséquences fixées avant le calcul

Question 1, sur la médiane de l'erreur lente au poignet :

| Erreur lente mesurée | Lecture |
|---|---|
| IC entièrement sous 2,87 % | La simulation était trop sévère sur ce point |
| IC contenant 2,87 % | Compatible avec la simulation |
| IC entièrement au-dessus de 2,87 % | La simulation était trop optimiste : la note de faisabilité est corrigée |

Contre-épreuve : les paramètres d'erreur sont mesurés et testés sur les mêmes nuits, c'est donc une description
et non une validation de la simulation. Si l'IC de l'écart d'AUC exclut 0, la note de faisabilité le signale
et ne cite plus la phase A seule comme estimation de ce que ferait une montre.

Question 2 :

| Résultat | Conséquence |
|---|---|
| Réussi (80 nuits ou plus par classe) | La piste est soutenue pour cet emplacement et ce capteur, après réglage du seuil ; à confirmer sur d'autres nuits |
| Réussi, et le seuil de la phase A passe aussi | Elle est soutenue même sans réglage |
| Critère non atteint au bras ou au doigt | L'oxymétrie portée n'est pas soutenue avec ce capteur ; l'oxymètre de laboratoire reste la référence |
| Critère non atteint au poignet, seul emplacement mesuré | Le poignet n'est pas soutenu ; la piste passe au bras ou au doigt |
| Sans verdict (moins de 80 nuits dans une classe) | Chiffres publiés avec leurs intervalles ; aucune décision produit |

Un verdict obtenu au bras ou au doigt ne dit rien de la montre. « Non atteint » veut dire que la borne basse ne
dépasse pas 60 % : cela peut venir du capteur ou d'un effectif trop faible, et on publie toujours l'intervalle.

## Déroulement

1. Accord écrit, puis réception.
2. **Contrôle de structure** : fichiers, fréquences, unités, durées, part de signal valide, nombre de
   nuits par classe. Ni erreur, ni ODI, ni lien entre SpO2 et IAH.
3. **Gel** : section datée (source, emplacement principal, règle de cotation, nuits), script et tests
   commités.
4. Précontrôle, puis **passage unique** avec l'accord de Marc (`src/single_pass.py`).
5. Publication des agrégats seuls, avec citation et relecture par l'équipe qui fournit les données.

## Ce que ce plan ne fait pas

- Ni nouveau modèle, ni réglage de l'algorithme d'ODI sur les données reçues.
- Pas d'accéléromètre (Stanford, Eindhoven) : c'est la suite du scénario C, dans un plan à part.
- Aucune collecte sur des personnes.

## Gel du 17 décembre 2026

Aucune donnée de capteur n'a été reçue ni lue à cette date. **On a décidé** : seuil appris en deux plis croisés
sur le vrai capteur, bras ou doigt en priorité sans écarter le poignet, séparation par patient, et protocole
entièrement figé avant la réception des données.

### 1. Figé avant la réception, et non plus après le contrôle de structure

Cette règle remplace les étapes 1 à 3 du « Déroulement ».

1. Le script du passage unique et ses tests, sur données synthétiques, sont commités **avant la réception**.
2. Accord écrit, puis réception.
3. Contrôle de structure, sans erreur du capteur, ni ODI, ni lien entre SpO2 et IAH.
4. Une section datée note la source, les emplacements présents, la cotation et l'effectif par classe. Elle **applique**
   les règles de ce plan, sans en choisir de nouvelles. Seule la lecture du format des fichiers peut être adaptée.
5. Précontrôle, puis passage unique.

Tout autre changement après la réception est écrit et daté, et le résultat concerné devient **exploratoire**, sans verdict.

### 2. Séparation par patient

- Une nuit par patient, la première. Les deux moitiés sont tirées **par patient**.
- Toutes les mesures d'un même patient (bras, doigt, poignet) restent dans la même moitié, pour tous les emplacements.
- Sans identifiant stable par patient, les questions 1 et 2 sont publiées en description, sans verdict.

### 3. Adapter un seuil n'est pas le valider

| Ce qu'on fait | Nom employé | Ce qu'on peut dire |
|---|---|---|
| Seuil appris en plis croisés sur la même source | **Adaptation du seuil** à ce capteur et à cette population | La méthode marche après réglage, dans cette source |
| Seuil de la phase A appliqué tel quel | **Transfert sans réglage** | Le seuil simulé convient, ou non, à ce capteur |
| Seuil appris sur toute la première source, figé, puis appliqué à une autre | **Validation indépendante** | Ce seuil se transporte à d'autres patients |

- Le résultat des plis croisés n'est **jamais** appelé « validation ». C'est une estimation locale, conditionnelle aux deux
  seuils. Un succès se lit « critère atteint après adaptation du seuil ».
- La validation indépendante demande une seconde source, avec d'autres patients, le même type de capteur et le même
  emplacement. Le seuil est commité avant d'ouvrir cette source ; même critère, 80 nuits par classe. Si le capteur
  ou l'emplacement change, le résultat est descriptif, car un échec pourrait venir de l'un ou de l'autre.

### 4. Comparer les emplacements

- Tous les emplacements reçus sont publiés dans le même tableau, avec les mêmes calculs, même si le résultat est mauvais.
- Chaque emplacement a son propre seuil, appris dans les mêmes moitiés. Le bras, ou à défaut le doigt, reste la
  lecture principale ; les autres n'ont pas de verdict, sauf le poignet s'il est le seul mesuré.
- Comparaison **sur les mêmes patients**, ceux dont la nuit est valide aux deux emplacements : écarts d'AUC, de sensibilité
  et de spécificité, IC 95 % par bootstrap apparié (1 000 tirages, graine 42, stratifié par classe). Descriptif.
- La part des nuits mesurables est donnée pour chaque emplacement : ne comparer que les nuits réussies avantagerait
  un capteur qui échoue souvent.
- Deux emplacements mesurés sur des patients ou par des équipes différents ne sont pas comparés directement.

### 5. Erreur lente : lecture principale hors des désaturations

Sur signal synthétique, un capteur sans dérive mais qui rate des désaturations de 60 s affiche une erreur lente de
2,6 points, presque la valeur simulée (2,87). Hors désaturations, la mesure donne 0. Les conséquences de la question 1
se lisent donc sur l'erreur lente **hors des désaturations** (élargies de 30 s) ; celle sur toute la nuit est publiée à côté.

### 6. Effectifs : estimation plus prudente

Le tableau du 11 décembre traite une classe à la fois, avec un seuil déjà connu. En comptant l'apprentissage du seuil et
les deux classes ensemble (`scripts/simulate_phase_b_sample_size.py`, scores fictifs, ordres de grandeur), la chance
d'atteindre le critère en plis croisés devient :

| Nuits par classe | AUC 0,76 (CSEM, poignet) | AUC 0,85 (montre simulée) | AUC 0,92 (CSEM, bras) |
|---|---|---|---|
| 80 | 7 % | 50 % | 95 % |
| 200 | 24 % | 89 % | 100 % |
| 400 | 46 % | 99 % | 100 % |

Au poignet, un critère non atteint serait donc attendu si l'AUC réelle est proche de 0,76.

### 7. Précisions sur la source de Séoul

90 inscrits, 53 analysés : 28 avec un IAH ≥ 15 et 25 en dessous, selon la cotation humaine. C'est donc une **description**.
Les témoins ont été choisis sans symptôme, ce qui facilite la séparation des classes : le résultat chez les 33 patients
seuls est publié à côté. Les nuits perdues sont comptées à part selon la cause (signal, batterie, oubli de la montre).
Déjà lu avant ce gel, face à l'IAH coté par un humain : AUC 0,931, sensibilité 79 %, spécificité 100 %.

### 8. Arrêt et reprise

- Sans nouvelles données au **30 janvier 2027**, cette phase se termine avec la note 1.1.
- Elle reste prête à reprendre : ce plan garde sa valeur, et la reprise suit les étapes de la section 1. Si des articles ou
  des données ont été lus entre-temps, une section datée le dit avant la réception.
- L'accéléromètre seul est arrêté. Il ne serait réévalué qu'avec de nouvelles données assez intéressantes, dans un plan à part.

## Précisions du script, 17 décembre 2026

Toujours avant toute donnée reçue. Le passage unique est écrit (`scripts/evaluate_phase_b.py`) et testé sur des signaux
fictifs. Il lit un format neutre (`src/data/phase_b_source.py`) : à la réception, seule la conversion vers ce format
s'écrit. Les règles ci-dessus ne changent pas ; ces points n'y étaient pas tranchés :

- **Cotation** : une seule pour toute la source, la première disponible dans l'ordre du plan. Un patient sans cette cotation
  est écarté et compté.
- **Moitiés** : tirées une seule fois, sur tous les patients dont l'IAH est connu, puis gardées pour tous les emplacements et
  pour la lecture à 2 h.
- **Capteur lent** : si l'intervalle médian entre deux mesures dépasse 10 s, l'ODI n'est pas calculé. La durée valide est
  alors le nombre de mesures multiplié par cet intervalle.
- **Contre-épreuve** : la simulation reprend l'erreur lente mesurée **hors des désaturations**, la lecture principale de la question 1.
- **Nuit absente** : un emplacement manquant chez un patient doit avoir une cause écrite, sinon le précontrôle s'arrête.
- **Réception** : la section datée s'intitule « Réception : nom de la source » et contient l'empreinte des données, affichée par
  le précontrôle. Sans elle, le passage est refusé.
