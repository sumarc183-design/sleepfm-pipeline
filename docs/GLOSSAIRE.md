# Glossaire

Termes employés dans ce dépôt, expliqués pour un lecteur qui n'est spécialiste ni du sommeil ni de
l'apprentissage automatique : un médecin, un partenaire ou un relecteur.

## Le sommeil et sa mesure

| Terme | Explication |
|---|---|
| **Polysomnographie (PSG)** | Enregistrement d'une nuit complète au laboratoire du sommeil : activité du cerveau (EEG), des yeux, des muscles, du cœur (ECG), respiration, oxygène du sang. C'est l'examen de référence. |
| **EDF** | Format de fichier standard des polysomnographies. Les annotations (stades, événements) sont souvent à part, dans un fichier XML. |
| **Époque** | Tranche de 30 secondes. La nuit est découpée en époques, et chacune reçoit un stade. |
| **Stades du sommeil** | Cinq classes : éveil (Wake), sommeil léger (N1, N2), sommeil profond (N3) et sommeil paradoxal (REM). |
| **Stadification** | Attribuer un stade à chaque époque. Un technicien le fait à la main selon les règles de l'AASM ; ici, un modèle tente de le faire. |
| **AASM** | Société américaine de médecine du sommeil, dont les règles de lecture servent de référence. |
| **Apnée** | Arrêt de la respiration d'au moins 10 secondes pendant le sommeil. |
| **Hypopnée** | Respiration fortement diminuée, sans arrêt complet, accompagnée d'une baisse d'oxygène (3 % ou 4 % selon la définition) ou d'un micro-réveil. Plus difficile à repérer qu'une apnée. |
| **IAH** | Indice d'apnées-hypopnées : nombre d'apnées et d'hypopnées par heure de sommeil. Un IAH ≥ 15 correspond à une apnée du sommeil au moins modérée. C'est le seuil retenu ici. |
| **SpO2** | Saturation du sang en oxygène, mesurée au doigt par un oxymètre. |
| **ODI** | Indice de désaturation : nombre de baisses d'oxygène par heure. Il se calcule avec la seule SpO2. |
| **Cohorte** | Ensemble de nuits venant d'une même étude ou d'un même centre : PhysioNet 2018, MESA, SHHS-1, UCDDB, PSG-Audio (Athènes), HMC (La Haye), DCSM (Copenhague). |
| **NSRR** | National Sleep Research Resource : la plateforme américaine qui distribue MESA et SHHS, sous accord d'utilisation. Ses données ne sont jamais republiées ici. |

## Les modèles

| Terme | Explication |
|---|---|
| **Modèle de fondation** | Grand modèle entraîné à l'avance sur des milliers de nuits, sans tâche précise, pour apprendre une représentation générale du signal. SleepFM et OSF en sont deux. |
| **Embedding** | Résumé numérique d'une époque produit par le modèle de fondation : une liste de nombres qui en capte l'essentiel. Le modèle de fondation reste figé : on ne le réentraîne pas. |
| **Sonde** | Petit modèle placé au-dessus des embeddings pour une tâche précise, comme la stadification ou l'apnée. C'est la seule partie apprise ici. |
| **Régression logistique** | Sonde la plus simple : elle juge chaque époque isolément. |
| **BiGRU** | Sonde qui lit la nuit entière dans les deux sens, et tient donc compte des époques voisines. Elle fait mieux que la logistique en stadification. |
| **Règle** | Sonde figée avec son seuil de décision, appliquée telle quelle à une nouvelle cohorte pour juger si elle se transfère. |
| **Transfert** | Appliquer à un centre une sonde apprise sur un autre. Nos résultats montrent qu'il marche mal : il faut réapprendre la sonde par centre. |

## Les outils existants

