# Messages d'erreur et résolution

Ce que l'application ou ses commandes affichent quand elles refusent un fichier ou s'arrêtent, et quoi faire.
Une analyse arrêtée ne publie jamais de rapport partiel : le dossier `<session>.partiel` est effacé (voir
[CONFIDENTIALITE.md](CONFIDENTIALITE.md)). Le journal technique `journal/sleepfm.log` du dossier des données (`%LOCALAPPDATA%\SleepFM-Recherche`, ou `prive/` depuis le dépôt) donne l'étape, la
version et le type d'erreur, sans donnée de patient : le joindre à un signalement.

## Contrôle du fichier EDF

| Message | Cause | Que faire |
|---|---|---|
| EDF refusé • … | en-tête illisible, fichier tronqué, taille ou durée incohérente | réexporter l'EDF depuis le logiciel du polygraphe ; vérifier que la copie est complète |
| Le fichier dépasse la limite de 1,5 Go. | nuit trop longue ou fréquences très élevées | exporter seulement les voies utiles (voir [IMPORT_EDF.md](IMPORT_EDF.md)) |
| Voies absentes • … | une voie requise n'est pas trouvée par son libellé | indiquer le numéro ou le libellé de la voie dans le profil JSON du centre |
| Voies refusées • … (signal constant) | voie plate : électrode débranchée ou voie vide | vérifier l'enregistrement ; une voie plate ne peut pas être analysée |
| Voies refusées • … (valeurs aux bornes) | une grande part des valeurs est à la limite numérique : signal saturé ou perdu | revoir le gain à l'export, ou exclure cette nuit |
| Libellé absent ou en double • voies … : désignez-les par leur numéro. | deux voies portent le même libellé, ou une voie n'a pas de libellé ; la voie attendue peut alors aussi apparaître comme absente | désigner la bonne voie par son numéro dans le profil |
| Voies refusées • … (unité) | unité incompatible avec la voie | corriger l'unité à l'export ; une unité absente ne fait qu'avertir |
| Fréquence incompatible sur la voie N. | fréquence d'échantillonnage non entière | réexporter avec une durée d'enregistrement entière (1 s par exemple) |
| Durée attendue entre 30 secondes et 24 heures. | enregistrement trop court ou trop long | vérifier l'export |
| Profil JSON illisible ou ambigu. | fichier de profil mal formé, voie citée deux fois, valeur qui n'est ni un libellé ni un numéro | corriger le profil (exemples dans [IMPORT_EDF.md](IMPORT_EDF.md)) |
| Le profil du centre ne s'applique pas à la démo. | profil choisi avec la démonstration | lancer la démo sans profil |

## Analyse

| Message | Cause | Que faire |
|---|---|---|
| Corrigez les alertes avant de lancer l'analyse. | le contrôle a trouvé un problème bloquant | corriger selon le tableau ci-dessus, puis refaire le contrôle |
| Confirmez les avertissements avant de lancer l'analyse. | avertissements non bloquants (unité absente, quelques valeurs aux bornes) | les lire, puis confirmer (`--accept-warnings` en ligne de commande) |
| Modèle absent : fichiers nommés. | poids OSF (`osf_backbone.pth`), sonde (`ridge.npz`) ou son empreinte (`ridge.sha256`) manquant | depuis le dépôt, `python scripts/setup_models.py` ; sinon réinstaller l'application ([INSTALLATION_WINDOWS.md](INSTALLATION_WINDOWS.md)) |
| Empreinte de sonde incompatible, Sonde invalide, Empreinte OSF incompatible | fichier de modèle abîmé ou remplacé | réinstaller l'application ; ne jamais copier un modèle d'une autre version |
| Le fichier a changé depuis le contrôle / pendant la lecture / pendant l'analyse. | l'EDF a été modifié, déplacé ou resynchronisé pendant le travail | attendre la fin de la copie ou de la synchronisation, puis refaire le contrôle |
| Le fichier a disparu pendant l'analyse. | EDF supprimé ou support débranché | rebrancher ou recopier, puis refaire le contrôle |
| Préparation impossible. | fenêtres de 30 s constantes ou signal inexploitable par endroits | vérifier l'enregistrement autour des zones plates |
| Écriture du rapport impossible : aucun dossier publié. | disque plein, dossier en lecture seule ou droits insuffisants | libérer de la place ou rendre les droits, puis relancer : l'analyse suivante repart de zéro |
| Dossier de sortie incompatible. | dossier de sortie déjà existant ou hors de `prive/` | choisir un nouveau nom sous `prive/` |
| Traitement interrompu. Vérifiez le fichier, les modèles et les droits locaux. | erreur imprévue | consulter le journal technique et le joindre au signalement |

