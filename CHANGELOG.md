# Changelog

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/). Versions
selon [SemVer](https://semver.org/lang/fr/).

## [Non publié]

### Modifié (31 décembre 2026)

- Application installée : sessions, adaptations, échelle de l'oxymètre et journal sont écrits hors du programme, dans `%LOCALAPPDATA%\SleepFM-Recherche` (un dossier de l'utilisateur pour un paquet installé ailleurs, `SLEEPFM_DONNEES` pour en imposer un) ; depuis le dépôt, ils restent sous `prive/` (`src/user_data.py`).
- CI : le paquet est aussi installé sans mode éditable ; la démo, le contrôle des voies et le dossier des données de l'utilisateur, hors du paquet, y sont vérifiés.
- Fiche technique : les chiffres de la recherche sont séparés de ceux de l'application, dont l'exactitude telle que livrée n'est pas mesurée ; erreur de durée de sommeil sans EEG corrigée (11 contre 23 min, 53 contre 78 min) ; temps de l'oxymètre mesuré (0,1 s).
- Désinstalleur : le message nomme le dossier où restent sessions, adaptations, échelle et journal (`%LOCALAPPDATA%\SleepFM-Recherche`), et non plus `app\prive` ; test ajouté.
- Application installée : les guides d'installation nomment aussi l'échelle de l'oxymètre dans le dossier des données ; docstring et mise en forme de `centre_session.py` corrigées.
- Rapport et écran : un recalage de l'oxymètre qui ne faisait pas mieux que l'échelle de SHHS-1 en validation croisée est signalé à chaque examen.
- Oxymètre : deux voies SpO2 au même libellé sont signalées comme ambiguës, numéros des voies donnés, et non plus absentes ; `--channel` accepte un numéro de voie, et un numéro inexistant est nommé.
- Documents publics sans calendrier interne ni mention du tuteur (feuille de route en étapes, titres des notes) ; plan produit interne et coût indicatif d'un pilote retirés du dépôt.
- README : trois lignes en tête (ce que c'est, pour qui, comment l'essayer) avant les résultats ; source du prototype au poignet citée (arXiv 2507.08399).
- Paquet Windows : les guides livrés renvoient aux résultats par un lien GitHub complet ; `DROITS_DONNEES.md` et `ACKNOWLEDGEMENTS.md` livrés ; le test des liens ne tolère plus d'exception.

### Modifié (30 décembre 2026)

- Recalage de l'oxymètre : quand la colonne `patient` est fournie, la validation croisée laisse de côté un patient entier (toutes ses nuits), pour qu'une nuit jumelle du même patient ne serve plus à estimer la sienne.
- `run_baseline.py` sur données synthétiques ou poids aléatoires : l'avertissement « PAS interprétables » s'affiche en tête de la sortie (et toujours à la fin), et la comparaison au tableau 8 de l'article n'est plus imprimée, pour qu'un essai du démarrage rapide ne se lise pas comme « 0,07 contre 0,70 » ; test.
- Métadonnées du paquet : description à jour, mots-clés, classificateurs (dont « Private :: Do Not Upload », qui empêche une publication accidentelle sur PyPI) et liens (dépôt, documentation, tickets, journal des versions) ; badges de version et de licence dans le README.
- Documents lus d'abord par un tiers (index des docs, résumé anglais, fiches partenaires, cartes du modèle, résultats, prédiction EDF, installation Windows) : calendrier interne (J30, J60, J90) et mentions du tuteur retirés du texte, noms de fichiers inchangés ; « Version interne » remplacé par le statut réel (logiciel de recherche non signé, pas un dispositif médical) ; en-tête du résumé anglais ramené à une date de mise à jour.
- « Modèle absent » nomme les fichiers manquants (poids OSF, sonde, empreinte) et la commande qui les fournit (`scripts/setup_models.py`) ; ligne d'ERREURS.md et test de robustesse mis à jour.

### Corrigé (30 décembre 2026)

- Construction Windows : le contrôle d'import écrivait le journal technique (`prive/journal/sleepfm.log`) dans le paquet, ce qui faisait échouer l'assemblage ; il l'écrit désormais hors du paquet.

### Ajouté (30 décembre 2026)

- Test : une SpO2 sans unité est lue en % dans l'application, mais refusée sans chiffre si ses valeurs vont de 0 à 1.
- `scripts/build_manifest.py` : écrit le manifeste d'une version (`results/MANIFEST_v<version>.json`) avec les mêmes rubriques que les manifestes écrits à la main jusqu'à la 1.2.0, refuse un arbre non commité ou un manifeste déjà publié, et `--check` revérifie un manifeste contre les fichiers présents ; test qui retrouve la sélection de la 1.2.0.
- `docs/FICHE_TECHNIQUE.md` : fonctions et résultats mesurés, entrées, sorties, poste, temps de calcul et limites ; les seuils cités sont vérifiés contre le code (`tests/test_doc_parameters.py`).
- Guides d'installation Windows et de l'interface en anglais (`docs/INSTALLATION_WINDOWS.en.md`, `docs/INTERFACE.en.md`), avec les noms des boutons tels qu'à l'écran ; liens depuis les versions françaises et l'encadré anglais du README ; joints au paquet Windows.
- Capture de la démonstration d'une nuit (`docs/images/demo_nuit.png`) dans le README : GitHub n'affiche pas la page HTML, qu'il fallait télécharger pour la voir.
- `tests/test_repository_size.py` : aucun nouveau fichier suivi de plus de 5 Mo ; les quatre gros fichiers déjà publiés (prédictions et MLP PhysioNet) restent, à taille constante. Un nouveau modèle ou de nouvelles prédictions vont en pièce jointe d'une version publiée.
- `CONTRIBUTING.md`, modèles de ticket (problème, question ; sécurité et partenariat renvoyés ailleurs) et de demande de fusion ; SECURITY.md pointe sur le signalement privé de GitHub, désormais activé, et cite la sonde jointe à la version publiée.
- `scripts/setup_models.py` : télécharge sous Windows, Linux ou macOS, sans bash, les poids OSF (Hugging Face) et la sonde des stades jointe à la version publiée, vérifie chaque SHA-256 avant de garder le fichier et écrit l'empreinte de la sonde ; la démo marche ainsi depuis un clone neuf. README, guide, interface et prédiction EDF donnent la procédure ; tests sans réseau.

### Ajouté (29 décembre 2026)

