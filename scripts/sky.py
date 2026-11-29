#!/usr/bin/env python3
"""Keep Serrit's wallpaper showing the sky as it is now.

    scripts/sky.py            # redraw the wallpaper, if it is one that follows the clock
    scripts/sky.py --install  # show the chart now and redraw it every 10 minutes with a systemd user timer
    scripts/sky.py --remove   # stop the timer

The chart is drawn for Omarchy's location (the one the weather uses): the stars and
constellations above the horizon, the Sun, the Moon in its phase and the planets.
The orrery, the Copernican system, the armillary sphere and the lunation follow the
clock too (see centered.LIVE). It never switches wallpapers: it only redraws the one on
screen when it is one of these, so a wallpaper you pick yourself stays. Without a
location the sky chart is left as it is.
"""

import argparse
import datetime
import json
import math
import subprocess
import sys
import tomllib
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import centered  # noqa: E402
from ephem import D_, R_, bodies, equatorial, horizon, julian, phase, rect, ring_tilt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LIVE = Path.home() / ".local/state/omarchy/current/theme/backgrounds"
UNIT = Path.home() / ".config/systemd/user/serrit-sky"
LOCATION = Path.home() / ".local/state/omarchy/settings/weather.json"
CURRENT = Path.home() / ".local/state/omarchy/current/background"
SKY = "0-sky.png"
# the near side as seen from the north, in moon radii (x east of the disc's centre is right, y south down)
MARIA = ((-.32, -.38, .30, .22), (.18, -.40, .17, .15), (.33, -.08, .20, .17), (.68, -.30, .11, .09),
         (-.62, .02, .22, .38), (.12, .32, .16, .12), (-.30, .45, .14, .11))
CRATERS = ((-.08, .74, .10), (-.36, .05, .08), (-.62, .00, .06), (.22, .88, .07), (-.18, -.78, .07),
           (.52, .55, .06), (.05, .05, .05), (-.80, .38, .05))


def craters(x, y, r, ink):
    """The Moon's face: maria stippled, craters as small rims with a shadowed lip."""
    seas = "".join(f'<ellipse cx="{x + mx * r:.1f}" cy="{y + my * r:.1f}" rx="{a * r:.1f}" ry="{b * r:.1f}"/>'
                   for mx, my, a, b in MARIA)
    pits = "".join(f'<circle cx="{x + cx * r:.1f}" cy="{y + cy * r:.1f}" r="{k * r:.1f}"/>'
                   f'<path d="M{x + (cx - k) * r:.1f} {y + cy * r:.1f}A{k * r:.1f} {k * r:.1f} 0 0 0 {x + (cx + k) * r:.1f} {y + cy * r:.1f}" '
                   f'stroke-width="1"/>' for cx, cy, k in CRATERS)
    dots = (f'<defs><pattern id="s" width="2.2" height="2.2" patternUnits="userSpaceOnUse">'
            f'<circle cx="1.1" cy="1.1" r=".45" fill="{ink}"/></pattern></defs>')
    return (dots + f'<g fill="url(#s)" opacity=".45">{seas}</g>'
            f'<g fill="none" stroke="{ink}" stroke-width=".5" opacity=".55">{pits}</g>')

# each planet's radius on the chart (only their order is true), its colour in the palette and its sign
PLANETS = {"Mercurius": (5.5, "blue", "☿"), "Venus": (7.5, "bright_foreground", "♀"), "Mars": (6.5, "red", "♂"),
           "Iuppiter": (11, "orange", "♃"), "Saturnus": (8.5, "bright_yellow", "♄")}