| Terme | Explication |
|---|---|
| **U-Sleep** | Réseau de stadification publié en 2021 par l'université de Copenhague, qui lit l'EEG et l'EOG. Outil ouvert de référence. |
| **SLEEPYLAND** | Ensemble ouvert de neuf modèles (U-Sleep, DeepResNet et SleepTransformer, chacun en trois versions : EEG et EOG, EEG seule, EOG seule), distribué par ses auteurs dans une image Docker. C'est le meilleur outil ouvert que nous connaissions. |
| **YASA** | Logiciel libre en Python qui stadifie à partir de caractéristiques de l'EEG, de l'EOG et de l'EMG, avec un classifieur LightGBM. Très léger. |
| **Témoin réappris** | Outil existant dont la dernière étape est réapprise sur les mêmes nuits du centre que notre sonde (YASA réappris, SLEEPYLAND réappris). Il dit si un gain vient d'OSF ou seulement de l'adaptation au centre. |
| **Réglage avant le gel** | Essais de configuration faits sur des nuits déjà lues (PhysioNet, DCSM), avant de figer le plan d'une comparaison, pour ne rien ajuster ensuite sur les nuits de test. |

## Les mesures de performance

| Terme | Explication |
|---|---|
| **κ de Cohen (kappa)** | Accord entre le modèle et le technicien, corrigé du hasard. 0 = pas mieux que le hasard, 1 = accord parfait. Entre deux techniciens humains, il se situe en général autour de 0,7 à 0,8. |
| **F1** | Moyenne entre ne rien manquer et ne pas se tromper, calculée par classe puis moyennée. |
| **Sensibilité** | Part des patients malades que le modèle détecte. |
| **Spécificité** | Part des patients sains que le modèle reconnaît comme sains. |
| **AUC (ROC-AUC)** | Capacité à classer un malade au-dessus d'un sain, tous seuils confondus. 0,5 = hasard, 1 = parfait. |
| **AP (AUPRC)** | Variante de l'AUC adaptée aux événements rares, comme les fenêtres respiratoires anormales. |
| **IC 95 %** | Intervalle de confiance : la plage où se trouve probablement la vraie valeur. Un écart dont l'intervalle contient 0 n'est pas démontré. |
| **Bootstrap** | Calcul de l'intervalle par rééchantillonnage répété des nuits. |
| **Clopper-Pearson** | Intervalle exact pour une proportion (sensibilité, spécificité), utile quand il y a peu de nuits. |
| **Validation croisée** | Évaluation où les données sont découpées en plusieurs parts, chacune servant tour à tour de test. Elle reste interne à une cohorte. |
| **Courbe d'apprentissage** | Performance en fonction du nombre de nuits annotées utilisées pour apprendre la sonde. C'est elle qui donne le repère de 800 nuits sur MESA. |

## La méthode

| Terme | Explication |
|---|---|
| **Plan figé** | Document qui fixe la question, les données, les mesures et le critère de succès **avant** le calcul. Il ne se réécrit pas ensuite : un ajout se fait en section datée. |
| **Gel du plan** | Section datée ajoutée à un plan, avec l'empreinte du découpage des nuits, qui le fige avant tout score. Le précontrôle refuse de lancer un passage unique sans elle. |
| **Passage unique** | Évaluation d'une cohorte de confirmation faite une seule fois, sans retouche possible après avoir vu le résultat. |
| **Précontrôle** | Vérification complète des entrées (fichiers, annotations, empreintes) juste avant un passage unique, pour qu'il ne soit pas gâché par un fichier défectueux. |
| **Marqueur** | Fichier créé au lancement d'un passage unique, qui interdit tout second passage. |
| **Empreinte (SHA-256)** | Code unique calculé à partir d'un fichier. Si le fichier change d'un seul octet, l'empreinte change : elle prouve qu'on utilise bien la version prévue. |
| **Manifeste** | Liste figée des nuits d'une cohorte, protégée par son empreinte. |
| **Contrat des caches** | Ensemble des fichiers de prétraitement dont dépendent les embeddings calculés. Le modifier obligerait à tout recalculer. |
| **Non concluant** | Verdict donné quand il y a trop peu de nuits dans une classe (moins de 80) pour juger. C'est le cas de PSG-Audio. |
| **Descriptif** | Résultat présenté pour information, sans critère de succès fixé à l'avance : UCDDB, courbe d'apprentissage. |
