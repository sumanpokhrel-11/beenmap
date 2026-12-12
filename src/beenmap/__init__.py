"""beenmap: shade the districts or countries you've visited and pin your landmarks.

Builds one self-contained HTML page with an SVG map. No tiles, no CDN, works offline.
"""

import csv
import difflib
import html
import json
import math
import re
from importlib.resources import files
from pathlib import Path

__version__ = "0.1.0"
__all__ = ["load", "load_map", "validate", "render", "build", "builtin_maps", "BeenmapError"]

FIELDS = {"name", "lat", "lon", "date", "country", "city", "region", "category", "note", "photo", "link"}
OPTIONS = {"title", "subtitle", "map", "name_field", "visited", "color", "sidebar"}
DEFAULTS = {"title": "Places I've been", "subtitle": "", "map": "nepal", "name_field": None,
            "visited": [], "color": "#e76f51", "sidebar": True}
NAME_FIELDS = ("name", "NAME", "Name", "NAME_EN", "name_en", "ADMIN", "DIST_EN", "DISTRICT", "STATE", "st_nm")
DATE_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{3}([0-9a-fA-F]{3})?$")
BAD_URL_RE = re.compile(r"^\s*(javascript|data|vbscript):", re.I)
WIDTH = 1000  # SVG user units; the page scales it to fit


class BeenmapError(ValueError):
    """Raised for unreadable or invalid input. `errors` lists every problem found."""

    def __init__(self, errors):
        self.errors = errors if isinstance(errors, list) else [errors]
        super().__init__("\n".join(self.errors))


# ---------------------------------------------------------------- input files

def load(path):
    """Read a .yaml/.yml, .json or .csv places file. Returns (places, options)."""
    return _load(path)[:2]


def _load(path):
    """Like load(), plus a list of warnings found while parsing (duplicate YAML keys)."""
    path = Path(path)
    warnings = []
    if not path.is_file():
        raise BeenmapError(f"file not found: {path}")
    suffix = path.suffix.lower()
    text = path.read_text(encoding="utf-8-sig")
    if suffix == ".csv":
        return list(csv.DictReader(text.splitlines())), {}, warnings
    if suffix in (".yaml", ".yml"):
        try:
            import yaml
        except ImportError:
            raise BeenmapError("YAML input needs PyYAML: pip install 'beenmap[yaml]'") from None
        class Loader(yaml.SafeLoader):
            pass

        def mapping(loader, node):
            # A forgotten "- " merges the next place into the previous one and
            # PyYAML silently keeps the last value, so flag repeated keys.
            seen = set()
            for key_node, _ in node.value:
                key = loader.construct_object(key_node, deep=True)
                try:
                    dup = key in seen
                    seen.add(key)
                except TypeError:  # unhashable key, construct_mapping reports it
                    continue
                if dup:
                    warnings.append(f"line {key_node.start_mark.line + 1}: duplicate key '{key}', "
                                    "the earlier value is lost (missing '- ' before a new place?)")
            return loader.construct_mapping(node, deep=True)

        Loader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
        try:
            data = yaml.load(text, Loader=Loader)
        except yaml.YAMLError as e:
            raise BeenmapError(f"{path}: invalid YAML: {e}") from None
    elif suffix == ".json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise BeenmapError(f"{path}: invalid JSON: {e}") from None
    else:
        raise BeenmapError(f"unsupported file type '{suffix}' (use .yaml, .json or .csv)")
    if data is None:
        data = []
    if isinstance(data, list):
        return data, {}, warnings
    if isinstance(data, dict):
        places = data.get("places") or []
        if not isinstance(places, list):
            raise BeenmapError("'places' must be a list")
        return places, {k: v for k, v in data.items() if k != "places"}, warnings
    raise BeenmapError("expected a list of places, or a mapping with a 'places' list")


def builtin_maps():
    """Names of the maps shipped with beenmap."""
    return sorted(p.name[:-5] for p in files("beenmap").joinpath("maps").iterdir() if p.name.endswith(".json"))


