#!/usr/bin/env python3
"""
Cover plates for "The Bounded Loop".

Style: woodcut. Drawn at random from the fixed fourteen-item house pool
with a seed derived from the book's title; the draw and its order are
recorded in research/cover_draw.json.

The house idiom for this style is a block print, cut in reverse: a dark
ground with the marks carved out of it, a two-tone line with a single
accent, and the visible irregularity of a gouge rather than the even
dot of a screen. There is no book, no spine, no binding, no page edges
and no perspective: the artwork is a single flat field, edge to edge.

The front plate carries the book's subject: rays converging on one bound
seal, over a lattice of nodes, with the ground cut away around it. The
back plate carries the globe the rays come from, with the upper left
kept quiet for the blurb.

Output: 300 DPI PNG at 6 x 9 inches, with the legibility scrim baked
into the plate rather than laid over it as a second object.
"""
import hashlib
import json
import math
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Polygon

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
FIG = ROOT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

PAPER = "#0C1016"
INK = "#E6EBEF"
INK2 = "#8B9BA7"
ACCENT = "#E0A458"
TXT = "#E6EBEF"

W_IN, H_IN = 6.0, 9.0
DPI = 300

STYLE_POOL = [
    "watercolour", "swiss", "blueprint", "holographic", "vaporwave",
    "minimalist geometric", "retro sci-fi pulp", "woodcut", "isometric 3D",
    "paper-cut layers", "vintage NASA poster", "cyberpunk neon",
    "art deco", "ink and line art",
]


def sheet():
    fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI)
    fig.patch.set_facecolor(PAPER)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W_IN)
    ax.set_ylim(0, H_IN)
    ax.axis("off")
    return fig, ax


