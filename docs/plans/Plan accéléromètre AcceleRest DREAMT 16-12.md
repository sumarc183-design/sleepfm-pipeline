# Accéléromètre du poignet : encodeur AcceleRest sur DREAMT — plan du 16 décembre 2026

> **Statut : fixé le 16 décembre 2026**, commité avant tout calcul de score. **Analyse exploratoire et descriptive** :
> les 80 nuits et le résultat de la règle simple sont déjà connus. Aucun verdict sur le critère du projet.

Suite du scénario C ([plan du 7 décembre](Plan%20%C3%A9tude%20de%20faisabilit%C3%A9%20objet%20connect%C3%A9%20apn%C3%A9e%2007-12.md),
[résultats](../RESULTATS.md#faisabilité-objet-connecté-scénario-c--accéléromètre-du-poignet-sur-dreamt-10-décembre-2026)).

## Question

La règle simple du 10 décembre donne 62 % de sensibilité, 59 % de spécificité et une AUC de 0,76 sur 80 nuits.
**Un encodeur préentraîné tire-t-il plus de ce signal que la règle simple ?** On a décidé de faire cet essai, et un
seul, au lieu de régler la règle simple sur des nuits déjà lues.

## Pourquoi AcceleRest, et avec quelles limites

- [AcceleRest](https://doi.org/10.1038/s44323-026-00116-x) est préentraîné sur environ 700 000 jours d'accéléromètre de
  poignet (UK Biobank), avec un objectif centré sur la respiration.
- **L'encodeur n'a rien appris de DREAMT.** Les auteurs ont utilisé 39 nuits DREAMT pour leurs étages de prédiction,
  encodeur figé. Contrôle du 16 décembre : l'encodeur du fichier de préentraînement et celui livré avec leur détecteur
  respiratoire ont les mêmes poids, sauf une couche de normalisation de sortie. On prend celle du préentraînement.
- **Leurs étages de prédiction ne sont pas utilisés** : la liste de leurs 39 nuits n'est pas publiée, ni leur
  classifieur par nuit.
- Le choix de leur objectif de préentraînement a été fait sur une autre cohorte (TBI), pas sur DREAMT.
- Leur dépôt n'a pas de fichier de licence ; l'article annonce un usage académique. Usage de recherche, en local. Ni
  leur code ni leurs poids ne sont copiés dans ce dépôt : l'encodeur est réécrit après lecture de leur code, et donne la même sortie que le leur
  sur des signaux synthétiques (écart maximal 4·10⁻⁶).

## Données, inchangées

- Les **80 nuits** de la lecture principale du 10 décembre (39 d'IAH ≥ 15, 41 sous 15), avec les mêmes deux moitiés
  (graine 42). Le script refait d'abord la règle simple et s'arrête si le chiffre publié n'est pas retrouvé.
- **Nouveau : les colonnes d'événements sont lues** (apnée obstructive, centrale, hypopnée, événements multiples). Elles
  servent d'étiquettes pour apprendre, jamais d'entrée. L'IAH ne sert qu'aux moitiés, au seuil et à la lecture.
- Regardé avant ce plan, sans lien avec l'IAH : durée des événements annotés (médiane 15 à 29 s selon le type) et
  décalage entre mouvement et éveil (6 s en début de nuit, 31 s à la fin). Ce décalage va dans le même sens que la
  dérive d'horloge décrite par les auteurs.

## Méthode, fixée

1. **Signal** : 32 Hz d'origine, en g, ramené à 30 Hz, calibré sur la gravité (van Hees et al. 2014). Si la calibration
   est impossible, la nuit est gardée sans calibration et comptée.
2. **Représentation** : 256 valeurs par tranche de 30 s, moyenne des contextes de 128 min décalés de 16 min.
3. **Étiquettes** : horloge corrigée du facteur 0,9985 des auteurs ; tranche endormie si au moins la moitié de ses
   secondes dorment ; tranche respiratoire à partir de 5 s d'événement.
4. **Détecteur** : une régression logistique (C = 1, classes équilibrées) sur les valeurs centrées et réduites, apprise sur les
   tranches de sommeil de 40 nuits. **Un seul modèle, aucun réglage.**
5. **Score d'une nuit** : probabilité moyenne d'événement pendant le sommeil.
6. **Deux moitiés croisées** : le détecteur appris sur l'une lit l'autre, puis l'inverse. Le seuil de chaque moitié vient
   de scores internes croisés (cinq plis de nuits), avec la même règle de seuil que le 10 décembre.

## Mesures

**Principale** : écart d'AUC entre l'encodeur et la règle simple, sur les mêmes nuits. L'AUC est la moyenne des deux
moitiés, pour les deux méthodes, car deux détecteurs n'ont pas la même échelle. IC à 95 % par 1 000 rééchantillonnages des nuits,
dans chaque moitié et chaque classe, graine 42. Les détecteurs y sont tenus pour fixés : l'incertitude est un peu sous-estimée.

**Secondaires, sans conclusion propre** : sensibilité et spécificité avec IC, AUC toutes nuits confondues, corrélation
avec l'IAH, AUC du détecteur par tranche, et la même lecture sans le sommeil de la PSG (moyenne sur tout
l'enregistrement, comparée à l'indice par heure de signal valide).

## Lecture fixée avant le calcul

| IC à 95 % de l'écart d'AUC | Ce qu'on écrit | Suite |
|---|---|---|
| Entièrement au-dessus de 0 | Gain sur ces nuits, à confirmer sur d'autres | Demander des nuits d'un capteur plus récent, avec un nouveau plan |
| Contient 0 | Aucun gain démontré | Arrêt de l'accéléromètre seul sur DREAMT |
| Entièrement sous 0 | Moins bien que la règle simple | Arrêt de l'accéléromètre seul sur DREAMT |

Le résultat est publié dans les trois cas, à côté de celui du 10 décembre, qui ne change pas.

## Ce que cet essai ne dira pas

- **Seul un gros gain est visible.** D'après une simulation sans données réelles, un gain d'AUC de 0,10 serait détecté
  environ une fois sur deux (39 à 60 % des cas), un gain de 0,14 dans 70 à 88 % des cas. « Aucun gain démontré » ne
  voudra donc pas dire « égal ». Sans aucun gain, la règle en annoncerait un à tort dans 1 à 3 % des cas.
- Sans gain, on ne saura pas séparer la limite du bracelet (un pas de 1/64 g, proche de l'amplitude respiratoire)
  de celle de l'accéléromètre en général.
- Les chiffres des auteurs (sensibilité 66 % [52 ; 80], spécificité 81 % [73 ; 87] pour un IAH ≥ 15) viennent d'autres
  patients et d'autres capteurs : ils ne servent pas de comparaison.

## Passage

`scripts/evaluate_wrist_accelerest.py` : `--extract` prépare les représentations sans lire l'IAH, `--precheck-only` contrôle
les fichiers, puis **un seul passage avec l'accord de Marc**, après le commit du plan et du code. Aucun second essai avec
d'autres réglages sur DREAMT, quel que soit le résultat. Représentations dans `embeddings/`, valeurs par nuit dans
`prive/`, agrégats dans `results/accelerest_dreamt.json`.
