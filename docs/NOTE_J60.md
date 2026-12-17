# Note J60 — Comparaison SleepFM / OSF (31 décembre 2026)

**Livrée en avance, le 10 décembre 2026.** L'échéance J60 reste le 31 décembre 2026. Cette note ne
contient aucun nouveau calcul : elle reprend les résultats déjà publiés dans
[RESULTATS.md](RESULTATS.md) et détaillés dans la [note J90](NOTE_SYNTHESE_J90.md), section 4.2.

## Question

Sur la stadification du sommeil, avec des encodeurs gelés et des sondes apprises sur chaque cohorte,
SleepFM fait-il mieux qu'OSF, un modèle de fondation concurrent ?

## Résultats (BiGRU, κ de Cohen, écart OSF − SleepFM [IC 95 %])

| Cohorte | Nuits de test | SleepFM | OSF | Écart | Statut |
|---|---|---|---|---|---|
| PhysioNet 2018 | 100 | 0,664 | 0,717 | +0,052 [+0,032 ; +0,073] | Exploratoire, critère fixé avant ; 4 canaux OSF absents |
| MESA | 500 | 0,772 | 0,766 | −0,005 [−0,014 ; +0,003] | Passage unique (26 nov.) : aucune différence démontrée |
| SHHS-1 | 679 | 0,768 | 0,798 | +0,030 [+0,024 ; +0,036] | Passage unique (3 au 7 déc.) : OSF au-dessus ; externe exposé pour OSF |

## Lecture

- **OSF est le choix recommandé** : au-dessus sur PhysioNet 2018 et SHHS-1, sans différence
  démontrée sur MESA, qui reste la seule comparaison externe indépendante pour les deux modèles.
- **Exposition** : 588 des 679 nuits SHHS-1 de test ont servi au préentraînement d'OSF. Sur les 91
  nuits jamais vues, l'écart est le même (+0,029 [+0,008 ; +0,049], lecture exploratoire).
- **Les sondes se réapprennent par centre** : celles apprises sur PhysioNet ou MESA se transfèrent mal
  à une autre cohorte, surtout avec SleepFM.
- **Limite** : le protocole est le même pour les deux modèles, mais sa conformité au prétraitement de
  SleepBench n'est pas vérifiable, ce prétraitement n'étant pas publié.

## Conclusion J60

Pour la stadification, on recommande OSF, avec des encodeurs gelés et une sonde apprise sur chaque
cohorte. Cette conclusion est celle reprise dans la version 1.0.0 (note J90).

**Validé le 17 décembre 2026, avec deux réserves** : la conformité au prétraitement de SleepBench n'est pas vérifiable,
et OSF avait déjà vu 588 des 679 nuits SHHS-1 de test lors de son préentraînement.

Plans figés avant calcul : `docs/plans/`. Données : PhysioNet 2018, MESA et SHHS-1 (NSRR) ; seuls des
agrégats sont publiés. Remerciements : [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md).