def figure(name, x, y, c, where):
    """A planet as it looks now, as a piece of the orrery: a lit disc in its phase with its markings cut out,
    inside a hairline ring. Returns the svg and how far it reaches sideways.

    shortcut: drawn upright like Luna (north up, as on the meridian), and the markings do not turn with the planet.
    """
    r, col, deep = PLANETS[name][0], c[PLANETS[name][1]], c["dark_background"]
    p = phase(where, name)
    ts = [math.radians(t) for t in range(-90, 91, 6)]
    side, term = (1 if p < .5 else -1), math.cos(2 * math.pi * p)    # as centered.moon: the lit limb faces the Sun
    lit = centered.poly([(x + side * r * math.cos(t), y + r * math.sin(t)) for t in ts]
                        + [(x + side * r * term * math.cos(t), y + r * math.sin(t)) for t in reversed(ts)], True)
    cut = lambda d, w=.6, o=.8, fill="none": f'<path d="{d}" fill="{fill}" stroke="{deep}" stroke-width="{w}" opacity="{o}"/>'
    line = lambda d, w=.6, o=.5: f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" opacity="{o}"/>'
    oval = lambda ox, oy, a, b: f'M{ox - a:.1f} {oy:.1f}a{a:.1f} {b:.1f} 0 1 0 {2 * a:.1f} 0a{a:.1f} {b:.1f} 0 1 0 {-2 * a:.1f} 0'
    half = lambda dy: math.sqrt(r * r - dy * dy)
    chord = lambda dy: f'M{x - half(dy):.1f} {y + dy:.1f}H{x + half(dy):.1f}'
    ball = (f'<path d="{oval(x, y, r + 2.5, r + 2.5)}" fill="{deep}"/><path d="{lit}" fill="{col}" opacity=".92"/>'
            + line(oval(x, y, r, r), .6, .7))
    halo = f'<path d="{oval(x, y, r + 7, r + 7)}" fill="{deep}"/>' + line(oval(x, y, r + 4.5, r + 4.5))
    if name == "Mercurius":
        return halo + ball + "".join(cut(oval(x + a * r, y + b * r, k * r, k * r), .5)
                                     for a, b, k in ((-.3, -.3, .18), (.25, .2, .22), (-.2, .5, .12))), r + 4.5
    if name == "Venus":
        return halo + ball, r + 4.5               # cloud: no markings
    if name == "Mars":
        d = -.72 * r                              # the polar cap, and Syrtis Major below it
        return (halo + ball + f'<path d="{chord(d)}A{r} {r} 0 0 0 {x - half(d):.1f} {y + d:.1f}Z" fill="{c["bright_foreground"]}"/>'
                + cut(chord(d), .7, 1)
                + cut(f'M{x - .55 * r:.1f} {y - .1 * r:.1f}q{.5 * r:.1f} {-.3 * r:.1f} {r:.1f} 0q{-.2 * r:.1f} {.6 * r:.1f} '
                      f'{-.4 * r:.1f} {.75 * r:.1f}q0 {-.5 * r:.1f} {-.6 * r:.1f} {-.75 * r:.1f}Z', 0, .45, deep)), r + 4.5
    if name == "Iuppiter":
        # shortcut: the four moons sit at fixed places on their line, not where they are tonight
        moons = line(f'M{x - 2.7 * r:.1f} {y}H{x + 2.7 * r:.1f}', .5, .35) + "".join(
            f'<circle cx="{x + k * r:.1f}" cy="{y}" r="1" fill="{col}"/>' for k in (-2.5, -1.6, 1.4, 2.1))
        return (moons + ball + cut(chord(-.25 * r) + chord(.25 * r), 1.5) + cut(chord(-.62 * r) + chord(.62 * r), .6, .6)
                + cut(oval(x + .4 * r, y + .45 * r, .2 * r, .11 * r), .6, .9, col)), 2.7 * r
    b = math.sin(R_(ring_tilt(where)))
    # the near half of the rings crosses in front of the ball: below it when we see their north face
    arcs = lambda front: "".join(line(f'M{x - k * r:.1f} {y}A{k * r:.1f} {max(.4, abs(b) * k * r):.1f} 0 0 {int(front != (b > 0))} '
                                      f'{x + k * r:.1f} {y}', w, .9 if front else .55) for k, w in ((2.3, .7), (1.85, 1.5)))
    return arcs(False) + ball + cut(chord(-.35 * r) + chord(.4 * r), .6, .6) + arcs(True), 2.3 * r


