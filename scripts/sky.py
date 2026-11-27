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
from ephem import D_, R_, bodies, equatorial, horizon, julian, rect  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LIVE = Path.home() / ".local/state/omarchy/current/theme/backgrounds"
UNIT = Path.home() / ".config/systemd/user/serrit-sky"
LOCATION = Path.home() / ".local/state/omarchy/settings/weather.json"
CURRENT = Path.home() / ".local/state/omarchy/current/background"
SKY = "0-sky.png"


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
    """The sky above lat, lon at `when` on a round engraved chart: zenith in the middle, north up, east left."""
    ink, hi, gold, sage = c["foreground"], c["bright_foreground"], c["accent"], c["dark_foreground"]
    cx, cy, R = centered.CX, centered.CY, 340
    sky = json.loads((Path(__file__).resolve().parent / "sky.json").read_text())
    jd = julian(when)

    def xy(alt, az):
        rho = R * math.tan(R_(90 - alt) / 2)    # stereographic from the zenith: the horizon lands on R
        return cx - rho * math.sin(R_(az)), cy - rho * math.cos(R_(az))

    up = lambda ra, dec: horizon(ra, dec, jd, lat, lon)
    out = [f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{c["dark_background"]}" stroke="{ink}" stroke-width=".9" opacity=".9"/>',
           f'<circle cx="{cx}" cy="{cy}" r="{R + 14}" fill="none" stroke="{ink}" stroke-width=".5" opacity=".5"/>',
           f'<path d="{"".join(centered.poly([xy(0, a), xy(-(3.4 if a % 30 == 0 else 1.4), a)]) for a in range(0, 360, 5))}" '
           f'stroke="{ink}" stroke-width=".5" opacity=".55"/>']
    for alt in (30, 60):                          # altitude circles
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{R * math.tan(R_(90 - alt) / 2):.1f}" fill="none" stroke="{ink}" '
                   f'stroke-width=".5" stroke-dasharray="1 4" opacity=".4"/>')
    for name, x, y, anchor in (("Septentrio", cx, cy - R - 26, "middle"), ("Oriens", cx - R - 26, cy + 4, "end"),
                               ("Meridies", cx, cy + R + 36, "middle"), ("Occidens", cx + R + 26, cy + 4, "start")):
        out.append(centered.label(x, y, name, c, 11, anchor))
    segs = []
    for line in sky["lines"]:
        pts = [up(ra, dec) for ra, dec in line]
        segs += [centered.poly([xy(*a), xy(*b)]) for a, b in zip(pts, pts[1:]) if a[0] > 0 and b[0] > 0]
    out.append(f'<path d="{"".join(segs)}" stroke="{ink}" stroke-width=".5" stroke-dasharray="1 3" opacity=".5"/>')
    for name, ra, dec, rank in sky["names"]:
        alt, az = up(ra, dec)
        if rank <= 2 and alt > 6:
            x, y = xy(alt, az)
            out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-family="{centered.SERIF}" font-size="8" '
                       f'letter-spacing="2" fill="{sage}" opacity=".6">{name.upper()}</text>')
    for ra, dec, mag in sky["stars"]:
        alt, az = up(ra, dec)
        if alt > 0:
            x, y = xy(alt, az)
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{.55 + (5.2 - mag) * .5:.1f}" fill="{hi}" '
                       f'opacity="{min(1, .45 + (5 - mag) * .15):.2f}"/>')
    where, tags = bodies(jd), []
    for name, (blon, blat, dist) in where.items():
        alt, az = up(*equatorial(blon, blat, jd))
        if name == "Luna":
            alt -= D_(math.asin(math.cos(R_(alt)) / dist))   # parallax: the Moon sits lower than from Earth's centre
        if alt <= 0:
            continue
        x, y = xy(alt, az)
        if name == "Sol":
            rays = "".join(centered.poly([(x + 13 * math.cos(R_(a)), y + 13 * math.sin(R_(a))),
                                          (x + (21 if a % 30 == 0 else 17) * math.cos(R_(a)), y + (21 if a % 30 == 0 else 17) * math.sin(R_(a)))])
                           for a in range(0, 360, 15))
            out.append(f'<g stroke="{gold}" fill="none"><circle cx="{x:.1f}" cy="{y:.1f}" r="9" stroke-width="1"/>'
                       f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{gold}" stroke="none"/>'
                       f'<path d="{rays}" stroke-width=".7" opacity=".8"/></g>'
                       + centered.label(x + 26, y + 4, "Sol", c, 11, "start", gold=True))
        elif name == "Luna":
            p = ((blon - where["Sol"][0]) % 360) / 360
            out.append(centered.moon(x, y, 12, p, ink, .8) +
                       f'<circle cx="{x:.1f}" cy="{y:.1f}" r="12" fill="none" stroke="{gold}" stroke-width="1"/>'
                       f'<circle cx="{x:.1f}" cy="{y:.1f}" r="18" fill="none" stroke="{gold}" stroke-width=".5" '
                       f'stroke-dasharray="1 3" opacity=".7"/>' + centered.label(x + 24, y + 4, "Luna", c, 11, "start", gold=True))
        else:
            ty = y - 6
            while any(abs(x - tx) < 60 and abs(ty - t) < 13 for tx, t in tags):
                ty += 13                          # planets in conjunction: stack their names
            tags.append((x, ty))
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{hi}"/>'
                       f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="none" stroke="{ink}" stroke-width=".5" opacity=".7"/>'
                       + centered.label(x + 11, ty, name, c, 10, "start"))
    local = when.astimezone()
    head = (f"{centered.roman(local.day)} · {centered.roman(local.month)} · {centered.roman(local.year)}"
            f"  ·  HORA {centered.roman(local.hour or 24)}")
    caption = f"Facies caeli  ·  {abs(lat):.0f}° {'N' if lat >= 0 else 'S'}"
    return centered.frame(c, 0, "".join(out), caption, cy - R - 44, cy + R + 44, head=head)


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
    install() if args.install else remove() if args.remove else tick()
