#!/usr/bin/env python3
"""Draw the centered wallpapers in the colors.toml palette.

    scripts/centered.py [-o backgrounds] [--size 3840x2160] [--seed 7]

Plates from an old astronomy book, printed in parchment ink on slate: one
small engraved figure in the middle of a flat field, a plate number above
and a Latin caption below. Line work and hatching only, one gold mark each.
Builds SVGs and renders them with rsvg-convert (librsvg).
"""

import argparse
import datetime
import math
import random
import subprocess
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H = 1920, 1080          # drawing units; the render scales to --size
CX, CY = 960, 510          # a touch above centre, where the eye sits
SERIF = "Noto Serif, serif"
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]


def poly(pts, close=False):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + ("Z" if close else "")


def label(x, y, text, c, size=11, anchor="middle", gold=False, italic=True):
    """An engraver's letter or note beside a figure."""
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{SERIF}" '
            f'font-style="{"italic" if italic else "normal"}" font-size="{size}" '
            f'fill="{c["accent"] if gold else c["dark_foreground"]}">{text}</text>')


def page(c):
    """The svg head: hatch patterns and the flat slate field."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">'
            f'<defs><pattern id="h" width="3.2" height="3.2" patternUnits="userSpaceOnUse" '
            f'patternTransform="rotate(45)"><path d="M0 0V3.2" stroke="{c["foreground"]}" stroke-width=".55"/></pattern>'
            f'<pattern id="x" width="3.2" height="3.2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            f'<path d="M0 0V3.2M0 0H3.2" stroke="{c["foreground"]}" stroke-width=".5"/></pattern>'
            f'<radialGradient id="g" cx="50%" cy="47%" r="75%"><stop offset="0" stop-color="{c["background"]}"/>'
            f'<stop offset="1" stop-color="{c["dark_background"]}"/></radialGradient></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#g)"/>')


def frame(c, n, body, caption, top, bottom, head=None):
    """One figure in the middle, the plate number (or another head line) above it and the caption below."""
    sage = c["dark_foreground"]
    return "\n".join([
        page(c),
        f'<text x="{CX}" y="{top - 44}" text-anchor="middle" font-family="{SERIF}" font-size="10" '
        f'letter-spacing="3" fill="{sage}" opacity=".7">{head or f"TAB. {ROMAN[n - 1]}."}</text>',
        body,
        f'<path d="M{CX - 22} {bottom + 34}H{CX - 5}M{CX + 5} {bottom + 34}H{CX + 22}" stroke="{sage}" '
        f'stroke-width=".6" opacity=".6"/><circle cx="{CX}" cy="{bottom + 34}" r="1.2" fill="{sage}" opacity=".7"/>',
        f'<text x="{CX}" y="{bottom + 62}" text-anchor="middle" font-family="{SERIF}" font-style="italic" '
        f'font-size="15" letter-spacing="1.2" fill="{c["light_foreground"]}" opacity=".85">{caption}</text>',
        "</svg>",
    ])


def orrery(c, rnd):
    ink, hi, gold = c["foreground"], c["bright_foreground"], c["accent"]
    tilt, sq = math.radians(-8), 0.42

    def pt(r, deg):
        a = math.radians(deg)
        x, y = r * math.cos(a), r * math.sin(a) * sq
        return CX + x * math.cos(tilt) - y * math.sin(tilt), CY + x * math.sin(tilt) + y * math.cos(tilt)

    def ring(r, attrs):
        return (f'<ellipse cx="{CX}" cy="{CY}" rx="{r}" ry="{r * sq:.1f}" transform="rotate(-8 {CX} {CY})" '
                f'fill="none" {attrs}/>')

    out = [ring(175, f'stroke="{ink}" stroke-width=".6" stroke-dasharray="3 4" opacity=".45"'),
           f'<path d="{"".join(poly([pt(175, a), pt(175 + (9 if a % 30 == 0 else 4), a)]) for a in range(0, 360, 6))}" '
           f'stroke="{ink}" stroke-width=".55" opacity=".4"/>']
    for i, r in enumerate((45, 80, 118, 150)):
        out.append(ring(r, f'stroke="{hi}" stroke-width=".8" opacity=".7"' if i == 1
                        else f'stroke="{ink}" stroke-width=".6" opacity=".32"'))
    for (r, a), sign in zip(((45, 210), (80, 330), (118, 120), (150, 20)), "☿♀♂♃"):
        x, y = pt(r, a)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.3" fill="{hi}"/>' + label(x + 9, y - 6, sign, c, 10, "start"))
    out.append(f'<g transform="translate({CX} {CY})" stroke="{gold}" fill="none">'
               f'<circle r="11" stroke-width=".9"/><circle r="4" fill="{gold}" stroke="none"/></g>')
    return "".join(out), "Systema mundi", CY - 75, CY + 80


def compass(c, rnd):
    ink, gold, deep = c["foreground"], c["accent"], c["dark_background"]
    R = 150

    def at(r, deg):
        a = math.radians(deg - 90)
        return CX + r * math.cos(a), CY + r * math.sin(a)

    out = [f'<g fill="none" stroke="{ink}">',
           f'<circle cx="{CX}" cy="{CY}" r="{R}" stroke-width=".9" opacity=".75"/>',
           f'<circle cx="{CX}" cy="{CY}" r="{R - 10}" stroke-width=".5" opacity=".5"/>',
           f'<circle cx="{CX}" cy="{CY}" r="{R - 62}" stroke-width=".5" stroke-dasharray="1 3" opacity=".5"/>',
           f'<path d="{"".join(poly([at(R - 10, a), at(R - (2 if a % 45 else 0), a)]) for a in range(0, 360, 5))}" '
           f'stroke-width=".55" opacity=".6"/>', "</g>"]
    # points: diagonals behind, cardinals in front; each half-hatched like an engraved rose
    for deg, length, half in [(a, 92, 10) for a in range(45, 360, 90)] + [(a, R - 14, 14) for a in range(0, 360, 90)]:
        tip, base = at(length, deg), (CX, CY)
        lft, rgt = at(half, deg - 90), at(half, deg + 90)
        col = gold if deg == 0 else ink
        out.append(f'<path d="{poly([base, lft, tip], True)}" fill="{deep}" stroke="{col}" stroke-width=".8"/>'
                   f'<path d="{poly([base, rgt, tip], True)}" fill="{"url(#h)" if deg else gold}" '
                   f'fill-opacity="{1 if deg else .85}" stroke="{col}" stroke-width=".8"/>')
    out.append(f'<circle cx="{CX}" cy="{CY}" r="4" fill="{deep}" stroke="{ink}" stroke-width=".8"/>')
    for deg, name in ((0, "N"), (90, "E"), (180, "S"), (270, "O")):
        x, y = at(R + 20, deg)
        out.append(label(x, y + 4, name, c, 12, gold=deg == 0, italic=False))
    return "".join(out), "Rosa ventorum", CY - R - 30, CY + R + 22


def planet(c, rnd):
    ink, gold, deep = c["foreground"], c["accent"], c["dark_background"]
    r, rx, ry, tilt = 105, 205, 44, -14

    def ring_arc(front):
        # the near half of the ring passes in front of the planet
        a0, a1 = (0, 180) if front else (180, 360)
        return poly((CX + rx * math.cos(math.radians(a)), CY + ry * math.sin(math.radians(a)))
                    for a in range(a0, a1 + 1, 2))

    def rings(front):
        return "".join(
            f'<path d="{ring_arc(front)}" transform="rotate({tilt} {CX} {CY}) translate({CX} {CY}) '
            f'scale({s}) translate({-CX} {-CY})" fill="none" stroke="{ink}" stroke-width="{w / s:.2f}" opacity="{o}"/>'
            for s, w, o in ((1, .9, .7), (.86, .6, .4), (.8, .6, .4)))

    lats = "".join(
        f'<path d="M{CX - r * math.cos(math.radians(lat)):.1f} {CY - r * math.sin(math.radians(lat)):.1f}'
        f'A{r * math.cos(math.radians(lat)):.1f} {r * math.cos(math.radians(lat)) * .16:.1f} 0 0 0 '
        f'{CX + r * math.cos(math.radians(lat)):.1f} {CY - r * math.sin(math.radians(lat)):.1f}"/>'
        for lat in range(-75, 76, 15))
    mx, my = CX + 250, CY - 120
    body = [
        f'<mask id="shade"><radialGradient id="s" cx="72%" cy="62%" r="70%"><stop offset=".35" stop-color="#000"/>'
        f'<stop offset="1" stop-color="#fff"/></radialGradient><circle cx="{CX}" cy="{CY}" r="{r}" fill="url(#s)"/></mask>',
        rings(False),
        f'<circle cx="{CX}" cy="{CY}" r="{r}" fill="{deep}"/>',
        f'<g transform="rotate({tilt} {CX} {CY})" fill="none" stroke="{ink}" stroke-width=".55" opacity=".45">{lats}</g>',
        f'<circle cx="{CX}" cy="{CY}" r="{r}" fill="url(#h)" mask="url(#shade)" opacity=".8"/>',
        f'<circle cx="{CX}" cy="{CY}" r="{r}" fill="none" stroke="{ink}" stroke-width=".9" opacity=".8"/>',
        rings(True),
        f'<circle cx="{mx}" cy="{my}" r="5" fill="{gold}"/>',
        f'<circle cx="{mx}" cy="{my}" r="11" fill="none" stroke="{gold}" stroke-width=".7" opacity=".5"/>',
        label(mx + 18, my + 4, "Titan", c, 11, "start"),
    ]
    return "".join(body), "Saturnus cum annulo", CY - 135, CY + 115


def moon(x0, y0, r, p, ink, width=.8):
    """A moon at phase p (0 new, .5 full, 1 new again): the dark part hatched inside a ruled limb."""
    ts = [math.radians(t) for t in range(-90, 91, 6 if r < 15 else 3)]
    waxing = p < .5
    term = math.cos(2 * math.pi * p)  # terminator: +1 at new moon, 0 at quarter, -1 at full
    limb = [(x0 + (-1 if waxing else 1) * r * math.cos(t), y0 + r * math.sin(t)) for t in ts]
    edge = [(x0 + (1 if waxing else -1) * r * term * math.cos(t), y0 + r * math.sin(t)) for t in reversed(ts)]
    return (f'<path d="{poly(limb + edge, True)}" fill="url(#h)" opacity=".85"/>'
            f'<circle cx="{x0:.1f}" cy="{y0:.1f}" r="{r}" fill="none" stroke="{ink}" stroke-width="{width}" opacity=".7"/>')


def phases(c, rnd):
    ink, gold = c["foreground"], c["accent"]
    r, gap = 24, 80
    out = []
    for k in range(1, 8):
        x0, p = CX + (k - 4) * gap, k / 8
        # the moon's age in days at this phase, as old almanacs number it
        out.append(label(x0, CY + r + 26, ROMAN_DAYS[k - 1], c, 10, gold=k == 4))
        if k == 4:
            out.append(f'<circle cx="{x0}" cy="{CY}" r="{r}" fill="none" stroke="{gold}" stroke-width="1"/>'
                       f'<circle cx="{x0}" cy="{CY}" r="{r + 7}" fill="none" stroke="{gold}" stroke-width=".5" '
                       f'stroke-dasharray="1 3" opacity=".7"/>')
            continue
        out.append(moon(x0, CY, r, p, ink))
    return "".join(out), "Lunatio", CY - 40, CY + 60


ROMAN_DAYS = ["iv", "vii", "xi", "xv", "xviii", "xxii", "xxvi"]

SYNODIC = 29.530588853                       # mean days from new moon to new moon
NEW_MOON = datetime.datetime(2000, 1, 6, 18, 14, tzinfo=datetime.timezone.utc)
PHASE_NAMES = ["Luna nova", "Luna crescens", "Quadra prima", "Luna gibbosa",
               "Plenilunium", "Luna gibbosa", "Quadra ultima", "Luna decrescens"]


def roman(n):
    out = ""
    for value, numeral in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"),
                           (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= value:
            out, n = out + numeral, n - value
    return out


def moon_age(when):
    """Days since the last new moon. shortcut: mean cycle, off by up to about half a day; use an ephemeris if that matters."""
    return ((when - NEW_MOON).total_seconds() / 86400) % SYNODIC


def tonight(c, when):
    """Tonight's moon, large and in gold, over the thirty days of this lunation with tonight ringed."""
    ink, gold = c["foreground"], c["accent"]
    age = moon_age(when)
    p = age / SYNODIC
    lit = round((1 - math.cos(2 * math.pi * p)) * 50)
    out = [moon(CX, CY - 30, 64, p, ink, 1).replace(f'stroke="{ink}" stroke-width="1" opacity=".7"',
                                                   f'stroke="{gold}" stroke-width="1.2" opacity="1"'),
           f'<circle cx="{CX}" cy="{CY - 30}" r="74" fill="none" stroke="{gold}" stroke-width=".6" '
           f'stroke-dasharray="1 4" opacity=".7"/>',
           label(CX, CY + 74, f"dies {roman(int(age) + 1).lower()} lunae  ·  {lit}% lucis", c, 12)]
    gap, r, y = 20, 6.5, CY + 120
    x0 = CX - gap * 14.5
    for d in range(30):
        x, q = x0 + d * gap, (d + .5) / SYNODIC
        if q < 1 and abs(q - .5) > .02:
            out.append(moon(x, y, r, q, ink, .5))
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y}" r="{r}" fill="none" stroke="{ink}" stroke-width=".5" opacity=".7"/>')
        if d == int(age):
            out.append(f'<circle cx="{x:.1f}" cy="{y}" r="{r + 4}" fill="none" stroke="{gold}" stroke-width=".8"/>')
    name = PHASE_NAMES[int(((p + 1 / 16) % 1) * 8)]
    head = f"{roman(when.day)} · {roman(when.month)} · {roman(when.year)}"
    return frame(c, 0, "".join(out), name, CY - 104, y + 10, head=head)


