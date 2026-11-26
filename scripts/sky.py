#!/usr/bin/env python3
"""Turn Serrit's wallpaper with the hour, and draw tonight's moon in the evening.

    scripts/sky.py            # set the plate for this hour, if Serrit is the current theme
    scripts/sky.py --install  # run it every 10 minutes with a systemd user timer
    scripts/sky.py --remove   # stop the timer

Day (sunrise to sunset) shows the Copernican plate, evening (sunset to 23:00)
tonight's moon, night (23:00 to sunrise) Orion. Times follow the system clock and
timezone; sunrise and sunset come from Omarchy's location (the one the weather
uses), or 07:00 and 18:00 when there is none. It only changes the wallpaper when
a new part of the day starts, so a wallpaper you pick yourself stays until then.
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

ROOT = Path(__file__).resolve().parent.parent
LIVE = Path.home() / ".local/state/omarchy/current/theme/backgrounds"
STATE = Path.home() / ".local/state/serrit-sky/last"
UNIT = Path.home() / ".config/systemd/user/serrit-sky"
LOCATION = Path.home() / ".local/state/omarchy/settings/weather.json"
PLATES = {"day": "17-copernicus.png", "evening": "0-tonight.png", "night": "8-orion.png"}
BEDTIME = 23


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


def sun(date, lat, lon):
    """Sunrise and sunset on that date as aware UTC datetimes, or None when the sun does not cross the horizon."""
    n = round(date.toordinal() + 1721425 - 2451545 + 0.0008)
    j = n - lon / 360
    m = math.radians((357.5291 + 0.98560028 * j) % 360)
    lam = math.radians((math.degrees(m) + 1.9148 * math.sin(m) + 0.02 * math.sin(2 * m)
                        + 0.0003 * math.sin(3 * m) + 282.9372) % 360)
    transit = 2451545 + j + 0.0053 * math.sin(m) - 0.0069 * math.sin(2 * lam)
    dec = math.asin(math.sin(lam) * math.sin(math.radians(23.4397)))
    cos_w = ((math.sin(math.radians(-0.833)) - math.sin(math.radians(lat)) * math.sin(dec))
             / (math.cos(math.radians(lat)) * math.cos(dec)))
    if abs(cos_w) > 1:
        return None
    w = math.degrees(math.acos(cos_w)) / 360
    utc = lambda jd: datetime.datetime.fromtimestamp((jd - 2440587.5) * 86400, datetime.timezone.utc)
    return utc(transit - w), utc(transit + w)


def band(now, where):
    """The part of the day at local time `now`, and the date it began on (night runs past midnight)."""
    times = sun(now.date(), *where) if where else None
    if times:
        rise, dusk = (t.astimezone(now.tzinfo).time() for t in times)
    else:                                         # no location, or polar day/night
        rise, dusk = datetime.time(7), datetime.time(18)
    t, bed = now.time(), datetime.time(BEDTIME)
    yesterday = now.date() - datetime.timedelta(days=1)
    if dusk < rise:                               # sunset after midnight: far north in early summer
        return ("day", yesterday) if t < dusk else ("night", yesterday) if t < rise else ("day", now.date())
    if t < rise:
        return "night", yesterday
    if t < dusk:
        return "day", now.date()
    return ("evening" if t < bed else "night"), now.date()


def draw_tonight(now):
    """Render tonight's moon plate into the live theme, the same size as the other plates."""
    colors = tomllib.loads((ROOT / "colors.toml").read_text())
    svg = centered.tonight(colors, now.astimezone(datetime.timezone.utc))
    subprocess.run(["rsvg-convert", "-w", "3840", "-h", "2160", "-o", str(LIVE / "0-tonight.png")],
                   input=svg.encode(), check=True)


def tick():
    current = subprocess.run(["omarchy-theme-current"], capture_output=True, text=True).stdout.strip()
    if current != "Serrit" or not LIVE.is_dir():
        return
    now = datetime.datetime.now().astimezone()
    name, began = band(now, location())
    plate = PLATES[name]
    key = f"{began} {name}"
    if STATE.exists() and STATE.read_text().strip() == key:
        return                                   # same part of the day: leave the user's choice alone
    if plate == "0-tonight.png":
        draw_tonight(now)
    if not (LIVE / plate).exists():
        return
    subprocess.run(["omarchy-theme-bg-set", str(LIVE / plate)], check=True)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(key)


def install():
    UNIT.parent.mkdir(parents=True, exist_ok=True)
    Path(f"{UNIT}.service").write_text(
        "[Unit]\nDescription=Serrit: turn the wallpaper with the hour\n\n"
        f"[Service]\nType=oneshot\nExecStart={sys.executable} {Path(__file__).resolve()}\n")
    Path(f"{UNIT}.timer").write_text(
        "[Unit]\nDescription=Serrit: turn the wallpaper with the hour\n\n"
        "[Timer]\nOnCalendar=*:0/10\nOnStartupSec=30s\nPersistent=true\n"
        "OnClockChange=true\nOnTimezoneChange=true\n\n[Install]\nWantedBy=timers.target\n")
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
    subprocess.run(["systemctl", "--user", "enable", "--now", "serrit-sky.timer"], check=True)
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
    cet = datetime.timezone(datetime.timedelta(hours=1))
    rise, dusk = (t.astimezone(cet) for t in sun(datetime.date(2026, 11, 26), 39.47, -0.38))
    assert (rise.strftime("%H:%M"), dusk.strftime("%H:%M")) == ("07:57", "17:40")  # Valencia, late November
    at = lambda h: band(datetime.datetime(2026, 11, 26, h, 30, tzinfo=cet), (39.47, -0.38))[0]
    assert [at(h) for h in (0, 7, 8, 17, 18, 22, 23)] == ["night", "night", "day", "day", "evening", "evening", "night"]  # 17:30 is before sunset
    assert band(datetime.datetime(2026, 11, 27, 1, tzinfo=cet), None) == ("night", datetime.date(2026, 11, 26))
    assert sun(datetime.date(2026, 6, 21), 80, 0) is None               # midnight sun
    cest = datetime.timezone(datetime.timedelta(hours=2))
    bodo = lambda h, m=0: band(datetime.datetime(2026, 5, 28, h, m, tzinfo=cest), (67.28, 14.40))
    assert [bodo(0)[0], bodo(1)[0], bodo(4)[0], bodo(23, 30)[0]] == ["day", "night", "day", "day"]  # sets 00:11, rises 01:48
    install() if args.install else remove() if args.remove else tick()
