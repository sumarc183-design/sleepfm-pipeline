"""Application Windows locale de relecture de recherche."""

import os
import sys
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

ROOT = Path(__file__).resolve().parents[1]
if not __package__:  # lancé comme fichier (python scripts/…) ; installé, le paquet suffit
    sys.path.insert(0, str(ROOT))
NAVY = "#10293e"
INK = "#142e43"
GREEN = "#007567"
MINT = "#bcf2dc"
GRAY = "#50677a"
BG = "#f1f5f8"
WHITE = "#ffffff"
AMBER = "#984409"


def job(operation, *args):
    if operation in ("preflight", "adapt"):
        from src import centre_adaptation

        return getattr(centre_adaptation, operation)(*args)
    from src import centre_session

    return getattr(centre_session, operation)(*args)


def warm_up():
    """Charge torch, scipy et le modèle d'interface pendant que la fenêtre s'affiche.

    Un calcul demandé avant la fin attend derrière ce chargement (environ 3 s mesurées le 24 décembre) : le pied de page
    affiche « Initialisation » d'ici là, et une erreur de chargement y reste visible.
    """
    from src import centre_session  # noqa: F401


def clock(seconds):
    seconds = int(seconds)
    return f"{seconds // 3600:02}:{seconds // 60 % 60:02}:{seconds % 60:02}"


def label(parent, text, size=10, color=INK, bold=False, **kw):
    return tk.Label(
        parent,
        text=text,
        font=("Segoe UI", size, "bold" if bold else "normal"),
        fg=color,
        bg=parent["bg"],
        anchor="w",
        justify="left",
        **kw,
    )


def button(parent, text, command, primary=False):
    return tk.Button(
        parent,
        text=text,
        font=("Segoe UI", 10, "bold"),
        command=command,
        bg=GREEN if primary else "#e2edf2",
        fg=WHITE if primary else INK,
        activebackground=MINT,
        activeforeground=INK,
        padx=15,
        pady=8,
        relief="flat",
        cursor="hand2",
        borderwidth=0,
    )