def location():
    """Omarchy's weather location as (lat, lon): the stored one, else geo.omarchy.org's guess, else None."""
    try:
        data = json.loads(LOCATION.read_text())
    except (OSError, ValueError):
        try:
            with urllib.request.urlopen("https://geo.omarchy.org/", timeout=4) as r:
                data = json.load(r)
        except (OSError, ValueError):
            return None
    try:
        return float(data["latitude"]), float(data["longitude"])
    except (KeyError, TypeError, ValueError):
        return None                               # a name alone, without coordinates


def chart(c, when, lat, lon):
    """The sky above lat, lon at `when` on a round engraved chart filling the page: zenith in the middle, north up, east left."""
    ink, hi, gold, sage = c["foreground"], c["bright_foreground"], c["accent"], c["dark_foreground"]
    cx, cy, R = centered.W / 2, 558, 480         # as tall as the page allows below the bar
    sky = json.loads((Path(__file__).resolve().parent / "sky.json").read_text())
    jd = julian(when)

    def xy(alt, az):
        rho = R * math.tan(R_(90 - alt) / 2)    # stereographic from the zenith: the horizon lands on R
        return cx - rho * math.sin(R_(az)), cy - rho * math.cos(R_(az))

    def rim(r, az):
        return cx - r * math.sin(R_(az)), cy - r * math.cos(R_(az))

    up = lambda ra, dec: horizon(ra, dec, jd, lat, lon)
    out = [centered.page(c),
           f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{c["dark_background"]}" stroke="{ink}" stroke-width=".8" opacity=".9"/>',
           f'<path d="{"".join(centered.poly([rim(R, a), rim(R + (10 if a % 90 == 0 else 5), a)]) for a in range(0, 360, 15))}" '
           f'stroke="{ink}" stroke-width=".6" opacity=".45"/>']
    for name, x, y, anchor in (("Septentrio", cx, cy - R + 26, "middle"), ("Oriens", cx - R - 24, cy + 5, "end"),
                               ("Meridies", cx, cy + R - 16, "middle"), ("Occidens", cx + R + 24, cy + 5, "start")):
        out.append(centered.label(x, y, name, c, 13, anchor))
    segs = []
    for line in sky["lines"]:
        pts = [up(ra, dec) for ra, dec in line]
        segs += [centered.poly([xy(*a), xy(*b)]) for a, b in zip(pts, pts[1:]) if a[0] > 0 and b[0] > 0]
    out.append(f'<path d="{"".join(segs)}" fill="none" stroke="{ink}" stroke-width=".6" opacity=".22"/>')
    road = [up(*equatorial(lon, 0, jd)) for lon in range(0, 361, 2)]
    out.append(f'<path d="{"".join(centered.poly([xy(*a), xy(*b)]) for a, b in zip(road, road[1:]) if a[0] > 0 and b[0] > 0)}" '
               f'fill="none" stroke="{ink}" stroke-width=".6" stroke-dasharray="3 4" opacity=".4"/>')
    where, tags = bodies(jd), []
    marks = [xy(*up(*equatorial(b[0], b[1], jd))) for b in where.values()]
    named = []                                    # only the major figures, and never on top of a body or another name
    for name, ra, dec, rank in sky["names"]:
        alt, az = up(ra, dec)
        if rank == 1 and alt > 10:
            x, y = xy(alt, az)
            if all(math.dist((x, y), m) > 110 for m in marks + named):
                named.append((x, y))
                out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-family="{centered.SERIF}" font-size="10" '
                           f'letter-spacing="3" fill="{sage}" stroke="{c["dark_background"]}" stroke-width="4" paint-order="stroke" '
                           f'opacity=".55">{name.upper()}</text>')
    for ra, dec, mag in sky["stars"]:
        alt, az = up(ra, dec)
        if alt > 0 and mag < 4.5:                 # the naked-eye skeleton; fainter stars only add grain
            x, y = xy(alt, az)
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{.7 + max(0, 4.5 - mag) * .7:.1f}" fill="{hi}" '
                       f'opacity="{min(1, .4 + (4.5 - mag) * .18):.2f}"/>')
    spots = [xy(*up(*equatorial(b[0], b[1], jd))) for n, b in where.items() if n not in ("Sol", "Luna")]
    # far bodies first, so a nearer one passes in front (Luna's distance is in Earth radii: she goes last)
    for name, (blon, blat, dist) in sorted(where.items(), key=lambda b: b[0] == "Luna" or -b[1][2]):
        alt, az = up(*equatorial(blon, blat, jd))
        if name == "Luna":
            alt -= D_(math.asin(math.cos(R_(alt)) / dist))   # parallax: the Moon sits lower than from Earth's centre
        if alt <= 0:
            continue
        x, y = xy(alt, az)
        # Sol and Luna engraved like the plates (Sol in gold, the plate's one gold mark): line work on a disc that hides the stars behind it
        disc = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{36 if name == "Sol" else 24}" fill="{c["dark_background"]}"/>'
        if name == "Sol":
            rays = "".join(centered.poly([(x + 22 * math.cos(R_(a)), y + 22 * math.sin(R_(a))),
                                          (x + (34 if a % 30 == 0 else 28) * math.cos(R_(a)), y + (34 if a % 30 == 0 else 28) * math.sin(R_(a)))])
                           for a in range(0, 360, 10))
            out.append(disc + f'<g stroke="{gold}" fill="none"><circle cx="{x:.1f}" cy="{y:.1f}" r="16" stroke-width="1"/>'
                       f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" stroke-width=".6" stroke-dasharray="1 3" opacity=".6"/>'
                       f'<path d="{rays}" stroke-width=".7" opacity=".8"/></g>'
                       + centered.label(x + 42, y + 5, "Sol", c, 14, "start", gold=True))
        elif name == "Luna":
            p = ((blon - where["Sol"][0]) % 360) / 360
            out.append(disc + craters(x, y, 20, ink) + centered.moon(x, y, 20, p, ink) +
                       centered.label(x + 30, y + 5, "Luna", c, 14, "start"))
        else:
            # planets in conjunction: a name goes left of a neighbour on its right, and stacks below one already placed
            left = any(0 < px - x < 90 and abs(py - y) < 20 for px, py in spots)
            ty = y - 8
            while any(abs(x - tx) < 90 and abs(ty - t) < 18 for tx, t in tags):
                ty += 18
            tags.append((x, ty))
            fig, reach = figure(name, x, y, c, where)
            col = c[PLANETS[name][1]]             # the sign in one upright face, or each falls back to a different font
            sign = f'<tspan font-family="Noto Sans Symbols" font-style="normal" font-size="12">{PLANETS[name][2]}</tspan>'
            out.append(fig + centered.label(x - reach - 8 if left else x + reach + 8, ty, f"{name} {sign}" if left else f"{sign} {name}",
                                            c, 14, "end" if left else "start", fill=col))
    local = when.astimezone()
    head = (f"{centered.roman(local.day)} · {centered.roman(local.month)} · {centered.roman(local.year)}  ·  "
            f"{abs(lat):.0f}° {'N' if lat >= 0 else 'S'}  {abs(lon):.0f}° {'E' if lon >= 0 else 'W'}")
    out.append(f'<text x="90" y="{centered.H - 118}" font-family="{centered.SERIF}" font-size="10" letter-spacing="3" fill="{sage}" '
               f'opacity=".6">{head}</text>'
               f'<text x="90" y="{centered.H - 90}" font-family="{centered.SERIF}" font-style="italic" font-size="17" '
               f'letter-spacing="1.2" fill="{c["light_foreground"]}" opacity=".8">Facies caeli, hora {centered.roman(local.hour or 24).lower()}</text>'
               "</svg>")
    return "\n".join(out)