- MESA, stades sans EEG : script des représentations à voies réduites (polygraphie, ECG seul) pour les 300 nuits tirées le 28 décembre, script d'évaluation (précontrôle puis passage unique) et tests, avant le gel du plan. Liste des nuits privée (`configs/mesa_staging_reduced.json`, empreinte dans `configs/NSRR_LISTES.md`).
- Tests des cas limites de l'application (`tests/test_centre_robustness.py`) : EDF tronqué, fréquence non entière sur une voie requise, modèle absent, sonde ou OSF abîmés, interruption pendant l'export, analyses successives et reprise après une erreur ; aucun dossier publié dans les cas d'échec.
- Paquet Python installable : espaces de noms `src` et `scripts` conservés dans la roue, dépendances de l'application déclarées (les mêmes que le paquet Windows), commandes `sleepfm-check`, `sleepfm-predict`, `sleepfm-oximeter`, `sleepfm-recalibrate` et `sleepfm-desktop` ; test qui construit la roue et l'importe hors du dépôt. Constat de l'audit du 28 décembre (la roue plaçait les modules à la racine).
- Interface : l'écran de relecture affiche la version, la sonde utilisée et l'oxymétrie (chiffres ou motif d'abstention), lus dans les fichiers publiés de la session ; bouton « Sessions précédentes » ; pied de page avec le numéro de version exact.
- Version : `src/version.py`, seule source du numéro, vérifiée contre `pyproject.toml` et `CITATION.cff` ; le rapport PDF donne en pied de page la version et le début des empreintes d'OSF et de la sonde, `provenance.json` la version (`software`).
- Recalage de l'oxymètre : validation croisée sur les nuits du centre (une nuit laissée de côté à la fois), κ quadratique de l'échelle recalée contre celle de SHHS-1, écrit dans l'échelle (`cross_validation`) ; avertissement si l'échelle recalée ne fait pas mieux. Descriptif, sans changer l'échelle.
- Page GitHub écrite pour les lecteurs : README sans mention de visibilité du dépôt ni jalons internes (tableau des versions à la place), clonage sans compte, accès aux données décrits sans dates internes ; LICENSE, SECURITY, PARTNERS et GUIDE sans mention « dépôt privé ».
- Notebooks (dont celui du téléchargement PSG-Audio) : le jeton GitHub (`GITHUB_TOKEN`) devient facultatif ; sans lui, le dépôt est cloné sans compte, et il n'est utilisé que s'il est fourni.
- Interface : « Sessions précédentes » rouvre la relecture d'une session passée (prédictions et dernière relecture enregistrée), qui se poursuit et s'enregistre dans un nouveau CSV ; dossier incomplet ou relecture discordante refusés. Tests de `load_session` et de l'interface.
- CI Linux : installation du paquet puis commandes `sleepfm-check` (sur l'EDF de démonstration), `sleepfm-predict`, `sleepfm-oximeter` et `sleepfm-recalibrate` lancées depuis un dossier hors du dépôt.
- Construction Windows : arrêt si une bibliothèque embarquée est absente de `requirements-lock-windows.txt` ou dans une autre version ; tests sur des versions fictives et sur l'environnement du PC de construction.
- Recalage de l'oxymètre : les nuits refusées au contrôle sont comptées par motif (« 3 × voie SpO2 refusée : signal constant »), dans le message d'échec comme dans le résumé d'un recalage réussi (`refused_reasons`) ; aucun chemin ni nom de patient.
- Application : deux voies au même libellé donnent d'abord « Libellé absent ou en double • voies 1, 2 : désignez-les par leur numéro », au lieu du seul « Voies absentes » de l'autre voie ; ligne correspondante dans ERREURS.md.
- `scripts/fit_centre_osf.py` ne modifie plus `sys.path` une fois installé, comme les autres scripts de l'application ; test qui l'impose à chaque script embarqué dans le paquet Windows.
- Limites techniques de l'application (taille, durée, fréquences) nommées une seule fois dans `src/centre_session.py` ; test `tests/test_doc_parameters.py` qui construit, à partir des constantes du code, les seuils écrits dans PREDICTION_EDF, ERREURS, IMPORT_EDF et REGLEMENTAIRE (taille, durée, fréquences, 4 h et 90 % d'oxymétrie, 10 et 50 nuits de recalage, 5 % aux bornes).
- Test `tests/test_doc_links.py` : tout lien relatif d'un fichier Markdown suivi mène à un fichier existant ; seules exceptions, trois liens de plans figés, laissés tels quels (cibles dans l'index des plans).
- Test `tests/test_results_json.py` : tout rapport de `results/` doit se lire en JSON strict (sans `NaN` ni infini), sauf les trois anciens rapports déjà dotés d'une copie stricte.
- `THIRD_PARTY_NOTICES.md` : inventaire des composants embarqués dans l'application Windows (Python, bibliothèque Visual C++, 37 bibliothèques avec version et licence déclarée), toutes à licence permissive et livrées avec leur texte de licence. Constat de l'audit du 28 décembre.
- `docs/REGLEMENTAIRE.md` : destination actuelle (recherche) et destination possible à qualifier, première analyse des risques reliée aux protections et aux tests, cycle de développement, besoins d'évaluation clinique, procédure d'incident ; ne tranche aucune classe. Constat de l'audit du 28 décembre.
- `docs/CONFIDENTIALITE.md` : données écrites sur le poste et leur contenu (ni nom ni chemin d'EDF), accès par le profil Windows, conservation et effacement (la désinstallation garde `app\prive\`), responsabilités du centre et de l'éditeur, contenu fermé du paquet distribué. Constat de l'audit du 28 décembre.

### Modifié (29 décembre 2026)

- Note de valeur commerciale : recalage de l'oxymètre par centre et durée de sommeil sans EEG ajoutés aux avantages mesurés ; nouvelle section sur la polygraphie ; section « L'offre retenue » (produit, clients, utilisateurs, inclus et exclu, arguments démontrés et à ne pas avancer, pilote, indicateurs de réussite, support).
- Feuille de route : recalage par centre, stades sans EEG (Athènes, La Haye, MESA en cours), vrai capteur porté sur données publiques (accès NSRR à demander), paquet installable et défauts bloquants de l'audit cochés.
- Note J90 (section 9) et résumé anglais : recalage de l'oxymètre par centre, oxymètre grand public simulé, stades sans EEG à Athènes (polygraphie) et à La Haye (ECG seul) ; MESA en calcul.
- Index des plans (`docs/plans/README.md`) à jour au 29 décembre : états des plans passés depuis le 23 (outils existants, relecture des hypopnées), sections « Oxymètre seul » et « Stades sans EEG », plans du 23 au 28 décembre ajoutés.

### Corrigé (29 décembre 2026)

- Test MESA des stades sans EEG : le contrôle du manifeste local des représentations est sauté quand elles sont absentes (CI), au lieu d'échouer.
- Références : les 14 DOI cités (README, documentation, `CITATION.cff`, notices) existent chez doi.org et leurs titres, auteurs et années correspondent aux références ; `CITATION.cff` donne désormais les auteurs de la base de Dublin (McNicholas et al.) au lieu de « PhysioNet », qui en est l'éditeur.
- Note de valeur commerciale : ce qui a été mesuré dans les passages de recherche est séparé de ce que l'application 1.2.0 a montré telle que livrée (tests techniques seulement, huit voies de PSG requises, pas de stades sans EEG).
- Cohérence des chiffres : les chiffres de synthèse du README, des notes J90 (FR, EN), des fiches du modèle, de la note commerciale et du guide de prédiction ont été recomptés depuis les rapports de `results/` et depuis le rapport privé SHHS-1 ; aucun écart. `tests/test_doc_figures.py` (40 contrôles) les recalcule depuis les rapports et échoue si un document s'en écarte.
- Guides de l'interface, de l'import EDF et de l'adaptation locale : version 1.2.0 publiée (plus « prévue ») ; l'adaptation locale renvoie aux mesures d'Athènes et de La Haye.
- README : résultats sans EEG du 28 décembre, recalage de l'oxymètre à Athènes, jalon « Stades sans EEG », installation en paquet et liens vers les pages d'erreurs, de confidentialité et de statut réglementaire.
- Paquet Python : la prédiction des stades demande l'installation modifiable (`pip install -e .`), qui lit les modèles du dépôt (vérifiée dans un environnement neuf) ; une roue installée ailleurs n'a pas les modèles et s'arrête sur « Modèle absent ». La documentation disait à tort que la roue les lisait dans le dépôt.
- Fiches du modèle (FR, EN) : section « Modèle de l'application (version 1.2.0) » (OSF figé et sonde ridge, adaptation locale, oxymétrie et abstentions, sorties) et résultats sans EEG du 28 décembre.
- `CITATION.cff` : références des jeux de données utilisés qui manquaient (HMC 1.1 de La Haye, DREAMT 2.2.0, MESA, SHHS).
- Documentation : `docs/ERREURS.md`, les messages d'erreur du contrôle, de l'analyse, de l'oxymétrie et du recalage, avec leur cause et quoi faire.
- Application Windows : `docs/ERREURS.md`, `docs/CONFIDENTIALITE.md` et les deux captures du guide de l'interface sont embarqués ; la notice d'installation les citait sans qu'ils soient dans le paquet. Un test vérifie que chaque lien d'un guide embarqué mène à un fichier embarqué (hors `RESULTATS.md` et `DROITS_DONNEES.md`, consultés sur le dépôt).
- Commandes installées `sleepfm-oximeter` et `sleepfm-recalibrate` : code de sortie 0 après un calcul réussi. Avant, elles sortaient avec 1, car leur fonction rendait le résultat (un dictionnaire) ; les automatisations les voyaient échouer. Nouveau point d'entrée `command()`, testé par un vrai processus.
- Échelle de l'oxymètre liée au profil de voies (schéma 3) : le recalage enregistre l'empreinte du profil (`--profil`, ou `--channel` qui vaut `{"SpO2": voie}`, ou le profil standard). L'application n'applique l'échelle du centre qu'à un examen lu avec ce même profil ; sinon elle garde celle de SHHS-1 et le rapport l'écrit (« Échelle de SHHS-1 (« Centre A » : autre profil de voies) »). Avant, l'échelle présente sur le poste servait à tout examen. Les échelles des schémas 1 et 2 sont à refaire. L'empreinte du profil passe dans `src/data/centre_edf.py`, la même pour la provenance, les sondes locales et les échelles.
- Rapport PDF et écran de résultats : un ODI hors de l'étendue du recalage affiche une troisième ligne, en évidence (« … hors de l'étendue du recalage (1 à 10) : extrapolation »). Avant, l'avertissement n'était que dans le JSON. Le pied de page des versions chevauchait la mention « Recherche uniquement » dès qu'il y avait de l'oxymétrie ; il est descendu, et un test vérifie qu'aucun texte du rapport n'en chevauche un autre.
- Oxymétrie : un seul chemin (`src/oximetry_check.py`) pour l'application, la commande `sleepfm-oximeter` et le recalage : même voie, même contrôle qualité, même motif de refus. Avant, le recalage et la commande sautaient le contrôle de l'EDF : dix nuits avec 20 % des valeurs à la borne haute, refusées par l'application, donnaient une échelle sans aucune exclusion. Le recalage compte à part les nuits refusées au contrôle (`refused_quality`).
- Recalage de l'oxymètre : un tableau dont tous les IAH notés sont identiques est refusé avant la régression, et une pente nulle aux arrondis près (sous 10⁻⁶) aussi ; avant, dix IAH de 15 donnaient une pente de 2,7 × 10⁻¹⁵, acceptée.
- Tests de l'interface (`tests/test_desktop.py`) : vraie fenêtre Tk sur la démo, du contrôle à la relecture enregistrée, message d'une erreur de l'application montré tel quel, erreur imprévue sans détail technique, puis reprise ; une seule racine Tk par fichier (en recréer une échoue parfois sous Windows). Couverture de l'application mesurée (88 %, `coverage` ajouté aux outils de développement, commande dans le guide).
- Captures de l'interface sur la démo synthétique (contrôle des voies, relecture de l'hypnogramme) dans `docs/images/`, montrées dans le README et le guide de l'interface.
- Analyses simultanées : le dossier de session construit par l'application n'est plus revérifié par `resolve()`, qui pouvait le juger hors de `prive/` sous Windows quand d'autres analyses créaient leurs dossiers au même instant (échec de la CI Windows). Un dossier choisi par l'utilisateur reste vérifié ; test ajouté pour un dossier hors de `prive/` ou déjà existant.
- Tests de l'application : voie requise plate ou à moitié perdue aux bornes, voie requise en double, disque plein et dossier en lecture seule (rien n'est publié, l'analyse suivante aboutit), quatre analyses simultanées (quatre dossiers distincts et complets).
- Application : journal technique local `prive/journal/sleepfm.log` (3 × 1 Mo au plus). Il note la version, le début, la fin et la durée du contrôle et de l'analyse, et, en cas d'échec, le type d'erreur et les lignes de code en cause. Il n'écrit jamais de chemin, de nom de voie, de valeur de signal ni de message d'erreur. S'il ne peut pas être écrit, l'application continue sans.
- Erreurs : un seul type, `InputError` (`src/errors.py`), pour une entrée refusée (EDF, voie SpO2, tableau de recalage). Les fonctions de lecture ne quittent plus le programme (`SystemExit`) ; seules les commandes le font. L'interface reconnaît ses erreurs par leur type, et non plus par leur nom.
- Application (vérification, analyse, oxymètre, recalage, interface) : le chemin du dépôt n'est plus ajouté à `sys.path` quand elle est installée comme paquet ; seulement quand un script est lancé comme fichier, ce que fait le lanceur Windows. Les scripts des passages figés ne changent pas.
- Tests d'Athènes sans EEG : les trois avertissements de κ indéfini viennent de nuits fictives à une seule classe de sévérité commune ; ils sont attendus et marqués comme tels, le code figé du passage n'est pas modifié.
- Échelle de l'oxymètre scellée : le recalage écrit son empreinte à côté (`<échelle>.sha256`) ; une échelle sans sceau, copiée ou modifiée hors de l'outil arrête l'analyse avec un message, au lieu d'être utilisée en silence. Constat de l'audit du 28 décembre.
- Oxymètre seul dans l'application : la voie SpO2 est celle du profil du centre (libellé ou numéro), et son contrôle est repris ; une voie absente, ambiguë, d'unité autre que %, refusée (signal constant, valeurs aux bornes) ou illisible donne un motif dans le PDF et `oxymetrie.json` (`status`), sans aucun chiffre ni classe, les stades restant calculés. Une SpO2 constante est refusée par l'estimateur et la commande ; une nuit dont moins de 90 % de la SpO2 valide est évaluable n'est plus interprétée (l'ODI y était dilué) ; durées en heures et minutes arrondies par défaut (une nuit refusée à 3 h 59 n'affiche plus « 4,0 h »). Constats de l'audit du 28 décembre ; tests pour chaque cas.
- Commande `scripts/predict_centre_osf.py` : elle passe par la même chaîne que l'application (contrôle, lecture OSF, oxymétrie, publication en une fois) et écrit les mêmes fichiers, dont `controle.json` et `oxymetrie.json`, qu'elle omettait. Constat de l'audit du 28 décembre ; test qui compare les deux sorties.
- Rapports de l'application et de la commande : publiés en une fois (dossier `.partiel` renommé à la fin), après une dernière vérification de l'empreinte de l'EDF qui suit sa dernière lecture, oxymétrie comprise. Un EDF remplacé ou supprimé pendant l'analyse, ou une écriture qui échoue, ne publie rien et efface le partiel ; PDF, CSV, provenance et JSON viennent toujours d'une même lecture. Constat de l'audit du 28 décembre ; tests de remplacement, suppression et erreur d'écriture.
- Recalage de l'oxymètre par centre : un EDF cité deux fois, même sous deux noms (contenu identique), refuse le tableau ; colonne `patient` facultative, avec au moins 10 patients distincts ; pente nulle ou négative et coefficients non finis refusés à l'écriture comme à la lecture ; nom du centre obligatoire (`--centre`), écrit dans l'échelle (schéma 2) ; l'application inscrit centre et empreinte SHA-256 de l'échelle dans le PDF et `provenance.json` ; un ODI hors de l'étendue du recalage est signalé ; domaine d'utilisation écrit dans le guide. Constats de l'audit du 28 décembre (deux nuits copiées cinq fois et IAH inversés donnaient une pente de −1,87) ; tests pour chaque cas.

### Résultats (28 décembre 2026)

- Stades sans EEG, passages uniques : à Athènes, la durée de sommeil estimée en polygraphie (ECG, sangles, débit) se trompe de 11,3 min contre 23,3 min pour le temps d'enregistrement, −12,0 min [−15,0 ; −8,6] : plus juste, gain sous la marge de 15 min. À La Haye, l'ECG seul se trompe de 52,9 min contre 78,4 min, −25,5 min [−38,2 ; −10,1] : nettement plus juste. Stades fins nettement dégradés sans EEG (κ 0,334 en polygraphie et 0,083 à l'ECG seul à Athènes, contre 0,515 ; 0,317 contre 0,726 à La Haye).

### Gelé (28 décembre 2026)

- Plan des stades à l'ECG seul à La Haye (HMC), avant toute lecture d'un stade : réplique d'Athènes sur un second centre, plis du 17 décembre, durée de sommeil face au temps d'enregistrement, marge de 15 min. Représentations ECG seul calculées pour les 151 nuits, aucune refusée ; script de calcul, script d'évaluation et tests.
- Plan des stades sans EEG à Athènes (polygraphie : ECG, sangles et débit ; ECG seul), avant toute lecture d'un stade : durée de sommeil estimée par OSF adapté sur 100 nuits du centre, face au temps d'enregistrement d'une polygraphie, marge de 15 min. Représentations à voies réduites calculées pour les 284 nuits, aucune refusée ; script de calcul, script d'évaluation (précontrôle puis passage unique) et tests.

### Modifié (28 décembre 2026)

- Formulations : la montre actimètre « n'apporte aucun gain démontré » à l'oxymètre sur MESA, et non « n'ajoute rien », dans le README (français et anglais), les fiches du modèle, la note de valeur commerciale, la note J90 et son résumé anglais ; installation présentée comme interne à Windows.
- Application : le pied de page affiche « Initialisation » pendant le chargement de torch, puis « Prêt » (4,2 s mesurées) ou l'échec du chargement ; un calcul demandé avant la fin l'indique.

### Corrigé (28 décembre 2026)

- Installateur Windows : les modules de l'oxymètre manquaient à la liste des fichiers embarqués ; ajoutés, avec un test qui vérifie que chaque module embarqué embarque ses imports. Construction, installation silencieuse, recalage, estimation, démo et désinstallation vérifiés le 27 décembre.
- Préparation de La Haye et de DCSM : une reprise ne garde une nuit que si les empreintes de la source, de l'EDF et du cache sont toutes identiques ; les nuits du manifeste sans empreinte sont refusées (« Reprise refusée »), sauf avec `--rebuild-unverified`, qui les recalcule.

### Ajouté (28 décembre 2026)

- Application : si l'EDF a une voie SpO2, le rapport PDF ajoute l'IAH estimé par l'oxymètre seul (ODI, classe, heures évaluables, échelle utilisée) et la session écrit `oxymetrie.json` ; l'échelle du centre (`prive/echelle_oxymetre.json`) est utilisée si elle existe.
- Oxymètre seul : IAH estimé sur un EDF (`scripts/estimate_ahi_oximeter.py`), avec les heures évaluables (SpO2 et référence présentes sur au moins 10 s) ; moins de 4 h évaluables : nuit « non interprétable », sans ODI ni classe. Une seule voie SpO2 lue, une fois ; JSON strict ; sortie en UTF-8 dans une console Windows.
- Oxymètre seul : recalage de l'échelle de l'ODI sur les nuits notées d'un centre (`scripts/recalibrate_oximeter.py`, au moins 10 nuits, 50 recommandées), méthode du passage du 24 décembre à l'identique ; `estimate_ahi_oximeter.py --scale` applique l'échelle du centre. Le fichier d'échelle ne garde ni chemin ni valeur par nuit.

### Modifié (24 décembre 2026)

- Note de valeur commerciale : l'échelle apprise de l'ODI, premier avantage net mesuré face à l'ODI brut des oxymètres (MESA), sans gain démontré à Athènes sans recalage local.
- Application : torch et scipy se chargent en arrière-plan dès l'ouverture de la fenêtre ; le premier clic sur « Essayer la démo » passe de 10,3 s à 0,1 s (clic 8 s après l'ouverture), sorties inchangées.
- README, fiches du modèle (français et anglais) et feuille de route à jour des passages du 23 et du 24 décembre : outils existants à Athènes et à La Haye, capteur porté et ODI appris ; liste de la finition et de la mise en production avant J90.

### Corrigé (24 décembre 2026)