def eclipse(c, rnd):
    """Sun, Earth and the Moon in Earth's shadow: umbra and penumbra as tangent lines."""
    ink, gold, deep = c["foreground"], c["accent"], c["dark_background"]
    sx, sr, ex, er = CX - 330, 46, CX + 40, 17
    d = ex - sx
    apex = sx + d * sr / (sr - er)            # where the umbra closes
    cross = sx + d * sr / (sr + er)           # where the penumbra lines cross
    t_out = math.acos(sr / (apex - sx))
    t_in = math.acos(sr / (cross - sx))
    out = [f'<g fill="none" stroke="{ink}" stroke-width=".6">']
    for s in (1, -1):
        p0 = (sx + sr * math.cos(t_out), CY + s * sr * math.sin(t_out))
        out.append(f'<path d="{poly([p0, (apex, CY)])}" opacity=".55"/>')
        q0 = (sx + sr * math.cos(t_in), CY - s * sr * math.sin(t_in))
        k = (ex + 300 - q0[0]) / (cross - q0[0])
        out.append(f'<path d="{poly([q0, (q0[0] + k * (cross - q0[0]), q0[1] + k * (CY - q0[1]))])}" '
                   f'stroke-dasharray="2 3" opacity=".45"/>')
    out.append("</g>")
    # the umbra behind Earth, hatched
    te = math.acos(er / (apex - ex))
    out.append(f'<path d="{poly([(ex + er * math.cos(te), CY - er * math.sin(te)), (apex, CY), (ex + er * math.cos(te), CY + er * math.sin(te))], True)}" '
               f'fill="url(#h)" opacity=".55"/>')
    # the Moon's orbit and the Moon inside the shadow
    mx = ex + 150
    out.append(f'<ellipse cx="{ex}" cy="{CY}" rx="150" ry="34" fill="none" stroke="{ink}" stroke-width=".5" '
               f'stroke-dasharray="1 3" opacity=".5"/>')
    out.append(f'<circle cx="{mx}" cy="{CY}" r="6" fill="url(#x)" stroke="{ink}" stroke-width=".7"/>')
    # Earth, night side hatched
    out.append(f'<circle cx="{ex}" cy="{CY}" r="{er}" fill="{deep}" stroke="{ink}" stroke-width=".8"/>'
               f'<path d="M{ex} {CY - er}A{er} {er} 0 0 1 {ex} {CY + er}Z" fill="url(#h)"/>')
    # the Sun in gold, with short engraved rays
    rays = "".join(poly([(sx + (sr + 6) * math.cos(math.radians(a)), CY + (sr + 6) * math.sin(math.radians(a))),
                         (sx + (sr + (16 if a % 30 == 0 else 10)) * math.cos(math.radians(a)),
                          CY + (sr + (16 if a % 30 == 0 else 10)) * math.sin(math.radians(a)))])
                   for a in range(0, 360, 10))
    out.append(f'<g stroke="{gold}" fill="none"><circle cx="{sx}" cy="{CY}" r="{sr}" stroke-width=".9"/>'
               f'<circle cx="{sx}" cy="{CY}" r="{sr - 6}" stroke-width=".5" stroke-dasharray="1 3"/>'
               f'<path d="{rays}" stroke-width=".7" opacity=".8"/></g>')
    out += [label(sx, CY + sr + 38, "Sol", c, 11), label(ex, CY + er + 24, "Terra", c, 11),
            label(mx, CY + 24, "Luna", c, 11), label(apex + 10, CY + 4, "a", c, 11, "start")]
    return "".join(out), "Eclipsis lunae", CY - 70, CY + 85


