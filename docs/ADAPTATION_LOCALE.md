# Adapter la stadification aux enregistrements d’un centre

Fonction expérimentale de [SleepFM pour Windows](INTERFACE.md). Essais sur EDF synthétiques.
Dans l’application, aucun bénéfice démontré sur les données d’un centre. Hors de l’application, la même idée
(sonde d’OSF réapprise sur 100 nuits notées du centre) a été mesurée à Athènes et à La Haye : au-dessus des outils
existants tels quels, sous SLEEPYLAND réappris sur les mêmes nuits
([résultats](https://github.com/sumarc183-design/sleepfm-pipeline/blob/main/docs/RESULTATS.md#athènes-psg-audio-23-décembre-2026--au-dessus-des-outils-tels-quels-pas-des-outils-réappris)).
Les résultats restent hors du parcours de soin.

## Préparer le lot

Définir le protocole du centre avant tout calcul, avec les autorisations nécessaires, la taille du lot et
la répartition des patients. Utiliser uniquement des données locales autorisées, avec une référence humaine
indépendante. La sonde de référence utilise les données d’apprentissage PhysioNet 2018. Écarter tout
chevauchement avec ces données. L’application ne peut pas vérifier l’identité réelle des personnes.

Créer un dossier protégé contenant les EDF, leurs annotations et un manifeste CSV UTF-8.
Utiliser un pseudonyme stable par patient, y compris si plusieurs nuits lui appartiennent.
Exemple de structure, sans valeur de recommandation sur les effectifs.

```csv
patient,lot,edf,annotations
P01,train,nuit01.edf,nuit01.csv
P01,train,nuit02.edf,nuit02.csv
P02,test,nuit03.edf,nuit03.csv
```

Chaque CSV d’annotations doit commencer à zéro et couvrir toutes les fenêtres complètes de 30 secondes
dans l’ordre. Le fragment final de moins de 30 secondes reste exclu. Exemple pour les 150 premières secondes.

```csv
debut_s,fin_s,stade
0,30,Éveil
30,60,N1
60,90,N2
90,120,N3
120,150,REM
```

Ces cinq libellés sont les seuls acceptés. Les cinq stades doivent être représentés dans l’ensemble
d’apprentissage. Les exports de prédiction et de relecture de l’application ne sont pas des références.
Vérifier manuellement la correspondance des paires EDF et CSV et l’origine temporelle des annotations.

## Dans l’application

1. Ouvrir `SleepFM.cmd`. Choisir si nécessaire le [profil JSON](IMPORT_EDF.md) commun au lot.
2. Cliquer sur **Adapter au centre** et sélectionner le manifeste. Un motif bloquant sur un EDF suspend le lot,
   avec la ligne du manifeste en cause. Les avertissements (bornes atteintes, unité absente…) s’affichent nuit par
   nuit et doivent être confirmés avant le calcul ; le rapport compte les nuits acceptées avec un avertissement.
   Vérifier les effectifs par patient et par nuit. Un patient ne peut pas figurer dans les deux lots.
3. Cliquer sur **Entraîner et comparer**. OSF reste figé. Seule la régression ridge est ajustée sur
   les nuits train. Les deux sondes sont comparées sur les mêmes fenêtres test. Le calcul peut être long.
4. Consulter **Ouvrir le dossier du modèle**. Garder ensemble `centre.npz` et `comparaison.json` dans
   `adaptations/` du dossier des données (`%LOCALAPPDATA%\SleepFM-Recherche`, ou `prive/` depuis le dépôt). Chaque exécution crée un dossier distinct. Le modèle contient des empreintes
   par nuit. Conserver ces fichiers confidentiels et ne charger que des modèles de confiance.
5. Pour une nouvelle nuit, ouvrir l’EDF avec le même profil. Choisir **Avec une sonde locale…** puis
   `centre.npz`. **Analyser avec PhysioNet** utilise toujours la référence. Le PDF indique l’origine
   de la sonde. Le logiciel refuse les fichiers ou signaux préparés identiques à ceux du lot local.

## Interpréter la comparaison

Le rapport donne les effectifs et deux matrices de confusion, avec les annotations en lignes et les
prédictions en colonnes, dans l’ordre indiqué par `classes`. L’accord brut est la fraction de fenêtres
correctes. Le kappa de Cohen corrige l’accord attendu au hasard. Il vaut `null` s’il est indéfini.
Les fenêtres sont regroupées sur le lot test, donc une nuit plus longue pèse davantage.

Ces mesures sont descriptives, sans intervalle de confiance ni décision de supériorité. L’application
ne garantit pas un effectif suffisant et ne verrouille pas le lot contre une nouvelle exécution.
Ne pas modifier les réglages à partir des résultats du test. Le [plan du prototype](plans/Plan%20adaptation%20locale%20EDF%2016-12.md)
couvre la vérification technique sur données synthétiques.
