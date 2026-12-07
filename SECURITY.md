# Sécurité et données

## Signaler un problème

Ce dépôt est privé et reste un projet de recherche. Pour signaler une faille, une fuite de données ou
un secret exposé, n'ouvrez pas de ticket public : utilisez le signalement privé de GitHub (onglet
« Security », « Report a vulnerability ») ou écrivez directement au mainteneur. Une réponse est donnée
sous 7 jours ouvrés.

## Ce qui ne doit jamais entrer dans le dépôt

- **Données de patients** : signaux, annotations, fiches ou prédictions par nuit issus de NSRR
  (MESA, SHHS), de PhysioNet ou de PSG-Audio. Ils restent dans `data/`, `embeddings/` ou `prive/`,
  ignorés par Git. Seuls des résultats agrégés sont publiés (voir [docs/DROITS_DONNEES.md](docs/DROITS_DONNEES.md)).
- **Secrets** : jeton NSRR (`~/.nsrr_token`), jetons GitHub ou Kaggle. Ils ne sont ni commités, ni
  affichés, ni écrits dans un journal.
- **Poids restreints** : les poids tiers sont téléchargés depuis leur source officielle et vérifiés par
  empreinte, pas redistribués ici.

En cas de commit accidentel de l'un de ces éléments : révoquer le secret immédiatement, prévenir le
mainteneur, puis réécrire l'historique concerné.

## Intégration continue

La CI ne lit que le code du dépôt (`permissions: contents: read`), ses Actions sont épinglées par SHA
et elle n'utilise que des données synthétiques. Aucun secret n'est requis pour la faire tourner.

## Usage clinique

Aucun résultat de ce dépôt n'est validé pour un usage clinique ou diagnostique (voir
[docs/MODEL_CARD.md](docs/MODEL_CARD.md)).
