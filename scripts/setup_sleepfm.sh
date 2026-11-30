#!/usr/bin/env bash
# Clone le code officiel SleepFM et OSF dans third_party/, aux révisions utilisées pour les résultats,
# et vérifie les poids préentraînés par empreinte (audit du 27 novembre 2026).
set -euo pipefail

# Révisions et empreintes des résultats archivés (mêmes valeurs que les notebooks).
SLEEPFM_REVISION="a886960f5b6977bc525b0aacdd8811e5529d8fa3"
OSF_CODE_REVISION="d7e4edbc77f2b72713402234036c72b98b9b83ca"
OSF_WEIGHTS_REVISION="f2067f2d95b3bff43e4a690a471ba3d4457f12a7"
SLEEPFM_SHA256="a2fe7e5abf70f8a448c5577a085e0b7096332dcb1ec7497916e425446ac24575"
OSF_SHA256="c51190b1942556969af3c3d63c2e59430ddb1ea0377c50ea87df83712fc31857"

sha256() {
  if command -v sha256sum >/dev/null; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi
}

checkout() {  # dossier, URL, révision
  [ -d "$1" ] || git clone -q "$2" "$1"
  git -C "$1" fetch -q origin
  git -C "$1" checkout -q "$3"
  echo "$1 : $(git -C "$1" rev-parse HEAD)"
}

verify() {  # fichier, empreinte attendue
  local digest
  digest="$(sha256 "$1")"
  if [ "$digest" != "$2" ]; then
    echo "$1 : empreinte inattendue $digest" >&2
    exit 1
  fi
}

mkdir -p third_party
cd third_party

checkout sleepfm https://github.com/rthapa84/sleepfm-codebase.git "$SLEEPFM_REVISION"
checkout osf https://github.com/yang-ai-lab/OSF-Open-Sleep-FM.git "$OSF_CODE_REVISION"

if [ ! -f osf/osf_backbone.pth ]; then
  # Téléchargement dans un fichier temporaire, vérifié avant d'être renommé : une coupure ne laisse
  # jamais un fichier partiel à l'emplacement final (audit du 30 novembre 2026).
  curl -fsSL -o osf/osf_backbone.pth.part \
    "https://huggingface.co/yang-ai-lab/OSF-Base/resolve/${OSF_WEIGHTS_REVISION}/osf_backbone.pth"
  verify osf/osf_backbone.pth.part "$OSF_SHA256"
  mv osf/osf_backbone.pth.part osf/osf_backbone.pth
fi

verify sleepfm/sleepfm/checkpoint/best.pt "$SLEEPFM_SHA256"
verify osf/osf_backbone.pth "$OSF_SHA256"
echo "Poids SleepFM et OSF vérifiés."
