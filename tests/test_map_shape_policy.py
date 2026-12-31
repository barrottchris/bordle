import json
from pathlib import Path

import pytest
from shapely.geometry import Point, mapping, shape

from services.map_exceptions import (
    FRANCE_METROPOLITAN_AREA,
    REMOTE_COMPONENT_AREAS,
    apply_map_shape_policy,
    split_french_guiana,
)


ROOT = Path(__file__).resolve().parents[1]
MAP_ASSETS = (
    ("data/countries_shapes.json", "name"),
    ("data/countries_shapes_france.json", "name"),
    ("static/map_data/border_outlines.geojson", "ADMIN"),
)


def _feature(data, name_property, name):
    return next(
        feature
        for feature in data["features"]
        if feature["properties"].get(name_property) == name
    )


@pytest.mark.parametrize(("relative_path", "name_property"), MAP_ASSETS)
def test_remote_non_bordering_regions_are_removed(relative_path, name_property):
    data = json.loads((ROOT / relative_path).read_text(encoding="utf-8"))

    for name, region, area in REMOTE_COMPONENT_AREAS:
        geometry = shape(_feature(data, name_property, name)["geometry"])
        parts = (
            list(geometry.geoms) if geometry.geom_type == "MultiPolygon" else [geometry]
        )
        assert all(
            not area.covers(part.representative_point()) for part in parts
        ), f"{name} still contains {region}, which is marked for removal"

    france = shape(_feature(data, name_property, "France")["geometry"])
    france_parts = (
        list(france.geoms) if france.geom_type == "MultiPolygon" else [france]
    )
    assert all(
        FRANCE_METROPOLITAN_AREA.covers(part.representative_point())
        for part in france_parts
    )


def test_map_shape_policy_removes_remote_components_and_is_idempotent():
    data = json.loads((ROOT / "data/countries.geojson").read_text(encoding="utf-8"))
    france = _feature(data, "ADMIN", "France")
    france_geometry, french_guiana = split_french_guiana(
        shape(france["geometry"]), required=True
    )
    france["geometry"] = mapping(france_geometry)
    data["features"].append(
        {
            "type": "Feature",
            "properties": {"ADMIN": "French Guiana"},
            "geometry": mapping(french_guiana),
        }
    )

    assert apply_map_shape_policy(data, "ADMIN")
    assert not apply_map_shape_policy(data, "ADMIN")

    united_states = shape(
        _feature(data, "ADMIN", "United States of America")["geometry"]
    )
    assert united_states.covers(Point(-150.0, 64.0))
    assert not united_states.covers(Point(-155.5, 19.5))
    assert shape(_feature(data, "ADMIN", "French Guiana")["geometry"]).covers(
        Point(-53.0, 4.0)
    )


def test_exclaves_and_nearby_border_regions_remain():
    data = json.loads((ROOT / "data/countries_shapes.json").read_text(encoding="utf-8"))
    retained_regions = (
        ("United States of America", Point(-150.0, 64.0)),
        ("Angola", Point(12.3, -5.5)),
        ("Azerbaijan", Point(45.48, 39.322)),
        ("Russia", Point(20.5, 54.7)),
        ("Spain", Point(-5.36, 35.89)),
        ("France", Point(9.0, 42.2)),
    )

    for country, point in retained_regions:
        geometry = shape(_feature(data, "name", country)["geometry"])
        assert geometry.covers(point), f"{country} lost a region that should remain"
