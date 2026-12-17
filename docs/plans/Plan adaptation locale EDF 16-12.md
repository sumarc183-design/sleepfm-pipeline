# Adaptation locale EDF, 16 décembre 2026

Essai fonctionnel sur signaux et annotations synthétiques uniquement. Aucune cohorte de recherche.
Vérifier la séparation des patients, l’alignement exact des fenêtres depuis zéro, les doublons,
la sauvegarde indépendante et la réutilisation de la sonde. Aucun ajustement après lecture du test.

Le centre fixe au préalable dans un manifeste les lots train et test par pseudonyme stable.
Annotations de référence indépendantes en cinq classes sur toutes les fenêtres de 30 secondes.
Même grille, huit voies, OSF figé et ridge multiclasse de pénalité 1 que le prototype PhysioNet.
Apprentissage sur train seulement. Sur test, mêmes fenêtres pour les deux sondes. Accumuler
les matrices de confusion et calculer le kappa de Cohen global et la proportion d’accord.
Kappa non estimable si dénominateur nul. Résultats descriptifs, sans seuil ni sélection automatique.
Les données réelles nécessiteront un protocole propre au centre avant l’étude.
