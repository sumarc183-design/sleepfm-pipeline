# Montre simulée : plusieurs tirages du bruit — plan du 16 décembre 2026

> **Statut : fixé le 16 décembre 2026**, commité avant tout calcul sur les nuits. **Analyse exploratoire** : les
> nuits et leur résultat sont déjà connus. Elle ne change pas le verdict publié de la phase A.

Suite de la phase A ([plan du 7 décembre](Plan%20%C3%A9tude%20de%20faisabilit%C3%A9%20objet%20connect%C3%A9%20apn%C3%A9e%2007-12.md),
[résultats](../RESULTATS.md#faisabilité-objet-connecté-phase-a--odi-dune-spo2-de-bague-ou-de-montre-9-décembre-2026)).

## Question

En phase A, chaque nuit a été dégradée une seule fois. La spécificité de la montre simulée (A2) sur SHHS-1
passe de justesse : borne basse à 0,613 pour un minimum de 0,60. **Le critère serait-il atteint avec d'autres
tirages du bruit ?**

## Données et paramètres, inchangés

- Les nuits retenues en phase A, telles quelles : 399 nuits SHHS-1 d'apprentissage, 679 nuits SHHS-1 de test,
  499 nuits MESA de test. IAH officiel `ahi_a0h3`, repris du fichier privé de la phase A (empreinte vérifiée).
- Scénario A2 seul, mêmes valeurs : décalage 2 %, erreur lente 2,87 % corrélée sur 60 s, 32 % de pertes. Même
  ODI, même règle de seuil, même fonction de verdict (`judge`, 1 000 tirages de nuits, graine 42).
- Calcul local seulement ; rien par nuit n'est publié.

## Calcul

1. **Contrôle** : le tirage publié est refait et doit redonner exactement les ODI de la phase A pour toutes les
   nuits. Sinon, arrêt sans résultat.
2. **500 nouveaux tirages.** Le tirage k d'une nuit utilise la graine 42 et l'empreinte de `A2/tirage-k/nuit`. Le
   tirage publié n'en fait pas partie.
3. À chaque tirage, le seuil est **réappris** sur les 399 nuits, puis appliqué tel quel aux deux lots de test.

Un seul passage, avec marqueur. Le nombre de tirages n'est pas augmenté après lecture.

## Mesures

**Principale** : part des 500 tirages où le critère est atteint sur SHHS-1 (bornes basses des IC 95 % de la
sensibilité et de la spécificité strictement au-dessus de 60 %).

Secondaires, descriptives, pour SHHS-1 et MESA :

- médiane, 2,5e et 97,5e centiles du seuil, de la sensibilité, de la spécificité, de leurs bornes basses et de
  l'AUC ; place du tirage publié parmi les 500 ;
- part des tirages où le critère est atteint sur MESA ;
- **intervalle élargi** : à chaque tirage, deux rééchantillonnages des nuits d'apprentissage (seuil réappris) et
  des nuits de test, soit 1 000 valeurs. Il compte le bruit, le seuil et les nuits à la fois.

## Lecture fixée avant le calcul

| Part des tirages réussis sur SHHS-1 | Ce qu'on écrit |
|---|---|
| 95 % ou plus | Le résultat de la phase A ne dépend pas du tirage |
| 50 % à moins de 95 % | Il en dépend en partie : la réussite est probable, pas acquise |
| Moins de 50 % | Le tirage publié était favorable : avec ces hypothèses, la montre simulée échoue le plus souvent |

Dans tous les cas, la part est publiée à côté du verdict de la phase A dans les résultats, la note de faisabilité
et le README, et le verdict publié reste affiché comme il a été obtenu.

## Ce que cette analyse ne dit pas

- Elle garde les hypothèses d'erreur de la phase A. Elle ne dit pas si une vraie montre fait ces erreurs : c'est
  la question de la phase B.
- Elle n'est pas une nouvelle validation : mêmes nuits, même centre pour le seuil.
- Ni la bague (A1), ni les autres valeurs d'erreur lente ne sont refaites, et aucun paramètre n'est ajusté ensuite.
