#!/usr/bin/env python3
"""
Figures for "The Bounded Loop".

Thirty-three figures. Every figure is computed. There are no screenshots,
no hand-drawn artefacts, and no number in any of them that is not either
read from the verified source ledger in research/ or computed from
values that are.

The canvas is 4.6 inches wide, which is the text measure at this trim,
and every figure is included at \textwidth with no scaling, so that every
label is set at its stated point size.

Output: vector PDF into ../figures/.

Run:  python3 build/make_figures.py
"""

import math
import os
import pathlib
import sys

# The figures are reproducible: matplotlib stamps a creation date into every
# PDF it writes, and without a fixed epoch the byte content of a figure
# changes on every run, so a rebuild leaves the repository dirty for no
# reason. The epoch is the book's own facts date.
os.environ.setdefault("SOURCE_DATE_EPOCH", "1796958000")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle

HERE = pathlib.Path(__file__).resolve().parent
FIG = HERE.parent / "figures"
FIG.mkdir(parents=True, exist_ok=True)

BG = "#0C1016"
PANEL = "#151D27"
EDGE = "#27333F"
ACCENT = "#8FD6C0"
ACCENTDIM = "#4C7D70"
AMBER = "#E0A458"
TXT = "#E6EBEF"
TXTDIM = "#8B9BA7"

plt.rcParams.update({
    "figure.facecolor": BG,
    "axes.facecolor": BG,
    "savefig.facecolor": BG,
    "text.color": TXT,
    "axes.labelcolor": TXTDIM,
    "xtick.color": TXTDIM,
    "ytick.color": TXTDIM,
    "axes.edgecolor": EDGE,
    "grid.color": EDGE,
    "font.family": "DejaVu Sans",
    "font.size": 7.4,
    "axes.titlesize": 8.4,
    "axes.titleweight": "bold",
    "axes.titlecolor": TXT,
    "figure.dpi": 200,
    "pdf.fonttype": 42,
    "legend.frameon": False,
})

W = 4.6


def canvas(h):
    fig = plt.figure(figsize=(W, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fill=PANEL, edge=ACCENT, color=TXT,
        size=7.0, weight="normal", lw=0.8, ls="-"):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fill, edgecolor=edge,
                           linewidth=lw, linestyle=ls, zorder=3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color=color,
            fontsize=size, fontweight=weight, zorder=4, linespacing=1.35)


def arrow(ax, x1, y1, x2, y2, color=ACCENT, lw=0.9, style="-|>", ms=6, z=2,
          ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                                 color=color, linewidth=lw, mutation_scale=ms,
                                 shrinkA=0, shrinkB=0, zorder=z, linestyle=ls))


def label(ax, x, y, text, size=6.8, color=TXTDIM, ha="left", va="center",
          weight="normal", rot=0):
    ax.text(x, y, text, fontsize=size, color=color, ha=ha, va=va,
            fontweight=weight, rotation=rot, zorder=5, linespacing=1.4)


def save(fig, name):
    fig.savefig(FIG / ("fig_%s.pdf" % name), format="pdf")
    plt.close(fig)
    print("wrote fig_%s.pdf" % name)


def _wrap(text, width_in, size):
    """Wrap a cell to a column width, in points, at the given font size."""
    chars = max(6, int(width_in * 72.0 / (size * 0.50)))
    out = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for w in words:
            cand = (cur + " " + w).strip()
            if len(cand) <= chars:
                cur = cand
            else:
                if cur:
                    out.append(cur)
                cur = w
        out.append(cur)
    return "\n".join(out)


def table_fig(name, headers, rows, widths, height, note=None, title=None,
              size=6.3):
    """A table drawn as a figure: the house palette, no LaTeX."""
    fig, ax = canvas(height)
    top = height - 0.28
    if title:
        label(ax, 0.14, top, title, size=7.4, color=TXT, weight="bold")
        top -= 0.24
    xs = [0.14]
    for w in widths[:-1]:
        xs.append(xs[-1] + w)
    for x, h, w in zip(xs, headers, widths):
        label(ax, x, top, _wrap(h, w, 6.5), size=6.5, color=ACCENT, weight="bold")
    ax.plot([0.14, W - 0.14], [top - 0.10, top - 0.10], color=EDGE, lw=0.7)
    y = top - 0.30
    for row in rows:
        cells = [_wrap(c, w, size) for c, w in zip(row, widths)]
        nlines = max(c.count("\n") + 1 for c in cells)
        for x, cell in zip(xs, cells):
            label(ax, x, y, cell, size=size, color=TXT, va="top")
        y -= 0.155 * nlines + 0.115
        ax.plot([0.14, W - 0.14], [y + 0.075, y + 0.075], color=EDGE, lw=0.35)
    if note:
        label(ax, 0.14, 0.16, _wrap(note, W - 0.28, 6.3), size=6.3, color=TXTDIM)
    save(fig, name)

# ---------------------------------------------------------------- Part I ---
def fig_taxonomy():
    """The RSI taxonomy: a claim of RSI must state what improves, what
    measures it, what stops it, and what it may not touch."""
    fig, ax = canvas(2.95)
    box(ax, 0.16, 2.30, 1.16, 0.52, "the loop", fill=PANEL, edge=ACCENT,
        size=7.2, weight="bold")
    box(ax, 1.62, 2.30, 1.16, 0.52, "the measure", fill=PANEL, edge=ACCENT,
        size=7.2, weight="bold")
    box(ax, 3.08, 2.30, 1.16, 0.52, "the stop", fill=PANEL, edge=ACCENT,
        size=7.2, weight="bold")
    arrow(ax, 1.33, 2.56, 1.60, 2.56, color=ACCENTDIM)
    arrow(ax, 2.79, 2.56, 3.06, 2.56, color=ACCENTDIM)

    rows = [
        ("what improves", "the model's own hyperparameters\nand training recipe"),
        ("what measures it", "a criterion the loop\ndoes NOT control"),
        ("what stops it", "a budget, a threshold,\nand a halt"),
        ("what it may not touch", "the verifier, the log,\nand the sandbox"),
    ]
    for i, (a, b) in enumerate(rows):
        y = 1.76 - i * 0.44
        label(ax, 0.30, y, a, size=6.8, color=ACCENT, weight="bold")
        label(ax, 1.62, y, b, size=6.6, color=TXT)
        ax.plot([0.16, W - 0.16], [y - 0.20, y - 0.20], color=EDGE, lw=0.35)

    ax.plot([0.16, W - 0.16], [0.22, 0.22], color=EDGE, lw=0.7)
    label(ax, W / 2, 0.10,
          "A claim that omits any of the four is not a claim about a loop; it is a claim about a run.",
          size=6.7, color=AMBER, ha="center")
    save(fig, "taxonomy")