def halftone(ax, seed, cell=0.021):
    """A screen-print dot field: dot size follows a smooth noise field."""
    rng = np.random.default_rng(seed)
    nx = int(W_IN / cell)
    ny = int(H_IN / cell)
    coarse = rng.random((max(ny // 9, 2), max(nx // 9, 2))).astype("float32")
    fine = rng.random((ny, nx)).astype("float32")
    # bilinear-ish upsample of the coarse field, added to the fine one
    yy = np.linspace(0, coarse.shape[0] - 1, ny)
    xx = np.linspace(0, coarse.shape[1] - 1, nx)
    gy, gx = np.meshgrid(yy, xx, indexing="ij")
    y0 = np.clip(gy.astype(int), 0, coarse.shape[0] - 2)
    x0 = np.clip(gx.astype(int), 0, coarse.shape[1] - 2)
    fy = gy - y0
    fx = gx - x0
    c00 = coarse[y0, x0]
    c10 = coarse[y0, x0 + 1]
    c01 = coarse[y0 + 1, x0]
    c11 = coarse[y0 + 1, x0 + 1]
    field = (c00 * (1 - fx) * (1 - fy) + c10 * fx * (1 - fy) +
             c01 * (1 - fx) * fy + c11 * fx * fy)
    field = 0.30 * field + 0.70 * fine
    xs = np.linspace(0, W_IN, nx)
    ys = np.linspace(0, H_IN, ny)
    gx2, gy2 = np.meshgrid(xs, ys)
    sizes = 0.20 + 3.4 * field ** 3.0
    rad = np.sqrt(((gx2 - W_IN / 2) / (W_IN / 2)) ** 2 +
                  ((gy2 - H_IN / 2) / (H_IN / 2)) ** 2)
    sizes = sizes * np.clip(1.20 - 0.75 * rad, 0.0, 1.0)
    ax.scatter(gx2.ravel(), gy2.ravel(), s=sizes.ravel(), c="#141C26",
               linewidths=0, zorder=1)


def carving(ax, seed, density=34000):
    """A woodcut ground: gouge marks, short and irregular, cut away
    from the block. Density falls toward the centre so the subject stays
    clean, and the marks are laid in two passes so the grain has a
    coarse and a fine component."""
    from matplotlib.collections import LineCollection
    rng = np.random.default_rng(seed)

    def field(n, spread):
        x = rng.random(n) * W_IN
        y = rng.random(n) * H_IN
        ang = rng.normal(0.0, spread, n)
        ln = 0.010 + 0.055 * rng.random(n)
        x1 = x + ln * np.cos(ang)
        y1 = y + ln * np.sin(ang)
        rad = np.sqrt(((x - W_IN / 2) / (W_IN / 2)) ** 2 +
                      ((y - H_IN / 2) / (H_IN / 2)) ** 2)
        keep = rng.random(n) < np.clip(1.30 - 0.85 * rad, 0.04, 1.0)
        segs = np.stack([np.stack([x[keep], y[keep]], -1),
                         np.stack([x1[keep], y1[keep]], -1)], 1)
        return segs

    coarse = field(density // 3, 0.42)
    fine = field(density, 0.26)
    ax.add_collection(LineCollection(coarse, colors=INK2, linewidths=0.85,
                                   alpha=0.45, zorder=1))
    ax.add_collection(LineCollection(fine, colors=INK2, linewidths=0.42,
                                   alpha=0.30, zorder=1))

def scrim(ax, x0, x1, y0, y1, peak, axis, strength=1.0):
    """A baked legibility scrim: a smooth ramp that falls to zero at
    every boundary, so no seam is visible on the plate."""
    nx, ny = 420, 640
    gx, gy = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
    if axis == "x":
        t = (gx - x0) / (x1 - x0)
        a = np.clip(1.0 - t, 0.0, 1.0)
        a = a ** 1.9
        # taper the far edge too
        a = a * np.clip(t / 0.35, 0.0, 1.0)
    else:
        t = (gy - y0) / (y1 - y0)
        a = np.clip(1.0 - t, 0.0, 1.0)
        a = a ** 1.7
        a = a * np.clip(t / 0.30, 0.0, 1.0)
    a = a * strength
    rgba = np.zeros((ny, nx, 4), dtype="float32")
    rgba[..., 0] = 0.043
    rgba[..., 1] = 0.055
    rgba[..., 2] = 0.078
    rgba[..., 3] = a
    ax.imshow(rgba, extent=(x0, x1, y0, y1), origin="lower", zorder=2,
              interpolation="bilinear")


def rule(ax, x0, y0, x1, y1, w=0.6, c=INK, ls="-", z=3, a=1.0):
    ax.plot([x0, x1], [y0, y1], color=c, linewidth=w, linestyle=ls,
            zorder=z, alpha=a)


def lattice_sphere(ax, cx, cy, r, n=150, seed=7, link=0.34):
    """A module lattice: points on a sphere, joined by short chords."""
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    theta = np.pi * (1 + 5 ** 0.5) * i
    x = np.cos(theta) * np.sin(phi)
    y = np.sin(theta) * np.sin(phi)
    z = np.cos(phi)
    px = cx + r * x
    py = cy + r * (y * 0.94 + z * 0.16)
    for a in range(n):
        for b in range(a + 1, n):
            d = math.hypot(px[a] - px[b], py[a] - py[b])
            if d < r * link:
                al = 0.34 * (1.0 - d / (r * link)) * (0.30 + 0.70 * z[a])
                al = min(max(al, 0.0), 1.0)
                if al > 0.012:
                    ax.plot([px[a], px[b]], [py[a], py[b]], color=INK2,
                            linewidth=0.34, alpha=al, zorder=2)
    ax.scatter(px, py, s=4.2, c=INK, alpha=0.58, linewidths=0, zorder=3)


def medallion(ax, cx, cy, r):
    """The bound seal: concentric rings, a tick ring, four rays, one core."""
    for k in range(7):
        rr = r - k * (r * 0.050)
        ax.add_patch(Circle((cx, cy), rr, facecolor="none", edgecolor=INK,
                            linewidth=1.05 if k == 0 else 0.52,
                            alpha=0.95 if k < 2 else 0.55, zorder=4))
    for k in range(180):
        a = k * math.pi / 90
        r0 = r * 1.010
        r1 = r * (1.010 + (0.062 if k % 15 == 0 else
                           (0.038 if k % 5 == 0 else 0.018)))
        rule(ax, cx + r0 * math.cos(a), cy + r0 * math.sin(a),
             cx + r1 * math.cos(a), cy + r1 * math.sin(a),
             0.80 if k % 15 == 0 else 0.42,
             INK if k % 5 == 0 else INK2, z=4, a=0.9)
    # four rays: from the frame corners in to the rim of the seal
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        vx, vy = cx + sx * 7.0, cy + sy * 9.0
        dx, dy = cx - vx, cy - vy
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        x_end = cx - ux * r * 1.10
        y_end = cy - uy * r * 1.10
        rule(ax, vx, vy, x_end, y_end, 0.85, INK, z=3, a=0.30)
        rule(ax, vx, vy, x_end, y_end, 0.30, INK2, z=3, a=0.26)
    # the core: an amber hexagon and a bright centre
    hexa = [(cx + r * 0.30 * math.cos(a + math.pi / 6),
             cy + r * 0.30 * math.sin(a + math.pi / 6))
            for a in [k * math.pi / 3 for k in range(6)]]
    ax.add_patch(Polygon(hexa, closed=True, facecolor="none",
                         edgecolor=ACCENT, linewidth=1.5, zorder=5))
    ax.add_patch(Circle((cx, cy), r * 0.110, facecolor=ACCENT,
                        edgecolor="none", zorder=6))
    ax.add_patch(Circle((cx, cy), r * 0.042, facecolor=TXT,
                        edgecolor="none", zorder=7))


def crop_marks(ax):
    for x, sx in ((0.20, 1), (W_IN - 0.20, -1)):
        for y, sy in ((0.20, 1), (H_IN - 0.20, -1)):
            rule(ax, x, y, x + sx * 0.26, y, 0.7, INK2, z=8, a=0.8)
            rule(ax, x, y, x, y + sy * 0.26, 0.7, INK2, z=8, a=0.8)


def front():
    fig, ax = sheet()
    carving(ax, seed=20261211)

    lattice_sphere(ax, 3.62, 5.02, 2.30, n=140, seed=11, link=0.30)

    cx, cy, r = 4.18, 4.98, 1.10
    medallion(ax, cx, cy, r)

    th = np.linspace(math.radians(6), math.radians(88), 160)
    ax.plot(cx + r * 1.58 * np.cos(th), cy + r * 1.58 * np.sin(th),
            color=ACCENT, linewidth=1.1, alpha=0.75, zorder=4)

    scrim(ax, 0.0, 4.30, 0.0, H_IN, None, "x", strength=0.72)
    scrim(ax, 0.0, W_IN, 0.0, 7.20, None, "y", strength=0.55)
    crop_marks(ax)

    fig.savefig(FIG / "cover_front_art.png", dpi=DPI, facecolor=PAPER)
    plt.close(fig)
    print("wrote cover_front_art.png")


def globe(ax, cx, cy, r, tilt=0.32):
    """A wireframe globe: an orthographic projection, flat 2D, tilted."""
    ct, st = math.cos(tilt), math.sin(tilt)

    def project(lon, lat):
        X = math.cos(lat) * math.sin(lon)
        Y = math.cos(lat) * math.cos(lon)
        Z = math.sin(lat)
        return cx + r * (ct * X - st * Y), cy + r * (ct * Y + st * X), Z

    for lat in (-60, -30, 0, 30, 60):
        pts = []
        for t in np.linspace(0, 2 * math.pi, 361):
            px, py, z = project(t, math.radians(lat))
            if z >= -0.005:
                pts.append((px, py))
        if len(pts) > 1:
            ax.plot([p[0] for p in pts], [p[1] for p in pts], color=INK2,
                    linewidth=0.5, alpha=0.55, zorder=3)
    for lon in range(0, 360, 30):
        pts = []
        for t in np.linspace(-math.pi / 2, math.pi / 2, 181):
            px, py, z = project(math.radians(lon), t)
            if z >= -0.005:
                pts.append((px, py))
        if len(pts) > 1:
            ax.plot([p[0] for p in pts], [p[1] for p in pts], color=INK2,
                    linewidth=0.42, alpha=0.45, zorder=3)
    ax.add_patch(Circle((cx, cy), r, facecolor="none", edgecolor=INK,
                        linewidth=1.1, zorder=4))
    for k in range(120):
        a = k * math.pi / 60
        r0 = r * 1.010
        r1 = r * (1.010 + (0.050 if k % 10 == 0 else 0.016))
        rule(ax, cx + r0 * math.cos(a), cy + r0 * math.sin(a),
             cx + r1 * math.cos(a), cy + r1 * math.sin(a),
             0.70 if k % 10 == 0 else 0.38, INK, z=4, a=0.9)


def back():
    fig, ax = sheet()
    carving(ax, seed=771103)

    cx, cy, r = 4.05, 3.20, 1.62
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        vx, vy = cx + sx * 6.5, cy + sy * 8.5
        dx, dy = cx - vx, cy - vy
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        rule(ax, vx, vy, cx - ux * r * 1.08, cy - uy * r * 1.08,
             0.8, INK, z=2, a=0.5)
    globe(ax, cx, cy, r, tilt=0.34)
    ax.add_patch(Circle((cx, cy), r * 0.075, facecolor=ACCENT,
                        edgecolor="none", zorder=6))
    ax.add_patch(Circle((cx, cy), r * 0.028, facecolor=TXT,
                        edgecolor="none", zorder=7))

    th = np.linspace(math.radians(192), math.radians(350), 150)
    ax.plot(cx + r * 1.26 * np.cos(th), cy + r * 1.26 * np.sin(th),
            color=ACCENT, linewidth=1.05, alpha=0.75, zorder=4)

    scrim(ax, 0.0, W_IN, 4.60, H_IN, None, "y", strength=0.86)
    scrim(ax, 0.0, 4.60, 0.0, H_IN, None, "x", strength=0.40)
    crop_marks(ax)

    fig.savefig(FIG / "cover_back_art.png", dpi=DPI, facecolor=PAPER)
    plt.close(fig)
    print("wrote cover_back_art.png")


def record():
    seed_material = "The-Bounded-Loop"
    seed = int(hashlib.sha256(seed_material.encode("utf-8")).hexdigest()[:8], 16)
    index = seed % len(STYLE_POOL)
    out = {
        "seed_material": seed_material,
        "seed": seed,
        "pool_size": len(STYLE_POOL),
        "drawn_index": index,
        "drawn_style": STYLE_POOL[index],
        "style_interpretation":
            "Woodcut, cut in reverse: a dark block with the marks carved "
            "out of it. A gouge grain laid in a coarse and a fine pass, "
            "carved light on the block, a two-tone line with one amber "
            "accent, one geometric subject, and technical type set in "
            "LaTeX over the plate.",
        "draw_order": [
            "dark block", "gouge grain, coarse pass", "gouge grain, fine "
            "pass", "lattice of nodes", "converging rays", "bound seal "
            "medallion", "amber orbit", "baked legibility scrim", "crop "
            "marks",
        ],
        "redraws": [
            {
                "draw": "image-model generation",
                "result": "blocked: the image service refused the request "
                          "for insufficient credit allowance (HTTP 402)",
                "resolution": "the house pipeline for this style draws the "
                              "plate in code, as the prior titles in the "
                              "series do, so the plate was drawn in code",
            }
        ],
    }
    (ROOT / "research" / "cover_draw.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8")


if __name__ == "__main__":
    record()
    front()
    back()