- Tests : le test du passage PaPaGei redirige aussi la sortie privée, et ne bute plus sur le vrai passage du 23 décembre ; essais à blanc des deux passages ODI de bout en bout, jusqu'au marqueur « completed » et à un rapport JSON strict.

### Résultats (24 décembre 2026)

- ODI recalé par centre et oxymètre grand public, passage unique : à Athènes, recaler l'échelle sur 50 nuits du centre améliore nettement la classe de sévérité, κ +0,214 [0,079 ; 0,323] (0,599 contre 0,386), gain dès 10 nuits. Sur MESA, oxymètre grand public simulé (SpO2 lissée 16 s, arrondie) non concluant : −0,054 [−0,078 ; −0,030] pour une marge de 0,05. Coût : 0,10 s par nuit.
- ODI appris sur SHHS-1 appliqué tel quel à Athènes et à Dublin, passage unique : aucun gain démontré à Athènes (212 nuits), κ des classes de sévérité +0,024 [−0,011 ; 0,059] (0,386 contre 0,361) ; l'ODI y sous-estime fortement l'IAH. Dublin, 25 nuits, descriptif : +0,082 [−0,029 ; 0,230]. L'échelle se transporte entre cohortes américaines, pas démontré vers un centre européen sans recalage.
- ODI appris sur SHHS-1 contre ODI brut des oxymètres, passage unique : sur 499 nuits MESA, κ des classes de sévérité +0,056 [0,034 ; 0,077] (0,842 contre 0,787), sensibilité à 15 de 79 % contre 69 % ; même sens sur 679 nuits SHHS-1 (+0,050 [0,028 ; 0,073]). Gain net fixé d'avance, sur une autre cohorte que l'apprentissage.
- Montre actimètre et oxymètre de doigt sur MESA, passage unique (447 nuits) : aucun gain démontré de la montre, κ des classes de sévérité +0,007 [−0,009 ; 0,024] face à l'oxymètre seul appris. La montre compte l'éveil calme comme du sommeil (450 min contre 361). L'apprentissage de l'échelle de l'ODI pèse plus que la montre (κ 0,838 contre 0,790 pour l'ODI brut).

### Gelé (24 décembre 2026)

- Plan de l'ODI recalé par centre et de l'oxymètre grand public gelé avec son code et ses tests, avant tout calcul : à Athènes, échelle réapprise sur 50 nuits du centre en plis croisés répétés contre l'échelle SHHS-1 telle quelle ; sur MESA, SpO2 lissée sur 16 s et arrondie au point contre la SpO2 telle quelle, marge de 0,05 de κ ; temps de calcul par nuit.
- Plan de l'ODI appris testé à Athènes (PSG-Audio, 284 nuits) et à Dublin (UCDDB, 25 nuits) gelé avec son code et ses tests, avant tout calcul d'ODI sur ces deux centres : même échelle apprise sur SHHS-1, appliquée telle quelle ; références d'IAH du 26 et du 13 novembre figées par empreinte.
- Plan de l'ODI appris contre l'ODI brut gelé avec son code et ses tests, avant tout calcul : échelle apprise sur 399 nuits SHHS-1, appliquée telle quelle à MESA (test principal) et à SHHS-1 ; κ des classes de sévérité, lecture fixée d'avance.
- Plan de la montre actimètre et de l'oxymètre de doigt sur MESA gelé avec son code et ses tests, avant tout calcul : les 499 nuits de test du 7 décembre, sommeil selon l'algorithme du fabricant, κ des classes de sévérité entre oxymètre + montre et oxymètre seul, appris en validation croisée, lecture fixée d'avance.

## [1.2.0] — 2026-12-23

Comparaison aux outils existants sur deux centres jamais lus et pouls optique d'un vrai bracelet, passages uniques
publiés tels quels. À Athènes et à La Haye, OSF adapté au centre bat les outils libres tels quels, mais SLEEPYLAND
réappris fait mieux qu'OSF : l'avantage vient de l'adaptation. Sur DREAMT, le pouls optique lu par PaPaGei fait moins
bien que l'accéléromètre. Note de valeur commerciale. Manifeste : `results/MANIFEST_v1.2.0.json`.

