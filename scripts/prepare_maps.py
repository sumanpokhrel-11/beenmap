"""Rebuild the built-in maps in src/beenmap/maps/ from the original boundary data.

You only need this to update or add a built-in map. Normal users never run it.

Sources (download them into one folder and pass its path):
  nepal-geojson/   https://github.com/Acesmndr/nepal-geojson  (MIT, (c) Aashish Manandhar)
                   generated-geojson/nepal-with-districts-acesmndr.geojson,
                   generated-geojson/nepal-with-provinces-acesmndr.geojson
                   (Nepal's 2020 map, with Lipulekh, Kalapani and Limpiyadhura)
  world-atlas/     https://www.npmjs.com/package/world-atlas v2 (ISC, Natural Earth data, public domain)
                   countries-50m.json

Usage:  python scripts/prepare_maps.py /path/to/sources
"""

import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "src" / "beenmap" / "maps"

PROVINCES = {"1": "Koshi", "2": "Madhesh", "3": "Bagmati", "4": "Gandaki",
             "5": "Lumbini", "6": "Karnali", "7": "Sudurpashchim"}

# Common alternative spellings -> name used in the data.
NEPAL_ALIASES = {
    "Chitwan": "Chitawan", "Kavre": "Kabhrepalanchok", "Kavrepalanchok": "Kabhrepalanchok",
    "Kavrepalanchowk": "Kabhrepalanchok", "Kabhre": "Kabhrepalanchok", "Makwanpur": "Makawanpur",
    "Tanahun": "Tanahu", "Dhanusa": "Dhanusha", "Kapilvastu": "Kapilbastu",
    "Sindhupalchowk": "Sindhupalchok", "Udaypur": "Udayapur", "Tehrathum": "Terhathum",
    "Bardia": "Bardiya", "Ramechap": "Ramechhap", "Nawalpur": "Nawalparasi East",
    "Parasi": "Nawalparasi West", "Nawalparasi (Bardaghat Susta East)": "Nawalparasi East",
    "Nawalparasi (Bardaghat Susta West)": "Nawalparasi West", "Solu": "Solukhumbu",
    "Solukhumbhu": "Solukhumbu", "Sankhuwasava": "Sankhuwasabha", "Illam": "Ilam",
    "Okhaldunga": "Okhaldhunga", "Dolkha": "Dolakha", "Eastern Rukum": "Rukum East",
    "Western Rukum": "Rukum West", "Lalitpur (Patan)": "Lalitpur",
}


def rdp(points, eps):
    """Ramer-Douglas-Peucker line simplification (iterative)."""
    if len(points) < 3:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = points[a], points[b]
        dx, dy = x2 - x1, y2 - y1
        norm = (dx * dx + dy * dy) ** 0.5
        best, idx = 0.0, None
        for i in range(a + 1, b):
            x, y = points[i]
            if norm:
                d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / norm
            else:  # closed loop (start == end): use distance to that point
                d = ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
            if d > best:
                best, idx = d, i
        if idx is not None and best > eps:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(points, keep) if k]


def simplify_ring(ring, eps, digits):
    if ring[0] == ring[-1]:
        ring = ring[:-1]
    # Split the closed ring in two so RDP keeps it closed and well shaped.
    half = len(ring) // 2
    out = rdp(ring[: half + 1], eps)[:-1] + rdp(ring[half:] + ring[:1], eps)[:-1]
    out = [[round(x, digits), round(y, digits)] for x, y in out]
    dedup = [p for i, p in enumerate(out) if p != out[i - 1]]
    return dedup if len(dedup) >= 3 else None


def polygons(geom):
    return [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]


