# Attributions

## SleepFM (`src/models/effnet.py`, parties de `src/data/extract_physionet2018.py` et de `src/models/embeddings.py`)

- Dépôt : https://github.com/rthapa84/sleepfm-codebase
- Licence : MIT (Copyright 2024 les auteurs de SleepFM)

Adapté pour la lisibilité et pour supprimer la dépendance à un clone ajouté
à `sys.path` dans third_party/. L'architecture du modèle, les conventions de
canaux et les noms de clés du checkpoint sont strictement identiques, pour
que les poids préentraînés officiels se chargent sans renommage.

## OSF (`src/models/osf_vit1d.py`)

- Dépôt : https://github.com/yang-ai-lab/OSF-Open-Sleep-FM
- Licence : MIT

Adaptation de `osf/backbone/vit1d_cls.py::ViT` (signal PSG, token CLS,
découpage temporel ou par groupes de canaux). Noms des poids et sorties
vérifiés contre la source au commit `d75d616736a52733d8565edba9e0fd07dab41c4a`
sur des tenseurs synthétiques ; checkpoint préentraîné chargé en mode strict le 10 novembre 2026,
sans évaluation sur patients. Voir
`docs/OSF_COMPARISON.md` pour les différences de canaux et de schéma de
labels à traiter avant de comparer directement SleepFM et OSF.

## AcceleRest (`src/models/accelerest_encoder.py`)

- Article : npj Biological Timing and Sleep, https://doi.org/10.1038/s44323-026-00116-x
- Dépôt : https://github.com/NielsRLorenzen/AcceleRest (version v0.1.1, aucun fichier de licence au 16 décembre 2026 ;
  l'article annonce un usage académique libre)

Encodeur réécrit après lecture de l'article et du code des auteurs, pour charger leurs poids. Sortie vérifiée contre la
leur sur des signaux synthétiques (commit `9c57771e016141792b27bcf718b4b83885bbe6a0`). Ni le code ni les poids des auteurs ne sont
redistribués ici. Usage commercial accordé par les auteurs le 23 décembre 2026.

## Application Windows : composants embarqués

L'installateur (`scripts/build_windows.py`) embarque Python 3.12 (licence PSF, fichier `LICENSE.txt` copié), la
bibliothèque d'exécution Visual C++ 2022 de Microsoft (redistribuable, fournie avec Visual Studio Build Tools) et les
37 bibliothèques ci-dessous, aux versions de `requirements-lock-windows.txt`. Leur texte de licence est copié tel
quel avec chacune, dans son dossier `*.dist-info` sous `runtime/Lib/site-packages`. Aucune n'est modifiée ; les
licences MPL-2.0 (certifi, tqdm) ne demandent alors que la mise à disposition des fichiers d'origine, déjà livrés
tels quels. Inventaire du 29 décembre 2026, version 1.2.0 (métadonnées des paquets) :

| Bibliothèque | Version | Licence déclarée |
|---|---|---|
| certifi | 2026.10.23 | Mozilla Public License 2.0 (MPL 2.0) |
| charset-normalizer | 3.5.2 |  |
| colorama | 0.4.6 | BSD License |
| contourpy | 1.4.0 | BSD-3-Clause |
| cycler | 0.12.1 | BSD License |
| decorator | 5.3.1 |  |
| einops | 0.8.2 | MIT License |
| filelock | 4.5.0 | MIT |
| fonttools | 4.68.0 |  |
| fsspec | 2026.9.0 | BSD-3-Clause |
| h5py | 3.16.0 | BSD-3-Clause |
| idna | 3.20 | BSD-3-Clause |
| jinja2 | 3.1.6 | BSD License |
| kiwisolver | 1.5.1 | BSD License |
| lazy-loader | 0.6 | BSD-3-Clause |
| markupsafe | 3.0.4 | BSD-3-Clause |
| matplotlib | 3.11.2 | Python Software Foundation License |
| mne | 1.13.2 | BSD-3-Clause |
| mpmath | 1.3.0 | BSD License |
| networkx | 3.7 | BSD-3-Clause |
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| packaging | 26.3 | Apache-2.0 OR BSD-2-Clause |
| pillow | 13.0.0 | MIT-CMU |
| platformdirs | 4.14.5 | MIT |
| pooch | 1.9.0 | BSD-3-Clause |
| pyparsing | 3.3.3 | MIT |
| python-dateutil | 4.0.0 | BSD-3-Clause |
| requests | 2.34.2 | Apache Software License |
| scipy | 1.18.1 | BSD License |
| setuptools | 84.2.1 | MIT |
| sympy | 1.14.0 | BSD License |
| threadpoolctl | 3.8.0 | BSD-3-Clause |
| torch | 2.15.0 | Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib |
| tqdm | 4.70.1 |  |
| typing-extensions | 4.16.0 | PSF-2.0 |
| tzdata | 2026.6 |  |
| urllib3 | 2.8.0 | MIT |

## Textes des licences

Ces licences couvrent seulement le code adapté de SleepFM et d'OSF cité plus haut ; celles des bibliothèques embarquées sont livrées avec elles. Le reste du dépôt suit le fichier [LICENSE](LICENSE).

### SleepFM

```text
Copyright 2024 by the author(s)

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```

### OSF

```text
MIT License

Copyright (c) 2026 Health Intelligence Lab @ UCLA (https://github.com/yang-ai-lab)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
