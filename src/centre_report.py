"""Rapport de recherche sans identifiant ou date de l'examen."""

import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

STAGES = ("Éveil", "N1", "N2", "N3", "REM")


def shorten(centre):
    """Nom du centre tenu en 16 caractères dans le rapport."""
    centre = centre or ""
    return centre if len(centre) <= 16 else centre[:15] + "…"


def oximetry_lines(result):
    """Lignes du rapport pour l'estimation par l'oxymètre seul : deux, plus une si l'ODI sort de l'étendue du
    recalage (extrapolation) et une si le recalage ne faisait pas mieux que l'échelle de SHHS-1 en validation croisée ;
    aucun chiffre ni classe sans nuit exploitable."""
    from src.oximeter_estimate import duration_text

    if result is None:
        return None
    if result.get("status") not in ("ok", "non_interpretable"):
        reason = result["reason"]
        return ("Pas d'estimation par l'oxymètre ; les stades restent calculés.", reason[0].upper() + reason[1:] + ".")
    centre = shorten(result.get("scale_centre"))
    scale = (
        f"Échelle « {centre} » ({result['centre_nights']} nuits, {(result.get('scale_sha256') or '')[:8]})"
        if result["centre_nights"]
        else f"Échelle de SHHS-1 (« {skipped} » : autre profil de voies)"
        if (skipped := shorten(result.get("scale_skipped")))
        else "Échelle de SHHS-1, non recalée sur le centre"
    )
    coverage = f"{duration_text(result['evaluable_hours'])} évaluables sur {duration_text(result['valid_hours'])}"
    if not result["interpretable"]:
        return (
            f"Nuit non interprétable par l'oxymètre : {coverage}.",
            result["reason"][0].upper() + result["reason"][1:] + ".",
        )
    lines = (
        f"ODI {result['odi']:.1f} /h    •    IAH estimé {result['estimated_ahi']:.1f} /h, classe {result['severity']}"
        f"    •    {coverage}",
        scale + ". À confirmer par un examen noté.",
    )
    warnings = result.get("warnings", ())
    outside = [w for w in warnings if "extrapolation" in w]  # ODI hors de l'étendue du recalage
    weaker = [w for w in warnings if w.startswith("Recalage sans gain")]
    return lines + tuple(outside[:1]) + tuple(weaker[:1])


def render(stages, tail, demo, local=False, oximetry=None, versions=None):
    """`versions` : ligne de pied de page (logiciel, empreintes d'OSF et de la sonde), voir `version_line`."""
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
    lines = oximetry_lines(oximetry)
    shift = 0.0
    if lines:
        shift = 0.06
        # Lignes d'alerte : le bloc remonte sans toucher au tableau, le bas de page ne bouge pas.
        up = 0.019 if len(lines) > 2 else 0.0
        label(0.085, 0.203 + up, "Oxymétrie seule (SpO2)", 12, ink, True)
        label(0.085, 0.181 + up, lines[0], 9, ink)
        label(0.085, 0.162 + up, lines[1], 9, muted)
        for n, alert in enumerate(lines[2:]):  # extrapolation, recalage peu sûr : en évidence
            label(0.085, 0.143 - 0.015 * n + up, alert, 9, "#ab480e", True)
    label(0.085, 0.185 - shift, "Limites de lecture", 12, ink, True)
    training = "au centre" if local else "sur PhysioNet 2018"
    label(
        0.085, 0.153 - shift, f"OSF figé et classifieur linéaire entraîné {training}. Huit voies utilisées.", 9, muted
    )
    label(
        0.085,
        0.13 - shift,
        "Quatre voies à zéro (jambes, ronflement, second EOG). Grille fixe depuis le début.",
        9,
        muted,
    )
    label(
        0.085,
        0.107 - shift,
        "Performances descriptives du lot local uniquement. Aucune validation clinique."
        if local
        else "Exactitude non mesurée : ni sur des nuits indépendantes, ni sur cet appareil.",
        9,
        muted,
    )
    label(
        0.085,
        0.06 - shift * 0.6,
        "Recherche uniquement. Aucune utilisation pour le diagnostic ou les soins.",
        10,
        "#ab480e",
        True,
    )
    if versions:
        label(0.085, 0.008, versions, 7, muted)  # sous la mention rouge, même avec l'oxymétrie
    return fig


def version_line(backbone, probe):
    """« SleepFM-Recherche 1.2.0 • OSF c51190b1 • sonde 280376d3 » : version et début des empreintes."""
    from src.version import PRODUCT, VERSION

    return f"{PRODUCT} {VERSION}    •    OSF {backbone[:8]}    •    sonde {probe[:8]}"
