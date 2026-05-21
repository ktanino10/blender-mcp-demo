"""Generic spherical mascot bath bomb mold generator (E002).

Produces 2D engineering drawings (top view + section view, with dimension
lines) for a hemispherical concave bath bomb mold. The mascot face is built
from primitive shapes (circles, rectangle) and is intentionally generic so
that the output does not reproduce any pre-existing character design.

Outputs both SVG and PDF for each diameter.

Usage:
    python3 scripts/mascot_mold_2d.py                   # default: 50, 60, 70 mm
    python3 scripts/mascot_mold_2d.py --diameter 65     # single custom size
    python3 scripts/mascot_mold_2d.py --out-dir /tmp/x  # custom output dir
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np


@dataclass
class MoldSpec:
    diameter: float                # cavity inner diameter [mm]
    wall: float = 3.0              # shell wall thickness [mm]
    flange: float = 5.0            # parting flange width (radial) [mm]
    taper_deg: float = 1.0         # draft angle on outer wall [deg]
    vent_d: float = 1.0            # bottom vent hole diameter [mm]
    panels: int = 6                # number of meridian panel lines (upper half)
    eye_d_ratio: float = 0.13      # eye diameter as fraction of cavity diameter
    eye_xoffset_ratio: float = 0.23
    eye_yoffset_ratio: float = 0.05
    mouth_w_ratio: float = 0.33
    mouth_h_ratio: float = 0.05
    mouth_yoffset_ratio: float = -0.18
    pin_d: float = 2.5             # locating pin diameter [mm]
    pin_offset: float = 0.0        # derived: flange center radial offset

    @property
    def radius(self) -> float:
        return self.diameter / 2.0

    @property
    def outer_radius(self) -> float:
        return self.radius + self.wall

    @property
    def flange_outer_radius(self) -> float:
        return self.outer_radius + self.flange


def _arrow(ax, p1, p2, color="#444"):
    ax.annotate(
        "", xy=p2, xytext=p1,
        arrowprops=dict(arrowstyle="<->", color=color, lw=0.6, shrinkA=0, shrinkB=0),
    )


def _dim_horizontal(ax, x1, x2, y, text, offset=0.0, color="#444"):
    yo = y + offset
    _arrow(ax, (x1, yo), (x2, yo), color=color)
    ax.plot([x1, x1], [y, yo], color=color, lw=0.4)
    ax.plot([x2, x2], [y, yo], color=color, lw=0.4)
    ax.text((x1 + x2) / 2.0, yo + 0.6, text,
            ha="center", va="bottom", fontsize=7, color=color)


def _dim_vertical(ax, x, y1, y2, text, offset=0.0, color="#444"):
    xo = x + offset
    _arrow(ax, (xo, y1), (xo, y2), color=color)
    ax.plot([x, xo], [y1, y1], color=color, lw=0.4)
    ax.plot([x, xo], [y2, y2], color=color, lw=0.4)
    ax.text(xo + 0.6, (y1 + y2) / 2.0, text,
            ha="left", va="center", fontsize=7, color=color, rotation=90)


def _leader(ax, anchor, text, dx=8, dy=8, color="#444"):
    tx, ty = anchor[0] + dx, anchor[1] + dy
    ax.annotate(
        "", xy=anchor, xytext=(tx, ty),
        arrowprops=dict(arrowstyle="-", color=color, lw=0.4),
    )
    ax.text(tx, ty, text, fontsize=7, color=color,
            ha="left" if dx >= 0 else "right",
            va="bottom" if dy >= 0 else "top")


def draw_top_view(ax, s: MoldSpec) -> None:
    """Top view: looking down into the concave cavity of the upper half mold."""
    R = s.radius
    Ro = s.outer_radius
    Rf = s.flange_outer_radius

    ax.add_patch(plt.Circle((0, 0), Rf, fill=False, lw=0.9, color="black"))
    ax.add_patch(plt.Circle((0, 0), Ro, fill=False, lw=0.6, color="black",
                            linestyle=(0, (4, 2))))
    ax.add_patch(plt.Circle((0, 0), R, fill=False, lw=1.0, color="black"))

    for i in range(s.panels):
        a = 2 * math.pi * i / s.panels
        ax.plot([0, R * math.cos(a)], [0, R * math.sin(a)],
                lw=0.5, color="#888", linestyle=(0, (3, 2)))

    eye_r = s.diameter * s.eye_d_ratio / 2.0
    ex = s.diameter * s.eye_xoffset_ratio
    ey = s.diameter * s.eye_yoffset_ratio
    for sign in (-1, 1):
        ax.add_patch(plt.Circle((sign * ex, ey), eye_r,
                                fill=False, lw=0.8, color="black"))

    mw = s.diameter * s.mouth_w_ratio
    mh = s.diameter * s.mouth_h_ratio
    my = s.diameter * s.mouth_yoffset_ratio
    ax.add_patch(mpatches.Rectangle((-mw / 2, my - mh / 2), mw, mh,
                                    fill=False, lw=0.8, color="black"))

    pin_r = s.pin_d / 2.0
    pin_radial = (Ro + Rf) / 2.0
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        ax.add_patch(plt.Circle((pin_radial * math.cos(a),
                                 pin_radial * math.sin(a)),
                                pin_r, fill=False, lw=0.6, color="black"))

    margin = Rf + 18
    _dim_horizontal(ax, -R, R, -margin, f"φ{s.diameter:.1f}  (cavity)",
                    offset=-2)
    _dim_horizontal(ax, -Ro, Ro, -margin - 7,
                    f"φ{2 * Ro:.1f}  (shell OD)", offset=-2)
    _dim_horizontal(ax, -Rf, Rf, -margin - 14,
                    f"φ{2 * Rf:.1f}  (flange OD)", offset=-2)

    _dim_horizontal(ax, -ex, ex, ey + eye_r + 3,
                    f"{2 * ex:.1f}  (eye spacing, ctr-ctr)", offset=2)
    _leader(ax, (ex + eye_r, ey - eye_r * 0.4),
            f"eye φ{2 * eye_r:.1f}", dx=14, dy=-6)
    _leader(ax, (mw / 2, my - mh / 2),
            f"mouth {mw:.1f}×{mh:.1f}", dx=14, dy=-8)
    _leader(ax, (pin_radial * math.cos(math.pi / 4),
                 pin_radial * math.sin(math.pi / 4)),
            f"locating pin φ{s.pin_d:.1f} ×4", dx=10, dy=10)

    lim_x = Rf + 26
    lim_y_top = Rf + 18
    lim_y_bot = margin + 22
    ax.set_xlim(-lim_x, lim_x)
    ax.set_ylim(-lim_y_bot, lim_y_top)
    ax.set_aspect("equal")
    ax.set_title("TOP VIEW — upper half, looking into cavity",
                 fontsize=9)
    ax.grid(True, alpha=0.15, lw=0.3)
    ax.set_xlabel("mm", fontsize=7)
    ax.set_ylabel("mm", fontsize=7)
    ax.tick_params(labelsize=6)


def draw_section_view(ax, s: MoldSpec) -> None:
    """Vertical section through the diameter of the upper half mold."""
    R = s.radius
    wall = s.wall
    Ro = s.outer_radius
    Rf = s.flange_outer_radius
    taper = math.radians(s.taper_deg)

    theta = np.linspace(0, math.pi, 200)
    x_in = R * np.cos(theta)
    y_in = R * np.sin(theta)
    ax.plot(x_in, y_in, color="black", lw=1.0)

    h_outer = R + wall
    drift = h_outer * math.tan(taper)
    x_outer_top = np.array([-Ro + drift, Ro - drift])
    y_outer_top = np.array([h_outer, h_outer])
    x_outer_side_R = np.array([Ro - drift, Ro])
    y_outer_side_R = np.array([h_outer, 0])
    x_outer_side_L = np.array([-Ro + drift, -Ro])
    y_outer_side_L = np.array([h_outer, 0])
    ax.plot(x_outer_top, y_outer_top, color="black", lw=1.0)
    ax.plot(x_outer_side_R, y_outer_side_R, color="black", lw=1.0)
    ax.plot(x_outer_side_L, y_outer_side_L, color="black", lw=1.0)

    ax.plot([-Rf, -Ro], [0, 0], color="black", lw=1.0)
    ax.plot([Ro, Rf], [0, 0], color="black", lw=1.0)
    ax.plot([-Rf, -Rf], [0, -wall], color="black", lw=1.0)
    ax.plot([Rf, Rf], [0, -wall], color="black", lw=1.0)
    ax.plot([-Rf, Rf], [-wall, -wall], color="black", lw=1.0)

    vent_r = s.vent_d / 2.0
    ax.plot([-vent_r, -vent_r], [h_outer - 0.0, h_outer + 1.5],
            color="black", lw=0.6)
    ax.plot([vent_r, vent_r], [h_outer - 0.0, h_outer + 1.5],
            color="black", lw=0.6)
    ax.plot([0, 0], [R, h_outer + 1.5], color="#888", lw=0.4,
            linestyle=(0, (2, 2)))

    ax.plot([-Rf - 4, Rf + 4], [0, 0], color="#888", lw=0.4,
            linestyle=(0, (5, 3, 1, 3)))
    ax.text(Rf + 4.5, 0, "parting line", fontsize=6, color="#666",
            ha="left", va="center")

    _dim_horizontal(ax, -R, R, h_outer + 6,
                    f"φ{s.diameter:.1f}  (cavity)", offset=2)
    _dim_horizontal(ax, -Ro, Ro, h_outer + 13,
                    f"φ{2 * Ro:.1f}  (shell OD)", offset=2)
    _dim_horizontal(ax, -Rf, Rf, -wall - 6,
                    f"φ{2 * Rf:.1f}  (flange OD)", offset=-2)
    _dim_vertical(ax, Rf + 10, 0, h_outer,
                  f"H={h_outer:.1f}", offset=4)
    _dim_vertical(ax, Rf + 22, -wall, 0,
                  f"flange t={wall:.1f}", offset=4)

    _leader(ax, (R, R * 0.55),
            f"wall t={wall:.1f}", dx=18, dy=2)
    _leader(ax, (Ro - drift * 0.3, h_outer * 0.55),
            f"draft {s.taper_deg:.1f}°", dx=-18, dy=-10)
    _leader(ax, (0, h_outer + 1.5),
            f"vent φ{s.vent_d:.1f}", dx=14, dy=6)

    xlim = Rf + 36
    ax.set_xlim(-xlim, xlim)
    ax.set_ylim(-wall - 16, h_outer + 24)
    ax.set_aspect("equal")
    ax.set_title("SECTION A–A — upper half mold (vertical cut)",
                 fontsize=9)
    ax.grid(True, alpha=0.15, lw=0.3)
    ax.set_xlabel("mm", fontsize=7)
    ax.set_ylabel("mm", fontsize=7)
    ax.tick_params(labelsize=6)


def draw_sheet(s: MoldSpec, out_stem: Path) -> list[Path]:
    fig = plt.figure(figsize=(11.7, 8.3))
    gs = fig.add_gridspec(1, 2, width_ratios=[1, 1], wspace=0.25)
    ax_top = fig.add_subplot(gs[0, 0])
    ax_sec = fig.add_subplot(gs[0, 1])
    draw_top_view(ax_top, s)
    draw_section_view(ax_sec, s)

    fig.suptitle(
        f"Generic Spherical Mascot Bath Bomb Mold — Upper Half  "
        f"(cavity φ{s.diameter:.0f} mm)",
        fontsize=11, y=0.98,
    )
    notes = (
        f"Notes:\n"
        f"  • Cavity ID φ{s.diameter:.1f} mm, shell wall {s.wall:.1f} mm, "
        f"flange {s.flange:.1f} mm wide × {s.wall:.1f} mm thick.\n"
        f"  • Draft angle {s.taper_deg:.1f}° on outer wall for demolding. "
        f"Center vent hole φ{s.vent_d:.1f} mm at apex.\n"
        f"  • {s.panels} meridian panel guide lines (engraved hint, "
        f"0.3–0.5 mm deep). Face features (eyes, mouth) shown as outlines on "
        f"top view.\n"
        f"  • 4× locating pins φ{s.pin_d:.1f} mm at 45°/135°/225°/315° on "
        f"flange (mating lower half has matching holes).\n"
        f"  • Lower half is mirror-symmetric without face features."
    )
    fig.text(0.02, 0.02, notes, fontsize=7, family="monospace",
             va="bottom", ha="left", color="#333")

    out_pdf = out_stem.with_suffix(".pdf")
    out_svg = out_stem.with_suffix(".svg")
    fig.savefig(out_pdf, format="pdf", bbox_inches="tight")
    fig.savefig(out_svg, format="svg", bbox_inches="tight")
    plt.close(fig)
    return [out_pdf, out_svg]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--diameter", "-d", type=float, default=None,
        help="single cavity diameter in mm; if omitted, generates 50/60/70",
    )
    parser.add_argument(
        "--out-dir", type=Path,
        default=Path(__file__).resolve().parent.parent / "results" / "E002",
        help="output directory (default: results/E002 relative to repo root)",
    )
    args = parser.parse_args()

    diameters = [args.diameter] if args.diameter else [50.0, 60.0, 70.0]
    args.out_dir.mkdir(parents=True, exist_ok=True)

    produced: list[Path] = []
    for d in diameters:
        spec = MoldSpec(diameter=d)
        stem = args.out_dir / f"mascot_mold_{int(d):03d}mm"
        produced.extend(draw_sheet(spec, stem))

    print("Generated:")
    for p in produced:
        print(f"  - {p}")


if __name__ == "__main__":
    main()