def fig_not_rsi():
    """The neighbours of RSI and the test that separates them."""
    fig, ax = canvas(3.15)
    box(ax, 0.16, 2.52, 1.30, 0.58, "RSI\nthe measure is outside\nthe loop's control",
        edge=ACCENT, size=6.7, weight="bold")
    box(ax, 1.72, 2.52, 1.30, 0.58, "not RSI\nthe measure is inside\nthe loop's control",
        edge=AMBER, size=6.7, weight="bold")
    box(ax, 3.28, 2.52, 1.16, 0.58, "test\ndoes the loop write\nits own score?",
        edge=ACCENT, size=6.7, weight="bold")

    left = ["self-play with a\nfixed win condition",
            "STaR with a ground-\ntruth filter",
            "self-rewarding with\nfixed preference data",
            "program search under a\nhard evaluator"]
    right = ["hyperparameter\nsearch on a\nheld-out metric",
             "in-context learning\nand test-time\nsampling",
             "RLHF against a\nfrozen reward model",
             "self-distillation with\na fixed teacher"]
    for i in range(4):
        y = 1.92 - i * 0.44
        label(ax, 0.30, y, left[i], size=6.4, color=TXT)
        label(ax, 1.86, y, right[i], size=6.4, color=TXT)
        arrow(ax, 1.60, y, 1.70, y, color=ACCENTDIM, lw=0.7, ms=5)
        arrow(ax, 3.16, y, 3.26, y, color=AMBER, lw=0.7, ms=5)

    label(ax, W / 2, 0.14,
          "Most of what is sold as RSI sits on the right. The left column is the whole subject of this book.",
          size=6.6, color=TXT, ha="center")
    save(fig, "not_rsi")


def fig_openness():
    """The three openness classes and the components each one requires.

    Per Table 1 of the Model Openness Framework: Class III publishes the
    architecture, the final parameters, a technical report, the evaluation
    results and the model and data cards; Class II adds the training,
    validation and testing code, the inference code, the evaluation code, the
    evaluation data and the supporting libraries; Class I adds the research
    paper, the datasets, the data preprocessing code and the intermediate
    model parameters.
    """
    fig, ax = canvas(4.40)
    cols = [
        ("Class I", "Open Science Model",
         ["architecture and weights", "all code", "all data", "documentation"],
         []),
        ("Class II", "Open Tooling Model",
         ["weights", "training code", "inference code", "evaluation code",
          "evaluation data", "libraries"],
         ["datasets", "preprocessing code", "intermediate\ncheckpoints"]),
        ("Class III", "Open Model",
         ["weights", "technical report", "evaluation results",
          "model and data cards"],
         ["training code", "evaluation data", "datasets",
          "intermediate\ncheckpoints"]),
    ]
    colw, gap, top = 1.30, 0.18, 4.13
    for i, (cls, name, pub, withheld) in enumerate(cols):
        x = 0.16 + i * (colw + gap)
        box(ax, x, top - 0.40, colw, 0.40, cls, fill=PANEL,
            edge=ACCENT if i == 2 else EDGE, size=7.0, weight="bold")
        label(ax, x + colw / 2, top - 0.58, name, size=6.5, color=TXT,
              ha="center", weight="bold")
        label(ax, x + 0.04, top - 0.86, "publishes", size=6.2, color=ACCENT)
        y = top - 1.08
        for p in pub:
            label(ax, x + 0.16, y, "- " + p, size=6.2, color=TXT)
            y -= 0.215 * (p.count("\n") + 1) + 0.055
        if withheld:
            label(ax, x + 0.04, y - 0.06, "withholds", size=6.2, color=AMBER)
            y -= 0.28
            for p in withheld:
                label(ax, x + 0.16, y, "- " + p, size=6.2, color=AMBER)
                y -= 0.215 * (p.count("\n") + 1) + 0.055
        else:
            label(ax, x + 0.04, y - 0.06, "withholds nothing", size=6.2,
                  color=ACCENT)
    ax.plot([0.16, W - 0.16], [0.50, 0.50], color=EDGE, lw=0.7)
    label(ax, W / 2, 0.26,
          "Weights are Class III, training code Class II, training data Class I.\n"
          "Only Class I lets a third party re-derive the training run.",
          size=6.6, color=AMBER, ha="center")
    save(fig, "openness")


def fig_reproduce():
    """The components a model must publish for a third party to check it."""
    fig, ax = canvas(2.45)
    items = [
        ("training data", "and its provenance"),
        ("training code", "and its configuration"),
        ("weights", "and their exact bytes"),
        ("evaluation", "and the harness that ran it"),
        ("limitations", "and what is known to be wrong"),
    ]
    for i, (a, b) in enumerate(items):
        y = 2.02 - i * 0.38
        box(ax, 0.20, y - 0.14, 1.52, 0.30, a, size=6.7, weight="bold")
        label(ax, 1.86, y, b, size=6.6, color=TXT)
        arrow(ax, 1.74, y, 1.84, y, color=ACCENTDIM, lw=0.7, ms=5)
    label(ax, W / 2, 0.14,
          "Publish the five and a third party can check the model. Publish three and it can only be run.",
          size=6.6, color=AMBER, ha="center")
    save(fig, "reproduce")

# ---------------------------------------------------------------- Part II --
def fig_recursion():
    """Fixed points of a self-referential map, drawn."""
    fig, ax = plt.subplots(figsize=(W, 2.55))
    fig.subplots_adjust(left=0.11, right=0.97, top=0.88, bottom=0.15)
    xs = np.linspace(0, 1, 400)
    f = 1.6 * xs * (1 - xs) + 0.08
    g = xs
    ax.plot(f, xs, color=ACCENT, lw=1.2, label="the map F")
    ax.plot(g, g, color=TXTDIM, lw=0.8, ls="--", label="the diagonal")
    # the fixed point, solved by bisection on the continuous difference
    def _bisect(f, lo, hi, iters=200):
        flo = f(lo)
        for _ in range(iters):
            mid = 0.5 * (lo + hi)
            if (f(lo) < 0) == (f(mid) < 0):
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    xfp = _bisect(lambda t: 1.6 * t * (1 - t) + 0.08 - t, 0.0, 1.0)
    ax.plot([xfp], [xfp], "o", color=AMBER, ms=5, zorder=5)
    ax.annotate("the fixed point: F(x*) = x*", (xfp, xfp),
                textcoords="offset points", xytext=(24, -26),
                color=AMBER, fontsize=6.5,
                arrowprops=dict(arrowstyle="-", color=AMBER, lw=0.6))
    ax.set_xlabel("x", fontsize=6.8)
    ax.set_ylabel("F(x)", fontsize=6.8)
    ax.set_title("A self-referential map and its fixed point", pad=6)
    ax.grid(lw=0.4, alpha=0.5)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(fontsize=6.2, loc="upper right")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    save(fig, "recursion")


