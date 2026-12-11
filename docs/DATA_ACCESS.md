# Accès aux données NSRR (MESA, SHHS, CHAT)

## Ce qu'est le NSRR

Le National Sleep Research Resource (sleepdata.org) est le dépôt qui héberge
MESA, SHHS et CHAT sous forme de données dé-identifiées pour la recherche
secondaire. L'accès n'est pas un simple téléchargement : il passe par un
accord d'utilisation des données (Data Use Agreement).

## Procédure (à revérifier sur sleepdata.org au moment de la demande — le
processus peut évoluer)

1. Créer un compte gratuit sur https://sleepdata.org
2. Sur la page du dataset visé (ex. `/datasets/mesa`), cliquer sur
   "Request access" / "Data Access"
3. Remplir la demande : objectif de recherche, affiliation, usage prévu
   (recherche non commerciale vs. usage commercial — à déclarer honnêtement,
   MESA a un comité de revue plus strict que d'autres cohortes NSRR)
4. Signer le Data Use Agreement : pas de tentative de ré-identification,
   pas de redistribution, citation du dataset dans toute publication/rapport
5. Délai d'approbation : généralement quelques jours pour un DUA standard ;
   MESA peut demander une revue supplémentaire (plusieurs semaines) car
   c'est une cohorte multi-centres avec son propre comité de publication
6. Une fois approuvé : téléchargement via le site NSRR ou script
   (rsync/AWS S3 selon le dataset)

## Priorité de dépôt

1. **MESA** — évaluation sur une cohorte supplémentaire et indépendante.
   Ce n'est **pas** un préalable à la comparaison avec l'article SleepFM 2024,
   qui évalue déjà PhysioNet 2018 (section 4.6, tableau 8) ; MESA n'apparaît
   ni dans cet article ni dans le dépôt officiel.
2. **SHHS** — en parallèle ou juste après (évaluation à plus grande échelle)
3. **CHAT** — phase 2 (pédiatrie)

## État

Demande MESA et SHHS déposée le 2026-11-04 (n° 30917), **accès ouvert, vérifié le 2026-11-20** :
EDF et annotations MESA (2 056 nuits de la liste figée) et SHHS-1 (5 793) téléchargeables avec le
jeton personnel (`~/.nsrr_token`, jamais affiché ni commité). Téléchargement et extraction : **en local
seulement**, avec `scripts/run_nsrr_local.py` (EDF supprimés après lecture). Kaggle, utilisé en novembre et
début décembre 2026, ne l'est plus : il n'est pas déclaré dans la demande d'accès
([droits](DROITS_DONNEES.md#accord-nsrr-relu-le-9-décembre-2026)). sleepdata.org
n'envoie pas son certificat intermédiaire : il est joint dans `configs/certs/sectigo_dv_r36.pem`.

## Pourquoi ne pas attendre

Créer le compte sleepdata.org et déposer la demande MESA ne dépend
d'aucune autre étape technique — c'est purement administratif et c'est le
plus long délai. À lancer en parallèle du travail sur PhysioNet 2018, sans
bloquer la comparaison à l'article.
