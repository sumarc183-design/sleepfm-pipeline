# Répétition sur PhysioNet de la comparaison aux outils existants — 17 décembre 2026

> **Exploratoire, sans verdict.** Écrit avant le calcul. Les 100 nuits sont déjà connues : elles ont servi à plusieurs
> comparaisons de sondes. Le passage sur PSG-Audio, seul à donner un verdict, suit
> [son propre plan](Plan%20valeur%20ajout%C3%A9e%20stadification%20outils%20existants%2017-12.md).

## Pourquoi

1. Faire tourner toute la chaîne sur de vraies nuits avant le passage unique.
2. Avoir un ordre de grandeur : adapter une sonde à un centre fait-il mieux que les outils existants utilisés tels quels ? Et si
   oui, le gain vient-il d'OSF ou des annotations ?

## Ce qui est comparé

Mêmes méthodes que dans le plan principal : OSF + sonde BiGRU, U-Sleep, ensemble SLEEPYLAND (neuf modèles), YASA, et les deux
témoins réappris sur les mêmes nuits (YASA avec son classifieur, SLEEPYLAND avec notre sonde). Aucun réglage nouveau.

## Déroulement

- Les 100 nuits de test PhysioNet 2018, une par patient, en **cinq plis croisés** (graine 42) : 80 nuits pour adapter, 20 pour tester.
- Tailles d'adaptation : 10, 25, 50 et 80 nuits. Trois tirages par taille (graines 1 à 3), un seul à 80.
- Chaque nuit est prédite par une sonde apprise sans elle. Les 400 nuits d'apprentissage habituelles ne servent pas.
- Mesures : κ et F1 macro sur l'ensemble des fenêtres, écart à chaque outil et à chaque témoin, IC 95 % par bootstrap apparié des
  patients (1 000 tirages, graine 42).

## Limites connues d'avance

- Les réglages de la sonde BiGRU ont été choisis sur PhysioNet : cela peut nous avantager ici.
- Les IC ne comptent pas la variabilité due au recoupement des nuits d'adaptation entre plis.
- PhysioNet vient d'un seul centre, avec des nuits complètes. PSG-Audio a des nuits courtes et 73 % de N2 : le résultat peut y être
  différent, dans un sens ou dans l'autre.

## Ce que le résultat ne change pas

Ni le critère, ni la marge de 0,02, ni les tailles, ni les méthodes du plan PSG-Audio. Seule une erreur de programme trouvée ici
serait corrigée, et signalée. Le résultat est publié tel quel, même défavorable.

## Ajout du 18 décembre 2026, après le résultat

Exposition des outils à PhysioNet, vérifiée après coup : dans l'article SLEEPYLAND (arXiv 2506.08574, tableau 1), PHYS
(994 enregistrements) est une cohorte de **test hors domaine**, absente des dix-sept cohortes d'entraînement. Le U-Sleep
d'origine (Perslev 2021) l'avait vue, mais nos 68,0 % de F1 macro rejoignent les 69,4 % publiés pour le modèle
SLEEPYLAND hors domaine. OSF ne l'a pas vue (préentraînement sur NSRR seul). L'avantage du témoin SLEEPYLAND réappris
ne s'explique donc pas par une exposition. Rien d'autre ne change.