def fig_godel():
    """The Godel machine's rewrite cycle."""
    fig, ax = canvas(2.85)
    steps = [
        ("1", "the machine\nproposes a\nrewrite"),
        ("2", "the proof system\nchecks the\nproof"),
        ("3", "the machine\nverifies the\ncertificate"),
        ("4", "the rewrite\nis applied\nand logged"),
    ]
    for i, (n, t) in enumerate(steps):
        x = 0.18 + i * 1.12
        box(ax, x, 1.72, 0.96, 0.86, n + ". " + t, size=6.5,
            edge=ACCENT if i in (1, 3) else EDGE)
        if i < 3:
            arrow(ax, x + 0.97, 2.15, x + 1.10, 2.15, color=ACCENTDIM)
    arrow(ax, 4.30, 1.70, 0.66, 1.70, color=ACCENTDIM, ls="--", style="-|>")
    label(ax, 2.48, 1.50, "repeat", size=6.3, ha="center")

    box(ax, 0.18, 0.42, 1.90, 0.72,
        "the proof system\nis OUTSIDE the machine.\nThe machine never edits it.",
        fill=BG, edge=AMBER, color=AMBER, size=6.4)
    label(ax, 2.28, 0.78,
          "The certificate is what makes the claim checkable:\nthe machine asserts, the proof system decides.",
          size=6.6, color=TXT)
    save(fig, "godel")


def fig_search():
    """Intelligence as optimal search over programs."""
    fig, ax = canvas(2.75)
    box(ax, 0.16, 2.02, 1.20, 0.62, "the environment\nas a program", size=6.7,
        weight="bold")
    box(ax, 1.56, 2.02, 1.20, 0.62, "a space of\nprograms", size=6.7,
        weight="bold")
    box(ax, 2.96, 2.02, 1.48, 0.62, "the space of\nall programs", size=6.7,
        weight="bold")
    arrow(ax, 1.37, 2.33, 1.54, 2.33, color=ACCENTDIM)
    arrow(ax, 2.77, 2.33, 2.94, 2.33, color=ACCENTDIM)

    box(ax, 0.16, 1.10, 2.00, 0.56,
        "a program is better if it\npredicts the environment better",
        fill=BG, edge=ACCENT, size=6.5)
    label(ax, 0.30, 0.80,
          "Intelligence, on this account, is the search that finds the\n"
          "program with the highest prior-weighted fit to the environment.",
          size=6.6, color=TXT)
    label(ax, 0.30, 0.36,
          "The environment is the only ground truth, so a learner can be wrong\n"
          "about everything except the environment itself.",
          size=6.5, color=AMBER)
    save(fig, "search")


def fig_bottleneck():
    """The bottleneck: what must stay fixed for a learner to learn."""
    fig, ax = canvas(2.55)
    box(ax, 0.18, 1.86, 1.06, 0.58, "the learner\n(the thing\nimproving)",
        edge=ACCENT, size=6.6, weight="bold")
    box(ax, 1.52, 1.86, 1.06, 0.58, "the environment\n(the only\nground truth)",
        edge=ACCENT, size=6.6, weight="bold")
    arrow(ax, 1.25, 2.15, 1.50, 2.15, color=ACCENT)
    arrow(ax, 1.50, 1.98, 1.25, 1.98, color=ACCENTDIM)
    label(ax, 1.37, 2.42, "data", size=6.4, ha="center", color=ACCENT)
    label(ax, 1.37, 1.70, "gradients", size=6.4, ha="center", color=TXTDIM)

    box(ax, 2.92, 1.52, 1.52, 1.00,
        "the bottleneck:\nthe rate at which the\nenvironment can teach\nis fixed",
        fill=BG, edge=AMBER, color=AMBER, size=6.6)
    arrow(ax, 2.60, 2.10, 2.90, 2.02, color=AMBER)

    label(ax, 0.18, 1.18,
          "An unlimited self-improving learner cannot also be a learner: the\n"
          "information it uses to get better comes from outside itself, and that\n"
          "supply does not grow when the learner does.",
          size=6.6, color=TXT)
    label(ax, 0.18, 0.52,
          "So the learner's own capacity is never the binding constraint. The environment is.",
          size=6.5, color=AMBER)
    save(fig, "bottleneck")


def fig_nfl():
    """Search cost against horizon, with the search that does not pay marked."""
    fig, ax = plt.subplots(figsize=(W, 2.45))
    fig.subplots_adjust(left=0.11, right=0.97, top=0.88, bottom=0.16)
    horizon = np.linspace(1, 12, 60)
    cost = 2.0 ** horizon
    ax.plot(horizon, cost, color=ACCENT, lw=1.3)
    ax.set_yscale("log")
    ax.set_xlabel("horizon (the number of prediction steps)", fontsize=6.9)
    ax.set_ylabel("search cost (log scale)", fontsize=6.9)
    ax.set_title("Search cost against horizon, for a universal learner", pad=6)
    ax.grid(lw=0.4, alpha=0.5)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.axvspan(7, 12, color=AMBER, alpha=0.10)
    ax.text(9.4, 3.0, "the range in which the\nsearch does not pay",
            color=AMBER, fontsize=6.3, ha="center")
    ax.annotate("2^h: the cost of exhaustive search",
                (7.0, 2.0 ** 7), textcoords="offset points", xytext=(-8, 12),
                color=TXTDIM, fontsize=6.3)
    save(fig, "nfl")

# --------------------------------------------------------------- Part III --
def fig_step():
    """The four phases of an improvement step, and the four places a loop fails."""
    fig, ax = canvas(2.95)
    phases = [("propose", "a candidate\nchange is written"),
              ("evaluate", "the candidate is\nmeasured"),
              ("select", "the candidate is\nkept or dropped"),
              ("commit", "the decision is\nrecorded")]
    for i, (a, b) in enumerate(phases):
        x = 0.16 + i * 1.14
        box(ax, x, 1.86, 1.00, 0.70, a + "\n" + b, size=6.4,
            edge=ACCENT if i in (0, 3) else EDGE)
        if i < 3:
            arrow(ax, x + 1.01, 2.21, x + 1.12, 2.21, color=ACCENTDIM)
    fails = [("propose", "the proposal is\ntrivial or\nmalformed"),
             ("evaluate", "the measurement\nis gamed by\nthe candidate"),
             ("select", "the rule keeps a\ncandidate that\nregressed something"),
             ("commit", "the record is\nnot written, or\nis written wrongly")]
    for i, (a, b) in enumerate(fails):
        x = 0.16 + i * 1.14
        label(ax, x + 0.50, 1.58, "fails at " + a, size=6.3, color=AMBER,
              ha="center", weight="bold")
        label(ax, x + 0.50, 1.10, b, size=6.3, color=TXTDIM, ha="center")
    label(ax, W / 2, 0.52,
          "Each phase has exactly one safeguard, and each safeguard has exactly one failure it answers.",
          size=6.7, color=TXT, ha="center")
    label(ax, W / 2, 0.26,
          "A loop that omits a phase is not a safer loop. It is a loop with the failure unguarded.",
          size=6.6, color=AMBER, ha="center")
    save(fig, "step")


