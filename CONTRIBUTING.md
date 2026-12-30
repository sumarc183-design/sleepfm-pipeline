# Contribuer

*English: questions and bug reports are welcome as GitHub issues, in French or English. Code contributions
need a prior written agreement, because the code is "all rights reserved".*

## Poser une question ou signaler un problème

Ouvrez un [ticket](https://github.com/sumarc183-design/sleepfm-pipeline/issues/new/choose) avec le modèle
« Problème » ou « Question ». Pour un problème, joignez la version (`src/version.py` ou le titre de la
fenêtre), le système, la commande lancée et le message affiché ([messages et quoi faire](docs/ERREURS.md)).

**Ne joignez jamais de données de patient** : ni EDF, ni annotations, ni rapport, ni capture d'un
hypnogramme réel. Un fichier de démonstration suffit : `sleepfm-predict --demo --out prive/demo` ou le bouton « Essayer la démo ».

Faille de sécurité ou fuite de données : pas de ticket public, voir [SECURITY.md](SECURITY.md).

## Proposer du code

Le code est publié en « tous droits réservés » ([LICENSE](LICENSE)). Une demande de fusion n'est acceptée
qu'après un accord écrit sur son usage : ouvrez d'abord un ticket qui décrit le changement.

Une fois l'accord donné :

```bash
python -m pip install -r requirements-dev.txt
python -m ruff format . && python -m ruff check .
python -m pytest -q
```

- Un changement par demande, avec ses tests, et une ligne dans [CHANGELOG.md](CHANGELOG.md).
- Fichiers texte en UTF-8, fins de ligne LF.
- Les résultats publiés suivent un plan figé avant calcul et un passage unique
  ([docs/plans/](docs/plans/)) : un changement ne réajuste jamais un seuil après avoir vu un résultat.

## Partenariats

Centre de sommeil, laboratoire ou fabricant : voir [docs/PARTENAIRES.md](docs/PARTENAIRES.md)
([English](docs/PARTNERS.md)).
