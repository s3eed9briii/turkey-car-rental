"""Turn OSM's Istanbul district relations (Overpass `out geom`) into small SVG paths.

Usage: python -I build_districts.py IN.json OUT.json
Output: {"slug": "M x y L ... Z M ... Z", ...} in istanbul_map.py's map units.
"""
import json
import sys

LNG_SCALE, LAT_SCALE, WEST, NORTH = 755, 1000, 27.8, 41.7
TOLERANCE = 0.0006  # degrees (~60 m): small file, still the real shape

TR = str.maketrans("ıİşŞğĞüÜöÖçÇâÂ", "iisSgGuUoOcCaA")


def slugify(name):
    return name.translate(TR).lower().replace(" ", "")


def join_rings(ways):
    """Chain way segments (lists of (lon, lat)) into closed rings."""
    ways = [w[:] for w in ways if len(w) > 1]
    rings = []
    while ways:
        ring = ways.pop(0)
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for i, w in enumerate(ways):
                if w[0] == ring[-1]:
                    ring += w[1:]
                elif w[-1] == ring[-1]:
                    ring += w[-2::-1]
                elif w[-1] == ring[0]:
                    ring = w[:-1] + ring
                elif w[0] == ring[0]:
                    ring = w[:0:-1] + ring
                else:
                    continue
                ways.pop(i)
                changed = True
                break
        rings.append(ring)
    return rings


def simplify(pts, tol):
    """Douglas-Peucker."""
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    norm = (dx * dx + dy * dy) ** 0.5 or 1e-12
    best, idx = 0, 0
    for i in range(1, len(pts) - 1):
        x, y = pts[i]
        d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / norm
        if d > best:
            best, idx = d, i
    if best > tol:
        return simplify(pts[:idx + 1], tol)[:-1] + simplify(pts[idx:], tol)
    return [pts[0], pts[-1]]


def area(ring):
    return abs(sum(ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1] for i in range(len(ring) - 1))) / 2


def to_path(ring):
    pts = ["%s %s" % (round((lon - WEST) * LNG_SCALE, 1), round((NORTH - lat) * LAT_SCALE, 1)) for lon, lat in ring]
    return "M" + " L".join(pts) + " Z"


def main(src, dst):
    data = json.load(open(src, encoding="utf-8"))
    out = {}
    for rel in data["elements"]:
        name = rel["tags"].get("name", "")
        outer = [[(p["lon"], p["lat"]) for p in m["geometry"]]
                 for m in rel.get("members", []) if m["type"] == "way" and m.get("role") in ("outer", "") and "geometry" in m]
        rings = [r for r in join_rings(outer) if len(r) > 3]
        paths = []
        for r in rings:
            if r[0] != r[-1]:
                r = r + [r[0]]
            half = len(r) // 2  # a closed ring starts and ends on one point: simplify two halves
            s = simplify(r[:half + 1], TOLERANCE)[:-1] + simplify(r[half:], TOLERANCE)
            if len(s) >= 4 and area(r) > 0.00002:  # drop specks (tiny rocks)
                paths.append(to_path(s))
        out[slugify(name)] = {"name": name, "d": " ".join(paths)}
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(len(out), "districts,", sum(len(v["d"]) for v in out.values()) // 1024, "KB of paths")
    print(sorted(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