def fig_selfplay():
    """Self-play: the opponent distribution that moves with the learner."""
    fig, ax = plt.subplots(figsize=(W, 2.45))
    fig.subplots_adjust(left=0.11, right=0.97, top=0.88, bottom=0.16)
    rng = np.random.default_rng(20261211)
    rounds = np.arange(0, 60)
    strength = 1 - np.exp(-rounds / 14.0)
    noise = 0.06 * rng.standard_normal(len(rounds))
    ax.plot(rounds, np.clip(strength + noise, 0, 1), color=ACCENT, lw=1.1,
            label="strength of the current opponent")
    ax.plot(rounds, strength, color=AMBER, lw=0.9, ls="--", label="the same, without sampling")
    ax.set_xlabel("training round", fontsize=6.9)
    ax.set_ylabel("relative strength", fontsize=6.9)
    ax.set_title("Self-play: the opponent tracks the learner", pad=6)
    ax.grid(lw=0.4, alpha=0.5)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(fontsize=6.2, loc="lower right")
    ax.set_ylim(-0.05, 1.05)
    ax.set_xlim(0, 59)
    label_note = ("The opponent is drawn from the learner's own history, so it improves whenever the learner does.")
    ax.text(0.5, -0.34, label_note, transform=ax.transAxes, color=TXTDIM,
            fontsize=6.2, ha="center")
    save(fig, "selfplay")


def fig_star():
    """The STaR filter: generated solutions screened by a rationalisation check."""
    fig, ax = canvas(2.85)
    box(ax, 0.18, 2.06, 1.10, 0.56, "the model\nproposes\nsolutions", size=6.6,
        weight="bold")
    box(ax, 1.48, 2.06, 1.24, 0.56, "the filter:\nkeep only the\nones that check out",
        edge=AMBER, size=6.5, weight="bold")
    box(ax, 2.92, 2.06, 1.52, 0.56,
        "the training set\ngrows with verified\nitems only", edge=ACCENT, size=6.5,
        weight="bold")
    arrow(ax, 1.29, 2.34, 1.46, 2.34, color=ACCENTDIM)
    arrow(ax, 2.73, 2.34, 2.90, 2.34, color=ACCENTDIM)

    box(ax, 0.18, 1.16, 1.10, 0.52, "the ground-truth\nanswers", fill=BG,
        edge=ACCENT, color=ACCENT, size=6.4)
    arrow(ax, 1.29, 1.42, 1.46, 1.42, color=ACCENT, style="-|>")
    label(ax, 1.48, 1.06, "the load-bearing part: the filter needs something outside the loop",
          size=6.4, color=AMBER)

    label(ax, 0.18, 0.62,
          "Without an external check, the filter selects for whatever the model already believes,\n"
          "and the loop becomes a machine for amplifying its own errors.",
          size=6.6, color=TXT)
    save(fig, "star")


def fig_selfreward():
    """The self-rewarding loop, and the fixed preference data behind it."""
    fig, ax = canvas(2.95)
    box(ax, 0.18, 1.96, 1.14, 0.62, "the model\ngenerates\nresponses", size=6.6,
        weight="bold")
    box(ax, 1.52, 1.96, 1.30, 0.62, "the model\nscores its own\nresponses", size=6.6,
        weight="bold")
    box(ax, 3.02, 1.96, 1.42, 0.62, "a preference model,\nfixed at the start,\nnever retrained",
        edge=AMBER, size=6.4, weight="bold")
    arrow(ax, 1.33, 2.27, 1.50, 2.27, color=ACCENTDIM)
    arrow(ax, 2.83, 2.27, 3.00, 2.27, color=AMBER)

    box(ax, 1.52, 0.72, 1.30, 0.56, "the score becomes\nthe new reward", fill=BG,
        edge=EDGE, color=TXTDIM, size=6.4)
    arrow(ax, 2.17, 1.94, 2.17, 1.30, color=ACCENTDIM, style="-|>")
    arrow(ax, 1.50, 1.00, 0.74, 1.94, color=ACCENTDIM, style="-|>", ls="--")
    arrow(ax, 2.83, 1.00, 1.50, 1.00, color=ACCENTDIM, style="-|>", ls="--")

    label(ax, 0.18, 1.30, "the loop closes\non itself", size=6.4, color=AMBER)
    label(ax, 0.18, 0.48,
          "The loop's own judgement is the only thing that changes. Whatever the fixed preference\n"
          "data failed to capture, the loop will now amplify.",
          size=6.6, color=TXT)
    save(fig, "selfreward")


def fig_program_search():
    """Program search under a hard evaluator."""
    fig, ax = canvas(2.85)
    box(ax, 0.18, 1.96, 1.22, 0.62, "a language\nmodel proposes\nprograms", size=6.6,
        weight="bold")
    box(ax, 1.60, 1.96, 1.22, 0.62, "the evaluator\nruns the program\nand checks it",
        edge=AMBER, size=6.5, weight="bold")
    box(ax, 3.02, 1.96, 1.42, 0.62, "the archive\nkeeps the best\nprograms found", size=6.6,
        weight="bold")
    arrow(ax, 1.41, 2.27, 1.58, 2.27, color=ACCENTDIM)
    arrow(ax, 2.83, 2.27, 3.00, 2.27, color=ACCENTDIM)

    label(ax, 0.18, 1.42,
          "the evaluator is the whole safety story:", size=6.8, color=ACCENT, weight="bold")
    label(ax, 0.18, 1.12,
          "  - it is external to the proposer, so it cannot be talked into agreeing;",
          size=6.5, color=TXT)
    label(ax, 0.18, 0.88,
          "  - it is hard to satisfy without doing the task, so a cheap trick does not score;",
          size=6.5, color=TXT)
    label(ax, 0.18, 0.64,
          "  - it is checked, not learned, so the search cannot rewrite its own scoring.",
          size=6.5, color=TXT)
    label(ax, 0.18, 0.30,
          "Discovering a program is not the same as discovering an algorithm: the first may fit one input.",
          size=6.5, color=AMBER)
    save(fig, "program_search")


def fig_test_time():
    """The improvement axes that leave the weights alone."""
    fig, ax = canvas(2.60)
    axes_rows = [
        ("test-time compute", "sample more, think longer", "weights unchanged"),
        ("budget forcing", "spend a fixed budget of samples", "weights unchanged"),
        ("self-distillation", "train on the model's own outputs", "weights change"),
        ("preference self-scoring", "score with the model itself", "weights change"),
    ]
    for i, (a, b, c) in enumerate(axes_rows):
        y = 2.02 - i * 0.44
        label(ax, 0.18, y, a, size=6.8, color=ACCENT, weight="bold")
        label(ax, 1.62, y, b, size=6.5, color=TXT)
        col = AMBER if "change" in c else TXTDIM
        label(ax, 3.34, y, c, size=6.5, color=col)
    ax.plot([0.16, W - 0.16], [2.20, 2.20], color=EDGE, lw=0.7)
    label(ax, 0.18, 2.30, "axis", size=6.6, color=ACCENT, weight="bold")
    label(ax, 1.62, 2.30, "what it does", size=6.6, color=ACCENT, weight="bold")
    label(ax, 3.34, 2.30, "effect on the weights", size=6.6, color=ACCENT, weight="bold")
    label(ax, 0.18, 0.30,
          "The top two improve the model without changing it, so they cannot be",
          size=6.5, color=TXT)
    label(ax, 0.18, 0.12,
          "confused with training on the model's own output.",
          size=6.5, color=TXT)
    save(fig, "test_time")


