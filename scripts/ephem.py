"""Where the Sun, the Moon and the planets are: low-precision orbits after Paul Schlyter,
"How to compute planetary positions". Angles in degrees.

shortcut: no precession or nutation, positions are good to a few tenths of a degree until about 2050.
"""

import math

R_, D_ = math.radians, math.degrees
PLANETS = {  # N, i, w, a, e, M at 2000 Jan 0.0 and their daily change
    "Mercurius": ((48.3313, 3.24587e-5), (7.0047, 5e-8), (29.1241, 1.01444e-5), (.387098, 0), (.205635, 5.59e-10), (168.6562, 4.0923344368)),
    "Venus": ((76.6799, 2.4659e-5), (3.3946, 2.75e-8), (54.891, 1.38374e-5), (.72333, 0), (.006773, -1.302e-9), (48.0052, 1.6021302244)),
    "Mars": ((49.5574, 2.11081e-5), (1.8497, -1.78e-8), (286.5016, 2.92961e-5), (1.523688, 0), (.093405, 2.516e-9), (18.6021, .5240207766)),
    "Iuppiter": ((100.4542, 2.76854e-5), (1.303, -1.557e-7), (273.8777, 1.64505e-5), (5.20256, 0), (.048498, 4.469e-9), (19.895, .0830853001)),
    "Saturnus": ((113.6634, 2.3898e-5), (2.4886, -1.081e-7), (339.3939, 2.97661e-5), (9.55475, 0), (.055546, -9.499e-9), (316.967, .0334442282)),
}


