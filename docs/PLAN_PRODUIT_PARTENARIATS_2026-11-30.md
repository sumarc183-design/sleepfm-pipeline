# SleepFM — plan produit et partenariats

30 novembre 2026 · Document de travail interne

## Offre à tester

**Évaluer sur les données d’un centre du sommeil la transférabilité d’une stadification automatique, mesurer le coût d’adaptation et livrer une décision motivée.** L’offre mobilise le pipeline existant, la fiche partenaires et le protocole d’adaptation. Elle prend la forme d’une étude rétrospective de recherche avec un centre. Les sorties restent dans le cadre de l’étude, hors parcours de soin.

La première étape est un essai technique de compatibilité sur 10 à 20 examens déjà annotés, sous réserve du cadre institutionnel et de l’accès autorisé. Il vérifie les exports EDF, les canaux, les fréquences, la référence de stadification, le taux de traitement et les temps de préparation. Cet effectif sert uniquement à tester le flux. Fixer ensuite le nombre d’examens de l’évaluation, la séparation par patient, les critères et l’outil de comparaison avant le calcul.

Le livrable partenaire tient en trois pièces.

1. Un inventaire des formats, logiciels et incompatibilités, avec temps et causes de rejet.
2. Un rapport agrégé comparant la méthode à la référence et, si disponible, au logiciel en place. Prévoir un relevé comparatif du temps de travail sur des cas appariés avec et sans assistance, hors soin.
3. Une décision sur la suite de la collaboration, avec limites, coût observé et conditions de transfert. Le protocole définit aussi la restitution des résultats négatifs.

La stadification est le premier périmètre. L’apnée reste une piste de recherche séparée : la règle réapprise sur MESA a échoué sur SHHS-1 le 1er décembre 2026. Le repère de 800 nuits provient d’une seule cohorte et d’un seul tirage à cette taille. Tout usage commercial exige d’examiner les droits du code, des poids et des données ainsi que la destination du produit.

## Partenaires et marché français