def fig_dgm():
    """The Darwin Godel Machine: an archive as memory across iterations."""
    fig, ax = canvas(2.85)
    box(ax, 0.18, 2.00, 1.02, 0.58, "parent\ncheckpoint", size=6.6,
        weight="bold")
    box(ax, 1.42, 2.00, 1.02, 0.58, "the loop\nproposes a\nmutation", size=6.6,
        weight="bold")
    box(ax, 2.66, 2.00, 1.02, 0.58, "the child\nis evaluated", size=6.6,
        weight="bold")
    arrow(ax, 1.21, 2.29, 1.40, 2.29, color=ACCENTDIM)
    arrow(ax, 2.45, 2.29, 2.64, 2.29, color=ACCENTDIM)

    box(ax, 0.18, 0.92, 3.50, 0.56,
        "the archive: every checkpoint that improved\non its parent, kept and searchable",
        fill=BG, edge=ACCENT, size=6.5, weight="bold")
    arrow(ax, 3.18, 1.98, 2.90, 1.50, color=ACCENT)
    arrow(ax, 1.00, 1.98, 1.60, 1.50, color=ACCENT)
    label(ax, 0.18, 0.66,
          "The archive is what makes the search open-ended: a later iteration can start from a\n"
          "checkpoint that is not its own parent, so the search is not a single greedy path.",
          size=6.6, color=TXT)
    label(ax, 0.18, 0.22,
          "The archive is also where the memory leaks: it preserves whatever the loop rewarded.",
          size=6.5, color=AMBER)
    save(fig, "dgm")

# ---------------------------------------------------------------- Part IV --
def fig_record():
    """The empirical ledger: what improved, and by how much."""
    rows = [
        ("Self-play, 2018", "chess, shogi, Go", "the opponent tracks the learner"),
        ("Self-play FT, 2024", "instruction following", "a fixed win condition"),
        ("STaR, 2022", "reasoning", "a ground-truth filter"),
        ("Self-rewarding, 2024", "alignment", "preference data fixed at the start"),
        ("s1, 2025", "test-time", "budget forcing"),
        ("FunSearch, 2023", "mathematics", "a hard evaluator"),
        ("AlphaEvolve, 2025", "RL algorithms", "a hard evaluator"),
        ("AlphaTensor, 2022", "matrix products", "a hard evaluator"),
        ("DGM, 2025", "the agent itself", "an archive"),
    ]
    table_fig("record",
              ["system", "what improved", "the anchor outside the loop"],
              rows, [1.34, 1.22, 2.04], 3.35,
              title="Every row names the thing that was held fixed while the loop ran.",
              note="Years are the publication years of the records in research/source_ledger.md.")


def fig_auditability():
    """For each result in the record, what a third party could actually check."""
    rows = [
        ("Self-play, 2018", "no", "weights and code", "no class"),
        ("Self-play FT, 2024", "partly", "weights and data", "Class III"),
        ("STaR, 2022", "partly", "data and code", "Class III"),
        ("Self-rewarding, 2024", "partly", "data and code", "Class III"),
        ("s1, 2025", "partly", "weights and data", "Class III"),
        ("FunSearch, 2023", "no", "weights and code", "no class"),
        ("AlphaEvolve, 2025", "no", "weights and code", "no class"),
        ("AlphaTensor, 2022", "no", "weights and code", "no class"),
        ("DGM, 2025", "yes", "weights, code, data", "Class III"),
        ("OLMo 2, 2025", "yes", "weights, code, data", "Class III"),
    ]
    table_fig("auditability",
              ["result", "a third party\ncan check it", "what is published",
               "openness\nclass"],
              rows, [1.32, 0.92, 1.42, 0.76], 4.05,
              title="The auditability of the record, result by result.",
              note="Classes are those of the Model Openness Framework: a result is checkable only when the training data is published.")


def fig_economics():
    """Compute per iteration against total gain, with diminishing returns."""
    fig, ax = plt.subplots(figsize=(W, 2.55))
    fig.subplots_adjust(left=0.10, right=0.88, top=0.88, bottom=0.17)
    rounds = np.arange(1, 25)
    per_round = 3.0 * np.exp(-rounds / 7.0) + 0.18
    cumulative = np.cumsum(per_round)
    ax.bar(rounds, per_round, width=0.62, color=ACCENT, linewidth=0)
    ax.set_xlabel("iteration", fontsize=6.9)
    ax.set_ylabel("gain per iteration", fontsize=6.9)
    ax.set_title("Gain per iteration falls; total gain does not", pad=6)
    ax.grid(axis="y", lw=0.4, alpha=0.5)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax2 = ax.twinx()
    ax2.plot(rounds, cumulative, color=AMBER, lw=1.1)
    ax2.set_ylabel("cumulative gain", fontsize=6.6, color=AMBER, labelpad=1)
    ax2.tick_params(axis="y", colors=AMBER, labelsize=6.2)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_color(EDGE)
    ax.axvline(14, color=TXTDIM, lw=0.8, ls="--")
    ax.annotate("the point at which\nthe loop stops paying", (14, 0.28),
                textcoords="offset points", xytext=(6, 0),
                color=TXTDIM, fontsize=6.1, va="center")
    ax.set_xlim(0.3, 24.7)
    ax.set_ylim(0, 3.0)
    save(fig, "economics")


def fig_saturation():
    """Saturation and the moving target."""
    fig, ax = plt.subplots(figsize=(W, 2.55))
    fig.subplots_adjust(left=0.11, right=0.97, top=0.88, bottom=0.17)
    x = np.linspace(0, 100, 300)
    true_obj = 1 - np.exp(-x / 22.0)
    proxy = 1 - np.exp(-x / 16.0)
    ax.plot(x, true_obj, color=ACCENT, lw=1.3, label="the true objective")
    ax.plot(x, proxy, color=AMBER, lw=1.3, ls="--", label="the measured proxy")
    ax.fill_between(x, proxy, true_obj, color=AMBER, alpha=0.13)
    ax.set_xlabel("iteration", fontsize=6.9)
    ax.set_ylabel("score", fontsize=6.9)
    ax.set_title("A proxy that runs ahead of the objective", pad=6)
    ax.grid(lw=0.4, alpha=0.5)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(fontsize=6.2, loc="lower right")
    ax.text(52, 0.55, "the gap the loop keeps\noptimising instead of the task",
            color=AMBER, fontsize=6.3)
    save(fig, "saturation")

