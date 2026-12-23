# Pouls optique du poignet : encodeur PaPaGei sur DREAMT — plan du 23 décembre 2026

> **Statut : gelé le 23 décembre 2026**, avec son code et ses tests, avant tout calcul de score.
> **Analyse exploratoire et descriptive** : les 80 nuits, leur IAH et les résultats de l'accéléromètre sont déjà connus.
> Aucun verdict sur le critère du projet (moins de 80 nuits par classe).

Suite du scénario C ([plan du 7 décembre](Plan%20%C3%A9tude%20de%20faisabilit%C3%A9%20objet%20connect%C3%A9%20apn%C3%A9e%2007-12.md))
et de l'essai AcceleRest ([plan du 16 décembre](Plan%20acc%C3%A9l%C3%A9rom%C3%A8tre%20AcceleRest%20DREAMT%2016-12.md)).

## Question

Sur un vrai bracelet porté pendant une polysomnographie, l'accéléromètre seul donne une AUC de 0,76 (règle simple) et
0,77 (AcceleRest) pour un IAH ≥ 15, sans gain démontré de l'encodeur. **Le pouls optique du même bracelet, lu par un
encodeur préentraîné, détecte-t-il mieux l'apnée modérée à sévère que l'accéléromètre ?** C'est la seule voie de
capteur réel déjà en main : un signal moins riche qu'une polysomnographie, sans oxymétrie.

## Pourquoi PaPaGei, et avec quelles limites