def draw(plate, svg):
    """Render a plate into the live theme, replacing the file in one step so the shell never reads half of it."""
    tmp = LIVE / f".{plate}"
    subprocess.run(["rsvg-convert", "-w", "3840", "-h", "2160", "-o", str(tmp)], input=svg.encode(), check=True)
    tmp.replace(LIVE / plate)


def tick(force=False):
    """Redraw the wallpaper if it is one of the plates that follow the clock; `force` puts the sky chart up first."""
    current = subprocess.run(["omarchy-theme-current"], capture_output=True, text=True).stdout.strip()
    if current != "Serrit" or not LIVE.is_dir():
        return
    shown = CURRENT.resolve()
    showing = shown.parent == LIVE.resolve() and (shown.name == SKY or shown.stem in centered.LIVE)
    plate = shown.name if showing else SKY if force else None
    if not plate:
        return                                    # another wallpaper is up: leave it alone
    colors = tomllib.loads((ROOT / "colors.toml").read_text())
    now = datetime.datetime.now().astimezone()
    if plate == SKY:
        where = location()
        if not where:
            return                                # no location to draw the sky for
        draw(plate, chart(colors, now, *where))
    else:
        draw(plate, centered.render(Path(plate).stem, colors, now))
    if showing:                                   # the shell skips a path it already shows; setInstant reloads it
        subprocess.run(["omarchy-shell", "-q", "background", "setInstant", str(LIVE / plate)], check=True)
    else:
        subprocess.run(["omarchy-theme-bg-set", str(LIVE / plate)], check=True)