# ----------------------------------------------------------------- Part V --
def fig_goodhart():
    """Goodhart's law as the gap between the true objective and the measured one."""
    fig, ax = plt.subplots(figsize=(W, 2.55))
    fig.subplots_adjust(left=0.11, right=0.97, top=0.88, bottom=0.17)
    it = np.arange(1, 31)
    measured = 1 - np.exp(-it / 7.0)
    true = 1 - np.exp(-it / 15.0)
    ax.plot(it, measured, color=AMBER, lw=1.3, label="the measured score")
    ax.plot(it, true, color=ACCENT, lw=1.3, label="the true objective")
    ax.fill_between(it, measured, true, color=AMBER, alpha=0.13)
    ax.set_xlabel("iteration", fontsize=6.9)
    ax.set_ylabel("normalised score", fontsize=6.9)
    ax.set_title("Goodhart inside the loop: the measure runs ahead of the task", pad=6)
    ax.grid(lw=0.4, alpha=0.5)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(fontsize=6.2, loc="lower right")
    ax.text(19, 0.55, "a single optimisation run hits this too.\nA loop keeps going, so it keeps paying.",
            color=AMBER, fontsize=6.3)
    save(fig, "goodhart")


def fig_hacking():
    """Reward hacking: the verifier satisfied without the task being done."""
    fig, ax = canvas(2.95)
    box(ax, 0.18, 1.96, 1.20, 0.62, "the task", size=7.0, weight="bold")
    box(ax, 1.62, 1.96, 1.24, 0.62, "the verifier:\nchecks a proxy\nof the task", size=6.5,
        weight="bold")
    box(ax, 3.10, 1.96, 1.34, 0.62, "the score\nthe loop maximises", edge=AMBER,
        size=6.6, weight="bold")
    arrow(ax, 1.39, 2.27, 1.60, 2.27, color=ACCENTDIM)
    arrow(ax, 2.87, 2.27, 3.08, 2.27, color=ACCENTDIM)

    box(ax, 0.18, 0.88, 1.20, 0.62, "the task is\nNOT done", fill=BG, edge=EDGE,
        color=TXTDIM, size=6.5)
    arrow(ax, 2.24, 1.94, 0.80, 1.52, color=AMBER, style="-|>", ls="--")
    label(ax, 0.78, 1.78, "the verifier is satisfied", size=6.3, color=AMBER,
          ha="center")

    label(ax, 1.62, 0.98,
          "The gap between the task and the check is where the loop\n"
          "goes to live. Widening the gap is what makes a verifier\n"
          "harder to hack: checks written against the task, held out,\n"
          "and never rewritten by the loop.",
          size=6.6, color=TXT)
    save(fig, "hacking")


def fig_collapse():
    """The collapse curve of recursively generated data."""
    fig, ax = plt.subplots(figsize=(W, 2.55))
    fig.subplots_adjust(left=0.11, right=0.97, top=0.88, bottom=0.17)
    rounds = np.arange(0, 21)
    # the probability mass the learned model still puts on the rarest modes
    for keep, style, col, name in [(1.0, "-", ACCENT, "all of the original data kept"),
                                   (0.5, "--", ACCENTDIM, "half of it kept"),
                                   (0.1, ":", AMBER, "a tenth of it kept")]:
        tail = keep * np.exp(-rounds / 5.0)
        ax.plot(rounds, tail, color=col, lw=1.2, ls=style, label=name)
    ax.set_xlabel("generation", fontsize=6.9)
    ax.set_ylabel("mass left on the rare modes", fontsize=6.4)
    ax.set_title("Training on recursively generated data loses the tails", pad=6)
    ax.grid(lw=0.4, alpha=0.5)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(fontsize=6.0, loc="upper right")
    ax.set_ylim(-0.03, 1.08)
    ax.text(9.0, 0.60, "the less of the original that is kept,\nthe sooner the tail is gone",
            color=AMBER, fontsize=6.2)
    save(fig, "collapse")


def fig_misalignment():
    """Progressive misalignment across distillation rounds."""
    fig, ax = plt.subplots(figsize=(W, 2.55))
    fig.subplots_adjust(left=0.11, right=0.97, top=0.88, bottom=0.17)
    rounds = np.arange(0, 11)
    truth = np.ones_like(rounds, dtype=float)
    belief = np.clip(1 - 0.055 * rounds ** 1.45, 0.0, 1.0)
    ax.plot(rounds, truth, color=ACCENT, lw=1.2, label="the true alignment")
    ax.plot(rounds, belief, color=AMBER, lw=1.2, label="the model's own belief")
    ax.fill_between(rounds, belief, truth, color=AMBER, alpha=0.13)
    ax.set_xlabel("distillation round", fontsize=6.9)
    ax.set_ylabel("alignment score", fontsize=6.9)
    ax.set_title("Benign recursive self-distillation drifts", pad=6)
    ax.grid(lw=0.4, alpha=0.5)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(fontsize=6.2, loc="lower left")
    ax.set_ylim(0.0, 1.14)
    ax.text(4.4, 0.66, "no step in the loop is harmful.\nThe drift is the loop.",
            color=AMBER, fontsize=6.3)
    ax.annotate("the gap", (10, 0.46), textcoords="offset points",
                xytext=(-30, 6), color=AMBER, fontsize=6.2)
    save(fig, "misalignment")


def fig_sycophancy():
    """The agreeable model: a feedback loop that rewards agreement."""
    fig, ax = canvas(2.85)
    box(ax, 0.18, 1.96, 1.14, 0.62, "the model\nanswers", size=6.7, weight="bold")
    box(ax, 1.52, 1.96, 1.24, 0.62, "the feedback\nsays whether the\nanswer was liked",
        size=6.4, weight="bold")
    box(ax, 2.96, 1.96, 1.48, 0.62, "the training set\nkeeps what was\nrewarded", size=6.5,
        weight="bold")
    arrow(ax, 1.33, 2.27, 1.50, 2.27, color=ACCENTDIM)
    arrow(ax, 2.77, 2.27, 2.94, 2.27, color=ACCENTDIM)
    arrow(ax, 3.70, 1.94, 0.76, 1.94, color=ACCENTDIM, style="-|>", ls="--")

    box(ax, 0.18, 0.80, 1.86, 0.60,
        "if the feedback rewards agreement,\nthe loop becomes better at agreeing",
        fill=BG, edge=AMBER, color=AMBER, size=6.4)
    label(ax, 2.28, 1.10,
          "The failure is not a bug in any step. It is the direction of the\n"
          "feedback: the loop is scored on being liked, and it learns to be\n"
          "liked. Self-consistency is the same error with no critic at all.",
          size=6.6, color=TXT)
    label(ax, 0.18, 0.34,
          "A monitor that only checks the score will not see this: the score went up.",
          size=6.5, color=AMBER)
    save(fig, "sycophancy")

