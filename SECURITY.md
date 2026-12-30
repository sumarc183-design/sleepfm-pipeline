# Sécurité et données

## Signaler un problème

SleepFM Pipeline est un projet de recherche. Pour signaler une faille, une fuite de données ou un secret exposé,
n'ouvrez pas de ticket public : utilisez le [signalement privé de GitHub](https://github.com/sumarc183-design/sleepfm-pipeline/security/advisories/new)
(onglet « Security », « Report a vulnerability »), visible du seul mainteneur. Une réponse est donnée
sous 7 jours ouvrés.

## Ce qui ne doit jamais entrer dans le dépôt

- **Données à accès restreint** : signaux, annotations, listes d'identifiants, fiches ou prédictions par nuit
  issus de NSRR (MESA, SHHS) ou de DREAMT, et fiches par patient de PSG-Audio. Ils restent dans `data/`, `embeddings/` ou `prive/`,
  ignorés par Git ; seuls des résultats agrégés en sont publiés (voir [docs/DROITS_DONNEES.md](docs/DROITS_DONNEES.md)).
- **Secrets** : jeton NSRR (`~/.nsrr_token`), jetons GitHub ou Kaggle. Ils ne sont ni commités, ni
  affichés, ni écrits dans un journal.
- **Poids tiers** : ceux de SleepFM et d'OSF sont téléchargés depuis leur source officielle et vérifiés par
  empreinte (`scripts/setup_models.py`, `scripts/setup_sleepfm.sh`), pas redistribués ici.

## Ce que le dépôt contient

Des données dérivées de bases ouvertes sous licence ODC-BY (PhysioNet 2018 et UCDDB) : prédictions par
fenêtre ou par nuit (`results/*.npz`), sondes entraînées (`models/`, `results/*.joblib`, et la sonde des stades de l'application jointe à la
version publiée) et pages HTML
avec des extraits de signaux. Les identifiants sont ceux, anonymes, de ces bases publiques. Les anciennes
étiquettes `v0.2.0` à `v0.4.0` contiennent aussi des listes d'identifiants NSRR, retirées depuis
([détail](configs/NSRR_LISTES.md)).

En cas de commit accidentel de l'un de ces éléments : révoquer le secret immédiatement, prévenir le
mainteneur, puis réécrire l'historique concerné.

## Intégration continue

La CI ne lit que le code du dépôt (`permissions: contents: read`), ses Actions sont épinglées par SHA
et elle n'utilise que des données synthétiques. Aucun secret n'est requis pour la faire tourner.

## Usage clinique

Aucun résultat de ce dépôt n'est validé pour un usage clinique ou diagnostique (voir
[docs/MODEL_CARD.md](docs/MODEL_CARD.md)).
