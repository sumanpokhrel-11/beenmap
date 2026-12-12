import json

import pytest

from beenmap import BeenmapError, _prepare, build, builtin_maps, load, load_map, render, validate
from beenmap.cli import main

SWAYAMBHU = {"name": "Swayambhunath", "lat": 27.7149, "lon": 85.2904}
PHEWA = {"name": "Phewa Lake", "lat": 28.2096, "lon": 83.9595}
LUMBINI = {"name": "Lumbini", "lat": 27.4833, "lon": 83.2767}
EIFFEL = {"name": "Eiffel Tower", "lat": 48.8584, "lon": 2.2945}


def view(places, **opts):
    places, opts, _ = validate(places, opts)
    return _prepare(places, opts, load_map(opts["map"]))


def test_builtin_maps():
    assert {"nepal", "world"} <= set(builtin_maps())
    nepal = load_map("nepal")
    assert len(nepal["regions"]) == 77
    assert len({r["group"] for r in nepal["regions"]}) == 7


def test_places_land_in_the_right_district():
    v = view([SWAYAMBHU, PHEWA, LUMBINI])
    assert [p["region"] for p in v["places"]] == ["Kathmandu", "Kaski", "Rupandehi"]
    assert ("3/77", "districts") in v["stats"]
    assert ("3/7", "provinces") in v["stats"]  # Bagmati, Gandaki, Lumbini


def test_visited_list_aliases_and_suggestions():
    v = view([SWAYAMBHU], visited=["Chitwan", "kavre", "Kathmandu"])
    visited = {r["name"] for r in v["regions"] if r["visited"]}
    assert visited == {"Kathmandu", "Chitawan", "Kabhrepalanchok"}
    with pytest.raises(BeenmapError, match="did you mean 'Lalitpur'"):
        view([SWAYAMBHU], visited=["Lalitpr"])


def test_visited_only_without_places():
    v = view([], visited="Kaski, Mustang")
    assert ("2/77", "districts") in v["stats"]


def test_region_override_and_outside_warning():
    v = view([SWAYAMBHU, EIFFEL])
    assert len(v["places"]) == 1 and "outside" in v["warnings"][0]
    v = view([{**SWAYAMBHU, "region": "Lalitpur"}])
    assert v["places"][0]["region"] == "Lalitpur"


def test_world_map():
    v = view([EIFFEL, SWAYAMBHU], map="world", visited=["USA"])
    assert [p["region"] for p in v["places"]] == ["France", "Nepal"]
    assert any(r["name"] == "United States of America" and r["visited"] for r in v["regions"])


def test_custom_geojson(tmp_path):
    def square(x, y):
        return [[[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1], [x, y]]]
    gj = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"ST": "Alpha"}, "geometry": {"type": "Polygon", "coordinates": square(0, 0)}},
        {"type": "Feature", "properties": {"ST": "Beta"}, "geometry": {"type": "Polygon", "coordinates": square(1, 0)}},
    ]}
    (tmp_path / "states.geojson").write_text(json.dumps(gj))
    (tmp_path / "p.json").write_text(json.dumps({"map": "states.geojson", "name_field": "ST",
                                                 "places": [{"name": "X", "lat": 0.5, "lon": 1.5}]}))
    out, _ = build(tmp_path / "p.json", tmp_path / "m.html")  # map path is relative to the places file
    assert "<b>1/2</b>" in out.read_text()
    with pytest.raises(BeenmapError, match="name_field"):
        load_map(tmp_path / "states.geojson")


def test_all_errors_reported_together():
    with pytest.raises(BeenmapError) as e:
        validate([{"lat": 100, "lon": 0}, {"name": "B", "lat": "x", "lon": 1, "date": "March"}], {"color": "red"})
    msg = str(e.value)
    for part in ("'name' is required", "outside -90..90", "must be a number", "date must be", "color must be"):
        assert part in msg


def test_blocked_url_scheme():
    with pytest.raises(BeenmapError, match="blocked URL"):
        validate([{**SWAYAMBHU, "link": "javascript:alert(1)"}])


def test_script_injection_is_escaped():
    evil = {**SWAYAMBHU, "name": "</script><script>alert(1)</script>"}
    page = render([evil], {"title": "<b>x</b> {{CONFIG}}"})
    assert "</script><script>alert" not in page
    assert "&lt;b&gt;x&lt;/b&gt; {{CONFIG}}" in page  # escaped and not re-substituted


def test_load_formats(tmp_path):
    (tmp_path / "p.json").write_text(json.dumps({"title": "T", "places": [SWAYAMBHU]}))
    (tmp_path / "p.csv").write_text("name,lat,lon,note\nPhewa Lake,28.2096,83.9595,\n")
    (tmp_path / "p.yaml").write_text("- name: Lumbini\n  lat: 27.48\n  lon: 83.27\n  date: 2025-06-01\n")
    assert load(tmp_path / "p.json")[1] == {"title": "T"}
    assert validate(*load(tmp_path / "p.csv"))[0][0]["name"] == "Phewa Lake"
    assert validate(*load(tmp_path / "p.yaml"))[0][0]["date"] == "2025-06-01"


def test_duplicate_yaml_key_warns(tmp_path):
    f = tmp_path / "p.yaml"
    f.write_text("places:\n  - name: Lumbini\n    lat: 27.48\n    lon: 83.27\n"
                 "    name: Mustang\n    lat: 28.81\n    lon: 83.87\n")
    _, warnings = build(f, None)
    assert "line 5: duplicate key 'name'" in warnings[0]
    assert len(warnings) == 3  # name, lat, lon


def test_cli(tmp_path, capsys):
    src = tmp_path / "places.yaml"
    assert main(["init", str(src)]) == 0
    assert main(["init", str(src)]) == 1  # refuses to overwrite
    assert main(["check", str(src)]) == 0
    out = tmp_path / "site" / "index.html"
    assert main(["build", str(src), "-o", str(out), "--color", "#2a9d8f", "--no-sidebar", "--visited", "Ilam"]) == 0
    page = out.read_text()
    assert "#2a9d8f" in page and 'class="no-sidebar"' in page
    assert main(["build", str(src), "--visited", "Nowhere", "-o", str(out)]) == 1
    capsys.readouterr()
    assert main(["regions", "nepal"]) == 0
    assert "Kathmandu\tBagmati" in capsys.readouterr().out
