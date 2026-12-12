# Data format

beenmap reads three kinds of file. The format is picked from the file extension.

| Extension | Notes |
|---|---|
| `.yaml`, `.yml` | Recommended. Needs PyYAML (`pip install "beenmap[yaml]"`). |
| `.json` | No extra install needed. |
| `.csv` | Handy if you keep your list in Excel or Google Sheets. Page options go on the command line. |

A places file has page options at the top and a `places` list. You can also write a plain list of places if you're happy with the defaults.

## Page options

| Option | Default | What it does |
|---|---|---|
| `title` | `Places I've been` | Browser tab title and sidebar heading. |
| `subtitle` | empty | Small line under the title. |
| `map` | `nepal` | `nepal`, `world`, or a path to a GeoJSON file. A relative path is looked up next to the places file. See [custom maps](custom-maps.md). |
| `name_field` | auto | For custom maps only: the GeoJSON property that holds each region's name. |
| `visited` | none | A list of regions you've been to without pinning a place there. A comma-separated string also works. |
| `color` | `#e76f51` | Hex colour for visited regions. In YAML, put it in quotes (`"#2a9d8f"`), because `#` starts a comment. |
| `sidebar` | `true` | `false` shows the map only. |

## Place fields

| Field | Required | Example | Notes |
|---|---|---|---|
| `name` | yes | `Swayambhunath` | Shown in the list, the tooltip and the card. |
| `lat` | yes | `27.7149` | Latitude. |
| `lon` | yes | `85.2904` | Longitude. `lng` also works. |
| `region` | no | `Lalitpur` | Override the automatic district or country detection. Useful for a landmark right on a border. |
| `date` | no | `2024`, `2024-03`, `2024-03-15` | When you visited. Sorts the list (newest first) and feeds the "years" stat. |
| `city` | no | `Pokhara` | Shown under the name. If it's missing, the region name is shown instead. |
| `country` | no | `Nepal` | Shown on the place card. |
| `category` | no | `Temple` | Each category gets its own pin colour and a legend entry. |
| `note` | no | `Go early for the sunrise.` | A short story or tip, shown on the card. Plain text. |
| `photo` | no | `photos/swayam.jpg` | Image URL or a path relative to the HTML file. |
| `link` | no | `https://en.wikipedia.org/wiki/Swayambhunath` | Shown as "More" and opens in a new tab. |

## How regions get shaded

A region is shaded as visited if either of these is true:

1. One of your places falls inside it. beenmap works this out from `lat` and `lon`, or you can set `region` yourself.
2. It's named in the `visited` list.

A place that falls outside the map, such as the Eiffel Tower on the Nepal map, is left out with a warning. The rest of the map still builds.

## Region names

Run this to list every name a map uses:

```bash
beenmap regions nepal      # 77 districts with their province
beenmap regions world      # 240 countries and territories
```

Matching ignores case. The built-in maps also understand common alternative spellings:

| You write | Matches |
|---|---|
| Chitwan | Chitawan |
| Kavre, Kavrepalanchok, Kabhre | Kabhrepalanchok |
| Makwanpur | Makawanpur |
| Tanahun | Tanahu |
| Kapilvastu | Kapilbastu |
| Nawalpur / Parasi | Nawalparasi East / Nawalparasi West |
| Sindhupalchowk, Dhanusa, Udaypur, Tehrathum, Bardia ... | the spelling used in the data |
| USA, UK, UAE, Czech Republic, Turkiye, Burma ... | the world map's names |

If a name still doesn't match, the error suggests the closest one:

```text
error: visited: unknown district 'Lalitpr' (did you mean 'Lalitpur'?)
```

On the world map, overseas territories follow Natural Earth: French Guiana is part of France, for example, while Greenland is listed separately.

## Examples

### YAML

```yaml
title: Places I've been
subtitle: Exploring Nepal one district at a time
map: nepal
color: "#2a9d8f"
visited: [Bhaktapur, Lalitpur, Chitwan, Mustang]

places:
  - name: Swayambhunath
    lat: 27.7149
    lon: 85.2904
    date: 2024-03
    category: Temple
    note: The monkey temple.
    photo: photos/swayambhunath.jpg

  - name: Janaki Mandir
    lat: 26.7288
    lon: 85.9254
    date: 2023-02
    city: Janakpur
    category: Temple
```

### JSON

```json
{
  "title": "Countries I've been to",
  "map": "world",
  "visited": ["India", "Bhutan"],
  "places": [
    {"name": "Swayambhunath", "lat": 27.7149, "lon": 85.2904},
    {"name": "Eiffel Tower", "lat": 48.8584, "lon": 2.2945}
  ]
}
```

### CSV

The first row holds the column names, using the place fields above. Columns can be in any order.

```csv
name,lat,lon,date,city,category,note
Swayambhunath,27.7149,85.2904,2024-03,Kathmandu,Temple,The monkey temple
Janaki Mandir,26.7288,85.9254,2023-02,Janakpur,Temple,"Notes with commas need quotes"
```

```bash
beenmap build places.csv --title "Places I've been" --visited "Bhaktapur,Lalitpur"
```

## Checking your file

```bash
beenmap check places.yaml
```

This does a full dry-run build without writing anything. Field problems (missing names, bad coordinates, wrong dates) are all listed together. Once those are fixed, region names are checked against the map:

```text
error: place #4 (Taj Mahal): lat 127.17 is outside -90..90
error: place #7: 'name' is required
```

```text
error: visited: unknown district 'Kavrey' (did you mean 'Kabhrepalanchok'?)
```

Warnings don't stop the build:

```text
warning: place #2 (Phewa Lake): unknown field 'contry' ignored
warning: place 'Eiffel Tower' is outside the Nepal map and was left out (wrong coordinates, or set 'region' to place it)
```
