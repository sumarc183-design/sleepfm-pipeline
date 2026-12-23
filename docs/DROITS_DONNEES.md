# Droits sur les données et les modèles

Relevé du 20 novembre 2026, complété le 23 novembre (licences du dépôt PSG-Audio et des poids) et le 9 décembre (DREAMT, accord NSRR), puis le 22 décembre (DCSM). Ce n'est pas un avis juridique : ce document reprend ce que disent les
pages officielles lues ce jour-là, et liste ce qui reste à vérifier. Une licence peut changer :
vérifier à nouveau avant toute publication.

## En bref

- **Usage commercial** (23 décembre 2026) : accord obtenu des auteurs et des organismes pour toutes les données,
  tous les modèles et tous les accords d'accès utilisés ici, NSRR (MESA, SHHS-1), DREAMT et DCSM compris. Réponses
  écrites à ranger dans `prive/`. Les autres obligations ne changent pas : citer les sources, ne pas republier les
  données, ni aucun élément ou extrait.
- **PhysioNet 2018 et UCDDB** : Open Data Commons Attribution License v1.0 (ODC-BY). Réutilisation
  permise, **à condition de citer** la source (voir plus bas).
- **PSG-Audio** : article sous licence CC BY ; dépôt de données V3 sous **CC BY 4.0** (métadonnées
  DataCite du DOI, lues le 23 novembre 2026). Réutilisation permise, **à condition de citer**.
- **NSRR (MESA, SHHS-1)** : accès individuel soumis à un accord d'utilisation (DAUA) signé avec le
  Brigham and Women's Hospital. **Relu le 9 décembre 2026** (voir la section dédiée) : la publication
  des **résultats** est permise, sans relecture préalable par NSRR ; les données elles-mêmes, ou tout
  élément ou extrait, ne peuvent pas être publiées sans accord écrit.
- **DREAMT** (ajout du 9 décembre 2026) : accès restreint sur PhysioNet, *PhysioNet Restricted Health
  Data License 1.5.0* et accord d'utilisation du même numéro, signé par Marc avec son compte. Données
  gardées sur ce PC, **jamais republiées** ; seuls des agrégats sont publiés. L'accord demande de
  partager le code lié à toute publication tirée de ces données (voir le plan de faisabilité).
- **DCSM** (ajout du 22 décembre 2026) : archive publique de l'université de Copenhague (ERDA), **aucune licence
  indiquée** sur la page de l'archive, lue le 22-12 ; usage prévu par les auteurs : développer et comparer des
  algorithmes de stadification. Utilisé pour le réglage avant le gel seulement ; données gardées sur ce PC,
  **jamais republiées**, seuls des agrégats sont publiés. À citer : l'article U-Sleep. Usage commercial accordé par les auteurs le 23 décembre 2026.
- **Code adapté de SleepFM et d'OSF** : licence MIT, voir [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).
  Poids préentraînés (lu le 23 novembre 2026) : OSF sous **MIT** (fiche Hugging Face `yang-ai-lab/OSF-Base`) ;
  `best.pt` de SleepFM est distribué dans le dépôt sous MIT, **sans licence propre aux poids**.
- Aucune donnée NSRR ni PSG-Audio n'est publiée dans ce dépôt. Pour PhysioNet 2018 et UCDDB (ODC-BY),
  le dépôt publie des **données dérivées détaillées** : voir l'inventaire ci-dessous.

## Artefacts publics dérivés des données (inventaire du 23 novembre 2026)

Tous viennent de PhysioNet 2018 ou d'UCDDB, deux jeux publics sous ODC-BY 1.0 qui permettent la
redistribution de données dérivées à condition de citer la source. Les identifiants sont ceux,
publics, des enregistrements PhysioNet (`tr03-0052`…) ; ils permettent de relier les fichiers entre
eux et à la source, pas à une personne.