def armillary(c, rnd):
    """The armillary sphere: meridian, horizon, equator, tropics, ecliptic, on a stand."""
    ink, hi, gold, deep = c["foreground"], c["bright_foreground"], c["accent"], c["dark_background"]
    R, phi, k = 140, -28, 0.3                 # sphere radius, equator rotation, equator squash
    obl = math.radians(23.4)
    minor = math.radians(phi - 90)            # the pole lies along the equator's minor axis
    lift = R * math.sqrt(1 - k * k)

    def ell(cx, cy, rx, ry, rot, attrs):
        return (f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
                f'transform="rotate({rot} {cx:.1f} {cy:.1f})" fill="none" {attrs}/>')

    def along(t):
        return CX + t * math.cos(minor), CY + t * math.sin(minor)

    out = [
        # stand: stem, knop and a hatched foot
        f'<path d="M{CX} {CY + R + 6}V{CY + R + 58}" stroke="{ink}" stroke-width="1.6" opacity=".7"/>',
        f'<ellipse cx="{CX}" cy="{CY + R + 30}" rx="6" ry="4" fill="{deep}" stroke="{ink}" stroke-width=".7"/>',
        f'<path d="M{CX - 46} {CY + R + 66}Q{CX} {CY + R + 46} {CX + 46} {CY + R + 66}Z" fill="url(#h)" '
        f'stroke="{ink}" stroke-width=".7" opacity=".85"/>',
        # meridian ring, doubled and graduated
        f'<circle cx="{CX}" cy="{CY}" r="{R + 8}" fill="none" stroke="{ink}" stroke-width=".8" opacity=".75"/>',
        f'<circle cx="{CX}" cy="{CY}" r="{R}" fill="none" stroke="{ink}" stroke-width=".6" opacity=".6"/>',
        f'<path d="{"".join(poly([(CX + R * math.cos(math.radians(a)), CY + R * math.sin(math.radians(a))), (CX + (R + 8) * math.cos(math.radians(a)), CY + (R + 8) * math.sin(math.radians(a)))]) for a in range(0, 360, 6))}" '
        f'stroke="{ink}" stroke-width=".45" opacity=".55"/>',
        # horizon ring, broad and flat
        ell(CX, CY, R + 26, (R + 26) * .2, 0, f'stroke="{ink}" stroke-width=".8" opacity=".7"'),
        ell(CX, CY, R + 16, (R + 16) * .2, 0, f'stroke="{ink}" stroke-width=".5" opacity=".5"'),
        # equator and the two tropics
        ell(CX, CY, R, R * k, phi, f'stroke="{hi}" stroke-width=".8" opacity=".75"'),
    ]
    for s in (1, -1):
        tx, ty = along(s * lift * math.sin(obl))
        out.append(ell(tx, ty, R * math.cos(obl), R * math.cos(obl) * k, phi,
                       f'stroke="{ink}" stroke-width=".5" stroke-dasharray="2 3" opacity=".5"'))
    # ecliptic band with zodiac ticks
    ecl = phi + 23.4
    out.append(ell(CX, CY, R, R * .42, ecl, f'stroke="{ink}" stroke-width=".7" opacity=".7"'))
    out.append(ell(CX, CY, R - 9, (R - 9) * .42, ecl, f'stroke="{ink}" stroke-width=".5" opacity=".5"'))
    e = math.radians(ecl)
    ticks = []
    for a in range(0, 360, 30):
        t = math.radians(a)
        p1 = (R - 9) * math.cos(t), (R - 9) * .42 * math.sin(t)
        p2 = R * math.cos(t), R * .42 * math.sin(t)
        ticks.append(poly([(CX + x * math.cos(e) - y * math.sin(e), CY + x * math.sin(e) + y * math.cos(e)) for x, y in (p1, p2)]))
    out.append(f'<path d="{"".join(ticks)}" stroke="{ink}" stroke-width=".55" opacity=".6"/>')
    # polar axis through the sphere, with the Earth at the centre
    n1, s1 = along(R + 34), along(-(R + 34))
    out.append(f'<path d="{poly([n1, s1])}" stroke="{ink}" stroke-width=".7" opacity=".7"/>')
    out.append(f'<circle cx="{n1[0]:.1f}" cy="{n1[1]:.1f}" r="2.2" fill="{ink}"/>'
               f'<circle cx="{s1[0]:.1f}" cy="{s1[1]:.1f}" r="2.2" fill="{ink}"/>')
    out.append(f'<circle cx="{CX}" cy="{CY}" r="11" fill="{deep}" stroke="{ink}" stroke-width=".8"/>'
               f'<path d="M{CX} {CY - 11}A11 11 0 0 1 {CX} {CY + 11}Z" fill="url(#h)"/>')
    # the Sun on the ecliptic
    t = math.radians(205)
    x, y = R * math.cos(t), R * .42 * math.sin(t)
    sx, sy = CX + x * math.cos(e) - y * math.sin(e), CY + x * math.sin(e) + y * math.cos(e)
    out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="4.5" fill="{gold}"/>'
               f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="9" fill="none" stroke="{gold}" stroke-width=".6" opacity=".6"/>')
    out += [label(n1[0] + 8, n1[1] - 4, "P", c, 11, "start"), label(s1[0] - 8, s1[1] + 12, "p", c, 11, "end")]
    return "".join(out), "Sphaera armillaris", CY - R - 40, CY + R + 66