- [PaPaGei](https://arxiv.org/abs/2410.20542) (ICLR 2025) est un encodeur de pouls optique préentraîné sur environ
  57 000 heures de signal. Le modèle PaPaGei-S (`ResNet1DMoE`) est utilisé tel quel, encodeur figé.
- **L'encodeur n'a rien appris de DREAMT** : ses poids viennent de VitalDB, MIMIC-III et MESA
  ([Zenodo](https://zenodo.org/records/13983110)). MESA y figure : aucun essai de ce plan ne porte sur MESA.
- Accord des auteurs obtenu le 23 décembre 2026 pour les poids et pour DREAMT ; les réponses écrites vont dans `prive/`.
- Code officiel de PaPaGei, commit `0c537dad4d2850e15b724260de820dd68d77f0b0`, utilisé tel quel dans un environnement à
  part (`../outils-comparaison/papagei-env`, versions dans `papagei-env-versions.txt`, pyPPG 1.0.73) ; seuls le
  chargement des poids sur processeur et la lecture de DREAMT sont écrits ici. Poids PaPaGei-S : SHA-256
  `79d68671e51bdc951fee853e5a8241099e38148ff26ed888b843849332e0b988`, 5,8 millions de paramètres.
- Le bracelet de DREAMT (Empatica E4) donne le pouls optique à 64 Hz, sans saturation en oxygène. **Ce plan ne mesure pas
  l'oxymétrie**, qui reste le signal le plus fort pour l'apnée ([phase B](Plan%20phase%20B%20capteur%20r%C3%A9el%20apn%C3%A9e%2011-12.md)).

## Données, inchangées

- Les **80 nuits** de la lecture principale du 10 décembre (39 d'IAH ≥ 15, 41 sous 15), avec les mêmes deux moitiés
  (graine 42). Le script refait d'abord la règle simple de l'accéléromètre et s'arrête si le chiffre publié n'est pas
  retrouvé.
- Colonnes d'événements (apnée obstructive, centrale, hypopnée, événements multiples) : étiquettes pour apprendre,
  jamais une entrée, comme le 16 décembre. L'IAH ne sert qu'aux moitiés, au seuil et à la lecture.

## Méthode, fixée

1. **Signal** : colonne `BVP`, 64 Hz, ramenée à 125 Hz, puis le prétraitement publié de PaPaGei (filtrage et
   normalisation par segment). Segments de 10 s sans chevauchement.
2. **Représentation** : sortie de l'encodeur pour chaque segment ; une tranche de 30 s reçoit la moyenne de ses trois
   segments. Une tranche avec un segment manquant est écartée et comptée.
3. **Étiquettes** : les mêmes que le 16 décembre (horloge corrigée du facteur 0,9985 ; tranche endormie si au moins la
   moitié de ses secondes dorment ; tranche respiratoire à partir de 5 s d'événement).
4. **Détecteur** : une régression logistique (C = 1, classes équilibrées) sur les valeurs centrées et réduites, apprise
   sur les tranches de sommeil de 40 nuits. **Un seul modèle, aucun réglage.**
5. **Score d'une nuit** : probabilité moyenne d'événement pendant le sommeil.
6. **Deux moitiés croisées**, et seuil de chaque moitié tiré de scores internes croisés (cinq plis de nuits), avec la
   même règle de seuil que le 10 décembre.

## Mesures

**Principale** : écart d'AUC entre PaPaGei et la règle simple de l'accéléromètre, sur les mêmes nuits, avec le même
calcul que le 16 décembre (moyenne des deux moitiés ; IC à 95 % par 1 000 rééchantillonnages des nuits, dans chaque
moitié et chaque classe, graine 42 ; détecteurs tenus pour fixés).

**Secondaires, sans conclusion propre** :
- écart d'AUC face à AcceleRest, à partir de ses scores par nuit déjà calculés ;
- sensibilité et spécificité avec IC, corrélation avec l'IAH, AUC du détecteur par tranche ;
- **coût de déploiement** : nombre de paramètres et taille de l'encodeur, secondes de calcul par nuit sur ce PC sans
  carte graphique, à côté de la règle simple et d'AcceleRest ;
- **stades en quatre classes** (veille, léger N1-N2, profond N3, paradoxal), même régression logistique sur les tranches
  de 30 s, mêmes moitiés : κ de PaPaGei, d'AcceleRest et des deux réunis. Repère seulement, sans seuil de réussite.

Les chiffres publiés des montres du commerce (Apple : sensibilité 66 %, spécificité 98 % ; Samsung : 83 % et 88 %, pour
un IAH ≥ 15) viennent d'autres patients, d'autres capteurs et d'autres références : ils situent le résultat, ils ne
servent pas de comparaison.

## Lecture fixée avant le calcul

| IC à 95 % de l'écart d'AUC (principal) | Ce qu'on écrit | Suite |
|---|---|---|
| Entièrement au-dessus de 0 | Le pouls optique fait mieux que l'accéléromètre sur ces nuits, à confirmer sur une autre source | Demander des nuits de pouls optique à une autre équipe, avec un nouveau plan |
| Contient 0 | Aucun gain démontré du pouls optique | Le poignet sans oxymétrie s'arrête sur DREAMT ; la phase B (oxymétrie) reste la voie |
| Entièrement sous 0 | Moins bien que l'accéléromètre | Même suite |

Le résultat est publié dans les trois cas, à côté de ceux du 10 et du 16 décembre, qui ne changent pas.

## Ce que cet essai ne dira pas

- **Seul un gros gain est visible**, comme le 16 décembre : un gain d'AUC de 0,10 serait détecté environ une fois sur
  deux. « Aucun gain démontré » ne voudra pas dire « égal ».
- Ce n'est **pas une validation indépendante** : les nuits et leur IAH sont déjà connus, et le détecteur est appris sur
  la même source.
- Aucun essai avec d'autres réglages sur DREAMT, quel que soit le résultat.

## Passage

`scripts/evaluate_wrist_papagei.py` : les représentations sont préparées par
`scripts/extract_papagei_dreamt.py`, sans lire l'IAH (une dizaine de secondes par nuit sur ce PC), `--precheck-only` contrôle les fichiers, puis **un seul passage avec l'accord de Marc**, après le
commit du plan et du code. Représentations dans `embeddings/`, valeurs par nuit dans `prive/`, agrégats dans
`results/papagei_dreamt.json`.

## Gel du plan

Gelé le 23 décembre 2026, avant tout calcul de score sur le pouls optique. Rien d'autre ne change dans ce plan.

- Poids de PaPaGei-S : SHA-256 `79d68671e51bdc951fee853e5a8241099e38148ff26ed888b843849332e0b988` (`models/papagei/papagei_s.pt`).
- Code officiel de PaPaGei : commit `0c537dad4d2850e15b724260de820dd68d77f0b0`.
- Script d'extraction : SHA-256 `d0cc6533b8cf818de073508bd7697293455ab43caa08572d9d49852d98a007f2` ; représentations des 100 nuits déjà préparées, sans lecture de l'IAH ni des événements.
- Nuits, moitiés et règle simple de l'accéléromètre : celles du 16 décembre, recalculées et comparées par le script.

## Sources

[PaPaGei, article](https://arxiv.org/abs/2410.20542) · [PaPaGei, code](https://github.com/Nokia-Bell-Labs/papagei-foundation-model) ·
[PaPaGei, poids](https://zenodo.org/records/13983110) · [DREAMT](https://physionet.org/content/dreamt/) ·
[Apple, validation](https://apple.com/health/pdf/sleep-apnea/Sleep_Apnea_Notifications_on_Apple_Watch_September_2024.pdf) ·
[Samsung, décision FDA DEN230041](https://www.accessdata.fda.gov/cdrh_docs/reviews/DEN230041.pdf)
