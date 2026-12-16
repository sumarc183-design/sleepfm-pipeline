# Prototype de stadification EDF du 16 décembre 2026

Objectif technique de la version 1.3. Préparer une sonde OSF disponible localement, sans évaluation de performance.
Utiliser uniquement les 400 sujets train du découpage PhysioNet 2018 existant, embeddings CLS 768 figés.
Aucune lecture des tests, de la réserve ou des cohortes externes. Régression ridge multiclasse sur cibles
indicatrices, variables centrées réduites, pénalité 1, intercept libre, sans réglage ni pondération.
Argmax parmi éveil, N1, N2, N3, REM. Aucun score de confiance.

Essai fonctionnel sur EDF synthétique uniquement. Grille de 30 secondes depuis zéro, queue exclue,
huit voies du contrat PhysioNet OSF obligatoires, quatre voies à zéro, conversion polyphase à 64 Hz
par époque, normalisation par nuit et écrêtage à six écarts types. Vérifier la forme et la finitude,
le refus des entrées incompatibles, les sorties CSV et PDF. Aucune conclusion scientifique ou clinique.

## Ajout du 16 décembre 2026, 10 h 30

- Plan écrit à 10 h 03, sonde apprise à 10 h 04, commit plus tard dans la journée : l'ordre n'est pas prouvé par Git.
- La fonction est prévue pour la version 1.2, et non 1.3.
- Relecture : le κ de la sonde a été calculé sur 80 de ses nuits d'apprentissage (0,748), pour vérifier l'ordre des
  classes. Ce n'est pas une mesure de performance.
- Le contrôle distingue désormais motifs bloquants et avertissements à accepter ; la préparation des signaux, la
  sonde et ses poids ne changent pas.