def orion(c, rnd):
    """Orion from its catalogue positions, on a small graduated chart with Bayer letters."""
    ink, hi, gold = c["foreground"], c["bright_foreground"], c["accent"]
    S, k, ra0 = 170, 13.0, 83.6                # half-size of the chart, px per degree, centre RA
    # (Bayer letter, RA deg, Dec deg, magnitude)
    stars = {"α": (88.79, 7.41, .5), "β": (78.63, -8.20, .13), "γ": (81.28, 6.35, 1.6), "δ": (83.00, -.30, 2.2),
             "ε": (84.05, -1.20, 1.7), "ζ": (85.19, -1.94, 1.8), "κ": (86.94, -9.67, 2.1), "λ": (83.78, 9.93, 3.4)}

    def xy(ra, dec):
        return CX - (ra - ra0) * math.cos(math.radians(dec)) * k, CY - dec * k

    lines = [("λ", "α"), ("λ", "γ"), ("α", "ζ"), ("γ", "δ"), ("δ", "ε"), ("ε", "ζ"), ("ζ", "κ"), ("δ", "β")]
    out = [f'<rect x="{CX - S}" y="{CY - S}" width="{2 * S}" height="{2 * S}" fill="none" stroke="{ink}" '
           f'stroke-width=".8" opacity=".7"/>',
           f'<rect x="{CX - S - 7}" y="{CY - S - 7}" width="{2 * S + 14}" height="{2 * S + 14}" fill="none" '
           f'stroke="{ink}" stroke-width=".5" opacity=".5"/>']
    ticks = []
    for dg in range(-13, 14):
        o, ln = dg * k, (5 if dg % 5 == 0 else 2.5)
        if abs(o) < S:
            ticks += [poly([(CX - S, CY + o), (CX - S + ln, CY + o)]), poly([(CX + S, CY + o), (CX + S - ln, CY + o)]),
                      poly([(CX + o, CY - S), (CX + o, CY - S + ln)]), poly([(CX + o, CY + S), (CX + o, CY + S - ln)])]
    out.append(f'<path d="{"".join(ticks)}" stroke="{ink}" stroke-width=".5" opacity=".6"/>')
    grid = "".join(poly([(CX - S, CY - d * k), (CX + S, CY - d * k)]) for d in (-10, 0, 10))
    grid += "".join(poly([xy(ra, 13), xy(ra, -13)]) for ra in (80, 85))
    out.append(f'<path d="{grid}" stroke="{ink}" stroke-width=".5" stroke-dasharray="1 4" opacity=".45"/>')
    for d in (-10, 0, 10):
        out.append(label(CX + S + 12, CY - d * k + 3.5, f"{d:+d}°".replace("+0", "0"), c, 9, "start", italic=False))
    for _ in range(46):                      # faint field stars
        x, y = CX + rnd.uniform(-S + 8, S - 8), CY + rnd.uniform(-S + 8, S - 8)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rnd.uniform(.4, .9):.1f}" fill="{ink}" '
                   f'opacity="{rnd.uniform(.25, .6):.2f}"/>')
    out.append(f'<path d="{"".join(poly([xy(*stars[a][:2]), xy(*stars[b][:2])]) for a, b in lines)}" '
               f'stroke="{ink}" stroke-width=".55" stroke-dasharray="1 3" opacity=".55"/>')
    for letter, (ra, dec, mag) in stars.items():
        x, y = xy(ra, dec)
        col = gold if letter == "α" else hi
        r = 1.2 + (3.6 - mag) * .9
        rays = "".join(poly([(x + (r + 2) * math.cos(math.radians(a)), y + (r + 2) * math.sin(math.radians(a))),
                             (x + (r + (7 if a % 90 == 0 else 4)) * math.cos(math.radians(a)),
                              y + (r + (7 if a % 90 == 0 else 4)) * math.sin(math.radians(a)))])
                       for a in range(0, 360, 45)) if mag < 2.3 else ""
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{col}"/>'
                   f'<path d="{rays}" stroke="{col}" stroke-width=".6"/>'
                   # the belt stars sit close together, so their letters go below
                   + (label(x, y + r + 15, letter, c, 11) if letter in "εζ"
                      else label(x + r + 7, y - r - 2, letter, c, 11, "start", gold=letter == "α")))
    return "".join(out), "Orion", CY - S - 7, CY + S + 7