| Acteur | Rôle proposé | Première demande |
| --- | --- | --- |
| Tuteur et équipe académique | Introduction et portage de l’étude | Identifier un centre disposé à décrire son flux et un responsable institutionnel. |
| Service du sommeil de la Pitié-Salpêtrière | Premier interlocuteur potentiel pour la stadification en PSG et la recherche | Un entretien exploratoire avec un médecin ou un technicien de recherche. [Service AP-HP](https://www.aphp.fr/pitie-salpetriere/service-de-pathologies-du-sommeil-r3s) |
| Centres adultes de l’annuaire SFRMS | Liste d’autres prospects à qualifier | Retenir les sites qui disposent d’archives annotées, d’exports compatibles et d’un porteur de recherche. [Annuaire SFRMS](https://www.sfrms-sommeil.org/agrements/les-centres-francais-agrees-par-la-sfrms/) |
| Équipe recherche, responsable des données et informatique du site | Gouvernance, environnement de calcul, accès | Confirmer qui autorise l’accès, qui exploite les sorties et combien de temps le site peut consacrer au pilote. |

La SFRMS indique avoir agréé près de 50 centres. C’est une base de prospection institutionnelle. Le marché accessible reste à mesurer après qualification des centres et des budgets. Le médecin ou technicien connaît le besoin, le responsable de recherche peut porter l’étude, et le décideur budgétaire doit être identifié chez chaque partenaire.

Le logiciel déjà installé est le comparateur commercial. SOMNOmedics propose par exemple une stadification assistée intégrée à DOMINO. Tester une valeur différente et mesurable auprès des centres qui possèdent déjà un outil de scoring : audit indépendant sur leurs propres données, compatibilité effective des exports, mesure du transfert et coûts documentés. [DOMINO-AI](https://somnomedics.de/en/solutions/sleep_diagnostics/diagnostic_software/domino-ai/)

## Économie du pilote

Les valeurs suivantes sont des hypothèses de chiffrage internes, sans devis ni prix de marché. Elles valorisent aussi le temps apporté en nature. Remplacer les taux et les heures après un entretien de cadrage.

| Poste | Hypothèse centrale | Total |
| --- | ---: | ---: |
| Ingénierie, données, analyse et restitution | 40 h × 60 € | 2 400 € |
| Temps clinique ou de recherche du site | 12 h × 100 € | 1 200 € |
| Coordination, informatique, gouvernance | 8 h × 75 € | 600 € |
| Calcul et stockage incrémentaux | 200 € | 200 € |
| Sous-total | | 4 400 € |
| Réserve de 20 % | | 880 € |
| **Coût complet indicatif** | | **5 280 €** |

Avec les mêmes autres hypothèses, 20 heures d’ingénierie donnent 3 840 € réserve comprise et 60 heures donnent 6 720 €. Tenir un relevé réel dès le premier lot. L’extraction actuelle a été mesurée autour de 2,5 minutes CPU par nuit dans le contexte documenté. Le coût de travail humain dépend surtout des exports, des annotations et de la validation. [Mesures internes](ADAPTATION_CENTRE.md)

Vérifier d’abord le portage et les apports en temps auprès du tuteur ou du centre. Après identification du porteur et de la phase de développement, comparer les aides de faisabilité et les appels à projets de recherche ouverts. Aucune éligibilité ni subvention n’est acquise. [Bourse French Tech](https://www.bpifrance.fr/catalogue-offres/bourse-french-tech) · [Appels à projets Health Data Hub](https://health-data-hub.fr/nos-appels-projets)

## Plan des 30 prochains jours

| Échéance | Action | Mesure proposée |
| --- | --- | --- |
| Semaine 1 | Faire relire le périmètre par le tuteur et préparer une démo sur données publiques ou synthétiques. | Une démo de deux minutes et une fiche pilote courte dérivée de la fiche partenaires. |
| Semaines 2–3 | Qualifier dix centres à partir de l’annuaire et chercher des introductions ciblées. | Trois entretiens comme objectif de travail, avec flux actuel, outil utilisé, problème prioritaire et porteur potentiel documentés. |
| Semaine 4 | Définir avec le centre le plus intéressé un essai technique, ses responsabilités, son budget et ses critères. | Un responsable nommé côté site, un format d’export confirmé et une prochaine décision datée. Si aucun centre ne confirme ces éléments, ajuster l’offre avec les retours recueillis. |

**Questions d’entretien.** Comment passez-vous de l’enregistrement au compte rendu aujourd’hui ? Où se trouve le temps perdu ou la variabilité ? Quelle fonction remplit déjà votre logiciel ? Quel export et quelles annotations pouvez-vous vérifier ? Qui pourrait porter une étude rétrospective et autoriser son environnement de calcul ?

**Brouillon de prise de contact**

> Objet — Étude rétrospective sur le transfert de la stadification du sommeil
>
> Bonjour,
>
> Je travaille sur l’évaluation de modèles de stadification du sommeil lorsqu’ils sont appliqués aux enregistrements d’un autre centre. Nos résultats montrent que les performances peuvent baisser lors du transfert, puis remonter après adaptation locale.
>
> Je cherche à confronter ce protocole au fonctionnement réel d’un service du sommeil. Auriez-vous vingt minutes pour parler de votre flux de lecture, des exports disponibles et de l’intérêt éventuel d’un essai technique rétrospectif ? Aucun fichier patient n’est nécessaire pour ce premier échange.
>
> Bien cordialement,
>
> Marc Su

## Articulation avec Visual Health Platform

Les deux projets peuvent réutiliser la trame de partenariat, la méthode de qualification, le suivi des coûts et le modèle de restitution. Les pilotes et les interlocuteurs restent propres à chaque spécialité. Visual Health dispose déjà d’une fiche partenaire et d’un document de contexte. Si cette piste est prioritaire ensuite, tester un pilote rétrospectif ciblé sur un seul flux, par exemple la qualité des images de fond d’œil, et vérifier séparément les droits commerciaux des poids et des données. [Fiche partenaires Visual Health](https://github.com/sumarc183-design/visual-health-platform/blob/main/docs/PARTNERS.md)