def load_map(spec, name_field=None):
    """Load a built-in map by name ('nepal', 'world') or any GeoJSON file of polygons.

    Returns a dict with 'regions' (each {'name', 'group', 'rings'}), unit labels and credit.
    """
    spec = str(spec)
    if spec in builtin_maps():
        return json.loads(files("beenmap").joinpath("maps", f"{spec}.json").read_text(encoding="utf-8"))
    path = Path(spec)
    if not path.is_file():
        raise BeenmapError(f"map '{spec}' is not a built-in map ({', '.join(builtin_maps())}) or an existing GeoJSON file")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise BeenmapError(f"{path}: invalid GeoJSON: {e}") from None
    feats = data.get("features") if isinstance(data, dict) else None
    if not feats:
        raise BeenmapError(f"{path}: expected a GeoJSON FeatureCollection with polygon features")
    regions = []
    for i, f in enumerate(feats, start=1):
        geom, props = f.get("geometry") or {}, f.get("properties") or {}
        if geom.get("type") not in ("Polygon", "MultiPolygon"):
            continue
        key = name_field or next((k for k in NAME_FIELDS if props.get(k)), None)
        if not key or not props.get(key):
            raise BeenmapError(f"{path}: feature #{i} has no name; set name_field to the property that holds it "
                               f"(available: {', '.join(props) or 'none'})")
        polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        rings = [[[round(x, 5), round(y, 5)] for x, y, *_ in ring] for poly in polys for ring in poly]
        regions.append({"name": str(props[key]), "rings": rings})
    if not regions:
        raise BeenmapError(f"{path}: no Polygon or MultiPolygon features found")
    return {"title": path.stem, "unit": "region", "units": "regions", "credit": "", "aliases": {}, "regions": regions}


# ---------------------------------------------------------------- validation

def _url_ok(value):
    return not BAD_URL_RE.match(value)


def validate(places, options=None):
    """Check and normalise places and options.

    Returns (clean_places, clean_options, warnings). Raises BeenmapError listing
    every error at once, so a big file can be fixed in one pass.
    """
    errors, warnings, clean = [], [], []
    opts = dict(DEFAULTS)
    for key, value in (options or {}).items():
        if key not in OPTIONS:
            warnings.append(f"unknown option '{key}' ignored")
        elif value is not None:
            opts[key] = value
    opts["sidebar"] = str(opts["sidebar"]).lower() not in ("false", "0", "no", "off")
    if isinstance(opts["visited"], str):
        opts["visited"] = [v.strip() for v in opts["visited"].split(",") if v.strip()]
    if not isinstance(opts["visited"], list):
        errors.append("visited must be a list of region names")
        opts["visited"] = []
    opts["visited"] = [str(v) for v in opts["visited"]]
    if not COLOR_RE.match(str(opts["color"])):
        errors.append(f"color must be a hex colour like #e76f51, got '{opts['color']}'")

    for i, raw in enumerate(places or [], start=1):
        where = f"place #{i}"
        if not isinstance(raw, dict):
            errors.append(f"{where}: expected a mapping, got {type(raw).__name__}")
            continue
        raw = dict(raw)
        if "lng" in raw and "lon" not in raw:
            raw["lon"] = raw.pop("lng")
        if raw.get("name"):
            where = f"place #{i} ({str(raw['name']).strip()})"
        place = {}
        for key, value in raw.items():
            if key not in FIELDS:
                warnings.append(f"{where}: unknown field '{key}' ignored")
            elif value is not None and str(value).strip() != "":
                place[key] = str(value).strip() if key not in ("lat", "lon") else value
        if not place.get("name"):
            errors.append(f"{where}: 'name' is required")
        for key, low, high in (("lat", -90, 90), ("lon", -180, 180)):
            try:
                place[key] = float(place[key])
                if not low <= place[key] <= high:
                    errors.append(f"{where}: {key} {place[key]} is outside {low}..{high}")
            except KeyError:
                errors.append(f"{where}: '{key}' is required")
            except (TypeError, ValueError):
                errors.append(f"{where}: {key} must be a number, got '{place[key]}'")
        if "date" in place and not DATE_RE.match(place["date"]):
            errors.append(f"{where}: date must be YYYY, YYYY-MM or YYYY-MM-DD, got '{place['date']}'")
        for key in ("photo", "link"):
            if key in place and not _url_ok(place[key]):
                errors.append(f"{where}: {key} uses a blocked URL scheme")
        clean.append(place)
    if not clean and not opts["visited"]:
        errors.append("nothing to show: add some places or a 'visited' list")
    if errors:
        raise BeenmapError(errors)
    return clean, opts, warnings