def comet(c, rnd):
    """A comet: gold nucleus, dotted coma and a fan of engraved tail lines."""
    ink, gold = c["foreground"], c["accent"]
    nx, ny = CX + 170, CY - 60
    ang = math.radians(162)                    # the tail points away from the Sun, down and left
    out = []
    for i in range(44):
        f = (i / 43) * 2 - 1                   # -1 .. 1 across the fan
        spread = math.radians(13) * f
        length = rnd.uniform(300, 380) * (1 - .35 * abs(f))
        a = ang + spread
        bend = math.radians(6) * (1 + abs(f))  # tails curve slightly
        x2, y2 = nx + length * math.cos(a + bend), ny + length * math.sin(a + bend)
        qx, qy = nx + .5 * length * math.cos(a), ny + .5 * length * math.sin(a)
        start = 8 + 6 * abs(f)
        sx, sy = nx + start * math.cos(a), ny + start * math.sin(a)
        out.append(f'<path d="M{sx:.1f} {sy:.1f}Q{qx:.1f} {qy:.1f} {x2:.1f} {y2:.1f}" '
                   f'opacity="{.6 - .45 * abs(f):.2f}"/>')
    body = [f'<g fill="none" stroke="{ink}" stroke-width=".5">{"".join(out)}</g>',
            f'<g fill="none" stroke="{ink}" stroke-width=".5" opacity=".55">'
            f'<circle cx="{nx}" cy="{ny}" r="11" stroke-dasharray="1 2.5"/>'
            f'<circle cx="{nx}" cy="{ny}" r="18" stroke-dasharray="1 4"/></g>',
            f'<circle cx="{nx}" cy="{ny}" r="3.6" fill="{gold}"/>',
            label(nx + 26, ny - 14, "nucleus", c, 11, "start"),
            label(CX - 175, CY + 45, "cauda", c, 11, "middle")]
    for _ in range(14):                      # a few stars seen through the tail's sky
        x, y = CX + rnd.uniform(-260, 260), CY + rnd.uniform(-140, 150)
        body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rnd.uniform(.5, 1.1):.1f}" fill="{ink}" '
                    f'opacity="{rnd.uniform(.3, .6):.2f}"/>')
    return "".join(body), "Cometa", CY - 150, CY + 150


