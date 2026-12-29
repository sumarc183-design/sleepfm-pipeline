"""Erreurs communes de l'application.

`InputError` : donnée d'entrée refusée (EDF, voie, tableau de recalage) ; son message s'adresse à l'utilisateur.
Les fonctions la lèvent ; seules les commandes la changent en sortie de programme (`SystemExit`),
et l'interface en `UserError` ou en motif d'abstention. Une fonction ne quitte donc jamais le programme.
"""


class InputError(ValueError):
    """Donnée d'entrée refusée ; message destiné à l'utilisateur, sans trace technique."""
