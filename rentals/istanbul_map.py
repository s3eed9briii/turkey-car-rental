"""Rota's own map of Istanbul: the 39 real district shapes as one SVG, lime where there are cars.

The shapes come from OpenStreetMap (© OpenStreetMap contributors, ODbL), downloaded once and
shrunk by rentals/data/build_districts.py into rentals/data/istanbul_districts.json (~65 KB).
No map service at run time: the map loads instantly, costs nothing and sends nobody the
visitor's address.
"""
import json
from functools import lru_cache
from pathlib import Path

# Map units: 1 degree of latitude = 1000; longitude is shrunk by cos(41°) so shapes look right.
# build_districts.py uses the same numbers.
LNG_SCALE = 755
LAT_SCALE = 1000
WEST, NORTH = 27.8, 41.7

LABELS = [("Black Sea", 41.28, 28.99, "sea"), ("Sea of Marmara", 40.925, 28.93, "sea"),
          ("Bosphorus", 41.115, 29.075, "strait")]
CORE = (40.96, 41.10, 28.85, 29.15)  # (south, north, west, east): always in view on the big maps


def project(lat, lng):
    """(lat, lng) -> (x, y) in map units."""
    return round((lng - WEST) * LNG_SCALE, 1), round((NORTH - lat) * LAT_SCALE, 1)


@lru_cache(maxsize=1)
def district_shapes():
    """{slug: {"name": ..., "d": svg path}} for Istanbul's 39 districts."""
    path = Path(__file__).parent / "data" / "istanbul_districts.json"
    return json.loads(path.read_text(encoding="utf-8"))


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
    with_cars = {p.get("slug"): p for p in pins}
    districts = [{"slug": slug, "d": shape["d"], "pin": with_cars.get(slug)}
                 for slug, shape in district_shapes().items() if shape["d"]]
    return {
        "view_box": f"{x0} {y0} {width} {round(y1 - y0, 1)}",
        "bounds": f"{x0} {y0} {x1} {y1}",  # map.js fits this box into the free part of the screen
        "scale": round(width / 400, 3),  # pin size until map.js measures the real width
        "districts": districts,
        "labels": [{"text": t, "x": project(lat, lng)[0], "y": project(lat, lng)[1], "kind": k}
                   for t, lat, lng, k in LABELS],
        "pins": pins,
    }
