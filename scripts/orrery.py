#!/usr/bin/env python3
"""Draw the orrery wallpaper in the colors.toml palette.

    scripts/orrery.py [-o backgrounds/1-orrery.png] [--seed 7] [--size 3840x2160]

An engraved star-atlas plate: a small orrery hung in a sparse starfield
with a faint dotted graticule, over a ground of fine wave lines that close
up toward the horizon and rise into contour-lined hills. Line work only,
gold for the sun and one body. Builds an SVG and renders it with
rsvg-convert (librsvg).
"""

import argparse
import math
import random
import subprocess
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H = 1920, 1080          # drawing units; the render scales to --size
CX, CY = 1260, 360         # sun
TILT, SQUASH = -9, 0.36    # the plane of the orbits, as seen from above
ORBITS = [70, 125, 185, 250]
RING = 290
# (orbit index, angle in degrees, gold)
BODIES = [(0, 300, False), (1, 160, True), (2, 35, False), (3, 230, False)]
SEA = 640                  # where the wave ground begins


def point(r, deg):
    """Screen position of a point on the tilted plane."""
    a, t = math.radians(deg), math.radians(TILT)
    x, y = r * math.cos(a), r * math.sin(a) * SQUASH
    return CX + x * math.cos(t) - y * math.sin(t), CY + x * math.sin(t) + y * math.cos(t)


def ellipse(r, attrs):
    return (f'<ellipse cx="{CX}" cy="{CY}" rx="{r}" ry="{r * SQUASH:.1f}" '
            f'transform="rotate({TILT} {CX} {CY})" fill="none" {attrs}/>')


def poly(pts):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def ripple(x, y):
    """One shared, slow displacement, so neighbouring lines never cross."""
    return 3 * math.sin(x / 97 + y / 90) + 1.4 * math.sin(x / 15 + y / 60) + 1.1 * math.sin(x / 41 - y / 47)


def hills(x):
    """Ridge line of the two hills, rising into the bottom corners."""
    left = 200 * math.exp(-((x + 60) / 430) ** 2)
    right = 225 * math.exp(-((x - 1990) / 390) ** 2)
    # the valley between them sinks below the frame, so no contour runs along the bottom edge
    return H + 40 - max(left, right) - 7 * math.sin(x / 53) - 4 * math.sin(x / 23)


def build(c, seed):
    rnd = random.Random(seed)
    ink, hi, gold, sage = c["foreground"], c["bright_foreground"], c["accent"], c["dark_foreground"]
    bg = c["background"]
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">',
        f'<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c["darker_background"]}"/>'
        f'<stop offset=".7" stop-color="{bg}"/></linearGradient>',
        f'<rect width="{W}" height="{H}" fill="url(#g)"/>',
    ]

    # graticule: declination arcs and meridians converging on a pole above the plate
    px, py = 820, -2600
    grat = []
    for dec in (250, 470):
        r = math.hypot(0, py) + dec
        grat.append(poly((px + r * math.sin(math.radians(a)), py + r * math.cos(math.radians(a)))
                         for a in [i / 10 for i in range(-250, 251)]))
    for a in range(-28, 29, 7):
        s, k = math.sin(math.radians(a)), math.cos(math.radians(a))
        grat.append(poly([(px + 2600 * s, py + 2600 * k), (px + 3800 * s, py + 3800 * k)]))
    out.append(f'<clipPath id="sky"><rect width="{W}" height="{SEA}"/></clipPath>')
    out.append(f'<path d="{"".join(grat)}" clip-path="url(#sky)" fill="none" stroke="{sage}" stroke-width=".7" '
               f'stroke-dasharray="1 6" opacity=".35"/>')

    for _ in range(170):
        x, y = rnd.uniform(0, W), rnd.uniform(30, SEA + 40)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rnd.uniform(.5, 1.3):.1f}" '
                   f'fill="{ink}" opacity="{rnd.uniform(.15, .55):.2f}"/>')
    for x, y, s in ((310, 230, 1.0), (560, 470, .8), (1690, 590, .9)):
        out.append(f'<g transform="translate({x} {y}) scale({s})" stroke="{hi}" stroke-width=".8" opacity=".75">'
                   f'<path d="M-9 0H9M0 -9V9"/><circle r="1.8" fill="{hi}" stroke="none"/></g>')

    # wave ground: lines close up and darken toward the hills
    rows, y = [], SEA
    while y < H + 10:
        t = (y - SEA) / (H - SEA)
        amp = 1 + 1.6 * t
        rows.append(f'<path d="{poly((x, y + amp * ripple(x, y)) for x in range(0, W + 6, 6))}" '
                    f'opacity="{.08 + .4 * t:.3f}"/>')
        y += 9 - 5.5 * t
    out.append(f'<g fill="none" stroke="{sage}" stroke-width=".55">{"".join(rows)}</g>')

    # hills occlude the sea, then carry contour lines that follow the ridge
    ridge = [(x, hills(x)) for x in range(-10, W + 16, 6)]
    out.append(f'<path d="{poly(ridge)}L{W + 10} {H}L-10 {H}Z" fill="{bg}"/>')
    contours = []
    for k in range(40):
        contours.append(f'<path d="{poly((x, yy + k * 4.2 + 1.2 * ripple(x, yy + k * 9)) for x, yy in ridge)}" '
                        f'opacity="{.6 - k * .012:.3f}"/>')
    out.append(f'<g fill="none" stroke="{ink}" stroke-width=".6">{"".join(contours)}</g>')

    # the orrery: graduated ring, four orbits, one lit
    ticks = "".join(poly([point(RING, a), point(RING + (12 if a % 30 == 0 else 6), a)]) for a in range(0, 360, 5))
    out += [
        ellipse(RING, f'stroke="{ink}" stroke-width=".7" stroke-dasharray="5 5" opacity=".45"'),
        f'<path d="{ticks}" stroke="{ink}" stroke-width=".6" opacity=".35"/>',
    ]
    lit = {i for i, _, g in BODIES if g}
    for i, r in enumerate(ORBITS):
        out.append(ellipse(r, f'stroke="{hi}" stroke-width=".9" opacity=".75"' if i in lit
                           else f'stroke="{ink}" stroke-width=".6" opacity=".3"'))
    for i, a, is_gold in BODIES:
        x, y = point(ORBITS[i], a)
        col = gold if is_gold else hi
        ring = f'<circle r="9" fill="none" stroke="{gold}" stroke-width=".8" opacity=".6"/>' if is_gold else ""
        out.append(f'<g transform="translate({x:.1f} {y:.1f})">{ring}'
                   f'<circle r="{3.2 if is_gold else 2.4}" fill="{col}"/></g>')
    out += [
        f'<g transform="translate({CX} {CY})" stroke="{gold}" fill="none">',
        '<circle r="19" stroke-width=".8" stroke-dasharray="1 4" opacity=".7"/>',
        '<circle r="10" stroke-width="1"/>',
        f'<circle r="4.5" fill="{gold}" stroke="none"/>',
        "</g></svg>",
    ]
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("-o", "--output", type=Path, default=ROOT / "backgrounds" / "1-orrery.png")
    p.add_argument("-s", "--size", default="3840x2160", help="output size WxH")
    p.add_argument("--seed", type=int, default=7, help="starfield seed")
    args = p.parse_args()
    colors = tomllib.loads((ROOT / "colors.toml").read_text())
    w, h = args.size.split("x")
    subprocess.run(["rsvg-convert", "-w", w, "-h", h, "-o", str(args.output)],
                   input=build(colors, args.seed).encode(), check=True)
    print(args.output)


if __name__ == "__main__":
    main()
