"""Rapport de recherche sans identifiant ou date de l'examen."""

import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

STAGES = ("Éveil", "N1", "N2", "N3", "REM")


def render(stages, tail, demo, local=False):
    ink = "#132d46"
    teal = "#00766a"
    muted = "#49667c"
    fig = Figure(figsize=(8.27, 11.69), facecolor="white")

    def label(x, y, text, size=10, color=ink, bold=False):
        fig.text(x, y, text, fontsize=size, color=color, weight="bold" if bold else "normal")

    label(
        0.085,
        0.94,
        "SLEEPFM    /    RECHERCHE                                        OSF    +    RIDGE     •     01",
        10,
        teal,
        True,
    )
    label(0.085, 0.878, "Stades du sommeil estimés", 24, ink, True)
    label(0.085, 0.84, "DÉMONSTRATION SYNTHÉTIQUE" if demo else "ESTIMATION EXPÉRIMENTALE", 11, "#ab480e", True)
    label(
        0.085,
        0.795,
        f"{len(stages) / 2:g} min analysées     /     {len(stages)} fenêtres de 30 s"
        f"     /     {tail:g} s exclues en fin de fichier",
        10,
        muted,
    )
    label(0.085, 0.735, "Hypnogramme", 14, ink, True)
    ax = fig.add_axes([0.16, 0.532, 0.74, 0.168])
    ax.step(
        np.arange(len(stages) + 1) / 2,
        np.array([4, 2, 1, 0, 3])[np.r_[stages, stages[-1]]],
        where="post",
        color=teal,
        lw=1.5,
    )
    ax.set_yticks(range(5), ["N3", "N2", "N1", "REM", "Éveil"])
    ax.set(xlim=(0, len(stages) / 2), ylim=(-0.4, 4.4))
    ax.xaxis.set_major_locator(MaxNLocator(7))
    ax.set_xlabel("Minutes depuis le début de l’enregistrement", fontsize=9, color=muted)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, labelsize=9, colors=muted, pad=6)
    ax.grid(axis="y", color="#d6e5eb")
    label(0.085, 0.44, "Répartition du temps analysé", 14, ink, True)
    counts = np.bincount(stages, minlength=5)
    for i, (name, count) in enumerate(zip(STAGES, counts, strict=True)):
        y = 0.397 - i * 0.038
        label(0.09, y, name, 10, ink, True)
        label(0.67, y, f"{count / 2:g} min")
        label(0.82, y, f"{count / len(stages):.1%}")
        bar = fig.add_axes([0.21, y, 0.41, 0.012], facecolor="#e8f0f3")
        bar.barh([0], [count / len(stages)], height=1, color=teal)
        bar.set(xlim=(0, 1), ylim=(-0.5, 0.5), xticks=[], yticks=[])
        bar.spines[:].set_visible(False)
    label(0.085, 0.185, "Limites de lecture", 12, ink, True)
    training = "au centre" if local else "sur PhysioNet 2018"
    label(0.085, 0.153, f"OSF figé et classifieur linéaire entraîné {training}. Huit voies utilisées.", 9, muted)
    label(0.085, 0.13, "Quatre voies à zéro (jambes, ronflement, second EOG). Grille fixe depuis le début.", 9, muted)
    label(
        0.085,
        0.107,
        "Performances descriptives du lot local uniquement. Aucune validation clinique."
        if local
        else "Exactitude non mesurée : ni sur des nuits indépendantes, ni sur cet appareil.",
        9,
        muted,
    )
    label(0.085, 0.06, "Recherche uniquement. Aucune utilisation pour le diagnostic ou les soins.", 10, "#ab480e", True)
    return fig
