"""Command line interface: `beenmap init | check | build | regions`."""

import argparse
import sys
from pathlib import Path

from . import BeenmapError, __version__, build, builtin_maps, load_map

SAMPLE = """\
# beenmap places file. Docs: https://github.com/sumanpokhrel-11/beenmap/blob/main/docs/data-format.md
title: Places I've been
subtitle: Exploring Nepal one district at a time
map: nepal              # nepal | world | path/to/your.geojson

# Districts you've been to but have no landmark pinned for (optional).
# Run `beenmap regions nepal` to see every name.
visited:
  - Bhaktapur
  - Lalitpur
  - Chitwan

places:
  - name: Swayambhunath
    lat: 27.7149
    lon: 85.2904
    date: 2024-03
    category: Temple
    note: The monkey temple. Go early for the sunrise over the valley.

  - name: Phewa Lake
    lat: 28.2096
    lon: 83.9595
    date: 2025-01
    city: Pokhara
    category: Nature
    link: https://en.wikipedia.org/wiki/Phewa_Lake

  - name: Lumbini
    lat: 27.4833
    lon: 83.2767
    date: 2025-06
    category: Heritage
    note: Birthplace of the Buddha.
"""


def main(argv=None):
    parser = argparse.ArgumentParser(prog="beenmap", description="Build a static map of the places you've visited.")
    parser.add_argument("--version", action="version", version=f"beenmap {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="write a sample places.yaml to start from")
    p_init.add_argument("path", nargs="?", default="places.yaml")
    p_init.add_argument("--force", action="store_true", help="overwrite an existing file")

    p_check = sub.add_parser("check", help="validate a places file without writing anything")
    p_check.add_argument("source")

    p_build = sub.add_parser("build", help="build the HTML map page")
    p_build.add_argument("source", help="places file (.yaml, .yml, .json or .csv)")
    p_build.add_argument("-o", "--output", default="map.html", help="output HTML file (default: map.html)")
    p_build.add_argument("--title")
    p_build.add_argument("--subtitle")
    p_build.add_argument("--map", help=f"built-in map ({', '.join(builtin_maps())}) or a GeoJSON file")
    p_build.add_argument("--name-field", help="GeoJSON property holding region names (custom maps)")
    p_build.add_argument("--visited", help="comma separated regions visited without a pinned place")
    p_build.add_argument("--color", help="colour for visited regions, e.g. #2a9d8f")
    p_build.add_argument("--no-sidebar", dest="sidebar", action="store_false", default=None,
                         help="map only, handy for small embeds")

    p_regions = sub.add_parser("regions", help="list the region names a map uses")
    p_regions.add_argument("map", nargs="?", default="nepal")
    p_regions.add_argument("--name-field")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "init":
            path = Path(args.path)
            if path.exists() and not args.force:
                raise BeenmapError(f"{path} already exists (use --force to overwrite)")
            path.write_text(SAMPLE, encoding="utf-8")
            print(f"wrote {path}. Edit it, then run: beenmap build {path}")
        elif args.cmd == "check":
            _, warnings = build(args.source, None)
            _warn(warnings)
            print("ok")
        elif args.cmd == "regions":
            gmap = load_map(args.map, args.name_field)
            for r in sorted(gmap["regions"], key=lambda r: (r.get("group", ""), r["name"])):
                print(f"{r['name']}\t{r['group']}" if r.get("group") else r["name"])
        else:
            visited = args.visited.split(",") if args.visited else None
            out, warnings = build(args.source, args.output, title=args.title, subtitle=args.subtitle,
                                  map=args.map, name_field=args.name_field, visited=visited,
                                  color=args.color, sidebar=args.sidebar)
            _warn(warnings)
            print(f"wrote {out}")
    except BeenmapError as e:
        for line in e.errors:
            print(f"error: {line}", file=sys.stderr)
        return 1
    return 0


def _warn(warnings):
    for line in warnings:
        print(f"warning: {line}", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