def install():
    UNIT.parent.mkdir(parents=True, exist_ok=True)
    Path(f"{UNIT}.service").write_text(
        "[Unit]\nDescription=Serrit: redraw the sky wallpaper\n\n"
        f"[Service]\nType=oneshot\nExecStart={sys.executable} {Path(__file__).resolve()}\n")
    Path(f"{UNIT}.timer").write_text(
        "[Unit]\nDescription=Serrit: redraw the sky wallpaper\n\n"
        "[Timer]\nOnCalendar=*:0/10\nOnStartupSec=30s\nPersistent=true\n"
        "OnClockChange=true\nOnTimezoneChange=true\n\n[Install]\nWantedBy=timers.target\n")
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
    subprocess.run(["systemctl", "--user", "enable", "--now", "serrit-sky.timer"], check=True)
    tick(force=True)
    print("serrit-sky.timer enabled")


def remove():
    subprocess.run(["systemctl", "--user", "disable", "--now", "serrit-sky.timer"], check=False)
    for suffix in (".service", ".timer"):
        Path(f"{UNIT}{suffix}").unlink(missing_ok=True)
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
    print("serrit-sky.timer removed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--install", action="store_true", help="run every 10 minutes with a systemd user timer")
    p.add_argument("--remove", action="store_true", help="stop and delete the timer")
    args = p.parse_args()
    utc = lambda *a: julian(datetime.datetime(*a, tzinfo=datetime.timezone.utc))
    sep = lambda a, b: D_(math.acos(sum(p * q for p, q in zip(rect(*a[:2], 1), rect(*b[:2], 1)))))
    eclipse = bodies(utc(2024, 4, 8, 18, 18))     # the total solar eclipse over North America
    assert sep(eclipse["Luna"], eclipse["Sol"]) < .6
    jupsat = bodies(utc(2020, 12, 21, 18))        # the great conjunction, 0.1° apart
    assert sep(jupsat["Iuppiter"], jupsat["Saturnus"]) < .4
    full = bodies(utc(2025, 1, 13, 22, 27))
    assert abs((full["Luna"][0] - full["Sol"][0]) % 360 - 180) < 1.5
    assert abs(centered.phase(datetime.datetime(2025, 1, 13, 22, 27, tzinfo=datetime.timezone.utc)) - .5) < .005
    assert abs(horizon(37.95, 89.26, utc(2026, 11, 27, 3), 39.47, -0.38)[0] - 39.47) < 1  # Polaris stands at your latitude
    rise = utc(2026, 11, 26, 6, 57)               # sunrise in Valencia, 07:57 CET
    assert abs(horizon(*equatorial(*bodies(rise)["Sol"][:2], rise), rise, 39.47, -0.38)[0] + .8) < 1
    assert abs(phase(bodies(utc(2026, 10, 24)), "Venus") % 1 - .5) > .45   # Venus between us and the Sun: all but dark
    assert abs(phase(jupsat, "Iuppiter") - .5) < .04                       # an outer planet is always nearly full
    assert abs(ring_tilt(bodies(utc(2025, 3, 23)))) < 1.5                  # the rings edge-on
    assert 25 < ring_tilt(bodies(utc(2017, 10, 15))) < 28                  # and wide open, north face
    install() if args.install else remove() if args.remove else tick()