# ---------------------------------------------------------------- geometry

def _contains(rings, x, y):
    """Even-odd point in polygon over all rings (handles holes and multipolygons)."""
    inside = False
    for ring in rings:
        j = len(ring) - 1
        for i in range(len(ring)):
            xi, yi = ring[i]
            xj, yj = ring[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                inside = not inside
            j = i
    return inside


def _resolver(gmap):
    index = {r["name"].lower(): i for i, r in enumerate(gmap["regions"])}
    for alias, real in gmap.get("aliases", {}).items():
        if real.lower() in index:
            index.setdefault(alias.lower(), index[real.lower()])

    def resolve(name):
        if name.lower() in index:
            return index[name.lower()], None
        close = difflib.get_close_matches(name.lower(), list(index), n=1, cutoff=0.6)
        hint = f" (did you mean '{gmap['regions'][index[close[0]]]['name']}'?)" if close else ""
        return None, f"unknown {gmap['unit']} '{name}'{hint}"
    return resolve


def _prepare(places, opts, gmap):
    """Assign each place to a region, project everything to SVG units. Returns view data."""
    regions = gmap["regions"]
    resolve = _resolver(gmap)
    errors, warnings = [], []
    pts = [p for r in regions for ring in r["rings"] for p in ring]
    min_x, max_x = min(p[0] for p in pts), max(p[0] for p in pts)
    min_y, max_y = min(p[1] for p in pts), max(p[1] for p in pts)
    k = math.cos(math.radians((min_y + max_y) / 2))  # equirectangular, corrected for latitude
    scale = WIDTH / ((max_x - min_x) * k)
    height = round((max_y - min_y) * scale, 1)

    def proj(lon, lat):
        return round((lon - min_x) * k * scale, 1), round((max_y - lat) * scale, 1)

    boxes = [(min(p[0] for ring in r["rings"] for p in ring), max(p[0] for ring in r["rings"] for p in ring),
              min(p[1] for ring in r["rings"] for p in ring), max(p[1] for ring in r["rings"] for p in ring))
             for r in regions]
    visited = {}
    shown = []
    for p in places:
        idx = None
        if "region" in p:
            idx, err = resolve(p["region"])
            if err:
                errors.append(f"place '{p['name']}': {err}")
                continue
        else:
            for i, (x0, x1, y0, y1) in enumerate(boxes):
                if x0 <= p["lon"] <= x1 and y0 <= p["lat"] <= y1 and _contains(regions[i]["rings"], p["lon"], p["lat"]):
                    idx = i
                    break
        if idx is None:
            warnings.append(f"place '{p['name']}' is outside the {gmap['title']} map and was left out "
                            f"(wrong coordinates, or set 'region' to place it)")
            continue
        p = dict(p, region=regions[idx]["name"])
        p["x"], p["y"] = proj(p["lon"], p["lat"])
        visited[idx] = visited.get(idx, 0) + 1
        shown.append(p)
    for name in opts["visited"]:
        idx, err = resolve(name)
        if err:
            errors.append(f"visited: {err}")
        else:
            visited.setdefault(idx, 0)
    if errors:
        raise BeenmapError(errors)

    paths = []
    for i, r in enumerate(regions):
        d = "".join("M" + " ".join("%g,%g" % proj(*pt) for pt in ring) + "Z" for ring in r["rings"])
        cls = ' class="v"' if i in visited else ""
        paths.append(f'<path d="{d}" data-i="{i}"{cls}/>')
    outline = "".join("M" + " ".join("%g,%g" % proj(*pt) for pt in ring) + "Z" for ring in gmap.get("outlines", []))

    info = [{"name": r["name"], "group": r.get("group", ""), "visited": i in visited, "count": visited.get(i, 0)}
            for i, r in enumerate(regions)]
    stats = [(str(len(shown)), "places" if len(shown) != 1 else "place"),
             (f"{len(visited)}/{len(regions)}", gmap["units"])]
    if gmap.get("group_units"):
        groups = {r.get("group") for r in regions}
        seen = {regions[i].get("group") for i in visited}
        stats.append((f"{len(seen)}/{len(groups)}", gmap["group_units"]))
    years = sorted({int(p["date"][:4]) for p in shown if "date" in p})
    if years:
        stats.append((str(years[0]) if len(years) == 1 else f"{years[0]}–{years[-1]}", "years"))
    return {"width": WIDTH, "height": height, "paths": "".join(paths), "outline": outline,
            "places": shown, "regions": info, "stats": stats, "warnings": warnings}


# ---------------------------------------------------------------- output

def _js_json(value):
    # Escape characters that could close the <script> block or start HTML parsing.
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":"))
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))


