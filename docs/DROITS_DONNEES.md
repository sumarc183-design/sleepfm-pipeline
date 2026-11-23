# Droits sur les données et les modèles

Relevé du 20 novembre 2026. Ce n'est pas un avis juridique : ce document reprend ce que disent les
pages officielles lues ce jour-là, et liste ce qui reste à vérifier. Une licence peut changer :
vérifier à nouveau avant toute publication ou tout usage commercial.

## En bref

- **PhysioNet 2018 et UCDDB** : Open Data Commons Attribution License v1.0 (ODC-BY). Réutilisation
  permise, **à condition de citer** la source (voir plus bas).
- **PSG-Audio** : article sous licence CC BY ; licence du dépôt de données **à confirmer** sur la page
  ScienceDB.
- **NSRR (MESA, SHHS-1)** : accès individuel soumis à un accord d'utilisation (DUA) signé. **Texte non
  relu à ce jour** : il n'est visible qu'une fois connecté à sleepdata.org. Il conditionne le calcul
  chez un tiers (Kaggle), la conservation des données dérivées et la formule de remerciement.
- **Code adapté de SleepFM et d'OSF** : licence MIT, voir [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).
  Licence des poids préentraînés (`best.pt`, `osf_backbone.pth`) **à confirmer** sur leurs pages de
  distribution.
- Aucune donnée de patient n'est publiée dans ce dépôt : seulement des listes d'identifiants
  publiques, des résultats agrégés et, pour PhysioNet 2018 et UCDDB (ODC-BY), des valeurs par nuit.

## Jeux de données

| Jeu | Version | Licence | Source | À citer |
|---|---|---|---|---|
| PhysioNet/CinC Challenge 2018 | 1.0.0 (21 février 2018) | ODC-BY 1.0 | [physionet.org/content/challenge-2018/1.0.0](https://physionet.org/content/challenge-2018/1.0.0/), DOI 10.13026/6phb-r450 | Ghassemi MM, Moody BE, Lehman LW, Song C, Li Q, Sun H, Mark RG, Westover MB, Clifford GD. *You Snooze, You Win: the PhysioNet/Computing in Cardiology Challenge 2018.* Computing in Cardiology 2018, vol. 45, p. 1-4. DOI 10.22489/CinC.2018.049 ; et la citation standard de PhysioNet |
| UCDDB (St Vincent's University Hospital / University College Dublin) | 1.0.0 (9 octobre 2007, révisée le 1er septembre 2011) | ODC-BY 1.0 | [physionet.org/content/ucddb/1.0.0](https://physionet.org/content/ucddb/1.0.0/), DOI 10.13026/C26C7D | Citation standard de PhysioNet |
| PSG-Audio | dépôt V3 (ScienceDB) | Article : CC BY. Dépôt : **à confirmer** | Korompili G et al. *PSG-Audio, a scored polysomnography dataset with simultaneous audio recordings for sleep apnea studies.* Scientific Data 2021;8:197. DOI 10.1038/s41597-021-00977-w ; données : DOI 10.11922/sciencedb.00345 | L'article et le dépôt |
| MESA, SHHS-1 (NSRR) | gem `nsrr-gem` v8.0.0 | DUA NSRR, demande individuelle n° 30917 | [sleepdata.org](https://sleepdata.org) | **À relever dans le DUA** (NSRR demande en général de citer ses subventions et l'étude source) |

Citation standard de PhysioNet, demandée par les deux pages lues : Pollard T, Moody BE, Lehman L, Gow B,
Fernandes C, Xie C, Johnson A, Mark RG, Heldt T. *PhysioNet as a global platform for biomedical
research.* Nature Health 2026;1(8):792-795. DOI 10.1038/s44360-026-00096-z.

## Modèles

| Modèle | Code | Poids |
|---|---|---|
| SleepFM | MIT, [rthapa84/sleepfm-codebase](https://github.com/rthapa84/sleepfm-codebase) | `best.pt` du même dépôt : licence **à confirmer** |
| OSF | MIT, [yang-ai-lab/OSF-Open-Sleep-FM](https://github.com/yang-ai-lab/OSF-Open-Sleep-FM) | `osf_backbone.pth` : licence **à confirmer** |

## Questions à trancher

1. **DUA NSRR** : le calcul sur Kaggle est-il permis ? Combien de temps peut-on garder les embeddings ?
   Quelle formule de remerciement faut-il ? Récupérer le DUA signé depuis le compte NSRR, puis recopier
   ici les clauses avec leur date (audit B1).
2. **PSG-Audio** : licence du dépôt ScienceDB (la page du jeu de données l'indique).
3. **Poids SleepFM et OSF** : licence des fichiers de poids, si elle diffère de celle du code.