| Famille | Fichiers | Contenu | Source |
|---|---|---|---|
| Listes figées | `configs/*_subjects.json` | identifiants d'enregistrements | PhysioNet 2018, UCDDB, PSG-Audio ; listes NSRR retirées du dépôt le 9-12 (empreintes dans `configs/NSRR_LISTES.md`) |
| Prédictions par époque | `results/*.predictions.npz`, `*.groups.npz` | stade prédit et vérité terrain par époque de 30 s, par enregistrement | PhysioNet 2018 |
| Valeurs par nuit | `results/respiratory_ahi_physionet2018.nights.npz`, `results/ucddb_ahi*.nights.npz` | IAH de référence et estimé, taux par nuit | PhysioNet 2018, UCDDB |
| Événements et seuils | `results/respiratory_*.npz` (events, runs, intervals, ordering, bootstrap, validation) | fenêtres et événements respiratoires prédits ou annotés, par enregistrement | PhysioNet 2018 |
| Démonstrations | `results/demo_night*.html`, `results/demo_errors_tr06-0193.html` | hypnogramme et prédictions d'une nuit nommée | PhysioNet 2018 |
| Relecture des hypopnées | `results/hypopnea_review.html` et `results/hypopnea_review_sample.json` | 40 fenêtres de signal brut (5 voies chacune) avec les événements annotés ; le JSON relie chaque fenêtre à son enregistrement (33 identifiants) et à sa position | PhysioNet 2018 |
| Résultats agrégés | `results/*.json` | métriques, intervalles, empreintes | tous |

