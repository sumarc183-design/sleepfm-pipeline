"""Encodeur AcceleRest (accéléromètre du poignet), réécrit d'après l'article et le code des auteurs.

Article : npj Biological Timing and Sleep, 10.1038/s44323-026-00116-x. Dépôt des auteurs :
https://github.com/NielsRLorenzen/AcceleRest (sans fichier de licence, usage académique annoncé) : aucun
code n'en est recopié et aucun poids n'est redistribué ici.
Les noms des couches suivent les poids publiés pour les charger tels quels.

Entrée : 128 min d'accélération en g, trois axes à 30 Hz, soit 256 tranches de 30 s. Sortie : 256 valeurs par
tranche. Poids du préentraînement seul (UK Biobank), sans aucune étape apprise sur DREAMT.
"""

from __future__ import annotations

from pathlib import Path

import torch
import torch.nn.functional as F
from torch import nn

from src.data.cache_contract import file_sha256

WEIGHTS_SHA256 = "e3bc356eb356fd1a60b007e2e9650e5d59f2f204304d074723b4f0f41c10b958"
RATE = 30
PATCH = 30 * RATE
CONTEXT = 256  # tranches de 30 s
DIM, HEADS, LAYERS = 256, 8, 12


def rotate(x: torch.Tensor) -> torch.Tensor:
    """Position rotative : chaque paire de composantes tourne d'un angle proportionnel au rang de la tranche."""
    length, size = x.shape[-2:]
    speed = 10000.0 ** (-torch.arange(0, size, 2, dtype=torch.float32) / size)
    angle = torch.outer(torch.arange(length, dtype=torch.float32), speed)
    even, odd = x[..., 0::2], x[..., 1::2]
    turned = (even * angle.cos() - odd * angle.sin(), odd * angle.cos() + even * angle.sin())
    return torch.stack(turned, dim=-1).flatten(-2)


class _Attention(nn.Module):
    def __init__(self):
        super().__init__()
        self.w_qkv = nn.Linear(DIM, 3 * DIM)
        self.w_o = nn.Linear(DIM, DIM)

    def forward(self, x):
        batch, length, _ = x.shape
        q, k, v = (t.view(batch, length, HEADS, -1).transpose(1, 2) for t in self.w_qkv(x).chunk(3, dim=-1))
        mixed = F.scaled_dot_product_attention(rotate(q), rotate(k), v)
        return self.w_o(mixed.transpose(1, 2).reshape(batch, length, DIM))


class _GatedFeedForward(nn.Module):
    def __init__(self):
        super().__init__()
        self.w1, self.w_gate = nn.Linear(DIM, 2 * DIM), nn.Linear(DIM, 2 * DIM)
        self.w2 = nn.Linear(2 * DIM, DIM)

    def forward(self, x):
        return self.w2(F.silu(self.w1(x)) * self.w_gate(x))


class _Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.attention, self.ffnn = _Attention(), _GatedFeedForward()
        self.attention_norm, self.ffnn_norm = nn.RMSNorm(DIM, eps=1e-5), nn.RMSNorm(DIM, eps=1e-5)

    def forward(self, x):
        x = x + self.attention(self.attention_norm(x))
        return x + self.ffnn(self.ffnn_norm(x))


class AcceleRestEncoder(nn.Module):
    """(lot, 3, tranches × 900) → (lot, tranches, 256)."""

    def __init__(self):
        super().__init__()
        self.patch_embedding = nn.ModuleDict({"embed": nn.Linear(3 * PATCH, DIM)})
        self.encoder = nn.ModuleDict({"encoder_blocks": nn.ModuleList(_Block() for _ in range(LAYERS))})
        self.norm = nn.RMSNorm(DIM)

    def forward(self, x):
        batch, axes, samples = x.shape
        if axes != 3 or samples % PATCH or not 0 < samples // PATCH <= CONTEXT:
            raise ValueError("Entrée attendue : 3 axes, 1 à 256 tranches entières de 30 s à 30 Hz")
        x = self.patch_embedding["embed"](x.view(batch, 3, -1, PATCH).transpose(1, 2).flatten(2))
        for block in self.encoder["encoder_blocks"]:
            x = block(x)
        return self.norm(x)


def load_encoder(path: Path) -> AcceleRestEncoder:
    """Encodeur figé ; refuse tout fichier de poids autre que celui du préentraînement publié (v0.1.1)."""
    if file_sha256(path) != WEIGHTS_SHA256:
        raise ValueError("Poids AcceleRest : empreinte inattendue")
    weights = torch.load(path, map_location="cpu", weights_only=True)
    unused = ("mask_token", "reconstruction_head.")  # servaient au préentraînement seulement
    model = AcceleRestEncoder()
    model.load_state_dict({k: v for k, v in weights.items() if not k.startswith(unused)})
    return model.eval().requires_grad_(False)