# --- whole-page plates: not one centred figure ---

def tabula(c, n, rnd):
    """A book page of six figures in a ruled plate, each with its number, like a real plate of Figs."""
    sage, ink = c["dark_foreground"], c["foreground"]
    x0, y0, x1, y1 = 230, 120, W - 230, H - 90
    cols, rows, s = 3, 2, .6
    cw, ch = (x1 - x0) / cols, (y1 - y0 - 50) / rows
    figs = [orrery, phases, compass, eclipse, planet, comet]
    out = [page(c),
           f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="none" stroke="{ink}" stroke-width=".8" opacity=".6"/>',
           f'<rect x="{x0 - 8}" y="{y0 - 8}" width="{x1 - x0 + 16}" height="{y1 - y0 + 16}" fill="none" stroke="{ink}" stroke-width=".5" opacity=".45"/>',
           f'<text x="{x1 - 14}" y="{y0 + 26}" text-anchor="end" font-family="{SERIF}" font-size="10" letter-spacing="3" '
           f'fill="{sage}" opacity=".7">TAB. {ROMAN[n - 1]}.</text>']
    for i, fig in enumerate(figs):
        body, caption, top, bottom = fig(c, rnd)
        gx, gy = x0 + cw * (i % cols + .5), y0 + 40 + ch * (i // cols + .5)
        mid = (top + bottom) / 2                      # centre each figure on its own extent
        out.append(f'<g transform="translate({gx:.1f} {gy - 14:.1f}) scale({s}) translate({-CX} {-mid:.1f})">{body}</g>')
        out.append(label(gx, gy + ch / 2 - 22, f"Fig. {i + 1}.  {caption}", c, 12))
    out.append(f'<text x="{CX}" y="{y1 + 52}" text-anchor="middle" font-family="{SERIF}" font-style="italic" font-size="15" '
               f'letter-spacing="1.2" fill="{c["light_foreground"]}" opacity=".85">Phaenomena coelestia</text>')
    out.append("</svg>")
    return "\n".join(out)


def calendarium(c, n, rnd):
    """Moon phases tiled edge to edge, one day a cell, so the lunations fall into diagonal bands."""
    ink, gold = c["foreground"], c["accent"]
    gap, r = 44, 10
    cols = int(W / gap) + 2
    out = [page(c), f'<g opacity=".55">']
    gold_cell = None
    for j in range(int(H / gap) + 2):
        for i in range(cols):
            x, y = i * gap + (gap / 2 if j % 2 else 0) - 10, j * gap + 6
            age = (j * cols + i) % SYNODIC
            p = age / SYNODIC
            if abs(p - .5) < .018:
                if gold_cell is None and abs(x - CX) < 160 and abs(y - CY) < 120:
                    gold_cell = (x, y)
                out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="none" stroke="{ink}" stroke-width=".6" opacity=".8"/>')
            else:
                out.append(moon(x, y, r, p, ink, .5))
    out.append("</g>")
    if gold_cell:
        x, y = gold_cell
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r + 1}" fill="{c["background"]}" stroke="{gold}" stroke-width=".9"/>'
                   f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r + 6}" fill="none" stroke="{gold}" stroke-width=".5" '
                   f'stroke-dasharray="1 3" opacity=".8"/>')
    out.append("</svg>")
    return "\n".join(out)