def _render(places, opts, gmap):
    view = _prepare(places, opts, gmap)
    stats = "".join(f"<div><b>{html.escape(v)}</b><span>{html.escape(label)}</span></div>" for v, label in view["stats"])
    config = {"places": view["places"], "regions": view["regions"], "unit": gmap["unit"],
              "groupUnit": gmap.get("group_unit", "").title()}
    values = {
        "TITLE": html.escape(str(opts["title"])),
        "SUBTITLE": html.escape(str(opts["subtitle"])),
        "BODY_CLASS": "" if opts["sidebar"] else "no-sidebar",
        "VERSION": __version__,
        "COLOR": opts["color"],
        "STATS": stats,
        "W": str(view["width"]),
        "H": str(view["height"]),
        "PATHS": view["paths"],
        "OUTLINE": view["outline"],
        "CREDIT": gmap.get("credit", ""),  # trusted: comes from the built-in map files only
        "CONFIG": _js_json(config),
    }
    page = files("beenmap").joinpath("template.html").read_text(encoding="utf-8")
    # Single pass, so user text that happens to contain "{{...}}" is never re-substituted.
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], page), view["warnings"]


def render(places, options=None):
    """Return the complete HTML page as a string. Input is validated first."""
    places, opts, _ = validate(places, options)
    return _render(places, opts, load_map(opts["map"], opts["name_field"]))[0]


def build(source, output="map.html", **options):
    """Load `source` (a file path or a list of place dicts) and write the HTML page to `output`.

    Keyword options (title, subtitle, map, name_field, visited, color, sidebar) override the file.
    A custom map path is looked up relative to the places file first.
    Pass output=None to validate everything without writing.
    Returns (output_path, warnings).
    """
    base = None
    if isinstance(source, (str, Path)):
        places, file_opts, load_warnings = _load(source)
        base = Path(source).parent
    else:
        places, file_opts, load_warnings = list(source), {}, []
    merged = {**file_opts, **{k: v for k, v in options.items() if v is not None}}
    places, opts, warnings = validate(places, merged)
    warnings = load_warnings + warnings
    spec = str(opts["map"])
    if base is not None and spec not in builtin_maps() and (base / spec).is_file():
        spec = str(base / spec)
    page, more = _render(places, opts, load_map(spec, opts["name_field"]))
    if output is None:  # dry run, used by `beenmap check`
        return None, warnings + more
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding="utf-8")
    return output, warnings + more
