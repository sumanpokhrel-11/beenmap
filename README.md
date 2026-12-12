# beenmap

Shade the districts or countries you've visited, pin your favourite landmarks, and put the map on any website.

Most people don't need a world map with three lonely dots. They want to see **which parts of their own country** they've explored. beenmap draws the real district (or country, or state) shapes, colours the ones you've been to, and adds your landmarks on top. You get stats like **"23/77 districts, 6/7 provinces"**.

The output is **one HTML file**: no map tiles, no CDN, no API key, no JavaScript to write. It works offline, opens straight from your disk, and drops into a basic HTML site with a single `<iframe>`.

![beenmap screenshot](docs/screenshot.png)

## Features

- **Region maps, not tiles.** The page draws district or country shapes as SVG, shades the visited ones, and shows the boundary lines for provinces.
- **Built-in maps.** `nepal` (77 districts, 7 provinces) and `world` (240 countries and territories) are included.
- **Any country.** You can point beenmap at a GeoJSON file of states, counties or prefectures. See [custom maps](docs/custom-maps.md).
- **Automatic district detection.** You only give coordinates, and beenmap works out which district each landmark is in.
- **Visited without a pin.** You can list districts you passed through as plain names, even with no landmark to show.
- **Forgiving names.** Spellings like `Chitwan`, `Kavre` and `Makwanpur` are recognised, and typos get a "did you mean" hint.
- **Interactive.** You can zoom and drag the map, hover for names, click a district to filter the list, and click a pin for its note, photo and link.
- **One self-contained file.** It works offline and on GitHub Pages, Netlify, cPanel or any static host.
- **Mobile friendly with automatic dark mode.** The visited colour is up to you.
- **Readable input.** You can use YAML, JSON or CSV, so you can keep your list in a spreadsheet if you like.
- **Zero dependencies.** PyYAML is optional, for YAML input.

## Install

```bash
pip install "beenmap[yaml]"     # with YAML support (recommended)
pip install beenmap             # JSON and CSV only, no dependencies
```

beenmap needs Python 3.9 or newer.

## Quick start

```bash
beenmap init                 # writes a sample places.yaml
# edit places.yaml
beenmap build places.yaml    # writes map.html
```

Open `map.html` in your browser.

A `places.yaml` looks like this:

```yaml
title: Places I've been
map: nepal

# Districts you visited but have nothing to pin for (optional)
visited: [Bhaktapur, Lalitpur, Chitwan]

places:
  - name: Swayambhunath
    lat: 27.7149
    lon: 85.2904
    date: 2024-03
    category: Temple
    note: Go early for the sunrise over the valley.

  - name: Phewa Lake
    lat: 28.2096
    lon: 83.9595
    date: 2025-01
    category: Nature
```

Swayambhunath is shaded into Kathmandu and Phewa Lake into Kaski automatically, and the three `visited` districts are shaded too.

**Finding coordinates:** in Google Maps, right-click a spot and click the numbers at the top of the menu to copy them. The first number is `lat`, the second is `lon`.

**District names:** run `beenmap regions nepal` to print all 77 with their provinces.

## Put it on your website

As its own page:

```bash
beenmap build places.yaml -o mysite/travels.html
```

Inside an existing page:

```html
<iframe src="travels.html" title="Places I've been"
        style="width:100%; height:600px; border:0;" loading="lazy"></iframe>
```

For small embeds, `--no-sidebar` gives you just the map. See [docs/embedding.md](docs/embedding.md) for responsive sizing and GitHub Pages.

## Command line

```text
beenmap init [PATH] [--force]     write a sample places file (default: places.yaml)
beenmap check SOURCE              validate everything without writing a file
beenmap build SOURCE [options]    build the HTML page
beenmap regions [MAP]             list a map's region names (default: nepal)

build options:
  -o, --output FILE      output file (default: map.html)
  --title TEXT           page and sidebar title
  --subtitle TEXT        small line under the title
  --map MAP              nepal | world | path/to/file.geojson
  --name-field FIELD     GeoJSON property that holds region names (custom maps)
  --visited A,B,C        extra visited regions, comma separated
  --color HEX            colour for visited regions, e.g. "#2a9d8f"
  --no-sidebar           map only
```

Command line options override the settings in your places file.

## Python API

```python
import beenmap

beenmap.build("places.yaml", "site/travels.html")

places = [{"name": "Lumbini", "lat": 27.4833, "lon": 83.2767, "date": "2025-06"}]
path, warnings = beenmap.build(places, "map.html", visited=["Kaski", "Mustang"], color="#2a9d8f")

html = beenmap.render(places, {"map": "nepal", "title": "My Nepal"})
```

| Function | What it does |
|---|---|
| `load(path)` | Reads a YAML, JSON or CSV places file and returns `(places, options)` |
| `validate(places, options)` | Returns `(places, options, warnings)`, or raises `BeenmapError` listing every field problem it found |
| `load_map(name_or_path, name_field=None)` | Loads a built-in map or a GeoJSON file |
| `builtin_maps()` | Returns `["nepal", "world"]` |
| `render(places, options)` | Returns the full HTML page as a string |
| `build(source, output, **options)` | Writes the page and returns `(path, warnings)`. Pass `output=None` to validate only |

## Documentation

- [Data format](docs/data-format.md): every field and option, plus YAML, JSON and CSV examples
- [Custom maps](docs/custom-maps.md): use your own country's states or districts
- [Embedding and hosting](docs/embedding.md): iframes, GitHub Pages, photos
- [Changelog](CHANGELOG.md)

## How it works

At build time, beenmap projects the boundary shapes into SVG paths. It uses a simple equirectangular projection corrected for latitude, which looks right at country scale. It finds each landmark's region with a point-in-polygon test, and writes a single HTML page containing the SVG, your places as JSON, and about 200 lines of plain JavaScript for zooming, tooltips and the list. Nothing is fetched when the page opens.

## Contributing

Issues and pull requests are welcome, especially new built-in maps. To run the tests:

```bash
pip install -e ".[dev]"
pytest
```

The built-in maps are generated by `scripts/prepare_maps.py`. The script's header lists where to get the source data.

## License

The code is under the MIT licence. See [LICENSE](LICENSE).

Boundary data:
- Nepal comes from [nepal-geojson](https://github.com/Acesmndr/nepal-geojson) by Aashish Manandhar (MIT). It follows Nepal's official 2020 map, including Lipulekh, Kalapani and Limpiyadhura.
- World comes from [Natural Earth](https://www.naturalearthdata.com/) (public domain).

Details are in [src/beenmap/maps/LICENSES.md](src/beenmap/maps/LICENSES.md).