## Oxymétrie

Quand l'oxymétrie est refusée, les stades restent calculés et le rapport l'indique : « Pas d'estimation par
l'oxymètre ; les stades restent calculés », suivi du motif.

| Motif | Que faire |
|---|---|
| aucune voie SpO2 reconnue | indiquer la voie SpO2 dans le profil (clé `SpO2`, libellé ou numéro) |
| plusieurs voies SpO2 possibles (voies 2, 3 par exemple) | préciser le numéro de la voie, dans le profil ou par `--channel 3` |
| voie SpO2 refusée : signal constant, valeurs aux bornes, libellé ambigu | vérifier le capteur et l'export |
| SpO2 en % attendue (unité …) ou pas en fraction | exporter la SpO2 en pourcentage |
| SpO2 constante sur toute la nuit : capteur à vérifier | capteur mal posé ou débranché |
| moins de 4 h où une désaturation peut être vue | nuit trop courte ou trop perturbée : pas d'estimation possible |
| SpO2 trop hachée : N % des secondes valides exploitables | trop de coupures du signal ; vérifier le capteur |
| en-tête EDF illisible pour la SpO2, voie SpO2 illisible | réexporter l'EDF |
| Échelle de SHHS-1 (« Centre » : autre profil de voies) | l'échelle du centre a été apprise avec un autre profil de voies que celui de l'examen : analyser avec ce profil, ou refaire le recalage avec `--profil` |
| Échelle d'oxymétrie du centre refusée (…) : refaire le recalage. | échelle modifiée, sans sceau, d'une version antérieure ou incomplète : relancer `recalibrate_oximeter.py` |

## Recalage de l'oxymètre

| Message | Que faire |
|---|---|
| Colonnes attendues : edf, iah (et patient, facultative) | corriger l'en-tête du tableau CSV |
| IAH illisible, hors plage ou patient manquant à la ligne N | corriger la ligne indiquée |
| EDF cité deux fois, Même EDF sous deux noms | retirer le doublon : une nuit ne compte qu'une fois |
| Au moins 10 nuits notées interprétables, Au moins 10 patients distincts | ajouter des nuits notées (voir [PREDICTION_EDF.md](PREDICTION_EDF.md)) |
| ODI identique sur toutes les nuits | les nuits ne varient pas assez ; en ajouter d'autres sévérités |
| IAH noté identique sur toutes les nuits, Pente … : l'IAH noté baisse ou ne varie pas | vérifier la colonne `iah` : il faut des nuits de sévérités différentes |
| N refusées au contrôle ; k × motif | ces nuits ont une SpO2 que l'application refuserait aussi (voir Oxymétrie ci-dessus) ; le nombre de nuits par motif suit, et figure aussi dans le résumé d'un recalage réussi (`refused_reasons`) | les corriger ou en ajouter d'autres |
| Profil JSON illisible ou ambigu (recalage) | donner le même profil que pour les analyses, et pas à la fois `--profil` et `--channel` |
| Le fichier d'échelle existe déjà | choisir un nouveau nom : une échelle n'est jamais écrasée |
| Nom du centre attendu : 1 à 60 lettres, chiffres, espaces, tirets ou points | raccourcir le nom, sans chemin ni caractère spécial |