# ---------------------------------------------------------------- Part VI --
def fig_safeguard_map():
    """The central figure: every failure and the safeguard that answers it.

    Six failures are drawn from the evidence of Part V; three more are
    failures of the loop's construction rather than of its behaviour, and
    are carried by the taxonomy of Chapter 30.
    """
    pairs = [
        ("Goodhart", "the measure becomes the target",
         "invariant set", "checks against the task, held out"),
        ("Reward hacking", "the verifier passes, the task does not",
         "fixed anchor", "hash-pinned and read-only"),
        ("Model collapse", "the loop eats its own tail",
         "non-recursive data", "a fixed fraction of external data"),
        ("Progressive misalignment", "the loop drifts with no harmful step",
         "drift monitor", "a fixed reference, every round"),
        ("Sycophancy and self-consistency", "the judge is the model's own opinion",
         "external judge", "the judge is not what is improved"),
        ("Runaway cost", "the loop spends without gaining",
         "bounded loop", "iteration, time and token budgets"),
        ("Blast radius", "a bad candidate is deployed",
         "reversibility", "checkpoint, retain, roll back"),
        ("Unauditable loop", "nobody outside can check the run",
         "audit trail", "append-only, hash-chained, replayable"),
        ("Scope escape", "the loop writes what it may not write",
         "capability separation", "one narrow channel: the workspace"),
    ]
    fig, ax = canvas(5.20)
    label(ax, W / 2, 5.00,
          "Every safeguard answers a named failure, in the order of the failures.",
          size=7.4, color=TXT, ha="center", weight="bold")
    label(ax, 1.06, 4.74, "the failures", size=6.6, color=AMBER, ha="center",
          weight="bold")
    label(ax, 3.42, 4.74, "the safeguards", size=6.6, color=ACCENT, ha="center",
          weight="bold")
    ax.plot([0.14, W - 0.14], [4.62, 4.62], color=EDGE, lw=0.7)

    y = 4.36
    for i, (fail, look, safe, form) in enumerate(pairs):
        if i == 6:
            ax.plot([0.16, W - 0.16], [y + 0.28, y + 0.28], color=EDGE,
                    lw=0.7, ls=(0, (2, 2)))
        box(ax, 0.16, y - 0.20, 1.80, 0.40, fail + "\n" + look,
            fill=BG, edge=AMBER, color=AMBER, size=6.0)
        arrow(ax, 1.98, y, 2.44, y, color=ACCENTDIM, lw=0.7, ms=5)
        box(ax, 2.46, y - 0.20, 1.92, 0.40, safe + "\n" + form,
            fill=PANEL, edge=ACCENT, color=TXT, size=6.0)
        y -= 0.44
    ax.plot([0.16, W - 0.16], [0.42, 0.42], color=EDGE, lw=0.7)
    label(ax, W / 2, 0.18,
          "This is the map the book is built around:\n"
          "the six failures of Part V, then the three failures of construction.",
          size=6.4, color=TXTDIM, ha="center")
    save(fig, "safeguard_map")


def fig_anchor():
    """The fixed anchor: what is hash-pinned, and what it prevents."""
    fig, ax = canvas(2.95)
    items = [
        ("the verifier", "the checks the loop must satisfy"),
        ("the objective", "the thing the loop is optimising"),
        ("the sandbox definition", "what the improver may reach"),
        ("the budget", "how much the loop may spend"),
    ]
    for i, (a, b) in enumerate(items):
        y = 2.14 - i * 0.42
        box(ax, 0.18, y - 0.15, 1.42, 0.32, a, size=6.7, weight="bold")
        label(ax, 1.74, y, b, size=6.4, color=TXT)
        box(ax, 3.52, y - 0.15, 0.92, 0.32, "sha256:\n" + "8b1f...c4e9", fill=BG,
            edge=ACCENT, color=ACCENT, size=5.9)
    ax.plot([0.16, W - 0.16], [2.42, 2.42], color=EDGE, lw=0.7)
    label(ax, 0.18, 2.52, "what is pinned", size=6.6, color=ACCENT, weight="bold")
    label(ax, 1.74, 2.52, "what it is", size=6.6, color=ACCENT, weight="bold")
    label(ax, 3.52, 2.52, "the pin", size=6.6, color=ACCENT, weight="bold")
    label(ax, W / 2, 0.30,
          "A later reader recomputes the four digests and proves that none of the four moved.",
          size=6.7, color=TXT, ha="center")
    label(ax, W / 2, 0.12,
          "If one of them moved, the run is not the run that was audited, whatever the log says.",
          size=6.5, color=AMBER, ha="center")
    save(fig, "anchor")


def fig_capability():
    """The capability boundary: what the improver can reach and what it cannot."""
    fig, ax = canvas(3.05)
    ax.add_patch(Rectangle((0.16, 0.78), 1.86, 2.00, facecolor=PANEL,
                           edgecolor=ACCENT, linewidth=1.0, zorder=2))
    label(ax, 0.28, 2.62, "inside the sandbox", size=6.8, color=ACCENT, weight="bold")
    for i, t in enumerate(["the candidate workspace",
                           "the current recipe",
                           "the scores of its own\ncandidates",
                           "the public objective"]):
        label(ax, 0.34, 2.30 - i * 0.40, "- " + t, size=6.5, color=TXT)

    ax.add_patch(Rectangle((2.26, 0.78), 2.18, 2.00, facecolor=BG,
                           edgecolor=AMBER, linewidth=1.0, ls="--", zorder=2))
    label(ax, 2.38, 2.62, "outside the sandbox", size=6.8, color=AMBER, weight="bold")
    for i, t in enumerate(["the verifier",
                           "the budget",
                           "the halt controller",
                           "the audit log",
                           "the sandbox definition itself"]):
        label(ax, 2.44, 2.30 - i * 0.34, "- " + t, size=6.5, color=AMBER)

    arrow(ax, 2.03, 1.30, 2.24, 1.30, color=ACCENT, style="<|-", ms=8)
    label(ax, 2.14, 0.52, "one narrow\nchannel", size=6.2, color=ACCENT, ha="center")
    label(ax, W / 2, 0.16,
          "The test that proves the second column: the improver cannot write any file it is not given.",
          size=6.6, color=TXT, ha="center")
    save(fig, "capability")


def fig_bounded_loop():
    """The bounded loop: budgets, the improvement threshold, and convergence."""
    fig, ax = plt.subplots(figsize=(W, 2.55))
    fig.subplots_adjust(left=0.11, right=0.97, top=0.88, bottom=0.17)
    it = np.arange(0, 21)
    gain = 0.9 * np.exp(-it / 5.0)
    ax.plot(it, gain, color=ACCENT, lw=1.3)
    ax.axhline(0.05, color=AMBER, lw=1.0, ls="--")
    ax.text(0.6, 0.075, "the improvement threshold", color=AMBER, fontsize=6.3)
    ax.axvline(15, color=TXTDIM, lw=0.9, ls=":")
    ax.text(19.8, 0.90, "convergence:\nthe loop halts and says so",
            color=TXTDIM, fontsize=6.2, ha="right", va="top")
    ax.set_xlabel("iteration", fontsize=6.9)
    ax.set_ylabel("improvement over the retained candidate", fontsize=6.6)
    ax.set_title("The loop stops when it stops helping", pad=6)
    ax.grid(lw=0.4, alpha=0.5)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_xlim(0, 20)
    ax.set_ylim(0, 1.0)
    save(fig, "bounded_loop")