### Ajouté (11 décembre 2026)
- Plan de la phase B (SpO2 d'un vrai capteur porté), proposé avant toute donnée reçue : effectifs, seuil
  appris en deux plis croisés, lecture au bras ou au doigt en priorité, erreur du capteur et conséquences
  fixées d'avance.

### Corrigé (11 décembre 2026)
- Note de faisabilité et résultats de la phase A : ajout du résultat publié d'un vrai capteur au poignet
  (arXiv 2507.08399, AUC 0,76, contre 0,85 pour la montre simulée), qui manquait. La simulation est sans doute
  trop optimiste pour le poignet ; chiffres et verdict de la phase A inchangés.
- Passage unique : un rapport manquant clôt le marqueur en échec, et un fichier déjà suivi par Git n'est plus
  accepté comme sortie privée. DREAMT : exclusions comptées par motif, sans identifiant ; « non calculable »
  quand un pli n'a pas les deux classes. Résultats publiés inchangés.
- Données NSRR : calcul local seulement dans les guides, notebooks Kaggle marqués « archive », registre des lieux
  de calcul complété ; `SECURITY.md` décrit ce que le dépôt contient réellement.
- README raccourci, liens directs et essai sur données synthétiques ; « 679 nuits sur 800 tirées » ; « aucune
  différence démontrée » à la place des formules d'équivalence. Conclusions inchangées.
- `pytest` 9, `filelock` 4.5.0 et actions GitHub Node 24, pour corriger des avis de sécurité et un avertissement.

### Corrigé (15 décembre 2026)
- Formulations : « aucun gain démontré par rapport à l'oxymétrie seule » et « aucune différence démontrée » sur
  MESA ; 679 nuits évaluées sur 800 tirées dans les fiches partenaires. Conclusions inchangées.
- Phase A : précision qu'elle repose sur un seul tirage du bruit et que l'écart avec le vrai capteur ne mesure pas
  l'erreur de la simulation. Chiffres et verdict inchangés.
- Résumé anglais : les identifiants NSRR ont été retirés le 9 décembre, les versions antérieures en contenaient.
- `run_baseline.py` : plus de « significatif » affiché sous 10 nuits de test ; intervalle « non estimable » avec une
  seule nuit, ce qui est le cas de la démonstration synthétique. Aucun résultat publié concerné.
- Notebooks NSRR archivés : arrêt dès la première cellule de code, avant tout accès au réseau ou à un secret.
- Passage unique : conduite à tenir quand un marqueur reste à « started » (`docs/GUIDE.md`), comportement testé.
- `robustness_sleepfm_channels.py` : empreinte de la sonde vérifiée avant son chargement, plus après.
- Index des plans : le plan UCDDB a été commité après ses deux passages descriptifs.

### Ajouté (16 décembre 2026)
- `src/data/sensor_error.py` : mesure de l'erreur d'un capteur de SpO2 porté (question 1 du plan proposé de la
  phase B), vérifiée sur des signaux synthétiques seulement. Aucune donnée de capteur lue.
- Import d'un EDF de centre (`docs/IMPORT_EDF.md`) : contrôle local, motifs bloquants et avertissements, voies
  désignées par un profil. Testé sur des EDF synthétiques et sur 15 nuits PSG-Audio.
- Stades estimés depuis un EDF (`docs/PREDICTION_EDF.md`) : OSF, sonde ridge et rapport PDF. **Exactitude non
  mesurée**, ni sur des nuits indépendantes, ni sur un autre appareil ; recherche seulement.
- Application Windows (`SleepFM.cmd`, `docs/INTERFACE.md`) : démonstration, contrôle, analyse et relecture d'une
  nuit, en local.
- Montre simulée refaite avec 500 autres tirages du bruit, plan commité avant le calcul, analyse exploratoire :
  critère atteint dans 87,8 % des tirages sur SHHS-1 et 61,4 % sur MESA. Le verdict publié de la phase A ne change
  pas, mais il dépend en partie du tirage (`docs/RESULTATS.md`, `results/montre_tirages.json`).
- Accéléromètre du poignet : essai exploratoire de l'encodeur AcceleRest sur les 80 nuits DREAMT, plan commité avant le
  calcul. Aucun gain démontré sur la règle simple (écart d'AUC +0,007 [−0,109 ; +0,116]) ; arrêt sur DREAMT.

### Modifié (16 décembre 2026)
- README : résultats ramenés à deux tableaux courts, lisibles sur téléphone ; le détail reste dans
  `docs/RESULTATS.md`. Aucun chiffre modifié.
- `run_baseline.py` : intervalles non estimables écrits `null` dans les JSON, écriture atomique.

### Ajouté (17 décembre 2026)
- Adaptation locale (`docs/ADAPTATION_LOCALE.md`) : sonde ridge apprise sur les nuits annotées d'un centre, patients
  séparés, comparée à la sonde PhysioNet. Vérifiée sur des signaux synthétiques seulement ; aucun bénéfice démontré.
- Installateur Windows x64 autonome (`docs/INSTALLATION_WINDOWS.md`), usage interne, sans signature numérique.
- Phase B (vrai capteur de SpO2) : protocole figé avant toute donnée reçue. Séparation par patient, adaptation du seuil
  distinguée d'une validation indépendante, emplacements comparés sur les mêmes patients, effectifs simulés
  (`scripts/simulate_phase_b_sample_size.py`). Sans nouvelles données au 30 janvier 2027, fin avec la note 1.1.
- Comparaison aux outils existants (YASA, SLEEPYLAND dont U-Sleep) : plan proposé, non figé, et scripts. Outils vérifiés
  sur 100 nuits PhysioNet déjà lues (F1 macro de l'ensemble 68,0 %, contre 69,4 % publiés). Aucun score sur PSG-Audio.
- Phase B : script du passage unique (`scripts/evaluate_phase_b.py`) et format d'entrée neutre, écrits et testés sur
  des signaux fictifs avant toute donnée reçue.
- Second centre pour la valeur ajoutée : HMC (La Haye, 151 nuits, CC BY 4.0). Plan proposé, préparation à l'aveugle et script
  de comparaison en trois plis par patient ; aucun score calculé.
- Répétition exploratoire de la comparaison sur 100 nuits PhysioNet déjà lues : plan écrit avant le calcul et script.
- J60 validé, avec deux réserves : conformité à SleepBench non vérifiable, exposition d'OSF à SHHS-1.

### Ajouté (18 décembre 2026)
- Répétition exploratoire sur PhysioNet face aux outils existants (`results/tools_rehearsal_physionet2018.json`) : le témoin
  SLEEPYLAND réappris dépasse OSF à toutes les tailles (−0,036 à −0,059 de κ) ; aucun verdict, nuits déjà lues.
- Droits sur les données (`docs/DROITS_DONNEES.md`) : HMC (version 1.1, CC BY 4.0, citations), YASA (BSD-3), SLEEPYLAND
  et U-Sleep (code MIT, aucune licence propre aux poids trouvée) et `sleepfm-clinical` (CC BY-NC 4.0, non utilisée).
- Plans de comparaison du 17-12 : ajout daté, la licence de PSG-Audio (CC BY 4.0) était déjà connue.
- LightGBM déclaré dans les dépendances (témoin YASA réappris) ; les précontrôles PSG-Audio et HMC font un apprentissage
  fictif de ce témoin et bloquent le passage s'il échoue ; son test n'est plus ignoré en CI.
- Phase B, contrôles d'entrée : motifs d'exclusion, groupe et peau limités à des codes prévus (aucun texte libre en
  sortie) ; identifiants simples et uniques sans tenir compte de la casse ; fichier hors de la source refusé ; une nuit
  sans signal ni cause est signalée même sans IAH.
- Plan de réglage avant le gel de la comparaison aux outils existants, écrit avant tout essai : 400 nuits PhysioNet et
  100 nuits DCSM pour choisir, UCDDB en indice, 494 nuits réservées pour un seul regard ; trois essais au plus, appliqués
  aussi au témoin ; critère de choix fixé d'avance.
- Fiches partenaires, adaptation à un centre et cartes du modèle : « 679 nuits réservées au test de la règle » au lieu de
  « jamais vues » (confusion possible avec le préentraînement d'OSF) ; calculs NSRR en local depuis le 2 décembre 2026.
- Test de la commande sur nuit brute : délai du refus d'un autre checkpoint porté de 30 à 120 s (échec par simple charge
  de la machine).
- Comparaisons PSG-Audio et HMC : la sortie privée par sujet doit être un `.npz` sous `prive/`, ignoré par Git, distinct
  du rapport et du marqueur, et absent ; sinon le précontrôle bloque.
- Lecture des sorties des outils : chaque matrice doit être (époques, 5), finie, positive et de somme 1 ; sorties réelles
  de PSG-Audio (284) et de HMC (151) conformes.
- Phase B : le précontrôle exige une section « Réception » au titre exact, avec son empreinte une seule fois ; une lecture
  secondaire n'est jamais étiquetée « verdict » (`sample_allows_verdict` et `verdict_allowed` distincts).
- DCSM (Copenhague) : préparation à l'aveugle de 100 nuits tirées, EDF neutre et représentations OSF, sans lire les stades.
- Script des essais de réglage (`scripts/tune_tools_before_freeze.py`), règle de choix du plan codée et testée ; ajout daté
  au plan : UCDDB écarté, ses voies électriques n'étant pas calibrées.
- Plan de répétition : ajout daté, PhysioNet est une cohorte de test hors domaine pour SLEEPYLAND et n'a pas été vue par OSF.
- README et fiches partenaires : la suite de l'apnée est expliquée (deux échecs, puis seuil recalé et oxymétrie) ; OSF
  recommandé face à SleepFM seulement, comparaison aux outils existants en cours, réserve sur SHHS-1 écrite.
- Comparaison HMC : le précontrôle vérifie que les caractéristiques de YASA sont dans le même ordre pour toutes les nuits,
  comme pour PSG-Audio.
- Comparaisons PSG-Audio et HMC : lecture secondaire « gain de l'adaptation » (chaque témoin réappris contre le même outil
  tel quel, IC 95 %), annoncée par ajout daté aux deux plans avant le gel.
- Réglage avant le gel : deux tours séparés (présélection à une graine, puis choix entre E0 et deux finalistes à trois
  graines), deux centres distincts exigés, décisions en nombres Python (JSON valide), progression sauvée en privé.
- Reprise des préparations HMC et DCSM : refusée si la cohorte ou l'empreinte du modèle OSF change, nuit refaite si son EDF ou son cache a changé, refus conservés.
- Grille des sorties d'outils : fenêtres répétées ou non croissantes refusées ; hypnogrammes DCSM vides, à code inconnu ou chevauchants refusés (les lacunes restent hors score).
- Prévérifications PSG-Audio et HMC : aucune annotation de stade ouverte avant le gel ; section « Gel du plan » exacte et empreinte unique exigées.

### Ajouté (21 décembre 2026)
- README : sur les 679 nuits SHHS-1, l'ajout des embeddings n'a pas démontré de gain par rapport à l'ODI seul (au lieu de « l'oxymétrie seule fait aussi bien »).
- Phase B : deux nuits au contenu identique sous deux identifiants sont refusées (une nuit par patient).
- Comparaisons PSG-Audio et HMC : nuits exportées, refusées (avec motif), avec représentations et utilisées ; temps de calcul par nuit de YASA et SLEEPYLAND et par apprentissage de la sonde.
- Réglage avant le gel : seules les nuits DCSM préparées sont lues, la nuit refusée est comptée ; reprise des essais déjà finis avec le même plan et les mêmes graines.
- Application EDF en ligne de commande : empreinte du profil de voies dans la provenance (aussi dans l'interface) ; EDF et sonde vérifiés inchangés jusqu'à la fin de la lecture, comme dans l'interface.
- Réglage avant le gel, présélection publiée telle quelle (exploratoire) : aucun essai ne remplit la règle sur la graine 1 ; E1 et E2 finalistes pour le tour de choix.
- Plans PSG-Audio et HMC, ajout daté avant le gel : nuits refusées et temps de calcul par nuit précisés (outils, sonde ; OSF chronométré à part sur PC libre).
- Chronométrage d'OSF par nuit sur ce PC (préparation et représentations), nuits tirées d'avance, charge du PC notée ; aucun score.

### Ajouté (22 décembre 2026)
- SLEEPYLAND : refus avant la première nuit si Docker est arrêté ou l'image absente (après un redémarrage, toutes les nuits échouaient en silence).
- Confirmation unique du réglage sur les 494 nuits réservées : script avec précontrôle et marqueur, règle du choix appliquée au seul jeu réservé ; rien n'est ouvert si E0 est gardé (ajout daté au plan de réglage).
- GUIDE : enchaînement de la comparaison aux outils existants et reprise après un redémarrage du PC (Docker Desktop, réglage, téléchargements PhysioNet).
- Réglage avant le gel, tour de choix publié tel quel : aucun essai ne remplit la règle, E0 reste ; la combinaison E1 reste sous SLEEPYLAND réappris ; les 494 nuits réservées ne sont pas ouvertes.
- Plans PSG-Audio et HMC, ajout daté : réglage terminé, la sonde actuelle (E0) reste ; plans prêts à être gelés.
- Coût d'OSF mesuré sur ce PC sans carte graphique : 71 s par nuit en médiane (10 nuits PhysioNet, 4 fils, aucun score).
- README réorganisé : tableau « Par où commencer », section Application Windows, état de la comparaison aux outils existants, données et documentation complétées.
- Droits sur les données : DCSM ajouté (archive ERDA sans licence indiquée, données jamais republiées, article U-Sleep à citer).

### Ajouté (23 décembre 2026)

- Index de la documentation (docs/README.md), rangé par usage, lié depuis le README.
- Navigation : sommaire du GUIDE (28 sections) ; glossaire des outils existants, du gel du plan, de HMC et DCSM ; liste des 34 plans par thème, avec leur état.
- Comparaison aux outils existants dans la feuille de route, les cartes du modèle (FR, EN) et le contexte ; versions exactes de l'environnement de YASA (requirements-yasa.txt, citées dans le GUIDE) ; source de l'archive DCSM notée dans son script de préparation.
- GUIDE : les copies EDF lues par YASA et SLEEPYLAND ont été supprimées pour PhysioNet et DCSM ; elles se régénèrent depuis les données brutes (étape 1 de la comparaison aux outils existants).
- Note de valeur commerciale (docs/NOTE_VALEUR_COMMERCIALE.md) : nos résultats d'Athènes, de La Haye et de DREAMT face aux produits existants (Apple, Samsung, EnsoSleep, DOMINO-AI) ; l'offre porte sur l'adaptation mesurée au centre, pas sur le modèle ; ce qui manque avant de vendre.

### Modifié (23 décembre 2026)

- Application : l'interface et la commande passent par une seule lecture EDF -> stades (mêmes vérifications d'EDF, de sonde et d'OSF) ; une seule empreinte du profil de voies, la même dans la provenance et dans une sonde locale ; un seul lecteur de profil JSON. Démo identique avant et après (stades, CSV, provenance).
- Adaptation locale : un avertissement n'arrête plus le lot ; il s'affiche avec sa ligne du manifeste et se confirme avant le calcul, le rapport compte les nuits acceptées ainsi ; un motif bloquant nomme sa ligne.
- Droits : l'usage commercial de toutes les données, de tous les modèles et de tous les accords d'accès (NSRR compris) est accordé depuis le 23 décembre 2026 ; mentions « non commercial » ou « recherche seulement » retirées de DROITS_DONNEES, THIRD_PARTY_NOTICES, du contexte et des fiches partenaires. Plans gelés et entrées passées inchangés.

### Gelé (23 décembre 2026)

- Plans d'Athènes (PSG-Audio) et de La Haye (HMC) gelés avant toute lecture de leurs stades : empreinte du découpage, réglage E0, poids d'OSF, image SLEEPYLAND, versions de YASA, commit du code.
- Plan du pouls optique du poignet (PaPaGei sur DREAMT) gelé avec son code et ses tests, avant tout calcul de score : poids et code officiel de PaPaGei, script d'extraction, mêmes nuits et moitiés que l'accéléromètre du 16 décembre.

### Corrigé (23 décembre 2026)

- Comparaison d'Athènes : la dernière époque, coupée par la fin de la session dans 270 nuits sur 284, est retirée au lieu de faire refuser la nuit ; tout autre décalage reste refusé. Ajout daté au plan, après le gel ; découpage et critère inchangés.

### Résultats (23 décembre 2026)

- Pouls optique du poignet (DREAMT, 80 nuits, passage unique, exploratoire) : PaPaGei fait moins bien que la règle simple de l'accéléromètre, écart d'AUC −0,22 [−0,39 ; −0,05]. Suite fixée d'avance : sans oxymétrie, le poignet s'arrête sur DREAMT. Rapport `results/papagei_dreamt.json`, citation dans ACKNOWLEDGEMENTS.
- Comparaison aux outils existants, passages uniques d'Athènes (PSG-Audio, 100 nuits de test) et de La Haye (HMC, 151 nuits en trois plis) : OSF adapté avec 100 nuits bat les outils tels quels (κ +0,19 [0,14 ; 0,23] à Athènes, +0,04 [0,02 ; 0,06] à La Haye), mais SLEEPYLAND réappris sur les mêmes nuits fait mieux qu'OSF dans les deux centres (−0,04 et −0,05) : l'avantage vient de l'adaptation, pas du modèle. Rapports `results/tools_comparison_psgaudio.json` et `results/tools_comparison_hmc.json`.

## [1.1.1] — 2026-12-11

Note J60, code des évaluations regroupé et documents à jour. Aucun résultat nouveau ni modifié.
Manifeste : `results/MANIFEST_v1.1.1.json`.

### Modifié (11 décembre 2026)
- Protocole de passage unique (marqueur, état Git, sorties privées) regroupé dans `src/single_pass.py` et
  testé ; il était recopié dans cinq scripts d'évaluation. Aucun calcul ni résultat modifié.
- Critères d'évaluation (seuil appris, intervalles, verdict) regroupés dans `src/evaluation.py` ; les scripts
  de faisabilité ne dépendent plus de ceux de SHHS-1. Chiffres publiés retrouvés à l'identique.
- README, cartes du modèle, résumé anglais et index des scripts mis à jour avec la note J60 et la version 1.1.0.

### Ajouté (10 décembre 2026)
- Note J60 (`docs/NOTE_J60.md`), livrée en avance : comparaison SleepFM / OSF sur PhysioNet 2018,
  MESA et SHHS-1, sans nouveau calcul ; lien depuis la feuille de route.

## [1.1.0] — 2026-12-10

Version de la note de faisabilité objet connecté (`docs/NOTE_FAISABILITE_1.1.md`) : phase A (SpO2 de
montre et de bague simulées) et scénario C (accéléromètre du poignet sur DREAMT). L'oxymétrie reste
la piste principale ; l'accéléromètre seul donne un signal faible. La conclusion J90 ne change pas.
Manifeste : `results/MANIFEST_v1.1.0.json`.

### Ajouté (10 décembre 2026)
- Note de faisabilité objet connecté d'une page (`docs/NOTE_FAISABILITE_1.1.md`).
- Scénario C de l'étude de faisabilité objet connecté (passage unique sur DREAMT 2.2.0) : chutes
  d'amplitude respiratoire à l'accéléromètre du poignet, par heure de sommeil, contre l'IAH ≥ 15.
  Sur 80 nuits lues en deux plis croisés : sensibilité 62 % [45 ; 76], spécificité 59 % [44 ; 74],
  AUC 0,76 ; descriptif, sans verdict (moins de 80 nuits par classe). Signal faible, nettement en
  dessous de l'oxymétrie de la phase A ; la résolution du capteur (Empatica E4) limite la lecture.
  Rapport agrégé `results/faisabilite_dreamt.json`, section dans `docs/RESULTATS.md`.
- Calcul de l'amplitude respiratoire au poignet (`src/data/wrist_respiration.py`) et script du
  passage unique (`scripts/evaluate_wrist_dreamt.py`) ; paramètres figés dans le plan avant calcul.
- Citations DREAMT dans `docs/ACKNOWLEDGEMENTS.md`.

## [1.0.0] — 2026-12-10

Version de la note de synthèse J90 et de son résumé anglais d'une page. Les résultats J90 sont achevés
en avance ; l'échéance J90 reste le 30 janvier 2027. La note porte sur la stadification : OSF est
recommandé (au-dessus de SleepFM sur SHHS-1 et PhysioNet 2018, aucune différence démontrée sur MESA),
encodeurs gelés et sondes apprises par cohorte. L'apnée passe par l'oxymétrie. La phase A de l'étude de
faisabilité objet connecté figure dans `docs/RESULTATS.md` ; elle sera présentée dans la version 1.1
avec le scénario DREAMT. Manifeste : `results/MANIFEST_v1.0.0.json`.

### Ajouté (9 décembre 2026)
- Phase A de l'étude de faisabilité objet connecté (passage unique) : l'ODI d'une SpO2 de montre
  simulée (erreur 3,5 %, 32 % de la nuit perdue) **passe le critère** sur SHHS-1 (sensibilité 85 %
  [80 ; 89], spécificité 66 % [61 ; 70]) et sur MESA avec le seuil SHHS-1 tel quel (78 % [72 ; 82],
  82 % [77 ; 86]). Sur SHHS-1, mesure de perte par rapport au passage ODI du 2 décembre (mêmes nuits) ;
  sur MESA, transfert exploratoire (nuits déjà vues dans les analyses d'apnée du 24 novembre). Verdict
  sous les hypothèses de simulation du plan. Rapport agrégé `results/faisabilite_odi.json`, section dans `docs/RESULTATS.md`.
- Note J90 proposée pour la 1.0.0 et résumé d'une page en anglais (`docs/SUMMARY_J90.en.md`) ;
  DREAMT dans `docs/DROITS_DONNEES.md` ; paramètres proposés du scénario C (section datée du plan).

### Modifié (9 décembre 2026)
- Accord NSRR relu (`docs/DROITS_DONNEES.md`) : résultats publiables, données et extraits non ;
  remerciements exigés dans `docs/ACKNOWLEDGEMENTS.md`. Listes d'identifiants NSRR retirées du suivi Git
  par prudence, empreintes dans `configs/NSRR_LISTES.md` ; le test qui les lit ne tourne qu'en local.
- Note J90 et résumé corrigés après relecture : résultats J90 achevés en avance, encodeur gelé et sondes
  apprises par cohorte (pas de zéro-shot), statut des nuits de la phase A.
- Téléchargement NSRR : un transfert figé est relancé au bout de 60 s au lieu de 600 s, trois essais.

### Ajouté (7 décembre 2026)
- Plan de l'étude de faisabilité objet connecté pour l'apnée, validé le 7 décembre :
  `docs/plans/Plan étude de faisabilité objet connecté apnée 07-12.md` (phase 0 documentaire
  faite ; ODI automatique et SpO2 dégradée sur SHHS-1 et MESA, accéléromètre au poignet sur DREAMT ;
  calcul autorisé dès décembre, une fois les paramètres figés, la note J90 restant prioritaire).
- Précisions de calcul de la phase A (section datée du plan, avant toute lecture de nuit) : règle ODI,
  scénario bague corrigé, sensibilité à l'erreur lente ; liste figée `configs/faisabilite_spo2_nights.json`.
- ODI automatique et dégradation de la SpO2 (`src/data/oximetry.py`), extraction de la voie SpO2
  (`scripts/extract_spo2_nsrr.py`) et évaluation en un seul passage (`scripts/evaluate_wearable_odi.py`).

## [0.4.0] — 2026-12-07

Version de la comparaison de stadification sur trois cohortes : OSF au-dessus de SleepFM sur SHHS-1
(BiGRU κ 0,798 contre 0,768), aucune différence démontrée sur MESA, OSF au-dessus sur PhysioNet 2018 ;
OSF devient la représentation recommandée. Elle regroupe aussi l'apnée sur SHHS-1 (règle réapprise en
échec, seuil recalé réussi, aucun gain démontré des embeddings sur l'ODI), la vue d'ensemble par cohorte,
la carte du modèle en anglais et les suites de l'audit du 7 décembre (exposition au préentraînement
d'OSF, CI épinglée, `SECURITY.md`). Manifeste : `results/MANIFEST_v0.4.0.json`.

### Ajouté (7 décembre 2026)
- Stadification SleepFM contre OSF sur SHHS-1 (passage unique du plan du 3 décembre, fini le 7) :
  **OSF au-dessus**, BiGRU κ 0,798 contre 0,768, écart +0,030 [+0,024 ; +0,036] sur 679 nuits de test ;
  même écart sur les 91 nuits non vues au préentraînement d'OSF (lecture exploratoire). Sondes MESA non
  transférables vers SHHS-1 (perte 0,395 pour SleepFM, 0,060 pour OSF). Résultats agrégés
  `results/staging_shhs1.json`, marqueur `results/nsrr_runs/staging_shhs1_03-12.json`, section dans
  `docs/RESULTATS.md` (vue d'ensemble et exposition au préentraînement), `docs/ROADMAP.md`.

### Modifié (7 décembre 2026)
- `docs/NOTE_SYNTHESE_J90.md` : stadification SHHS-1 (OSF au-dessus, exposition, transfert), seule
  l'issue obtenue gardée dans les conclusions ; recommandation OSF confirmée.
- README, cartes du modèle (français et anglais), fiches partenaires (français et anglais) : résultat
  SHHS-1 (OSF au-dessus), exposition au préentraînement d'OSF, transfert des sondes MESA ; OSF
  recommandé pour la stadification.
- Plan de stadification SHHS-1 : section datée, écrite avant le résultat d'OSF, sur les nuits vues au
  préentraînement d'OSF (588 des 679 nuits de test) ; SHHS-1 classé « externe exposé », MESA « externe
  indépendant » ; lecture exploratoire sur les 91 nuits non vues.
- CI : Actions épinglées par SHA (checkout v4.4.0, setup-python v5.6.0), permissions limitées à la
  lecture du dépôt, identifiants non conservés après le checkout.
- `SECURITY.md` : signalement privé d'une faille, données et secrets qui n'entrent jamais dans le dépôt,
  périmètre de la CI.

### Modifié (4 décembre 2026)
- `docs/PARTENAIRES.md` : résultats par cohorte (stadification et apnée, avec leur statut), en miroir de
  la fiche anglaise, et lien vers la carte du modèle en anglais.

### Ajouté (3 décembre 2026)
- Plan de stadification SleepFM contre OSF sur SHHS-1 (1 350 nuits d'apprentissage, 679 de test,
  listes déjà figées), validé par le tuteur le 3 décembre : `docs/plans/Plan stadification SleepFM OSF SHHS-1 03-12.md`.
- `scripts/compare_staging_shhs1.py` : passage unique du plan SHHS-1 (précontrôle complet, marqueur,
  transfert MESA avec contrôle de reproduction) ; `tests/test_compare_staging_shhs1.py` (16 tests synthétiques).
- `docs/MODEL_CARD.en.md` : carte du modèle en anglais (stadification par cohorte, limites connues,
  apnée, ressources), liée depuis la version française.

### Modifié (3 décembre 2026)
- `docs/PARTENAIRES.md` : section « Comment travailler ensemble » (vérification des exports, étude de
  stadification, apnée et oxymétrie) et résultat des 800 nuits SHHS-1, en miroir de la fiche anglaise.
- Carte du modèle : voie constante en entrée OSF documentée dans les limites connues (cause, exposition
  mesurée nulle, correction reportée après J90 avec une nouvelle version du contrat des caches).
- `scripts/evaluate_nsrr_ahi.py` : `clopper_pearson` importé de `src/data/ahi_secondary.py` au lieu d'une
  copie identique (docstring reportée).
- `scripts/report_ahi.py` : intervalles affichés « [a ; b] » au lieu de « [a-b] », pour qu'une borne
  négative reste lisible ; test ajouté.
- `docs/RESULTATS.md` : vue d'ensemble par cohorte (stadification et apnée, statut de chaque chiffre),
  sans nouveau calcul ; feuille de route : MESA et tableau consolidé cochés.
- `docs/PARTNERS.md` : résultats par cohorte (stadification et apnée, avec leur statut) et lien vers la
  carte du modèle en anglais.

### Ajouté (2 décembre 2026)
- Passage unique sur 800 nuits SHHS-1 jamais vues (679 évaluées) : seuil recalé **réussi** (sensibilité
  72 %, spécificité 68 %) ; embeddings et ODI **réussi** (93 %, 92 %), sans gain démontré sur l'ODI seul
  (+0,004 [−0,007 ; +0,014]). Marqueur `results/nsrr_runs/shhs1-recalibree-b2338711ff60-92c7851abec8.json`,
  section de `docs/RESULTATS.md`.
- `tests/test_evaluate_shhs1_recalibrated_run.py` : passage unique des 800 nuits de bout en bout sur
  données synthétiques (rapport, marqueur, refus d'une seconde exécution, cas sans ODI, plan modifié,
  panne après le marqueur).
- `scripts/report_ahi.py` : rapport Markdown agrégé du passage des 800 nuits (`kind =
  shhs1_recalibrated_confirmation`) : trois verdicts avec IC, B contre A, AUC en seconde lecture ; tests.

### Modifié (2 décembre 2026)
- `docs/PARTNERS.md` : section « Ways to work together » (vérification des exports, étude de
  stadification, apnée et oxymétrie) et résultat des 800 nuits SHHS-1.
- Note de synthèse J90 (conclusions : l'oxymétrie est la piste pour l'apnée, J90 centré sur la
  stadification, décisions du tuteur du 2 décembre), README, feuille de route et carte du modèle : résultat
  des 800 nuits SHHS-1.
- `notebooks/sleepfm_nsrr_shhs1_embeddings.ipynb` : paramètre `SKIP` pour reprendre une partie arrêtée
  en cours de route, au lieu d'une ligne ajoutée à la main.
- GUIDE : notebook SHHS-1, échantillons de 1 600 et 800 nuits, reprise d'une partie ; feuille de route
  (800 nuits : 720 couvertes).

### Ajouté (1er décembre 2026)
- Passage unique SHHS-1 de la règle réapprise sur MESA : **échec au critère** sur 1 349 nuits
  évaluées (sensibilité 22 % [17 ; 25], spécificité 96 % [94 ; 97], AUC 0,75, au niveau de la
  démographie seule). Marqueur `results/nsrr_runs/shhs1-regle_mesa-869822fd7566-baf28370c8c0.json`,
  section SHHS-1 de `docs/RESULTATS.md`.
- `configs/nsrr_shhs1_eval800.json` : 800 nuits SHHS-1 d'évaluation (positions 1 601 à 2 400 de la
  permutation de l'échantillon de 1 600), pour un seuil recalé et l'ODI, plan validé par le tuteur le 1er décembre.
- `notebooks/sleepfm_nsrr_shhs1_embeddings.ipynb` : paramètre `SAMPLE` (`sample1600` ou `eval800`).
- `scripts/evaluate_shhs1_recalibrated.py` et ses tests : calibration figée (`--fit`) des candidats C
  (seuil recalé), A (ODI seul) et B (embeddings et ODI) sur les 1 349 nuits, puis passage unique sur les
  800 nuits. Plan `docs/plans/Plan seuil recalibré et ODI IAH SHHS-1 01-12.md`, validé le 1er décembre.
- `scripts/export_strict_json.py` : copies JSON strictes (`results/strict/`) des trois archives qui
  contiennent une valeur non finie (`respiratory_amplitude_physionet2018.json`, `ucddb_ahi.json`,
  `ucddb_ahi_v2.json`) ; `null` à la place, chemin et empreinte de l'original consignés, originaux inchangés.

### Modifié (1er décembre 2026)
- Note de synthèse J90, README, fiches partenaire française et anglaise, carte du modèle et plan
  produit : échec de la règle réapprise sur SHHS-1 ; l'étude du seuil recalé et de l'ODI est présentée
  à part (plan validé par le tuteur le 1er décembre).

### Ajouté (30 novembre 2026)
- `docs/GLOSSAIRE.md` : termes du sommeil, des modèles, des mesures et de la méthode, pour
  non-spécialistes. Liens depuis le README et la fiche partenaire.
- `docs/ADAPTATION_CENTRE.md` : données à fournir, étapes, temps et calcul pour adapter le pipeline à
  un nouveau centre, à partir de nos mesures (aucun calcul nouveau).
- `docs/CONTEXTE.md` : besoin, acteurs existants et cadre réglementaire (dispositif médical, CNIL,
  HDS), avec sources lues le 30 novembre 2026.
- `docs/PARTNERS.md` : version anglaise de la fiche partenaire, reliée depuis le README.

### Modifié (30 novembre 2026)
- `LICENSE` : le dépôt est indiqué comme privé et consultable sur invitation, et non plus public.
  Conditions de la licence inchangées.
- README : présentation, schéma et résumé anglais à jour (MESA, apnée, courbe d'apprentissage) ;
  lignes MESA, règle réapprise et PSG-Audio dans « Apnée du sommeil en bref » ; avancement SHHS-1.
- Audit du 30-11 : `scripts/setup_sleepfm.sh` télécharge les poids OSF dans un fichier temporaire,
  vérifié avant renommage ; feuille de route à jour pour SHHS-1 (1 200/1 600) ; résumé anglais du
  README nuancé (800 nuits = repère descriptif MESA, transfert mesuré de PhysioNet vers MESA seulement).

## [0.3.0] — 2026-11-30

Version du jalon J30 (reproduction, atteint le 9 novembre). Elle regroupe aussi la comparaison
SleepFM / OSF sur MESA, la chaîne apnée et les contrôles externes faits depuis la 0.2.0. SHHS-1 reste
à faire.

### Ajouté (30 novembre 2026)
- `docs/PARTENAIRES.md` : fiche pour de futurs collaborateurs (positionnement, résultats traduits,
  ce que le projet ne prétend pas, ce qu'un partenariat demanderait, FAQ). Aucun chiffre nouveau.

### Modifié (27 novembre 2026, audit indépendant du 27-11)
- Notebooks : le dépôt étant privé, le clonage passe par le secret `GITHUB_TOKEN` (jeton en lecture
  seule, en en-tête HTTP, jamais affiché ni écrit dans `.git/config`) ; tout échec Git arrête la
  cellule ; la révision du code SleepFM tiers est affichée. README et GUIDE : procédure.
- README, feuille de route, carte du modèle : PSG-Audio terminé (non concluant), stadification MESA
  et courbe d'apprentissage. Note J90 : « aucune différence démontrée » au lieu d'« égalité » ; les
  800 nuits présentées comme repère descriptif MESA.
- `scripts/compare_staging_mesa.py` : le précontrôle relit chaque entrée avant le marqueur (manifeste
  par empreinte, NPZ avec fiche et empreinte, XML, IAH officiel des nuits de test, nuits PhysioNet) ;
  marqueur créé en mode exclusif. Passage du 26-11 inchangé.
- `scripts/setup_sleepfm.sh` et notebooks : révisions de SleepFM (`a886960`) et d'OSF (`d7e4edb`)
  épinglées, poids vérifiés par empreinte.

### Résultats (27 novembre 2026, courbe d'apprentissage MESA)
- `results/staging_learning_curve_mesa.json` : taille suffisante 800 nuits pour OSF et SleepFM (à
  400 nuits, le moins bon tirage manque la cible de 0,002 à 0,004). `docs/RESULTATS.md` et
  recommandation de la note J90 complétés.

### Ajouté (26 novembre 2026, courbe d'apprentissage MESA)
- Plan et `scripts/staging_learning_curve_mesa.py` : sonde BiGRU réapprise sur 50 à 800 nuits MESA,
  mêmes 500 nuits de test, pour chiffrer le nombre de nuits annotées à demander à un centre. Durée
  affichée après chaque tirage. Note J90 : recommandation orientée vers OSF (accord du tuteur).

### Résultats (26 novembre 2026, variabilité des nuits de validation)
- `results/respiratory_partition_variability.json` : 5 tirages, écart d'AP OSF − SleepFM de +0,042 à
  +0,070, IC excluant 0 sur 4 : « sensible à la partition ». `docs/RESULTATS.md` et note J90 complétés.

### Modifié (26 novembre 2026, variabilité des nuits de validation)
- `scripts/respiratory_partition_variability.py` : la graine 42 recalculée sur la machine sert de
  référence (décision du tuteur) ; l'écart avec le résultat du 12-11 est rapporté au lieu d'arrêter.

### Résultats (26 novembre 2026, PSG-Audio)
- Marqueur `results/nsrr_runs/psgaudio-…-physionet_median_v2.json` : passage unique sur 284 nuits,
  OSF non concluant faute de nuits négatives (10). Chiffres agrégés dans `docs/RESULTATS.md` et la
  note J90 ; valeurs par nuit dans `prive/`.

### Résultats (26 novembre 2026, stadification sur MESA)
- `results/staging_mesa.json` (agrégats seuls) et marqueur `results/nsrr_runs/staging_mesa_25-11.json` :
  passage unique du plan du 25-11, aucune différence démontrée entre SleepFM et OSF avec le BiGRU.
  `docs/RESULTATS.md` et la note J90 complétés.

### Modifié (26 novembre 2026, PSG-Audio)
- `scripts/after_extraction.py` lit PSG-Audio dans `embeddings/psgaudio_v2` (réextraction du 25-11,
  l'ancien cache est refusé depuis le changement de contrat du 24-11).
- `scripts/reject_psg_audio_nights.py` : exclusion « en-tête EDF illisible » (champ numérique en octets
  nuls), plan PSG-Audio complété le 26-11. Les autres échecs de lecture restent repris, pas exclus.
- `scripts/merge_embedding_parts.py` : la couverture trouve aussi la liste figée PSG-Audio
  (`configs/psgaudio_subjects.json`), qui n'a pas le préfixe `nsrr_`.

### Ajouté (25 novembre 2026, relecture des hypopnées)
- `results/hypopnea_review_judgments.csv` et `results/hypopnea_review_answers.json` : réponses du médecin
  relecteur aux questions 1 à 3 sur les 40 fenêtres, et leur synthèse par groupe. Note J90 complétée.

### Ajouté (25 novembre 2026, rapport SHHS-1)
- `scripts/report_ahi.py` met en forme le rapport du passage SHHS-1 (`kind = shhs1_mesa_rule_confirmation`) :
  effectifs, règle figée, critère avec IC exact et bootstrap, verdict, autres références, comparaisons
  et seconde lecture ; jamais de texte d'erreur, de motif d'exclusion ni d'identifiant de nuit.

### Ajouté (25 novembre 2026, stadification sur MESA)
- `scripts/compare_staging_mesa.py` : comparaison SleepFM / OSF de la stadification sur MESA (plan du
  25 novembre), mêmes sondes et réglages que sur PhysioNet 2018. Découpage préenregistré vérifié par
  empreinte, marqueur de passage unique, refus sur du code non commité, prédictions par fenêtre dans
  `prive/`. Analyses secondaires : 4 classes, F1 par stade, transfert des sondes PhysioNet, κ par
  catégorie d'IAH.

### Modifié (24 novembre 2026, lecture des EDF SHHS-1)
- `src/data/nsrr_channels.py` : SHHS-1 à deux voies de débit, `NEW AIR` (ou `new A/F`) prise avant
  `AIRFLOW`, plate sur ces EDF ; SaO2 sans unité acceptée si les valeurs sont en % (max ≤ 100,
  médiane ≥ 50). **Le contrat des caches change** (empreinte de `nsrr_channels.py`, l'ancienne
  `ea647817…` reste celle de MESA) ; MESA inchangée. Détail dans le plan du 24 novembre.

### Ajouté (23 novembre 2026)
- **Après l'extraction, une seule commande** (`scripts/after_extraction.py`) : couverture de la liste
  figée (refus s'il manque une nuit), recalcul de `run_status.json`, précontrôle ; `--evaluate` lance
  ensuite l'évaluation (une seule fois) et le rapport Markdown (`scripts/report_ahi.py`).

### Ajouté (23 novembre 2026, analyse du projet)
- **Index des scripts** (`scripts/README.md`), classés par thème.
- **Test de la seconde lecture** (`tests/test_secondary_reading_ahi.py`) : recalcule les trois
  `results/*.secondary.json` publiés et vérifie qu'ils sont retrouvés à l'identique.
- **Versions exactes de l'environnement local** (`requirements-lock-windows.txt`, Python 3.12.10).
- **Ressources de calcul** dans `docs/MODEL_CARD.md` (temps par nuit, par partie Kaggle, stockage).
- **GUIDE** : section « Cohortes externes » (NSRR, UCDDB, PSG-Audio).

### Modifié (23 novembre 2026, analyse du projet)
- **Licences vérifiées** (`docs/DROITS_DONNEES.md`) : dépôt PSG-Audio V3 sous CC BY 4.0, poids OSF sous
  MIT ; `best.pt` de SleepFM sans licence propre, distribué dans un dépôt MIT.
- `pyproject.toml` : description qui mentionne l'apnée et OSF ; cible ruff `py311`, comme
  `requires-python`.
- Mentions du Mac mises à jour (`requirements.txt`, GUIDE) : abandonné le 16 novembre 2026.
- `docs/ROADMAP.md` : MESA complète (2 056 nuits, précontrôle réussi), commande unique, PSG-Audio.

### Corrigé (audit indépendant du 23-11)
- **Voie OSF constante** (constat 1) : `night_to_osf` ne signale pas une voie constante non nulle
  (le filtre de rééchantillonnage crée des bords). Exposition mesurée : aucune nuit sur 1 600 MESA,
  122 PSG-Audio et 25 UCDDB. Le contrat des caches n'est pas modifié ; le précontrôle de
  l'évaluation refuse désormais toute nuit exposée (`constant_channels`).
- **Rapport Markdown partageable** (constats 2 et 5) : champs agrégés choisis un par un, aucun
  identifiant, motif d'exclusion ni message d'erreur ; seconde lecture intégrée prioritaire, fichier
  compagnon accepté seulement si l'empreinte de l'archive des nuits et l'effectif concordent ;
  schéma déclaré, refus clair des autres rapports.
- **Registre de passage unique** (constat 7) : en cas d'échec, seul le type d'erreur est consigné.
- **Droits** (constats 3 et 4) : inventaire des artefacts publics dérivés et lieux de calcul NSRR
  dans `docs/DROITS_DONNEES.md`.
- **Versions** (constat 8) : `pyproject.toml` et `CITATION.cff` en 0.2.0, comme le tag.

## [0.2.0] — 2026-11-23

### Ajouté (20 novembre 2026)
- **Seconde lecture de l'IAH, hors plan** (`src/data/ahi_secondary.py`) : VPP, VPN, exactitude
  (IC de Clopper-Pearson), F1, AUC et AUPRC du taux (IC bootstrap par nuit), compromis à six seuils,
  autres cibles de sévérité (IAH ≥ 5, ≥ 30), calibration de l'IAH (pente, moyennes par classe).
  Brier non applicable (pas de probabilité par nuit). Ajoutée au rapport de `evaluate_nsrr_ahi.py`
  (`secondary_reading`) sans effet sur le verdict ; calculée sur PhysioNet et UCDDB par
  `scripts/secondary_reading_ahi.py` (`results/*.secondary.json`). Résumé dans `docs/RESULTATS.md`.

### Corrigé (audit du 2026-11-20)
- **Fusion des parties Kaggle en flux** (`scripts/merge_embedding_parts.py`, B4) : seules les empreintes
  sont gardées en mémoire, copie par blocs ; fusion possible une partie à la fois. Option
  `--rattrapage-parts` qui écrit la liste des nuits à rattraper (B5).
- **Documentation publique à jour** (B2, B3, B6) : README (apnée, cohortes, état de NSRR, citations),
  `docs/MODEL_CARD.md` (section IAH), `ROADMAP.md`, `GUIDE.md` (plus de renvoi au Mac), résultats
  UCDDB et robustesse dans `RESULTATS.md`, `docs/DROITS_DONNEES.md` (licences et citations relevées le
  20-11), `CITATION.cff` (références des jeux de données), `docs/plans/README.md` (liens des plans figés).
- **Étude de faisabilité** rangée dans `prive/` (ignoré par Git) ; chemin par défaut de
  `--reference-csv` mis à jour.

### Corrigé (audit du 2026-11-09)
- **Modèles de la confirmation** : l'empreinte est vérifiée sur chaque fichier réellement chargé, et
  seules les deux sondes figées sont chargées. Un manifeste qui redirige une sonde vers un autre
  fichier est refusé avant toute trace et tout score. Le rapport enregistre les fichiers chargés et
  l'empreinte du manifeste. Export actuel rechargé sans changement.
- **Annotations invalides refusées** avant leur conversion en stades : colonnes attendues, indicateurs
  binaires finis, un seul stade actif par échantillon, longueurs cohérentes avec le signal et l'en-tête.
  Un échantillon sans stade actif ne devient plus N1. Les annotations réelles vérifiées sont conformes.
- **Rejets de la confirmation** : même règle que le bilan du run (raison lisible et non vide), et refus
  si aucune nuit n'est évaluable, avant tout score.
- **Comparaison entre runs** : mêmes fenêtres ne suffisent plus ; l'écart n'est attribué au seul
  entraînement que si les contrats des embeddings (JSON voisin de chaque archive) sont présents et
  identiques. Sinon il est présenté comme une comparaison de pipelines.
- **Fiche du modèle** : lien vers « Résultats en bref » réparé.

### Corrigé (audit du 2026-11-12)
- **Commit annoncé par un run** : un fichier Python non suivi dans `src/` ou `scripts/` compte comme
  du code modifié et est listé dans `untracked_code` ; la confirmation le refuse comme tout code modifié.

### Ajouté
- **IAH ≥ 15 par nuit** (`scripts/estimate_respiratory_ahi.py`, `src/data/ahi.py`) : fenêtres
  positives par heure, calibrées en IAH sur les 40 nuits de validation, un seul passage sur le
  test. Contrôles : probabilités identiques aux archives (sans franchissement de seuil), IAH de
  référence identique à l'étude de faisabilité. Plan et compte rendu dans `docs/`.
- **Stabilité du choix des seuils sur validation** : bootstrap par nuit avec
  sélection pondérée puis évaluation des nuits absentes, et validation croisée
  laissant une nuit de côté. Seuils et matrices archivés ; aucun réentraînement
  ni nouveau calcul sur le test. Plan et compte rendu dans `docs/`.
- **Diagnostic par événements sur validation** : références individuelles,
  couverture des événements, recouvrement par fenêtres positives et appariement
  un à un à cardinalité maximale. Les huit seuils restent fixes ; aucune
  nouvelle lecture des prédictions de test. Plan et compte rendu dans `docs/`.
- **Séquences respiratoires descriptives** : regroupement sans franchir les
  lacunes, distinction des séquences mixtes et des séquences de faux positifs,
  durées et taux par heure évaluée avec IC par nuit. Les seuils sont repris
  tels quels ; plan et compte rendu datés dans `docs/plans/` et `docs/resultats/`.
- **Compromis des seuils respiratoires** : cibles de sensibilité fixées sur la
  validation, modèles rechargés sans entraînement, test évalué avec ses scores
  archivés et IC par nuit. Seuils initiaux conservés ; plan et compte rendu
  datés dans `docs/plans/` et `docs/resultats/`.
- **Plans et comptes rendus dans le dépôt** : les plans fixés avant calcul (`docs/plans/`, identiques
  aux empreintes enregistrées dans les résultats) et les comptes rendus du 12 novembre (`docs/resultats/`)
  sont versionnés ; les scripts lisent leur plan dans `docs/plans/` par défaut. `docs/RESULTATS.md` est conservé.
- **Analyse des frontières de stade** : localisation de l'échantillon minoritaire,
  paires de stades et répartition des erreurs des sondes figées. Annotations et
  matrices vérifiées contre l'évaluation source ; plan et compte rendu dans `docs/plans/` et `docs/resultats/`.
- **Complément sur les transitions de la grille brute** : majorité stricte,
  labels HDF5 contrôlés contre la référence, séparation des fenêtres mixtes
  d'un échantillon, décompte des exclusions et conservation des prédictions.
  Plan et compte rendu datés dans `docs/plans/` et `docs/resultats/`, modèles figés inchangés.
- **Analyse descriptive des erreurs respiratoires** : groupes exclusifs par type
  d'événement, stades experts, nuits et IC de rappel par sujet ; modèles et seuils
  conservés. Plan et résultat datés dans `docs/plans/` et `docs/resultats/`, cas difficile ajouté à la démo.
- **Comparaison respiratoire OSF/SleepFM** : même cible, mêmes sujets et fenêtres,
  baseline SleepFM conservée ; 1 000 tirages par sujet. Plan, modèle, probabilités, inventaire
  des entrées et sources exécutées conservés. Démonstration enrichie des scores OSF.
- **Baseline respiratoire exploratoire** : annotations WFDB apnées/hypopnées alignées
  sur les embeddings figés, séparation par sujet 360/40/100, seuil sur validation,
  probabilités, modèle, empreintes et IC par sujet sauvegardés. Aucun usage des 494 sujets
  de confirmation ni de NSRR ; cible de recherche regroupant plusieurs événements.
- **Démonstration HTML autonome d'une nuit** : hypnogrammes et scores de stades,
  désaccords, événements et scores respiratoires ; sélection par identifiant et sources vérifiées.
- **Sondes figées versionnées** (`models/physionet2018_200` et `_500`, 15 Mo) : le dépôt cloné suffit
  pour relancer la confirmation ; empreintes identiques à celles de `results/confirmation_physionet2018.json`.
- **Bootstrap accéléré** (suggestion 4 de l'audit) : IC calculés depuis les matrices de confusion par sujet,
  mêmes tirages. Identiques sur données réelles (écart 0 sur la confirmation, 1e-16 sur le run à 500 sujets),
  environ 250 fois plus rapide (2 s au lieu de 500 s pour la confirmation).
- **Comparaison exploratoire SleepFM / OSF** (`scripts/compare_osf_sleepfm.py`, critère fixé avant le calcul) :
  sur les 100 nuits de test, mêmes fenêtres et mêmes sondes, OSF fait mieux (BiGRU κ 0,717 contre 0,664,
  écart +0,052 [+0,032 ; +0,073]) malgré 4 canaux absents. À confirmer sur MESA ou SHHS.
- **Entrée OSF depuis PhysioNet 2018** (option A, exploratoire) : `src/data/osf_physionet2018.py`
  (mêmes fenêtres que SleepFM, 8 canaux sur 12 et 4 mis à zéro, 64 Hz, z-score par nuit et bornage à ±6),
  `scripts/embed_osf_physionet2018.py` et notebook Kaggle `sleepfm_osf_physionet2018.ipynb`. Run non lancé ;
  sondes et comparaison restent à écrire.
- **Proposition de protocole SleepFM / OSF** (`docs/OSF_COMPARISON.md`) : correspondance des canaux
  PhysioNet 2018 (8 sur 12, dont un incertain), option exploratoire sur PhysioNet 2018 et comparaison
  équitable sur MESA ou SHHS après NSRR, règles communes fixées avant le calcul. À valider avec le tuteur.
- **Checkpoint préentraîné OSF vérifié** (`scripts/check_osf_checkpoint.py`, `results/osf_checkpoint_check.json`) :
  poids officiels (MIT, Hugging Face `f2067f2`) chargés en mode strict, 85,3 M paramètres, passage avant
  synthétique fini, empreinte et métadonnées enregistrées. Sorties identiques au code officiel avec ces
  vrais poids (écart 0, `results/osf_real_weights_equivalence.json`). Aucune évaluation sur patients.
- **Performances de la prédiction sur PSG brute mesurées** (`results/raw_grid_physionet2018.json`) :
  100 nuits de test, fenêtres d'un seul stade (83 %) : BiGRU κ 0,711 [0,678 ; 0,742], baseline 0,634.
  Pas de baisse par rapport à la grille annotée ; transitions non notées, score possiblement optimiste.
- **Évaluation de la prédiction sur PSG brute** : `scripts/embed_raw_grid.py` (embeddings des 100 nuits
  de test sur la grille fixe de 30 s, préchargement du sujet suivant, reprise, rejets motivés),
  `src/data/raw_grid_labels.py` (stade de l'expert par fenêtre, seulement pour noter ; fenêtres à cheval
  ou non annotées comptées à part), `scripts/evaluate_raw_grid.py` (modèles figés, κ et F1 avec IC par
  sujet, comparaison descriptive à la grille annotée) et notebook Kaggle
  `sleepfm_raw_grid_physionet2018.ipynb`. Aucun entraînement.
- **Bilan final vérifié** : `run_status.json` relit chaque cache demandé, contrôle
  les raisons des rejets et distingue les temporaires ; les seuls noms de fichiers
  ne suffisent plus pour annoncer un run complet. CLI et notebook refusent un bilan
  invalide avant succès, entraînement ou export ; les fichiers source restent intacts.
- **Contrôle des entrées OSF** (`scripts/check_osf_input.py`) : vérification du
  format d'un NPZ d'époques déjà préparées, ordre des canaux explicite, fréquence
  et durée strictes, refus des canaux dupliqués ou absents et des valeurs non finies.
  Rapport de provenance sans chargement de modèle ; aucun prétraitement clinique déduit.
- **Compatibilité du backbone OSF** : noms de projection d'attention alignés avec
  le code officiel, mode de découpage par groupes de canaux pris en charge,
  métadonnées et entrées invalides refusées. Sorties identiques à une référence
  officielle figée sur des tenseurs synthétiques ; aucun checkpoint préentraîné
  téléchargé ni évaluation sur patients.
- **Comparaison des caches** : les temps d'origine sont désormais comparés avant
  d'annoncer des fenêtres identiques ; temps absents signalés comme non vérifiés,
  tolérances absolues contrôlées et fichiers temporaires exclus du bilan.
- **Tableau consolidé lisible** : décimales à la française dans le Markdown (le CSV garde le point),
  champ manquant noté « absent », et rappel que la confirmation utilise les modèles figés du run à
  500 sujets (400 nuits, graine 42), que son JSON n'enregistre pas.
- **Consolidation des résultats sauvegardés** (`scripts/consolidate_results.py`) :
  tableaux CSV et Markdown des runs et confirmations terminées, sources SHA-256,
  effectifs et champs manquants explicites ; aucun modèle chargé ni score recalculé.
- **Validation avant travail** : listes de sujets non vides, uniques et sans chemins ;
  paramètres de lots invalides refusés avant calcul. Un cache existant sans manifeste
  ne reçoit plus automatiquement une provenance ; contrats incomplets refusés à l'import.
- **Reprise des lots** : contrat contrôlé avant toute suppression de cache corrompu,
  marqueur de rejet ou fichier temporaire. Nettoyage et `--retry-skipped` limités aux
  sujets demandés ; tailles et nombres de workers invalides refusés avant écriture.
- **PSG brute sans annotations** (`scripts/predict_raw_night.py`) : fichiers PhysioNet
  2018 `.hea`/`.mat`, grille fixe de 30 s depuis zéro, canaux et signal contrôlés,
  même contrat de signal et modèles exportés. CSV par nuit et JSON de provenance ;
  aucune modification des caches annotés. Les performances sur cette grille restent
  à évaluer. Écriture CSV atomique commune aux deux commandes de prédiction.
- **Confirmation sur les 494 sujets réservés** (passage unique, 2026-11-09) : écart de κ BiGRU moins
  baseline +0,094 [+0,086 ; +0,103], gain confirmé. Détail dans `docs/PROTOCOLE_CONFIRMATION.md` et
  `results/confirmation_physionet2018.json`.
- **Préchargement des données** : en mode par lots, le lot suivant se télécharge pendant l'extraction et
  les embeddings du lot en cours (au plus deux lots bruts sur disque). Résultats identiques ; une erreur
  de téléchargement arrête le run comme avant, sans laisser de dossier temporaire. Le temps affiché
  distingue la durée du téléchargement et l'attente réelle.
- **Durée de chaque étape** : `run_baseline.py` affiche, par lot, le temps de téléchargement, d'extraction
  et d'embeddings. Affichage seul, sans effet sur les calculs ; sert à repérer ce qui ralentit un run.
- **Protocole de confirmation validé** par le tuteur le 2026-11-06, critère compris (contenu inchangé).
- **Licence** : tous droits réservés (`LICENSE`), textes MIT de SleepFM et d'OSF reproduits dans `THIRD_PARTY_NOTICES.md`. Ne s'applique pas rétroactivement à ce qui a déjà été copié.
- **Commande de confirmation** (`scripts/confirm_frozen_models.py`), avec la liste figée des 494 sujets
  et les empreintes du protocole (`configs/`) : aucun entraînement, tout écart arrête le run avant le
  moindre score, un seul passage. Testée seulement sur des sujets déjà ouverts.
- **`--subjects-file`** : embeddings de sujets précis, sans sonde ni extension du découpage.
- **Bilan machine** (`run_status.json`) : ensemble exact demandé, réussi et rejeté, contrôlé par le notebook.
- **Variance des blocs d'embeddings** (`scripts/embedding_block_variance.py`) : calcul versionné.
- **Ablation par capteurs** (`scripts/ablation_modalites.py`) : baseline et BiGRU
  réentraînés sur chaque partie des embeddings (respiration, EEG/EOG, ECG), sans
  les recalculer. Exploratoire, une graine, sur des nuits de test déjà examinées :
  κ du BiGRU 0,664 avec tout, 0,669 avec l'EEG/EOG seul, 0,449 sans EEG/EOG. Ne
  simule ni un smartphone ni un objet connecté.
- **Graines et volume à 500 sujets** (`--train-nights`,
  `results/synthese_graines_volume_physionet2018_500.txt`) : sur 3 graines, κ du
  BiGRU complet de 0,664 à 0,682 ; gain sans ECG non établi ; perte sans EEG/EOG
  confirmée. Passer de 160 à 400 nuits : baseline +0,026 [+0,015 ; +0,037], BiGRU
  +0,012 à +0,035 selon la graine. Mêmes nuits de test, déjà examinées.
- **Protocole de confirmation** (`docs/PROTOCOLE_CONFIRMATION.md`), écrit avant
  d'ouvrir les 494 sujets réservés : modèles figés par empreinte, critère
  principal, exclusions et historique d'utilisation du test. À valider.
- **Import sûr des caches** (`src/data/cache_contract.py`) : le notebook compare
  le contrat complet de chaque source, signale tout conflit de fichier et garde
  la provenance de chaque fichier importé.
- **`--num-workers`** : workers du DataLoader séparés de `--num-threads`, 0 possible.
- **Traçabilité** : paramètres effectifs, nuits de validation et meilleur passage
  dans l'export (format 2) ; commit, état du code, versions et empreinte du
  découpage dans le JSON des résultats ; contrat aussi dans l'export du mode classique.
- **Prédiction sans stades** : `predict_night.py` accepte un cache sans `y`.
- **Écart apparié entre deux runs** dans `compare_test_nights.py`, seulement si
  les époques et les stades sont identiques.
- **Spectre de l'EEG par groupe d'époques** (`scripts/eeg_spectra_by_group.py`) :
  bandes de C3, alpha occipital et tonus du menton, par couple stade de
  l'expert / stade prédit, pour comprendre un désaccord.
- **Comparaison anciennes / nouvelles nuits de test**
  (`scripts/compare_test_nights.py`) : quand le découpage est étendu, κ sur
  les anciennes nuits de test, les nouvelles et l'ensemble, et nuits au κ le
  plus bas.
- **Découpage figé** (`--split-file`, `configs/split_physionet2018.json`) :
  un sujet garde son rôle quand on en ajoute ; les 80 / 20 sujets du run à
  100 sujets y sont enregistrés, étendus à 160 / 40 pour 200 sujets.
- **Manifeste du cache d'embeddings** (`manifest.json`) : empreinte du
  checkpoint, version du prétraitement, canaux, fréquence. Un cache d'un
  autre checkpoint est refusé, un autre prétraitement n'est jamais mélangé.
  Enregistré dans le JSON des résultats.
- **Temps d'origine de chaque époque** (`onset_s`) dans l'extraction et le
  cache ; **raison des rejets** enregistrée.
- **BiGRU pondéré** : option `class_weight="balanced"` de la sonde
  séquentielle et `scripts/compare_weighted_sequence.py`.
- **Notebook renommé** `notebooks/sleepfm_embeddings_physionet2018.ipynb`
  (« SleepFM — embeddings PhysioNet 2018 (GPU) ») ; règle de nommage des
  notebooks dans le GUIDE.
- **Export des sondes** (`--save-models`, `src/models/probe_export.py`) :
  sondes rechargeables avec leur manifeste (contrat d'entrée, classes,
  hyperparamètres, commit, versions) ; `scripts/predict_night.py` prédit
  l'hypnogramme d'une nuit en CSV, après contrôle du checkpoint et du
  prétraitement.
- **Comparaison de deux caches** (`scripts/compare_embedding_caches.py`) :
  mêmes époques, mêmes stades, embeddings identiques sur les sujets communs
  (pour vérifier le prétraitement version 2 sur les 100 premiers sujets).
- **CI** : tests aussi en Python 3.10, version minimale annoncée.
- **Examen des signaux bruts** (`scripts/inspect_night_signals.py`) : qualité
  des canaux et physiologie par stade (tonus du menton, mouvements oculaires,
  alpha). Deux nuits ratées : REM pris pour de l'éveil, EMG du menton quasi
  plat dans l'une, REM atypique dans l'autre.
- **`--embed-only`** (mode par lots) : calcule seulement les embeddings. Le
  notebook l'active par défaut : le GPU ne sert qu'à SleepFM, les sondes
  tournent ensuite sur le Mac (~20 à 25 min de GPU économisées par run).
- **Notebook** : 500 sujets par défaut (100 nuits de test, comme
  l'article) ; un Dataset Kaggle qui garde le zip des embeddings tel quel est
  décompressé avant l'import ; le découpage étendu est copié dans `Output`.
- **Notebook** (2026-11-04) : 200 sujets par défaut, dans `physionet2018_v2` avec le
  découpage figé ; sur Kaggle, n'importe que des embeddings au même
  prétraitement, et place prédictions et zip des embeddings dans `Output`.
- **Prédictions du test sauvegardées** (`<json>.predictions.npz`) : sujet,
  numéro d'époque, vrai stade, prédiction et probabilités de chaque sonde.
- **Ablation du contexte du BiGRU** (`scripts/ablation_sequence.py`) :
  contexte à la prédiction (nuit, 1 h, 5 min, 1 époque) et ordre mélangé.
- **Analyse des erreurs** (`scripts/analyse_errors.py`) à partir des
  prédictions sauvegardées : confusions, kappa par nuit, précision selon la
  distance au changement de stade, détail de N1.
- **AUPRC** (macro et par stade) et ROC-AUC par stade, dans la sortie et le
  JSON. La sortie compare la baseline officielle au tableau 8 de l'article
  SleepFM 2024 (PhysioNet 2018), stade par stade.

### Corrigé
- **Page du dépôt** : README raccourci avec résumé en anglais, résultats en bref et état du projet ; le détail passe, sans changement de chiffres, dans `docs/RESULTATS.md`. Chemins locaux retirés d'un fichier de résultats.
- **Import des caches** : destination avec des fichiers sans manifeste refusée, tous les conflits vérifiés
  avant copie, provenance avec SHA-256 écrite avant publication. Une interruption ne laisse que des fichiers
  vérifiés sous ce contrat.
- **Temps des caches récents** : au prétraitement version 2, `epoch_idx` et `onset_s` sont obligatoires, finis,
  positifs ou nuls et espacés d'au moins une époque (trous permis). Les caches historiques restent lisibles.
- **Téléchargement** : un transfert plus court que la taille annoncée est retenté et jamais gardé.
- **Comparaison entre runs** : temps d'origine comparés et doublons refusés ; sans temps, comparaison descriptive.
- **Ablation par capteurs** : les nouvelles archives gardent probabilités, classes, temps, sujets, paramètres,
  environnement et état du run, avec écriture atomique. Les archives du 6 nov. n'ont que les classes prédites :
  leurs AUROC ne se recalculent pas depuis ces fichiers.
- **Notebook** : bilan par identifiants, découpage sauvegardé hors du dépôt avant mise à jour et exporté dans
  les deux modes, révision du code explicite, `pip freeze` dans les sorties.
- **Poids aléatoires** : empreinte réelle du checkpoint synthétique, au lieu d'une étiquette commune.
- **Synthèse des graines** : « ne prédit jamais REM » valait pour le BiGRU seulement ; la baseline en prédit
  15 961 sur ce même bloc.
- **Documents** : découpage du guide (400 / 100), historique du protocole, version 2 du protocole.
- **Conclusions trop fortes** : le run à 500 sujets est présenté comme une
  évaluation élargie avec réutilisation partielle du test, pas comme une
  reproduction stricte ni un protocole aligné. L'effet du volume n'est établi que
  pour la baseline entre 160 et 400 nuits. Les nuits atypiques séparent mesures et
  hypothèses (`results/nuits_atypiques_physionet2018_500.txt`).
- **Spectre** : la plage 2-4 Hz manquait, et le « 80 % » additionnait deux
  médianes. Le delta couvre 0,5-4 Hz et la puissance lente se calcule par époque.
- **Arrondis du README** : un seul arrondi depuis le JSON (F1 du BiGRU 0,731, ROC-AUC du MLP 0,916).
- **Contrat d'inférence obligatoire** : manifeste absent ou incomplet, checkpoint,
  prétraitement, canaux, fréquence, classes ou dimension différents sont refusés
  avant de prédire, sauf `--allow-unverified-provenance`.
- **Import Kaggle** : deux sources de checkpoints différents pouvaient se mélanger
  sous un seul manifeste. Aucun mélange dans les résultats actuels, issus d'une seule source.
- **Validation des caches et du découpage** : temps partiellement manquants ou
  infinis, indices non entiers ou négatifs, labels à deux dimensions et partitions
  qui ne sont pas des listes sont refusés. Le BiGRU refuse aussi un temps manquant isolé.
- **Téléchargement** : fichier `.part` renommé à la fin et délai de réponse ; un
  transfert interrompu n'est plus pris pour un fichier complet.
- **Notebook** : le vrai code de retour du script est vérifié, et un run incomplet
  ou un JSON ancien ne produisent plus de message de succès.
- **Export des sondes** (`--save-models`) : le MLP, qui a aussi un attribut
  `model_`, était pris pour le BiGRU et l'export plantait. Seul un module
  torch est désormais déplacé sur CPU ; le test d'export couvre le MLP.
- **XGBoost sur Mac** : il plantait (segmentation fault) ou se bloquait
  dès que torch avait calculé dans le même processus (deux OpenMP
  différents, même sur un seul thread). `run_baseline.py` le retire des
  sondes sur Mac avec un avertissement ; ses tests sont sautés sur Mac et
  tournent en CI Linux.
- **Chargement OSF strict** : poids lus avec `weights_only=True`, et une clé
  manquante ou inattendue arrête le chargement (`allow_key_mismatch=True`
  pour un essai explicite).
- **Découpage figé validé** : sujet en double ou à la fois en train et en
  test refusé ; écriture atomique ; les nouveaux sujets ramènent la part du
  test à la fraction voulue (ajoutés un par un, ils allaient tous au train).
- **Caches vérifiés** : dimension, valeurs finies, stades connus, numéros
  d'époque uniques et temps croissants ; un cache invalide arrête le run.
- **Fin d'extraction** : fichiers de stades et de temps écrits de façon
  atomique et relus avant de sauter un sujet ; `--retry-skipped` retente les
  sujets rejetés.
- **Trous d'enregistrement** : le BiGRU et l'analyse d'erreurs coupent la
  nuit quand deux époques consécutives sont séparées de plus de 31 s (temps
  d'origine `onset_s`) ; sans ces temps (caches actuels), la nuit est
  supposée continue, avec un avertissement.
- **Scripts d'analyse** (ablation, BiGRU pondéré) : même chargement vérifié
  que le run principal (manifeste, découpage figé, caches).
- **Notebook** : s'arrête en erreur si le run n'a rien produit (le `| tee`
  masquait le code d'erreur).
- **Doc** : un seul run de référence dans le README ; formulations
  nuancées (checkpoint public non certifié identique à celui de l'article,
  « MLP essayé » plutôt que « frontière non linéaire »).
- **Début utile de l'enregistrement** (prétraitement version 2) : fin de la
  période « undefined » initiale, colonne désignée par son nom, comme le code
  officiel, au lieu du premier changement de la dernière colonne (« wake »).
  Identique sur les enregistrements vérifiés ; les caches actuels restent en
  version 1.
- **Extraction interrompue** : un dossier d'époques partiel n'est plus pris
  pour un sujet terminé ; le sujet est réextrait.
- **BiGRU** : le rembourrage des fenêtres courtes passait dans le GRU et
  influençait les vraies époques (sens retour). Le GRU reçoit maintenant la
  longueur réelle de chaque fenêtre. Effet mesuré négligeable (κ 0,6845 →
  0,6853).
- **Référence à l'article** : la documentation affirmait que SleepFM ne
  publiait pas de résultat sur PhysioNet 2018 et que la comparaison
  attendait MESA. L'article SleepFM 2024 évalue pourtant PhysioNet 2018
  (section 4.6, tableau 8 : ROC-AUC 0,924, AUPRC 0,759, F1 0,700). MESA
  devient une évaluation supplémentaire, pas un préalable.
- La formule « le test n'a servi qu'une fois » est précisée : le test ne sert
  à aucun choix, mais les mêmes nuits ont été évaluées par plusieurs runs.
- **Baseline** : le protocole officiel (`sleepfm/utils.py::train_model`)
  entraîne `LogisticRegression(class_weight="balanced")`. La baseline
  `logistic` est désormais pondérée ; l'ancienne, non pondérée, devient
  `logistic_unweighted`. Les résultats de la 0.1.0 venaient de la version
  non pondérée.
- **Convergence** : `max_iter` passe à 1 000 et la convergence de la
  régression logistique est vérifiée et affichée ; le notebook ne masque
  plus les avertissements.
- **Arrêt précoce du MLP** sur des nuits mises à part, au lieu d'époques
  tirées au hasard dans les mêmes nuits que l'entraînement (fuite).
- Chargement du checkpoint avec `weights_only=True`.
- **Reprise du mode par lots** : un `.npz` interrompu en pleine écriture
  restait sur le disque (ou le Drive), était pris pour un sujet traité et
  faisait planter le run suivant. L'écriture passe par un fichier
  temporaire renommé ensuite ; un cache illisible existant est détecté,
  supprimé et recalculé au démarrage.

### Résultats
- **500 sujets, 400 / 100 nuits** (2026-11-05), évaluation élargie, même nombre de
  nuits de test que l'article mais 40 déjà examinées : baseline pondérée κ 0,599 [0,570 ; 0,627], non pondérée
  0,613, MLP 0,591, BiGRU 0,664 [0,634 ; 0,694] (+0,065 [+0,047 ; +0,083],
  81 nuits sur 100). Article : ROC-AUC 0,921 / AUPRC 0,750 / F1 0,686 contre
  0,924 / 0,759 / 0,700. Sur les mêmes 36 163 époques du run à 200 sujets, écart
  apparié de 160 à 400 nuits, pour une graine par run : baseline +0,029
  [+0,008 ; +0,049], BiGRU +0,016 [−0,001 ; +0,031].
- 200 sujets, découpage figé étendu à 160 / 40 (2026-11-05), embeddings en
  prétraitement v2 calculés sur Kaggle : baseline pondérée κ 0,587
  [0,533 ; 0,643], non pondérée 0,608, MLP 0,586, BiGRU 0,656
  [0,594 ; 0,713] (+0,069 [+0,045 ; +0,096] sur la baseline, 33 nuits sur
  40). Sur les 20 anciennes nuits de test, les scores sont plus hauts qu'à 100
  sujets (baseline 0,620 contre 0,607, BiGRU 0,706 contre 0,685), avec un
  prétraitement également modifié (125 époques de plus) : comparaison
  descriptive. Deux nouvelles nuits de fort désaccord (κ 0,04 et 0,12) pèsent
  sur le total ; elles restent dans le test. Article : ROC-AUC 0,916 /
  AUPRC 0,750 / F1 0,679 contre 0,924 / 0,759 / 0,700.
- Deux nuits de fort désaccord examinées : tr03-1292 et tr04-0133. Mesures et
  hypothèses dans `results/nuits_atypiques_physionet2018_500.txt` ; ni erreur
  d'annotation ni erreur de modèle ne sont établies.
- Embeddings v2 contre v1 sur les 100 premières nuits : identiques sur 91 ;
  sur les 9 autres, la v2 récupère 480 époques de début de nuit, mêmes
  stades sur les époques communes.
- Comparaison à l'article SleepFM 2024 (tableau 8, PhysioNet 2018) :
  baseline officielle ROC-AUC 0,925 / AUPRC 0,770 / F1 0,683, contre
  0,924 / 0,759 / 0,700 publiés. Le profil du F1 par stade de la logistique
  non pondérée est le plus proche de l'article.
- Ablation du BiGRU sur 3 graines : gain de κ sur la baseline de +0,060 à
  +0,077 avec la nuit entière (toujours significatif), +0,03 à +0,04 avec
  l'ordre mélangé. L'ordre chronologique ajoute +0,02 à +0,04 en comparaison
  directe, significatif sur une graine sur trois : sa part exacte n'est pas
  établie (l'estimation « la moitié du gain » d'une seule graine est retirée).
  F1 de N1 du BiGRU : 0,46 à 0,48 selon la graine, pas de gain établi.
- Erreurs du BiGRU : gain surtout sur N2 et au milieu des segments stables,
  presque nul aux changements de stade ; rappel de N1 en baisse (0,47 contre
  0,53), plus souvent lissé en éveil.
- BiGRU pondéré : rappel de N1 0,58 (contre 0,47), F1 de N1 inchangé, κ
  0,629, soit −0,056 [−0,083 ; −0,033] face au BiGRU non pondéré, qui reste
  la référence.
- 100 sujets, split 80/20 par sujet, protocole officiel (2026-11-04) :
  baseline pondérée κ 0,606 [0,545 ; 0,669], non pondérée 0,646, MLP 0,623,
  BiGRU 0,684 [0,615 ; 0,739]. XGBoost éliminé par la sélection (gap F1
  +0,32). Mêmes chiffres sur GPU (Kaggle) et CPU (Colab), à 0,001 près.

### Ajouté
- Comparaison appariée de chaque sonde à la baseline, sur les mêmes nuits de
  test (bootstrap sur les sujets) : écart de κ et de F1 macro avec son IC,
  dans la sortie et le JSON (`vs_baseline`). Gain du BiGRU significatif
  (κ +0,078 [+0,041 ; +0,117]), pas celui du MLP.
- Intervalles de confiance à 95 % du kappa et du F1 macro par bootstrap sur
  les sujets de test.
- Matrice de confusion de la baseline (sortie et JSON).
- Notebook utilisable aussi sur Kaggle (détection automatique, import des
  embeddings depuis un Dataset Kaggle, résultats dans le panneau Output) ;
  il force aussi la mise à jour du code à la relance.
- Le JSON de résultats enregistre les sujets de train et de test, les
  réglages (sondes, `max_iter`, plis, seuils de sélection) et la convergence
  de chaque sonde : deux runs se comparent sans relire les logs.

## [0.1.0] — 2026-11-03

Premier jalon : baseline SleepFM reproduite de bout en bout sur PhysioNet 2018.

### Ajouté
- `run_baseline.py`, point d'entrée unique : split par sujet, extraction des
  époques, embeddings SleepFM figés (checkpoint officiel `best.pt`), sondes,
  évaluation, export JSON des métriques (`--results-json`).
- Mode par lots (`--physionet-subjects`, `--embeddings-dir`) : téléchargement
  au fil de l'eau, cache d'un `.npz` d'embeddings par sujet, reprise après
  interruption.
- Sondes comparées sur les mêmes embeddings : régression logistique
  (baseline), logistique pondérée, MLP, XGBoost, BiGRU sur la nuit.
- Sélection MLP / XGBoost par validation croisée par sujet sur le train,
  avec élimination en cas de surapprentissage ; test évalué une seule fois.
- Notebook Google Colab (GPU gratuit) avec cache sur Google Drive.
- Résultats : κ = 0,622, accuracy 0,722, F1 macro 0,681 sur 100 sujets
  (75 train / 25 test).
- CI (lint ruff puis tests), `pyproject.toml`, `pre-commit`, carte du modèle,
  guide d'utilisation.

### Corrigé
- Chargement du `best.pt` publié, dont les noms de clés diffèrent de ceux
  attendus par le script officiel.
- Commandes de démarrage du README (dossier de sortie du téléchargement).

### Retiré
- Random Forest (plus lent que XGBoost, moins adapté aux embeddings denses).
- `scripts/run_embedding_and_probe.py` et `src/eval/evaluate.py`, doublons de
  `run_baseline.py` et `src/models/linear_probe.py`.
- Dépendances inutilisées (`wfdb`, `matplotlib`, `pyyaml`, `pandas`).