def copernicus(c, n, rnd):
    """The Copernican system seen close: a great Sun off the corner, orbits sweeping across the page."""
    ink, hi, gold, sage = c["foreground"], c["bright_foreground"], c["accent"], c["dark_foreground"]
    sx, sy = -60, H + 120                            # the Sun sits beyond the bottom-left corner
    orbits = [(470, "Mercurius", -24), (640, "Venus", -52), (830, "Terra", -38), (1040, "Mars", -63),
              (1300, "Jupiter", -30), (1580, "Saturnus", -44)]

    def at(r, deg):
        a = math.radians(deg)
        return sx + r * math.cos(a), sy + r * math.sin(a)

    out = [page(c), f'<g fill="none" stroke="{ink}">']
    for r, name, a in orbits:
        out.append(f'<circle cx="{sx}" cy="{sy}" r="{r}" stroke-width="{.9 if name == "Terra" else .6}" '
                   f'opacity="{.7 if name == "Terra" else .4}"/>')
    # the sphere of fixed stars: a graduated ring with the twelve signs numbered in Roman
    R = 1680                                         # clears the corner caption
    out.append(f'<circle cx="{sx}" cy="{sy}" r="{R}" stroke-width=".8" opacity=".6"/>'
               f'<circle cx="{sx}" cy="{sy}" r="{R - 26}" stroke-width=".5" opacity=".45"/>')
    ticks = "".join(poly([at(R - 26, d / 2), at(R - 26 + (26 if d % 60 == 0 else 9 if d % 10 == 0 else 5), d / 2)])
                    for d in range(-200, 1, 1))
    out.append(f'<path d="{ticks}" stroke-width=".5" opacity=".5"/></g>')
    for k in range(3):                               # the three signs that cross the page
        d = -30 * k - 15
        x, y = at(R - 13, d)
        out.append(f'<text x="{x:.1f}" y="{y + 4:.1f}" text-anchor="middle" font-family="{SERIF}" font-size="11" '
                   f'fill="{sage}" transform="rotate({d + 90} {x:.1f} {y:.1f})">{ROMAN[k]}</text>')
    # planets on their orbits, the Earth with its Moon
    for r, name, a in orbits:
        x, y = at(r, a)
        size = 3 + (r > 1200) * 2.5
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size + 6}" fill="{c["background"]}" stroke="{ink}" stroke-width=".6" opacity=".9"/>'
                   f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size}" fill="{hi}"/>')
        if name == "Terra":
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="26" fill="none" stroke="{ink}" stroke-width=".5" stroke-dasharray="1 3" opacity=".6"/>')
            mx, my = x + 26 * math.cos(.8), y + 26 * math.sin(.8)
            out.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="2" fill="{ink}"/>')
        if name == "Saturnus":
            out.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{size + 11}" ry="4" transform="rotate(-18 {x:.1f} {y:.1f})" '
                       f'fill="none" stroke="{ink}" stroke-width=".6"/>')
        out.append(label(x + size + 14, y - size - 6, name, c, 12, "start"))
    # the Sun: gold rays reaching in from the corner
    rays = "".join(poly([at(250, d), at(250 + (70 if d % 10 == 0 else 38), d)]) for d in range(-90, 1, 2))
    out.append(f'<g fill="none" stroke="{gold}"><circle cx="{sx}" cy="{sy}" r="230" stroke-width="1"/>'
               f'<circle cx="{sx}" cy="{sy}" r="214" stroke-width=".5" stroke-dasharray="1 4"/>'
               f'<path d="{rays}" stroke-width=".7" opacity=".75"/></g>')
    out.append(f'<text x="{W - 90}" y="{H - 118}" text-anchor="end" font-family="{SERIF}" font-size="10" letter-spacing="3" '
               f'fill="{sage}" opacity=".7">TAB. {ROMAN[n - 1]}.</text>'
               f'<text x="{W - 90}" y="{H - 90}" text-anchor="end" font-family="{SERIF}" font-style="italic" font-size="15" '
               f'letter-spacing="1.2" fill="{c["light_foreground"]}" opacity=".85">Systema Copernicanum</text>')
    out.append("</svg>")
    return "\n".join(out)


PLATES = {"2-orrery-centered": orrery, "3-compass-rose": compass, "4-ringed-planet": planet, "5-lunation": phases,
          "6-eclipse": eclipse, "7-armillary": armillary, "8-orion": orion, "9-comet": comet}
# whole-page plates draw their own layout
PAGES = {"15-tabula": tabula, "16-calendarium": calendarium, "17-copernicus": copernicus}


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("-o", "--outdir", type=Path, default=ROOT / "backgrounds")
    p.add_argument("-s", "--size", default="3840x2160", help="output size WxH")
    p.add_argument("--seed", type=int, default=7, help="field-star seed")
    args = p.parse_args()
    colors = tomllib.loads((ROOT / "colors.toml").read_text())
    w, h = args.size.split("x")
    for n, (name, draw) in enumerate([*PLATES.items(), *PAGES.items()], 1):
        out = args.outdir / f"{name}.png"
        rnd = random.Random(args.seed + n)
        svg = frame(colors, n, *draw(colors, rnd)) if name in PLATES else draw(colors, n, rnd)
        subprocess.run(["rsvg-convert", "-w", w, "-h", h, "-o", str(out)], input=svg.encode(), check=True)
        print(out)


if __name__ == "__main__":
    main()