Politique : rien de NSRR ni de PSG-Audio au-delà des identifiants listés ; les sorties d'évaluation par
nuit de ces cohortes vont dans `prive/` (l'évaluateur refuse un chemin suivi par Git) et le rapport
Markdown (`scripts/report_ahi.py`) ne lit que des champs agrégés. Le registre de passage unique
(`results/nsrr_runs/`) ne garde que le type d'une erreur, jamais son message.

## Lieux de calcul des données NSRR

| Cohorte | Étape | Lieu | Parties |
|---|---|---|---|
| MESA | téléchargement des EDF et extraction des embeddings | Kaggle (GPU) | 0 à 5 et rattrapages, du 20 au 23-11 |
| SHHS-1 | téléchargement des EDF et extraction des embeddings | Kaggle (surtout GPU) | 0 à 3 (1 600 nuits), du 24 au 30-11 ; échantillon de 800 nuits, 1er et 2-12 |
| MESA | essai d'extraction sur processeur | ce PC | 5 nuits, 20-11 (`embeddings/nsrr_mesa_essai_cpu`) |
| MESA, SHHS-1 | annotations XML, CSV officiel, SpO2 de la phase A, évaluation | ce PC | — |

Sur Kaggle, chaque EDF est supprimé après lecture et n'entre jamais dans la sortie ; seuls les
embeddings sont exportés.
**Kaggle n'est pas une entité déclarée dans la demande d'accès** (DAUA, section 5, relu le 9-12) :
aucune nouvelle partie NSRR sur Kaggle. La dernière date du 2 décembre 2026 ; depuis, tout calcul NSRR
se fait sur ce PC. Suites à donner à ces calculs passés (section 7 de l'accord) : à décider.

## Jeux de données

| Jeu | Version | Licence | Source | À citer |
|---|---|---|---|---|
| PhysioNet/CinC Challenge 2018 | 1.0.0 (21 février 2018) | ODC-BY 1.0 | [physionet.org/content/challenge-2018/1.0.0](https://physionet.org/content/challenge-2018/1.0.0/), DOI 10.13026/6phb-r450 | Ghassemi MM, Moody BE, Lehman LW, Song C, Li Q, Sun H, Mark RG, Westover MB, Clifford GD. *You Snooze, You Win: the PhysioNet/Computing in Cardiology Challenge 2018.* Computing in Cardiology 2018, vol. 45, p. 1-4. DOI 10.22489/CinC.2018.049 ; et la citation standard de PhysioNet |
| UCDDB (St Vincent's University Hospital / University College Dublin) | 1.0.0 (9 octobre 2007, révisée le 1er septembre 2011) | ODC-BY 1.0 | [physionet.org/content/ucddb/1.0.0](https://physionet.org/content/ucddb/1.0.0/), DOI 10.13026/C26C7D | Citation standard de PhysioNet |
| PSG-Audio | dépôt V3 (ScienceDB) | Article : CC BY. Dépôt : CC BY 4.0 (DataCite, lu le 23-11) | Korompili G et al. *PSG-Audio, a scored polysomnography dataset with simultaneous audio recordings for sleep apnea studies.* Scientific Data 2021;8:197. DOI 10.1038/s41597-021-00977-w ; données : DOI 10.11922/sciencedb.00345 (enregistré chez DataCite sous 10.57760/sciencedb.00345) | L'article et le dépôt |
| DREAMT (Duke, bracelet Empatica E4 et polysomnographie) | 2.2.0 (2 juin 2026) | PhysioNet Restricted Health Data License 1.5.0 (accès restreint, accord signé) | [physionet.org/content/dreamt/2.2.0](https://physionet.org/content/dreamt/2.2.0/), DOI 10.13026/3f7y-2d80 | Wang K, Yang J, Shetty A, Dunn J. *DREAMT: Dataset for Real-time sleep stage EstimAtion using Multisensor wearable Technology* (version 2.2.0). PhysioNet, 2026. DOI 10.13026/3f7y-2d80 ; Wang WK et al. Proceedings of the fifth Conference on Health, Inference, and Learning, PMLR 248:380-396, 2024 ; citation standard de PhysioNet (Pollard T et al., *PhysioNet as a global platform for biomedical research*, Nature Health, 2026, DOI 10.1038/s44360-026-00096-z) ; texte complet dans [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md) |
| HMC (Haaglanden Medisch Centrum, La Haye) | 1.1 (18 mars 2022) | CC BY 4.0 (lu le 18-12) | [physionet.org/content/hmc-sleep-staging/1.1](https://physionet.org/content/hmc-sleep-staging/1.1/), DOI 10.13026/t79q-fr32 | Alvarez-Estevez D, Rijsman R. *Haaglanden Medisch Centrum sleep staging database* (version 1.1). PhysioNet, 2022. DOI 10.13026/t79q-fr32 ; Alvarez-Estevez D, Rijsman RM. *Inter-database validation of a deep learning approach for automatic sleep scoring.* PLoS ONE 2021;16(8):e0256111. DOI 10.1371/journal.pone.0256111 ; citation standard de PhysioNet |
| DCSM (Danish Center for Sleep Medicine, Copenhague) | archive ERDA du 15 mars 2021 | Aucune licence indiquée (page lue le 22-12) ; usage prévu : développement et comparaison d'algorithmes de stadification | [erda.ku.dk, archive db553715…](https://erda.ku.dk/public/archives/db553715ecbe1f3ac66c1dc569826eef/published-archive.html) | Perslev M, Darkner S, Kempfner L, Nikolic M, Jennum PJ, Igel C. *U-Sleep: resilient high-frequency sleep staging.* npj Digital Medicine 2021;4:72. DOI 10.1038/s41746-021-00440-5 |
| MESA, SHHS-1 (NSRR) | gem `nsrr-gem` v8.0.0 | DUA NSRR, demande individuelle n° 30917 | [sleepdata.org](https://sleepdata.org) | **À relever dans le DUA** (NSRR demande en général de citer ses subventions et l'étude source) |

Citation standard de PhysioNet, demandée par les trois pages lues : Pollard T, Moody BE, Lehman L, Gow B,
Fernandes C, Xie C, Johnson A, Mark RG, Heldt T. *PhysioNet as a global platform for biomedical
research.* Nature Health 2026;1(8):792-795. DOI 10.1038/s44360-026-00096-z.

## Accord NSRR relu le 9 décembre 2026

Texte copié par Marc depuis son compte sleepdata.org (demande n° 30917, déposée le 3 novembre 2026,
approuvée, accès ouvert le 20 novembre) ; copie dans `prive/`, jamais commitée. Ce relevé n'est pas un
avis juridique.

| Section | Ce qu'elle dit | Conséquence pour le projet |
|---|---|---|
| Usage déclaré | « Research evaluation and benchmarking of existing open-source models within a work-study program (education / internal R&D evaluation) » ; tester un produit est permis, y intégrer les données ne l'est pas | Stadification, apnée et faisabilité objet connecté sont couvertes ; usage commercial accordé le 23 décembre 2026. Les données restent hors du dépôt et ne sont jamais republiées |
| 3 | Données dé-identifiées ; aucune tentative de ré-identification | Respecté |
| 4 | Usage limité à l'objectif déclaré ; un changement substantiel demande un avenant | Usage commercial couvert par l'accord du 23 décembre 2026 |
| 5 | Aucun partage avec une personne ou entité non déclarée sans accord écrit. Les **résultats** peuvent être publiés ou présentés ; les **données, ou tout élément ou extrait**, non, sans accord écrit préalable | Résultats agrégés publiables. Pas de Kaggle pour NSRR. Listes d'identifiants NSRR retirées du suivi Git le 9-12, par prudence (empreintes dans `configs/NSRR_LISTES.md`) |
| 7 | Mesures de sécurité ; signaler à BWH tout usage non prévu | PC protégé par mot de passe (attesté dans la demande) |
| 8, 12 | Fin au bout de 3 ans ou à la fin de l'objectif ; alors, destruction des données et des notes ou rapports qui les contiennent | Supprimer EDF, SpO2 extraite, embeddings et sorties par nuit de `prive/` à la fin du projet |
| 11 | Pas de nom ni de logo de BWH ; **citer NSRR** dans toute publication ou présentation. Marc a refusé que son nom et son projet soient affichés sur sleepdata.org | Remerciements à ajouter |
| 16 | Citer les subventions et références de chaque cohorte (page NSRR de la cohorte) et « NSRR R24 HL114473: NHLBI National Sleep Research Resource. » | Remerciements à ajouter |

**Remerciements à reprendre dans toute publication** (pages publiques NSRR de MESA et de SHHS, recopiés
mot pour mot le 9 décembre 2026 dans [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md)) : Zhang GQ et al., *The
National Sleep Research Resource: towards a sleep data commons*, JAMIA 2018, DOI 10.1093/jamia/ocy064 ;
pour MESA, Chen X et al., Sleep 2015 (PMID 25409106) et les financements NHLBI de MESA et de son étude
ancillaire du sommeil (R01 HL098433) ; pour SHHS, Quan SF et al., Sleep 1997 (PMID 9493915) et les
accords de coopération NHLBI de SHHS ; et « NSRR R24 HL114473: NHLBI National Sleep Research Resource. »

## Modèles

| Modèle | Code | Poids |
|---|---|---|
| SleepFM | MIT, [rthapa84/sleepfm-codebase](https://github.com/rthapa84/sleepfm-codebase) | `best.pt` du même dépôt (MIT) ; aucune licence propre aux poids (lu le 23-11) |
| OSF | MIT, [yang-ai-lab/OSF-Open-Sleep-FM](https://github.com/yang-ai-lab/OSF-Open-Sleep-FM) | `osf_backbone.pth` : MIT, d'après la fiche Hugging Face [yang-ai-lab/OSF-Base](https://huggingface.co/yang-ai-lab/OSF-Base) (lu le 23-11) |
| SleepFM, nouvelle version (`sleepfm-clinical`) | CC BY-NC 4.0 ; usage commercial accordé par les auteurs le 23 décembre 2026 | Non utilisée ici |
| YASA (outil comparé) | BSD-3 | Modèles livrés avec le paquet ; garder les mentions |
| SLEEPYLAND / U-Sleep (outils comparés) | MIT | Aucune licence propre aux poids trouvée (relevé du 17-12) ; usage commercial accordé par les auteurs le 23 décembre 2026 |

## Questions à trancher

1. ~~**DUA NSRR** : Kaggle, conservation, remerciements~~ : relu le 9 décembre 2026 (section dédiée).
   Identifiants d'enregistrements NSRR : traités par prudence comme des « éléments » des données
   (section 5) ; listes retirées du suivi Git le 9 décembre 2026, empreintes dans `configs/NSRR_LISTES.md`.
   Elles restent dans l'historique Git et l'archive de la version 0.4.0 : réécriture de l'historique à
   décider par Marc.
2. ~~**PSG-Audio** : licence du dépôt ScienceDB~~ : CC BY 4.0, réglé le 23 novembre 2026.
3. **Poids SleepFM** : `best.pt` n'a pas de licence propre ; on le traite comme couvert par la licence MIT
   du dépôt qui le distribue. Usage commercial accordé par les auteurs le 23 décembre 2026. Poids
   OSF : MIT, réglé le 23 novembre 2026.