class Desktop:
    def __init__(self, root):
        self.root = root
        root.title("SleepFM   •   Espace de recherche")
        root.geometry("1080x730")
        root.minsize(910, 650)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.warming = self.pool.submit(warm_up)
        self.busy = False
        self.dirty = False
        self.source = self.config = self.review = self.folder = None
        top = tk.Frame(root, bg=NAVY, padx=26, pady=14)
        top.pack(fill="x")
        label(top, "SleepFM", 18, WHITE, True).pack(side="left")
        label(top, "     /     Étude du sommeil", 11, "#c0d2df").pack(side="left")
        label(top, "●   Local      •      Recherche uniquement", 10, MINT, True).pack(side="right")
        footer = tk.Frame(root, bg=BG, padx=26, pady=9)
        footer.pack(side="bottom", fill="x")
        from src.version import PRODUCT, VERSION

        label(footer, f"{PRODUCT} {VERSION}    /    Aucune utilisation pour le diagnostic ou les soins.", 9, GRAY).pack(
            side="left"
        )
        self.status = label(footer, "Initialisation", 9, GRAY, True)
        self.status.pack(side="right")
        self.root.after(200, self.warmed)
        self.progress = ttk.Progressbar(footer, mode="indeterminate", length=86)
        wrap = tk.Frame(root, bg=BG)
        wrap.pack(fill="both", expand=True, padx=22, pady=(20, 0))
        left = tk.Frame(wrap, bg=NAVY, width=258)
        left.pack(side="left", fill="y", padx=(0, 16))
        left.pack_propagate(False)
        col = tk.Frame(left, bg=NAVY)
        col.pack(fill="both", expand=True, padx=19, pady=20)
        label(col, "ENREGISTREMENT", 9, MINT, True).pack(fill="x")
        self.origin = label(col, "Aucun fichier", 14, WHITE, True, wraplength=214)
        self.origin.pack(fill="x", pady=(9, 16))
        self.buttons = []
        for text, cmd, primary in [
            ("Ouvrir un EDF", self.choose, True),
            ("Essayer la démo", self.demo, False),
            ("Profil JSON…", self.profile, False),
            ("Adapter au centre", self.adaptation, False),
            ("Sessions précédentes", self.sessions, False),
            ("Réinitialiser", self.reset, False),
        ]:
            b = button(col, text, cmd, primary)
            b.pack(fill="x", pady=4)
            self.buttons.append(b)
        self.profile_text = label(col, "Profil standard", 10, "#bfd4df", wraplength=214)
        self.profile_text.pack(fill="x", pady=10)
        guide = ROOT / "docs/INTERFACE.txt"
        if not guide.exists():
            guide = ROOT / "docs/INTERFACE.md"
        button(col, "Guide local", lambda: self.open(guide)).pack(side="bottom", fill="x")

        self.panel = tk.Frame(wrap, bg=WHITE, padx=27, pady=22)
        self.panel.pack(side="left", fill="both", expand=True)
        self.welcome()

    def screen(self, step, title):
        for widget in self.panel.winfo_children():
            widget.destroy()
        label(self.panel, step, 9, GREEN, True).pack(fill="x")
        label(self.panel, title, 19, INK, True).pack(fill="x", pady=(4, 12))

    def welcome(self):
        self.screen("01    /    IMPORT", "Analyser une nuit")
        label(
            self.panel,
            "Choisissez un enregistrement EDF continu ou testez le parcours avec dix minutes de signaux synthétiques.",
            11,
            GRAY,
            wraplength=540,
        ).pack(fill="x")
        wave = tk.Canvas(self.panel, height=100, bg="#e7f6f2", highlightthickness=0)
        wave.pack(fill="x", pady=20)

        def paint(event):
            import math

            points = [
                (
                    x,
                    50
                    + math.sin(x * 0.09) * 9
                    + math.sin(x * 0.33) * 5
                    + math.sin(x * 0.032) ** 8 * 24 * math.sin(x * 0.19),
                )
                for x in range(event.width)
            ]
            wave.delete("all")
            wave.create_line(points, width=2, fill=GREEN)

        wave.bind("<Configure>", paint)
        for n, title, desc in [
            ("01", "Contrôler les signaux", "Vérifiez les huit voies requises et les alertes."),
            ("02", "Estimer les stades", "Le calcul se déroule sur ce poste."),
            ("03", "Relire et exporter", "Inspectez chaque fenêtre et conservez vos corrections à part."),
        ]:
            label(self.panel, n + "    " + title, 12, INK, True).pack(fill="x", pady=(8, 0))
            label(self.panel, desc, 10, GRAY, wraplength=520).pack(fill="x", padx=34, pady=(2, 6))

    def open(self, path):
        try:
            os.startfile(path)
        except OSError:
            messagebox.showerror("Ouverture", "Aucune application disponible pour ce fichier.")

    def discard(self):
        return not self.dirty or messagebox.askyesno("Relecture", "Abandonner les modifications non enregistrées ?")

    def close(self):
        if self.busy:
            messagebox.showinfo("Calcul en cours", "Attendez la fin du calcul avant de fermer.")
        elif self.discard():
            self.pool.shutdown(wait=False)
            self.root.destroy()

    def reset(self):
        if self.discard():
            self.source = self.config = self.review = self.folder = None
            self.dirty = False
            self.origin.config(text="Aucun fichier")
            self.profile_text.config(text="Profil standard")
            self.status.config(text="Prêt")
            self.welcome()

    def choose(self):
        path = filedialog.askopenfilename(filetypes=[("Enregistrement EDF", "*.edf")])
        if path and self.discard():
            self.start(Path(path), self.config)

    def profile(self):
        path = filedialog.askopenfilename(filetypes=[("Profil JSON", "*.json")])
        if path and self.discard():
            self.start(self.source, Path(path)) if self.source else self.set_profile(Path(path))

    def set_profile(self, config):
        self.config = config
        self.profile_text.config(text="Profil personnalisé" if config else "Profil standard")

    def demo(self):
        if self.discard():
            self.start(None, None)

    def start(self, path, config):
        self.dirty = False
        self.review = self.folder = None
        self.source = path
        self.set_profile(config)
        self.origin.config(text="EDF local" if path else "Démo synthétique")
        self.work("check", "Contrôle des voies", self.checked, path, config)

    def warmed(self):
        if not self.warming.done():
            self.root.after(200, self.warmed)
        elif self.busy:
            return
        elif self.warming.exception() is not None:
            self.status.config(text="Initialisation impossible : modèles ou dépendances", fg=AMBER)
        else:
            self.status.config(text="Prêt", fg=GREEN)

    def work(self, operation, title, done, *args):
        self.busy = True
        for b in self.buttons:
            b.config(state="disabled")
        self.screen("TRAITEMENT LOCAL", title + "…")
        label(self.panel, "Vous pouvez laisser cette fenêtre ouverte pendant le calcul.", 10, GRAY).pack(fill="x")
        self.status.config(text="En cours" if self.warming.done() else "Initialisation, puis calcul", fg=GREEN)
        self.progress.pack(side="right", padx=10)
        self.progress.start()
        future = self.pool.submit(job, operation, *args)

        def poll():
            if not future.done():
                self.root.after(100, poll)
                return
            self.progress.stop()
            self.progress.pack_forget()
            self.busy = False
            for b in self.buttons:
                b.config(state="normal")
            self.status.config(text="Terminé")
            try:
                result = future.result()
            except Exception as exc:
                from src.centre_session import UserError

                self.status.config(text="Interrompu")
                self.screen("VÉRIFICATION", "Traitement interrompu")
                msg = (
                    str(exc) if isinstance(exc, UserError) else "Vérifiez le fichier, les modèles et les droits locaux."
                )
                label(self.panel, msg, 11, AMBER, wraplength=490).pack(fill="x")
                return
            done(result)

        self.root.after(100, poll)

    def checked(self, review):
        self.review = review
        qc = review.qc
        self.screen("02    /    CONTRÔLE", "Signaux à vérifier" if review.problems else "Contrôle terminé")
        label(
            self.panel,
            f"{clock(qc['duration_s'])}     •     {len(qc['channels'])} voies"
            f"     •     {int(qc['duration_s'] // 30)} fenêtres complètes",
            11,
            GRAY,
        ).pack(fill="x")
        if review.problems:
            label(self.panel, "\n".join(review.problems[:2]), 10, AMBER, True, wraplength=490).pack(fill="x", pady=8)
        else:
            if review.warnings:
                text = "Avertissements à confirmer • " + ", ".join(review.warnings)
                label(self.panel, text, 10, AMBER, True, wraplength=490).pack(fill="x", pady=8)
            actions = tk.Frame(self.panel, bg=WHITE)
            actions.pack(side="bottom", fill="x")
            button(actions, "Analyser avec PhysioNet", self.run, True).pack(side="left")
            if review.source is not None:
                button(actions, "Avec une sonde locale…", self.choose_probe).pack(side="right")
        box = tk.Frame(self.panel, bg=WHITE)
        box.pack(expand=True, fill="both", pady=14)
        table = ttk.Treeview(box, columns=("n", "name", "hz", "unit", "flags"), show="headings", height=6)
        scroll = ttk.Scrollbar(box, command=table.yview)
        scroll.pack(side="right", fill="y")
        table.configure(yscrollcommand=scroll.set)
        for key, title, width in zip(
            table["columns"], ["N°", "Voie", "Hz", "Unité", "Contrôle"], [40, 126, 60, 62, 220], strict=True
        ):
            table.heading(key, text=title)
            table.column(key, width=width, minwidth=30, stretch=key == "flags")
        table.pack(fill="both", expand=True)
        table.tag_configure("alert", foreground=AMBER)
        for row in qc["channels"]:
            flags = ", ".join(row["flags"]).replace("_", " ")
            table.insert(
                "",
                "end",
                values=(
                    row["index"],
                    row["channel"] or "Autre",
                    f"{row['hz']:g}",
                    row["unit"] or "—",
                    flags or "Sans alerte",
                ),
                tags=("alert",) if flags else (),
            )

        def details(event):
            if table.selection():
                messagebox.showinfo("Détail du contrôle", table.item(table.selection()[0], "values")[-1])

        table.bind("<Double-1>", details)

    def adaptation(self):
        if not self.discard():
            return
        path = filedialog.askopenfilename(title="Manifeste des nuits annotées", filetypes=[("Manifeste CSV", "*.csv")])
        if path:
            self.dirty = False
            self.source = self.review = self.folder = None
            self.origin.config(text="Adaptation locale")
            self.work("preflight", "Contrôle du lot", self.batch_ready, Path(path), self.config)

    def batch_ready(self, batch):
        from src.centre_adaptation import counts, warned

        self.screen("ADAPTATION    /    CONTRÔLE", "Vérifier la répartition")
        for key, title in [("train", "Apprentissage"), ("test", "Évaluation")]:
            stats = counts([n for n in batch[0] if n.split == key])
            label(self.panel, title, 12, INK, True).pack(fill="x", pady=(14, 4))
            label(
                self.panel,
                f"{stats['patients']} patients  •  {stats['nights']} nuits  •  {stats['epochs']} fenêtres",
                11,
                GRAY,
            ).pack(fill="x")
        notes = warned(batch[0])
        if notes:
            text = "Avertissements à confirmer\n" + "\n".join(notes[:6]) + ("\n…" if len(notes) > 6 else "")
            label(self.panel, text, 10, AMBER, True, wraplength=490).pack(fill="x", pady=(18, 0))
        label(
            self.panel,
            "Vérifiez les autorisations, les références et le protocole du centre avant le calcul.",
            10,
            AMBER,
            wraplength=490,
        ).pack(fill="x", pady=24)

        def train():
            question = "Avez-vous vérifié ces nuits ?\n\n• " + "\n• ".join(notes)
            if not notes or messagebox.askyesno("Avertissements du contrôle", question):
                self.work("adapt", "Adaptation et comparaison", self.compared, batch, bool(notes))

        button(self.panel, "Entraîner et comparer", train, True).pack(anchor="w")

    def compared(self, result):
        self.folder, report = result
        self.screen("ADAPTATION    /    RÉSULTATS", "Accord avec les annotations")
        label(
            self.panel,
            f"Évaluation descriptive sur {report['test']['patients']} patients et {report['test']['epochs']} fenêtres.",
            11,
            GRAY,
        ).pack(fill="x")
        for key, title in [("reference", "PhysioNet 2018"), ("centre", "Centre")]:
            values = report[key]
            k = values["kappa"]
            score = "non estimable" if k is None else f"{k:.3f}"
            label(self.panel, title, 12, INK, True).pack(fill="x", pady=(16, 3))
            label(self.panel, f"Kappa   {score}      •      Accord   {values['agreement']:.1%}", 11, GREEN).pack(
                fill="x"
            )
        label(
            self.panel,
            "Pour une nouvelle nuit, choisissez centre.npz après le contrôle EDF.",
            10,
            GRAY,
            wraplength=480,
        ).pack(fill="x", pady=22)
        button(self.panel, "Ouvrir le dossier du modèle", lambda: self.open(self.folder), True).pack(anchor="w")

    def sessions(self):
        """Reprend une session publiée : ses prédictions et la dernière relecture enregistrée."""
        from src.centre_session import UserError, load_session, sessions_folder

        path = filedialog.askdirectory(title="Session à reprendre", initialdir=sessions_folder(), mustexist=True)
        if not path or not self.discard():
            return
        try:
            original, edited, demo = load_session(Path(path))
        except UserError as exc:
            messagebox.showerror("Session", str(exc))
            return
        self.review = None
        self.origin.config(text="Session reprise")
        self.results((Path(path), original), edited, demo)

    def choose_probe(self):
        path = filedialog.askopenfilename(title="Sonde du centre", filetypes=[("Sonde locale", "*.npz")])
        if path:
            self.run(Path(path))

    def run(self, local=None):
        warnings = self.review.warnings
        question = "Avez-vous vérifié ces points sur les signaux ?\n\n• " + "\n• ".join(warnings)
        if not warnings or messagebox.askyesno("Avertissements du contrôle", question):
            self.work("analyze", "Estimation des stades", self.results, self.review, bool(warnings), local)

    def results(self, result, edited=None, demo=None):
        from src.centre_session import STAGES

        self.folder, self.original = result
        self.demo = self.review.source is None if demo is None else demo
        self.edited = list(edited or self.original)
        self.saved = self.edited.copy()
        self.dirty = False
        self.index = 0
        from src.centre_session import session_summary

        self.screen("03    /    RELECTURE", "Hypnogramme")
        label(
            self.panel,
            "Cliquez sur une fenêtre pour la relire. Le PDF conserve les prédictions initiales.",
            10,
            GRAY,
            wraplength=500,
        ).pack(fill="x")
        for i, line in enumerate(session_summary(self.folder)):
            label(self.panel, line, 9, INK if i == 1 else GRAY, i == 1, wraplength=560).pack(fill="x")
        actions = tk.Frame(self.panel, bg=WHITE)
        actions.pack(side="bottom", fill="x", pady=6)
        for text, cmd, primary in [
            ("Ouvrir le PDF", lambda: self.open(self.folder / "rapport.pdf"), False),
            ("Dossier", lambda: self.open(self.folder), False),
            ("Enregistrer la relecture", self.save, True),
        ]:
            button(actions, text, cmd, primary).pack(side="left", padx=(0, 8))
        edit = tk.Frame(self.panel, bg=WHITE)
        edit.pack(side="bottom", fill="x", pady=8)
        self.stage = ttk.Combobox(edit, values=STAGES, state="readonly", width=9, font=("Segoe UI", 11))
        for sign, delta in [("←", -1), ("→", 1)]:
            button(edit, sign, lambda d=delta: self.select(self.index + d)).pack(side="left", padx=(0, 6))
        self.stage.pack(side="left", padx=8)
        self.stage.bind("<<ComboboxSelected>>", lambda e: self.change(self.stage.get()))
        button(edit, "Rétablir", lambda: self.change(self.original[self.index])).pack(side="left")
        self.info = label(self.panel, "", 10, INK, True)
        self.info.pack(side="bottom", fill="x")
        self.chart = tk.Canvas(self.panel, bg=WHITE, height=170, highlightthickness=0)
        self.chart.pack(fill="both", expand=True, pady=10)
        self.chart.bind("<Configure>", lambda e: self.select(self.index))
        self.chart.bind(
            "<Button-1>",
            lambda e: self.select(int((e.x - 55) * len(self.edited) / max(1, self.chart.winfo_width() - 70))),
        )
        self.select(0)

    def select(self, index):
        n = len(self.edited)
        i = self.index = max(0, min(index, n - 1))
        self.stage.set(self.edited[i])
        changes = sum(a != b for a, b in zip(self.original, self.edited, strict=True))
        self.info.config(
            text=f"{clock(i * 30)} – {clock(i * 30 + 30)}     •     OSF   {self.original[i]}"
            f"     •     {changes} modification(s)"
        )
        c = self.chart
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 100 or h < 70:
            return
        dx = (w - 70) / n
        levels = {s: 14 + j * (h - 54) / 4 for j, s in enumerate(("Éveil", "REM", "N1", "N2", "N3"))}
        for name, y in levels.items():
            c.create_text(0, y, text=name, anchor="w", fill=GRAY)
            c.create_line(55, y, w - 15, y, fill="#dae5eb")
        c.create_rectangle(55 + i * dx, 0, 55 + (i + 1) * dx, h - 25, fill=MINT, outline=GREEN)
        coords = []
        for j, s in enumerate(self.edited):
            coords.extend((55 + j * dx, levels[s], 55 + (j + 1) * dx, levels[s]))
            if s != self.original[j]:
                c.create_oval(53 + (j + 0.5) * dx, h - 26, 57 + (j + 0.5) * dx, h - 22, fill=AMBER, outline="")
        c.create_line(coords, width=2, fill=GREEN)
        c.create_text(55, h - 9, text="00:00:00", anchor="w", fill=GRAY)
        c.create_text(w - 15, h - 9, text=clock(n * 30), anchor="e", fill=GRAY)

    def change(self, value):
        self.edited[self.index] = value
        self.dirty = self.edited != self.saved
        self.status.config(text="Non enregistré" if self.dirty else "À jour")
        self.select(self.index)

    def save(self):
        try:
            job("save_review", self.folder, self.original, self.edited, self.demo)
        except OSError:
            messagebox.showerror("Relecture", "Écriture impossible. Vérifiez le dossier de sortie.")
            return
        self.saved = self.edited.copy()
        self.dirty = False
        self.status.config(text="CSV enregistré")


def main():
    window = tk.Tk()
    Desktop(window)
    window.mainloop()


if __name__ == "__main__":
    main()
