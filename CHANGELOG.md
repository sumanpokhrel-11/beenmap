# Changelog

## 0.1.0 (unreleased)

First release.

- Region maps drawn as SVG: visited districts or countries are shaded and landmarks are pinned on top. No tiles, no CDN, works offline.
- Built-in maps: `nepal` (77 districts, 7 provinces, following the official 2020 map) and `world` (240 countries and territories)
- Custom maps from any GeoJSON file (`map: file.geojson`, `name_field`)
- Automatic district detection from coordinates, a `region` override, and a `visited` list for places without pins
- Alias spellings for Nepal districts and common country names, with "did you mean" suggestions
- Stats: places, regions, province groups and years
- On phones the panel collapses to a bar under the map with a "Show list" button; search only appears with 10+ places
- Warning for duplicate keys in YAML files (usually a missing `- ` that merges two places)
- Zoom, drag, tooltips, filtering by district, search, place cards with photo and link
- Responsive layout, automatic dark mode, custom visited colour
- `beenmap init`, `check`, `build` and `regions` commands
- YAML, JSON and CSV input, with all field errors reported together
- Python API: `load`, `validate`, `load_map`, `builtin_maps`, `render`, `build`
