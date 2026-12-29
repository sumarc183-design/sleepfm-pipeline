# Préparation réglementaire

29 décembre 2026 · Document de travail · Ne vaut ni qualification ni marquage. La qualification et la classe d'un
logiciel médical se décident avec un spécialiste, d'après sa destination : [règlement (UE) 2017/745](https://eur-lex.europa.eu/eli/reg/2017/745/oj/fra),
articles 2 et 5, annexe VIII règle 11, et [guide MDCG 2019-11 rév. 1](https://health.ec.europa.eu/document/download/b45335c5-1679-4c71-a91c-fc7a4d37f12b_en).

## 1. Destination aujourd'hui

**Outil de recherche, hors parcours de soin.** Le prototype Windows et les commandes estiment, à partir d'un EDF
enregistré dans un centre, les stades du sommeil et un IAH par l'oxymètre seul, pour des études rétrospectives et la
comparaison d'outils. Ses sorties ne servent ni au diagnostic, ni au dépistage, ni à une décision de soin, et le
rapport le dit en toutes lettres. Utilisateurs : équipes de recherche et professionnels du sommeil, sur leurs
propres données autorisées.

**Destination possible d'un produit, à qualifier.** Aide à la cotation d'une polysomnographie (stades, relus par un
professionnel) et estimation de la sévérité de l'apnée par l'oxymètre seul, recalée sur les nuits du centre. Un
logiciel qui fournit une information utilisée pour une décision diagnostique entre dans le champ de la règle 11 ; la
classe dépend de l'effet possible d'une erreur. Elle n'est pas décidée ici.

## 2. Analyse des risques (première version)

Chaque risque est relié à la protection en place et au test qui la vérifie.

| Risque | Effet possible | Protection en place | Vérification |
|---|---|---|---|
| Voie SpO2 absente, ambiguë, constante ou d'une autre unité lue comme une nuit normale | IAH faussement rassurant | Voie du profil, contrôle repris, refus motivé sans chiffre ni classe | `tests/test_centre_oximetry.py` |
| Nuit trop courte ou trop hachée | ODI dilué, classe trop basse | Abstention sous 4 h évaluables ou sous 90 % de la SpO2 valide évaluable | `tests/test_oximeter_estimate.py` |
| Rapport mêlant deux EDF, ou rapport incomplet | Résultat attribué au mauvais examen | Empreinte vérifiée après la dernière lecture ; publication en une fois | `tests/test_centre_session.py` |
| Échelle de recalage fausse (doublons, relation inversée, copiée ou modifiée) | IAH systématiquement faux dans un centre | Doublons refusés, pente positive exigée, sceau de l'échelle, centre et empreinte dans le rapport | `tests/test_oximeter_calibration.py` |
| ODI hors de l'étendue du recalage | Extrapolation | Avertissement dans le rapport | `tests/test_oximeter_calibration.py` |
| Modèle absent ou abîmé | Stades sans fondement | Empreintes d'OSF et de la sonde vérifiées avant calcul | `tests/test_centre_robustness.py` |
| Stades fins sans EEG | Stades faux présentés comme fiables | Huit voies de polysomnographie exigées ; stades sans EEG non proposés dans l'application | contrôle des voies requises |
| Données de patient hors du poste | Atteinte à la confidentialité | Calcul local, aucun envoi, paquet à liste fermée | [CONFIDENTIALITE.md](CONFIDENTIALITE.md) |
| Performance surestimée | Confiance excessive | Exactitude non mesurée sur l'appareil annoncée dans le rapport ; résultats négatifs publiés | [RESULTATS.md](RESULTATS.md) |

Restent à traiter avant un usage clinique : erreur de la cotation de référence (règle des hypopnées), dérive d'un
capteur dans le temps, usage hors du domaine du recalage (autre oxymètre, autre centre), facteurs humains de la
relecture.

## 3. Cycle de développement et de maintenance

- Chaque changement : un commit par tâche, tests automatiques sous Windows et Linux (CI), journal des changements
  (`CHANGELOG.md`), numéro de version unique (`src/version.py`) écrit dans chaque rapport.
- Chaque évaluation : plan gelé avec son code avant tout calcul, précontrôle, un seul passage, résultat publié tel
  quel, y compris défavorable ([plans](plans/README.md)).
- Chaque construction de l'application : liste fermée de fichiers, versions des bibliothèques verrouillées, empreintes
  des modèles vérifiées.
- Audits successifs consignés, constats suivis jusqu'à leur correction et leur test.

## 4. Évaluation clinique : ce qu'il faudrait

- Une étude sur les examens d'un centre partenaire, avec un protocole et un effectif justifiés, cotation de référence
  par des professionnels, critères fixés avant l'analyse.
- Pour l'oxymètre : les nuits d'un vrai capteur porté la même nuit qu'une polysomnographie ([phase B](plans/Plan%20phase%20B%20capteur%20r%C3%A9el%20apn%C3%A9e%2011-12.md)).
- Les résultats actuels, rétrospectifs et sur données publiques, en sont la préparation, pas le substitut.

## 5. Protection des données et responsabilités

Voir [CONFIDENTIALITE.md](CONFIDENTIALITE.md) : données restant sur le poste, conservation et effacement, partage des
responsabilités entre le centre (base légale, poste, conservation, règle de cotation) et l'éditeur (logiciel sans
envoi, contenu du paquet, documentation). Un contrat de pilote reprendrait ce partage, avec le responsable du
traitement côté centre.

## 6. Incidents

Un incident est un résultat faux, incohérent ou inattendu, une fuite possible de données ou un défaut de
l'application.

1. Le centre signale l'incident à l'éditeur avec le dossier de session concerné (`provenance.json`, `controle.json`,
   `oxymetrie.json`), sans EDF ni donnée nominative.
2. L'éditeur reproduit le cas sur des données synthétiques, en fait un test automatique, corrige, puis publie une
   version avec son journal.
3. Si le défaut a pu toucher d'autres sessions, l'éditeur indique au centre lesquelles retrouver, par version et
   empreinte des modèles.
4. Tant que l'outil reste un outil de recherche, aucun signalement de matériovigilance ne s'applique ; dans un usage
   clinique, la procédure du dispositif le prévoirait.