def nepal(src):
    base = src / "nepal-geojson" / "generated-geojson"
    districts = json.loads((base / "nepal-with-districts-acesmndr.geojson").read_text())
    states = json.loads((base / "nepal-with-provinces-acesmndr.geojson").read_text())
    eps, digits = 0.004, 3
    regions = []
    for f in districts["features"]:
        rings = [r for poly in polygons(f["geometry"]) for ring in poly
                 if (r := simplify_ring(ring, eps, digits))]
        name = f["properties"]["DISTRICT"].title()   # source is upper case, e.g. "EASTERN RUKUM"
        regions.append({"name": NEPAL_ALIASES.get(name, name),   # keep the names earlier versions used
                        "group": PROVINCES[str(f["properties"]["PROVINCE"])], "rings": rings})
    if len({r["name"] for r in regions}) != 77:
        sys.exit("nepal: expected 77 uniquely named districts")
    outlines = [r for f in states["features"] for poly in polygons(f["geometry"])
                for r in [simplify_ring(poly[0], eps, digits)] if r]
    return {"title": "Nepal", "unit": "district", "units": "districts",
            "group_unit": "province", "group_units": "provinces",
            "credit": 'Boundaries: <a href="https://github.com/Acesmndr/nepal-geojson">nepal-geojson</a> (MIT)',
            "aliases": NEPAL_ALIASES, "regions": sorted(regions, key=lambda r: r["name"]),
            "outlines": outlines}


def world(src):
    topo = json.loads((src / "world-atlas" / "countries-50m.json").read_text())
    (sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
    arcs, raw = [], []
    for arc in topo["arcs"]:  # delta-decode, then simplify each shared arc once: no gaps between countries
        x = y = 0
        pts = []
        for dx, dy in arc:
            x, y = x + dx, y + dy
            pts.append([x * sx + tx, y * sy + ty])
        raw.append(pts)
        arcs.append(rdp(pts, 0.06))

    def ring(idxs, src=arcs):
        pts = []
        for i in idxs:
            a = src[i] if i >= 0 else src[~i][::-1]
            pts.extend(a if not pts else a[1:])
        if min(x for x, _ in pts) < -170 and max(x for x, _ in pts) > 170:
            pts = [[x + 360 if x < 0 else x, y] for x, y in pts]  # crosses 180 deg (Russia, Fiji): keep it in one piece
        pts = [[round(x, 2), round(y, 2)] for x, y in pts]
        pts = [p for i, p in enumerate(pts) if p != pts[i - 1]]
        if len(pts) >= 3:
            return pts
        return ring(idxs, raw) if src is arcs else None  # tiny island: keep full detail

    regions = []
    for g in topo["objects"]["countries"]["geometries"]:
        if g.get("type") not in ("Polygon", "MultiPolygon") or g["properties"]["name"] == "Antarctica":
            continue
        polys = [g["arcs"]] if g["type"] == "Polygon" else g["arcs"]
        rings = [r for poly in polys for idxs in poly if (r := ring(idxs))]
        if rings:
            regions.append({"name": g["properties"]["name"], "rings": rings})
    return {"title": "World", "unit": "country", "units": "countries",
            "credit": 'Boundaries: <a href="https://www.naturalearthdata.com/">Natural Earth</a>',
            "aliases": {"USA": "United States of America", "United States": "United States of America",
                        "UK": "United Kingdom", "Czech Republic": "Czechia", "UAE": "United Arab Emirates",
                        "Korea": "South Korea", "Turkiye": "Turkey", "Burma": "Myanmar",
                        "Bosnia and Herzegovina": "Bosnia and Herz.", "North Macedonia": "Macedonia",
                        "Ivory Coast": "Côte d'Ivoire", "DR Congo": "Dem. Rep. Congo",
                        "Democratic Republic of the Congo": "Dem. Rep. Congo"},
            "regions": sorted(regions, key=lambda r: r["name"])}


if __name__ == "__main__":
    src = Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in (("nepal", nepal), ("world", world)):
        data = fn(src)
        path = OUT / f"{name}.json"
        path.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
        print(f"{path.name}: {len(data['regions'])} regions, {path.stat().st_size // 1024} KB")
