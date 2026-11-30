"""Rota's own drawn map of Istanbul: land, sea and a pin per district, as one SVG.

No map service: the coastlines below are simplified by hand (longitude, latitude), so the
map loads instantly, costs nothing and sends nobody the visitor's address. It is a sketch
for choosing a district, not a street map.
"""

# Map units: 1 degree of latitude = 1000; longitude is shrunk by cos(41°) so shapes look right.
LNG_SCALE = 755
LAT_SCALE = 1000
WEST, NORTH = 27.8, 41.7


def project(lat, lng):
    """(lat, lng) -> (x, y) in map units."""
    return round((lng - WEST) * LNG_SCALE, 1), round((NORTH - lat) * LAT_SCALE, 1)


EUROPE = [
    (27.8, 41.02), (28.0, 41.04), (28.10, 41.06), (28.20, 41.07), (28.25, 41.065), (28.32, 41.06),
    (28.40, 41.05), (28.47, 41.035), (28.53, 41.03), (28.58, 41.015), (28.62, 41.0), (28.66, 40.99),
    (28.70, 40.985), (28.74, 40.975), (28.78, 40.965), (28.81, 40.96), (28.84, 40.965), (28.87, 40.975),
    (28.90, 40.985), (28.93, 40.995), (28.96, 41.003), (28.985, 41.012), (28.99, 41.02), (29.0, 41.035),
    (29.02, 41.045), (29.035, 41.06), (29.045, 41.075), (29.055, 41.09), (29.06, 41.11), (29.055, 41.13),
    (29.06, 41.15), (29.07, 41.175), (29.09, 41.20), (29.115, 41.225), (29.10, 41.235), (29.06, 41.245),
    (29.02, 41.25), (28.97, 41.255), (28.90, 41.27), (28.82, 41.30), (28.72, 41.34), (28.65, 41.37),
    (28.55, 41.43), (28.40, 41.50), (28.25, 41.55), (28.10, 41.58), (27.8, 41.62),
]
ASIA = [
    (29.135, 41.225), (29.12, 41.20), (29.105, 41.17), (29.095, 41.14), (29.08, 41.12), (29.07, 41.10),
    (29.065, 41.085), (29.06, 41.07), (29.05, 41.055), (29.04, 41.045), (29.025, 41.035), (29.015, 41.025),
    (29.01, 41.01), (29.02, 40.995), (29.025, 40.98), (29.04, 40.968), (29.06, 40.965), (29.08, 40.962),
    (29.10, 40.955), (29.12, 40.94), (29.14, 40.925), (29.17, 40.905), (29.20, 40.89), (29.24, 40.875),
    (29.27, 40.86), (29.29, 40.835), (29.31, 40.815), (29.35, 40.79), (29.40, 40.77), (29.50, 40.77),
    (29.60, 40.775), (29.75, 40.77), (29.95, 40.76), (30.1, 40.76), (30.1, 41.14), (29.9, 41.16),
    (29.70, 41.17), (29.61, 41.18), (29.50, 41.19), (29.40, 41.20), (29.30, 41.215), (29.22, 41.225),
    (29.17, 41.235),
]
# (lng, lat, half-width, half-height) in degrees
ISLANDS = [(29.12, 40.858, 0.02, 0.011), (29.095, 40.877, 0.012, 0.007),
           (29.067, 40.882, 0.008, 0.005), (29.05, 40.908, 0.007, 0.004)]
LAKES = [(28.765, 41.012, 0.022, 0.018), (28.58, 41.06, 0.03, 0.022)]
GOLDEN_HORN = [(28.977, 41.018), (28.965, 41.025), (28.95, 41.035), (28.94, 41.045), (28.935, 41.056)]
LABELS = [("Black Sea", 41.28, 28.99, "sea"), ("Sea of Marmara", 40.925, 28.93, "sea"),
          ("EUROPE", 41.105, 28.88, "side"), ("ASIA", 41.06, 29.13, "side")]

CORE = (40.96, 41.10, 28.85, 29.15)  # (south, north, west, east): always in view on the big maps


def _path(coords):
    return "M" + " L".join("%s %s" % project(lat, lng) for lng, lat in coords) + " Z"


def _ellipse(lng, lat, half_w, half_h):
    x, y = project(lat, lng)
    return {"cx": x, "cy": y, "rx": round(half_w * LNG_SCALE, 1), "ry": round(half_h * LAT_SCALE, 1)}


def short_name(name):
    """ "Beyoğlu (Taksim, Galata)" -> "Beyoğlu" """
    return name.split(" (")[0]


def map_svg(points, size="full"):
    """Everything the template needs to draw the map with these pins."""
    if size == "small":
        lat, lng = points[0]["lat"], points[0]["lng"]
        south, north, west, east = lat - 0.08, lat + 0.08, lng - 0.14, lng + 0.14
    else:
        south, north, west, east = CORE
        for p in points:
            south, north = min(south, p["lat"]), max(north, p["lat"])
            west, east = min(west, p["lng"]), max(east, p["lng"])
        south, north, west, east = south - 0.03, north + 0.03, west - 0.04, east + 0.04
    x0, y0 = project(north, west)
    x1, y1 = project(south, east)
    width = round(x1 - x0, 1)
    pins = []
    for i, p in enumerate(points):
        x, y = project(p["lat"], p["lng"])
        pins.append({**p, "x": x, "y": y, "index": i, "short": short_name(p["name"])})
    return {
        "view_box": f"{x0} {y0} {width} {round(y1 - y0, 1)}",
        "bounds": f"{x0} {y0} {x1} {y1}",  # map.js fits this box into the free part of the screen
        "scale": round(width / 400, 3),  # pin size until map.js measures the real width
        "europe": _path(EUROPE),
        "asia": _path(ASIA),
        "islands": [_ellipse(*i) for i in ISLANDS],
        "lakes": [_ellipse(*i) for i in LAKES],
        "golden_horn": "M" + " L".join("%s %s" % project(lat, lng) for lng, lat in GOLDEN_HORN),
        "labels": [{"text": t, "x": project(lat, lng)[0], "y": project(lat, lng)[1], "kind": k}
                   for t, lat, lng, k in LABELS],
        "pins": pins,
    }