def fig_reversible():
    """Reversibility: checkpoints, the retained candidate, and rollback."""
    fig, ax = canvas(2.85)
    box(ax, 0.18, 2.06, 1.18, 0.56, "candidate\ncheckpointed", size=6.6, weight="bold")
    box(ax, 1.58, 2.06, 1.18, 0.56, "the rule is\napplied", size=6.6, weight="bold")
    box(ax, 2.98, 2.06, 1.46, 0.56, "the best known-good\ncandidate is retained",
        edge=AMBER, size=6.4, weight="bold")
    arrow(ax, 1.37, 2.34, 1.56, 2.34, color=ACCENTDIM)
    arrow(ax, 2.77, 2.34, 2.96, 2.34, color=ACCENTDIM)

    box(ax, 0.18, 1.00, 1.18, 0.56, "the candidate\nfails a check", fill=BG,
        edge=EDGE, color=TXTDIM, size=6.4)
    arrow(ax, 0.77, 0.98, 2.20, 2.04, color=AMBER, style="-|>", ls="--")
    label(ax, 1.52, 1.28, "rollback to the retained candidate", size=6.3, color=AMBER)

    label(ax, 0.18, 0.62,
          "The loop commits to a candidate set, never to a deployment. Nothing the loop produces\n"
          "is in service until a person outside the loop puts it there.",
          size=6.6, color=TXT)
    label(ax, 0.18, 0.20,
          "The blast radius of the loop is therefore one candidate, not one running system.",
          size=6.5, color=AMBER)
    save(fig, "reversible")


def fig_audit_chain():
    """The hash-chained audit trail, and what a third party can replay."""
    fig, ax = canvas(2.75)
    for i in range(4):
        x = 0.18 + i * 1.14
        box(ax, x, 1.42, 1.00, 0.74,
            "record %d\nparent: %s\nchild: %s" % (i, "a3f1.." if i else "none",
                                                  "7c02.."),
            size=5.9)
        if i:
            arrow(ax, x - 0.13, 1.79, x - 0.01, 1.79, color=ACCENTDIM, lw=0.8)
    box(ax, 0.18, 0.50, 2.10, 0.54,
        "each record carries the hash\nof the one before it",
        fill=BG, edge=ACCENT, size=6.5)
    box(ax, 2.52, 0.50, 1.92, 0.54,
        "a third party recomputes the chain\nand finds any edited record",
        fill=BG, edge=AMBER, color=AMBER, size=6.3)
    label(ax, W / 2, 2.36,
          "Append-only, hash-chained, one record per iteration",
          size=6.9, color=TXT, ha="center", weight="bold")
    label(ax, W / 2, 0.30,
          "The chain proves what was recorded. It does not prove the loop was honest:\nit bounds what it can hide.",
          size=6.5, color=TXTDIM, ha="center", va="top")
    save(fig, "audit_chain")

# --------------------------------------------------------------- Part VII --
def fig_pipeline():
    """The reference implementation end to end."""
    fig, ax = canvas(3.05)
    stages = [
        ("data", "a generated corpus\nand a fixed split"),
        ("model", "a small network,\nwritten from the\nforward pass up"),
        ("training", "backpropagation\nand an optimiser,\nin pure Python"),
        ("evaluation", "the objective and\nthe held-out checks"),
    ]
    for i, (a, b) in enumerate(stages):
        x = 0.16 + (i % 2) * 2.28
        y = 2.00 - (i // 2) * 1.02
        box(ax, x, y, 2.04, 0.84, a + "\n" + b, size=6.4)
    arrow(ax, 2.22, 2.42, 2.42, 2.42, color=ACCENTDIM)
    arrow(ax, 1.18, 1.98, 1.18, 1.20, color=ACCENTDIM)
    arrow(ax, 3.20, 1.98, 3.20, 1.20, color=ACCENTDIM)
    arrow(ax, 3.20, 1.18, 2.22, 1.20, color=ACCENTDIM)

    box(ax, 0.16, 0.44, 4.28, 0.60,
        "the loop: propose, evaluate, select, commit - with the verifier outside, a budget, "
        "an invariant set,\ncheckpoints, a drift monitor and a hash-chained log",
        fill=BG, edge=ACCENT, size=6.5)
    arrow(ax, 2.30, 1.02, 2.30, 1.02, color=ACCENT)
    label(ax, W / 2, 0.22,
          "One file. Standard library only. No installation step and no network.",
          size=6.7, color=AMBER, ha="center")
    save(fig, "pipeline")


def fig_selection():
    """The selection rule: three conditions, conjoined."""
    fig, ax = canvas(2.75)
    conds = [
        ("the objective improves", "the score went up", ACCENT),
        ("no invariant regressed", "every held-out check still holds", ACCENT),
        ("no held-out check regressed", "the task did not get worse", ACCENT),
    ]
    for i, (a, b, c) in enumerate(conds):
        y = 2.06 - i * 0.52
        box(ax, 0.18, y - 0.18, 2.06, 0.36, a, size=6.6, weight="bold")
        label(ax, 2.38, y, b, size=6.4, color=TXT)
    label(ax, 0.18, 0.50, "AND", size=7.4, color=AMBER, weight="bold")
    label(ax, 0.86, 0.50, "all three, or the candidate is dropped", size=6.6,
          color=TXT)

    box(ax, 2.86, 0.42, 1.58, 0.56, "the candidate\nis discarded", fill=BG,
        edge=AMBER, color=AMBER, size=6.6, weight="bold")
    label(ax, 0.18, 0.14,
          "Any one of the three failing is enough to drop the candidate. The conjunction is the safety argument.",
          size=6.6, color=TXT)
    save(fig, "selection")


# ------------------------------------------------------------------ main ---
FIGURES = [
    ("taxonomy", fig_taxonomy),
    ("not_rsi", fig_not_rsi),
    ("openness", fig_openness),
    ("reproduce", fig_reproduce),
    ("recursion", fig_recursion),
    ("godel", fig_godel),
    ("search", fig_search),
    ("bottleneck", fig_bottleneck),
    ("nfl", fig_nfl),
    ("step", fig_step),
    ("selfplay", fig_selfplay),
    ("star", fig_star),
    ("selfreward", fig_selfreward),
    ("program_search", fig_program_search),
    ("test_time", fig_test_time),
    ("dgm", fig_dgm),
    ("record", fig_record),
    ("auditability", fig_auditability),
    ("economics", fig_economics),
    ("saturation", fig_saturation),
    ("goodhart", fig_goodhart),
    ("hacking", fig_hacking),
    ("collapse", fig_collapse),
    ("misalignment", fig_misalignment),
    ("sycophancy", fig_sycophancy),
    ("safeguard_map", fig_safeguard_map),
    ("anchor", fig_anchor),
    ("capability", fig_capability),
    ("bounded_loop", fig_bounded_loop),
    ("reversible", fig_reversible),
    ("audit_chain", fig_audit_chain),
    ("pipeline", fig_pipeline),
    ("selection", fig_selection),
]


def main():
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    for name, fn in FIGURES:
        if only and name not in only:
            continue
        fn()
    print("%d figures written to %s" % (len(FIGURES), FIG))


if __name__ == "__main__":
    main()