def orbit(d, N, i, w, a, e, M):
    """Ecliptic longitude, latitude (degrees) and distance of a body on a Kepler orbit, d days after 2000 Jan 0.0."""
    N, i, w, M = (R_(v) for v in (N, i, w, M % 360))
    E = M + e * math.sin(M) * (1 + e * math.cos(M))
    for _ in range(5):
        E -= (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
    xv, yv = a * (math.cos(E) - e), a * math.sqrt(1 - e * e) * math.sin(E)
    r, u = math.hypot(xv, yv), math.atan2(yv, xv) + w
    x = r * (math.cos(N) * math.cos(u) - math.sin(N) * math.sin(u) * math.cos(i))
    y = r * (math.sin(N) * math.cos(u) + math.cos(N) * math.sin(u) * math.cos(i))
    z = r * math.sin(u) * math.sin(i)
    return D_(math.atan2(y, x)) % 360, D_(math.atan2(z, math.hypot(x, y))), r


def rect(lon, lat, r):
    return (r * math.cos(R_(lat)) * math.cos(R_(lon)), r * math.cos(R_(lat)) * math.sin(R_(lon)), r * math.sin(R_(lat)))


def bodies(jd):
    """Geocentric ecliptic (lon, lat, distance) of the Sun, the Moon (distance in Earth radii) and the five planets."""
    d = jd - 2451543.5
    sun_w, ms = 282.9404 + 4.70935e-5 * d, R_((356.047 + .9856002585 * d) % 360)
    slon, _, sr = orbit(d, 0, 0, sun_w, 1, .016709 - 1.151e-9 * d, D_(ms))
    out = {"Sol": (slon, 0, sr)}
    # the Moon, with its largest perturbations
    mn, mw, mm = 125.1228 - .0529538083 * d, 318.0634 + .1643573223 * d, (115.3654 + 13.0649929509 * d) % 360
    lon, lat, r = orbit(d, mn, 5.1454, mw, 60.2666, .0549, mm)
    Mm, Lm = R_(mm), R_(mm + mw + mn)
    D, F = Lm - R_(sun_w) - ms, Lm - R_(mn)
    lon += (-1.274 * math.sin(Mm - 2 * D) + .658 * math.sin(2 * D) - .186 * math.sin(ms) - .059 * math.sin(2 * Mm - 2 * D)
            - .057 * math.sin(Mm - 2 * D + ms) + .053 * math.sin(Mm + 2 * D) + .046 * math.sin(2 * D - ms)
            + .041 * math.sin(Mm - ms) - .035 * math.sin(D) - .031 * math.sin(Mm + ms))
    lat += -.173 * math.sin(F - 2 * D) - .055 * math.sin(Mm - F - 2 * D) - .046 * math.sin(Mm + F - 2 * D)
    out["Luna"] = (lon % 360, lat, r - .58 * math.cos(Mm - 2 * D) - .46 * math.cos(2 * D))
    sx, sy, _ = rect(slon, 0, sr)
    for name, (lon, lat, r) in helio(jd).items():
        x, y, z = rect(lon, lat, r)
        x, y = x + sx, y + sy                     # heliocentric to geocentric
        out[name] = (D_(math.atan2(y, x)) % 360, D_(math.atan2(z, math.hypot(x, y))), math.hypot(x, y, z))
    return out


def helio(jd):
    """Heliocentric ecliptic (lon, lat, distance in AU) of the five planets, with Jupiter's and Saturn's largest perturbations."""
    d = jd - 2451543.5
    mj, msat = R_(19.895 + .0830853001 * d), R_(316.967 + .0334442282 * d)
    fix = {"Iuppiter": -.332 * math.sin(2 * mj - 5 * msat - R_(67.6)) - .056 * math.sin(2 * mj - 2 * msat + R_(21)),
           "Saturnus": .812 * math.sin(2 * mj - 5 * msat - R_(67.6)) - .229 * math.cos(2 * mj - 4 * msat - R_(2))
                       + .119 * math.sin(mj - 2 * msat - R_(3))}
    out = {}
    for name, els in PLANETS.items():
        lon, lat, r = orbit(d, *(v0 + v1 * d for v0, v1 in els))
        out[name] = ((lon + fix.get(name, 0)) % 360, lat, r)
    return out


def phase(where, name):
    """A planet's phase counted like the Moon's (0 new, .5 full, 1 new again), from the angle Sun-planet-Earth in bodies()."""
    (slon, _, R), (lon, lat, D) = where["Sol"], where[name]
    r2 = R * R + D * D - 2 * R * D * math.cos(R_(lat)) * math.cos(R_(lon - slon))
    p = .5 - D_(math.acos((r2 + D * D - R * R) / (2 * math.sqrt(r2) * D))) / 360
    return p if (lon - slon) % 360 < 180 else 1 - p   # east of the Sun it is lit like a waxing moon


def ring_tilt(where):
    """How far Saturn's rings open towards the Earth, in degrees: positive when we see their north face."""
    lon, lat, _ = where["Saturnus"]
    i = R_(28.075)                                # the ring plane leans this much on the ecliptic, node at 169.51
    return D_(math.asin(math.sin(i) * math.cos(R_(lat)) * math.sin(R_(lon - 169.508)) - math.cos(i) * math.sin(R_(lat))))


def equatorial(lon, lat, jd):
    """Ecliptic to right ascension and declination, in degrees."""
    ecl = R_(23.4393 - 3.563e-7 * (jd - 2451543.5))
    x, y, z = rect(lon, lat, 1)
    y, z = y * math.cos(ecl) - z * math.sin(ecl), y * math.sin(ecl) + z * math.cos(ecl)
    return D_(math.atan2(y, x)) % 360, D_(math.asin(z))


def horizon(ra, dec, jd, lat, lon):
    """Altitude and azimuth (from north through east) in degrees, for an observer at lat, lon."""
    ha = R_(280.46061837 + 360.98564736629 * (jd - 2451545) + lon - ra)
    dec, lat = R_(dec), R_(lat)
    alt = math.asin(math.sin(dec) * math.sin(lat) + math.cos(dec) * math.cos(lat) * math.cos(ha))
    az = math.atan2(-math.sin(ha) * math.cos(dec), math.cos(lat) * math.sin(dec) - math.sin(lat) * math.cos(dec) * math.cos(ha))
    return D_(alt), D_(az) % 360


def julian(when):
    return when.timestamp() / 86400 + 2440587.5
