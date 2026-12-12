# Custom maps

The built-in maps cover Nepal and the world. For any other country (Indian states, US counties, Japanese prefectures, German Bundeslander), give beenmap a GeoJSON file of the regions.

## 1. Get a GeoJSON file

You need a GeoJSON `FeatureCollection` where each feature is a `Polygon` or `MultiPolygon` and has a name property. Good free sources:

- **geoBoundaries** (<https://www.geoboundaries.org/>) has administrative boundaries for almost every country at several levels (ADM1 for states or provinces, ADM2 for districts). Name property: `shapeName`.
- **Natural Earth** (<https://www.naturalearthdata.com/>) has admin-1 states and provinces worldwide. Name property: `name`.
- **GADM** (<https://gadm.org/>) is very detailed. Check its licence before redistributing.
- Many countries have community repositories on GitHub, like geoJSON-Nepal.

Always check the data licence and credit the source on your site.

## 2. Keep the file small

Detailed boundary files can be 10 to 50 MB, which makes the page slow. Simplify the file first. The easiest way is the free web tool [mapshaper.org](https://mapshaper.org/):

1. Drag your file in.
2. Click **Simplify** and drag the slider down to around 2 to 5%. Tick "prevent shape removal".
3. Export as GeoJSON.

A good target is under 500 KB. On the command line, `npx mapshaper input.geojson -simplify 3% keep-shapes -o output.geojson` does the same thing.

## 3. Point beenmap at it

```yaml
title: States I've visited
map: india-states.geojson     # relative to this places file
name_field: shapeName         # the property holding each region's name
visited: [Kerala, Goa]

places:
  - name: Taj Mahal
    lat: 27.1751
    lon: 78.0421
```

If you leave out `name_field`, beenmap tries common property names: `name`, `NAME`, `Name`, `NAME_EN`, `ADMIN`, `DIST_EN`, `DISTRICT`, `STATE` and `st_nm`. If none of them fit, the error lists the properties the file has, so you can pick the right one.

To see the names beenmap read from the file:

```bash
beenmap regions india-states.geojson --name-field shapeName
```

## What custom maps don't have

- **Province groups.** Built-in maps can show an extra stat like "5/7 provinces" with boundary lines for each group. Custom maps show the "regions" count only.
- **Spelling aliases.** Names have to match the file, but matching ignores case and the error suggests the closest name.

If you've made a clean map for your country, consider contributing it as a built-in map. Add it to `scripts/prepare_maps.py` and open a pull request.
