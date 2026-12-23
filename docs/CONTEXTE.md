# Contexte : besoin, acteurs et cadre

Ce document situe le projet pour un futur collaborateur : le besoin auquel il répond, les solutions qui
existent déjà, et le cadre réglementaire qu'un hôpital ou un industriel évoquera dès le premier échange.
Ce n'est pas une étude de marché. Depuis le 23 décembre 2026, l'usage commercial des données et des modèles
utilisés est accordé (voir [DROITS_DONNEES.md](DROITS_DONNEES.md)).

Sources lues le 30 novembre 2026. Les liens sont donnés pour chaque fait. Une autorisation, une loi ou
un chiffre peuvent changer : vérifier à nouveau avant de les citer à l'extérieur. Ce n'est pas un avis
juridique.

## Le besoin

- **Dans le monde** : environ 936 millions d'adultes de 30 à 69 ans auraient une apnée obstructive du
  sommeil légère à sévère, dont 425 millions modérée à sévère (IAH ≥ 15, le seuil retenu dans ce projet).
  Estimation de Benjafield et al., *Lancet Respiratory Medicine*, 2019, financée par ResMed, un fabricant
  d'appareils contre l'apnée. ([PubMed](https://pubmed.ncbi.nlm.nih.gov/31300334/))
- **En France** : d'après les enquêtes de 2007-2008 de Santé publique France, 4,9 % des adultes ont des
  symptômes évocateurs, mais seulement 2,4 % ont un diagnostic, et 15 % des personnes symptomatiques ont
  déjà eu un enregistrement du sommeil. Les données sont anciennes.
  ([Santé publique France](https://www.santepubliquefrance.fr/determinants-de-sante/sommeil/documents/article/le-syndrome-d-apnees-du-sommeil-en-france-un-syndrome-frequent-et-sous-diagnostique))
- **Le goulot** : le diagnostic repose sur un enregistrement du sommeil (polygraphie ou polysomnographie),
  long à faire et à lire. Il n'existe pas, à notre connaissance, de chiffre national récent sur les
  délais. Les sources locales parlent de **plusieurs mois** d'attente : un protocole d'étude de l'AP-HP
  ([AP-HP](https://www.aphp.fr/registre-des-essais-cliniques/evaluation-de-la-performance-clinique-dapnealr-un-dispositif-medical))
  et l'ouverture d'un centre du sommeil à Brest en avril 2026, motivée par des délais d'attente
  croissants ([ELSAN](https://www.elsan.care/fr/presse/troubles-du-sommeil-une-nouvelle-reponse-face-des-delais-dattente-croissants-brest)).

## Les acteurs existants

| Catégorie | Exemple | Statut | Différence avec ce projet |
|---|---|---|---|
| Lecture automatique des polysomnographies | EnsoSleep (EnsoData) | Autorisé par la FDA (510(k)), certifié par le programme de l'AASM pour la lecture automatique | Produit commercial et fermé, validé par son fabricant. Ici : une méthode ouverte qui mesure ce qui se transfère d'un centre à l'autre. ([AASM](https://aasm.org/aasm-announces-first-autoscoring-certification-awarded-to-ensodata/)) |
| Montre avec alerte apnée | Samsung Galaxy Watch | Autorisation De Novo de la FDA, février 2024 : évaluation du risque d'apnée modérée à sévère, en vente libre | Grand public, capteurs au poignet. Ici : polysomnographies de laboratoire. ([FDA](https://www.accessdata.fda.gov/cdrh_docs/reviews/DEN230041.pdf)) |
| Montre avec alerte apnée | Apple Watch | Autorisation 510(k) de la FDA du 13 septembre 2024 (K240929), en vente libre : sensibilité 66,3 % pour l'apnée modérée à sévère, spécificité 98,5 % | Idem. Le choix d'une spécificité très haute, au prix de la sensibilité, illustre le compromis d'un dépistage grand public. ([FDA](https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfPMN/pmn.cfm?ID=K240929)) |
| Stadification automatique ouverte | U-Sleep, l'ensemble SLEEPYLAND (neuf modèles), YASA | Outils de recherche gratuits ; code SLEEPYLAND sous MIT, YASA sous BSD-3 ; poids SLEEPYLAND sans licence propre trouvée (ajout du 23 décembre 2026) | Ce sont les outils auxquels OSF est comparé. Avant tout passage sur des nuits jamais lues, SLEEPYLAND adapté au centre fait mieux qu'OSF ([résultat](RESULTATS.md#réglage-avant-le-gel--choix-22-décembre-2026--e0-reste)). |
| Modèles de fondation du sommeil | SleepFM, OSF | Publications de recherche, code et poids sous licence MIT | Ce sont les modèles que ce projet évalue, sans les réentraîner. |

**Notre place** : ce projet n'est pas un concurrent de ces produits. Il apporte une évaluation
indépendante des modèles de fondation et un protocole d'adaptation à un nouveau centre, avec son coût
mesuré ([ADAPTATION_CENTRE.md](ADAPTATION_CENTRE.md)). Les montres montrent aussi que la piste « objet
connecté » intéresse les industriels : c'est la suite envisagée, après une étude de faisabilité.

## Cadre réglementaire et données

### Dispositif médical (Europe)

- Un logiciel qui fournit des informations utilisées pour un diagnostic relève du règlement (UE)
  2017/745 sur les dispositifs médicaux. Selon sa règle 11, il est au moins en **classe IIa**. Un
  logiciel de diagnostic de l'apnée est cité en exemple de classe IIa ou plus.
  ([règlement (UE) 2017/745, annexe VIII](https://eur-lex.europa.eu/eli/reg/2017/745/oj))
- Une proposition de révision de la Commission européenne (COM(2025) 1023) ferait partir les logiciels
  de la classe I, avec une classe plus haute selon la gravité de la situation clinique. Elle n'était pas
  adoptée en octobre 2026 : elle était encore en commission au Parlement européen, et une adoption est
  évoquée pour 2027. La règle 11 actuelle s'applique donc pleinement.
  ([Deemed Consulting, octobre 2026](https://www.deemedconsulting.com/insights/2026-10-05-eu-mdr-ivdr-targeted-revision-proposal-status))
- Un produit demanderait notamment un système qualité (norme ISO 13485), un cycle de vie logiciel
  maîtrisé (IEC 62304), une gestion des risques et une évaluation clinique. **Aucune démarche n'est
  engagée** : le projet reste de la recherche, et ses résultats ne doivent pas servir au diagnostic.

### Données de santé (France)

- Une recherche sur des données de soin déjà collectées, sans intervention sur le patient, peut suivre
  la **méthodologie de référence MR-004** de la CNIL : le responsable déclare s'y conformer, sans demande
  d'autorisation préalable, à condition de respecter la liste des données permises et ses règles de
  sécurité. Sinon, il faut une autorisation de la CNIL.
  ([CNIL, MR-004](https://www.cnil.fr/sites/cnil/files/2024-01/mr-004.pdf))
- L'hébergement de données de santé pour le compte d'un tiers demande un hébergeur certifié **HDS**.
  Faire tourner le pipeline dans le centre, en ne partageant que des résultats agrégés, évite de
  transférer les données.
- Pour les cohortes américaines (MESA, SHHS), l'accord d'utilisation de la NSRR s'applique : pas de
  republication ni de tentative de réidentification.

## Limites de ce relevé

- Le statut de la révision européenne vient d'un cabinet de conseil, pas d'un texte officiel. À
  revérifier sur le site du Parlement européen avant de le citer, car un vote est attendu en
  décembre 2026.
- Les délais de diagnostic en France ne reposent que sur des sources locales. Un chiffre national
  demanderait les données de l'Assurance maladie ou d'une enquête auprès des centres.
- Les chiffres de prévalence sont anciens (France) ou financés par un industriel (monde).
