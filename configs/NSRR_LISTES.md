# Listes de nuits NSRR (privées)

Les listes d'identifiants d'enregistrements MESA et SHHS-1 ne sont plus suivies par Git depuis le
10 décembre 2026. L'accord NSRR (section 5, relu le 9 décembre 2026) interdit de publier les données
« or any elements, parts or excerpts thereof » sans accord écrit ; par prudence, les identifiants sont
traités comme tels. Les fichiers restent sur le PC du projet, aux mêmes chemins, et les scripts les lisent
sans changement. Leur empreinte SHA-256 ci-dessous permet de vérifier qu'une copie est identique à celle
utilisée par les plans et les passages uniques (mêmes empreintes que dans les plans et les marqueurs).

| Fichier | SHA-256 |
|---|---|
| `configs/nsrr_mesa_subjects.json` | `aef9d758bca2f478642031fbe0c9f2869facf88bedc873e00c00ddcc122a1fe7` |
| `configs/nsrr_mesa_rattrapage.json` | `ed48fcb3ec6a858f13ab1d95840430b8ad41f32473eb4634ed90382b84608e42` |
| `configs/mesa_staging_split.json` | `74c9df5a6f0d115e48ad97682072996a7ff40a10d860e1a1a49ac1d02a296c14` |
| `configs/nsrr_shhs1_subjects.json` | `c06453bd4e3c5ba69b3751739b72ab211991b0d673f0bd3a0d5b262ac9144baf` |
| `configs/nsrr_shhs1_sample1600.json` | `869822fd7566b04a67f910d9036eef5e78183c715e3fc6ec684c12dab2cc5aa4` |
| `configs/nsrr_shhs1_eval800.json` | `b2338711ff609c14df0aeb00698dd3c1b3f8732fb085e51fd63d8d39b94abcbf` |
| `configs/faisabilite_spo2_nights.json` | `20834898ff8d3060fda5bfa5e63d64e5eda67f65060c4366bb7af658eb07bf74` |
| `configs/mesa_staging_reduced.json` | `9d3ed5d78665b3bfb36dfc1b69ff125bce11d005038c7ba42e91923e6d8ef9de` |

Ces listes ont été produites depuis l'index des fichiers NSRR (`scripts/freeze_nsrr_subjects.py`, graine 42
pour les tirages) : quiconque a un accès NSRR peut les régénérer et comparer l'empreinte.
