"""Explicit map exceptions for territories represented separately in Bordle."""

from shapely.geometry import MultiPolygon, box, mapping, shape


FRENCH_GUIANA_SEARCH_AREA = box(-56.0, 1.0, -50.0, 7.0)
FRENCH_GUIANA_AREA_RANGE = (5.0, 8.5)
FRANCE_METROPOLITAN_AREA = box(-6.0, 41.0, 10.0, 52.0)
PALESTINE_BORDERS = ("Egypt", "Israel", "Jordan")
WESTERN_SAHARA_BORDERS = ("Algeria", "Mauritania", "Morocco")

REMOTE_COMPONENT_AREAS = (
    ("United States of America", "Hawaii", box(-161.0, 18.0, -153.0, 23.0)),
    ("Netherlands", "Caribbean islands", box(-70.0, 11.0, -61.0, 19.0)),
    ("Portugal", "Azores", box(-32.0, 35.0, -24.0, 42.0)),
    ("Portugal", "Madeira", box(-18.0, 30.0, -15.0, 34.0)),
    ("Spain", "Canary Islands", box(-19.0, 26.0, -12.0, 30.0)),
    ("Ecuador", "Galapagos Islands", box(-93.0, -2.0, -89.0, 2.0)),
    ("India", "Andaman and Nicobar Islands", box(91.5, 5.5, 94.0, 14.5)),
    ("Chile", "Rapa Nui", box(-111.0, -29.0, -108.0, -26.0)),
    ("Norway", "Svalbard", box(8.0, 75.0, 35.0, 82.0)),
    ("Norway", "Jan Mayen", box(-10.0, 70.0, -7.0, 72.0)),
    ("Norway", "Bouvet Island", box(1.0, -56.0, 6.0, -53.0)),
    ("Yemen", "Socotra", box(52.0, 11.0, 55.0, 13.5)),
    ("Equatorial Guinea", "Annobon", box(5.0, -2.0, 6.0, -1.0)),
    ("Russia", "Franz Josef Land", box(30.0, 79.0, 70.0, 83.0)),
    ("Russia", "Novaya Zemlya", box(50.0, 70.0, 70.0, 78.0)),
    ("Russia", "Severnaya Zemlya", box(85.0, 77.0, 110.0, 83.0)),
    ("Russia", "New Siberian Islands", box(120.0, 70.0, 165.0, 78.0)),
    ("Russia", "Wrangel Island", box(175.0, 69.0, 181.0, 73.0)),
    ("Russia", "Wrangel Island", box(-180.0, 69.0, -177.0, 73.0)),
    ("New Zealand", "Chatham Islands", box(-178.0, -45.0, -175.0, -42.0)),
    ("New Zealand", "Kermadec Islands", box(-179.0, -32.0, -176.0, -28.0)),
    ("New Zealand", "Subantarctic Islands", box(165.0, -54.0, 171.0, -49.0)),
)


def _polygon_parts(geometry):
    if geometry.geom_type == "Polygon":
        return [geometry]
    if geometry.geom_type == "MultiPolygon":
        return list(geometry.geoms)
    raise ValueError(f"Expected Polygon or MultiPolygon, got {geometry.geom_type}")


def _combine_polygon_parts(parts):
    if not parts:
        raise ValueError("Map policy would remove the entire country geometry")
    geometry = parts[0] if len(parts) == 1 else MultiPolygon(parts)
    if not geometry.is_valid:
        raise ValueError("Map policy produced invalid country geometry")
    return geometry


def apply_map_shape_policy(feature_collection, name_property):
    """Remove remote, non-bordering regions from the displayed country shapes.

    French Guiana must be split into its own feature before this is applied.
    The original source GeoJSON is intentionally left untouched so it remains
    available for rebuilding that separate playable feature.
    """
    features_by_name = {}
    for feature in feature_collection["features"]:
        name = feature["properties"].get(name_property)
        if name:
            features_by_name.setdefault(name, []).append(feature)

    if len(features_by_name.get("French Guiana", [])) != 1:
        raise ValueError(
            "French Guiana must be a separate feature before applying map policy"
        )

    changed = False
    for name, region, area in REMOTE_COMPONENT_AREAS:
        matching_features = features_by_name.get(name, [])
        if len(matching_features) != 1:
            raise ValueError(f"Expected exactly one {name} feature for {region}")
        feature = matching_features[0]
        geometry = shape(feature["geometry"])
        parts = _polygon_parts(geometry)
        remaining = [
            part for part in parts if not area.covers(part.representative_point())
        ]
        if len(remaining) != len(parts):
            feature["geometry"] = mapping(_combine_polygon_parts(remaining))
            changed = True

    france_features = features_by_name.get("France", [])
    if len(france_features) != 1:
        raise ValueError("Expected exactly one France feature")
    france = france_features[0]
    france_parts = _polygon_parts(shape(france["geometry"]))
    metropolitan_parts = [
        part
        for part in france_parts
        if FRANCE_METROPOLITAN_AREA.covers(part.representative_point())
    ]
    if len(metropolitan_parts) != len(france_parts):
        france["geometry"] = mapping(_combine_polygon_parts(metropolitan_parts))
        changed = True

    return changed


def split_french_guiana(geometry, *, required=False):
    """Return France without French Guiana and the original Guiana polygon.

    Natural Earth's Admin-0 country feature dissolves French Guiana into
    France. The area/bounds guard selects that single South American component
    without relying on polygon ordering or inventing a new coastline.
    """
    if geometry.geom_type == "Polygon":
        parts = [geometry]
    elif geometry.geom_type == "MultiPolygon":
        parts = list(geometry.geoms)
    else:
        raise ValueError(f"Expected Polygon or MultiPolygon, got {geometry.geom_type}")

    min_area, max_area = FRENCH_GUIANA_AREA_RANGE
    candidates = [
        part
        for part in parts
        if min_area <= part.area <= max_area
        and FRENCH_GUIANA_SEARCH_AREA.covers(part.representative_point())
    ]
    if len(candidates) > 1:
        raise ValueError(
            f"Expected at most one French Guiana polygon; found {len(candidates)}"
        )
    if not candidates:
        if required:
            raise ValueError("French Guiana polygon was not found in France's geometry")
        return geometry, None

    french_guiana = candidates[0]
    remaining = [part for part in parts if part is not french_guiana]
    if not remaining:
        raise ValueError("Removing French Guiana would leave France with no geometry")

    france = remaining[0] if len(remaining) == 1 else MultiPolygon(remaining)
    if not france.is_valid or not french_guiana.is_valid:
        raise ValueError("French Guiana split produced invalid geometry")
    return france, french_guiana


def add_french_guiana_borders(border_map):
    """Add French Guiana as a playable region bordering Brazil and Suriname."""
    neighbors = ("Brazil", "Suriname")
    missing = [country for country in neighbors if country not in border_map]
    if missing:
        raise ValueError(f"Missing French Guiana neighbor(s) in border map: {missing}")

    changed = border_map.get("French Guiana") != list(neighbors)
    border_map["French Guiana"] = list(neighbors)
    for country in neighbors:
        updated_neighbors = sorted(set(border_map[country]) | {"French Guiana"})
        if border_map[country] != updated_neighbors:
            border_map[country] = updated_neighbors
            changed = True
    return changed


def add_palestine_and_western_sahara_borders(border_map):
    """Add land borders for Palestine and Western Sahara symmetrically."""
    regions = {
        "Palestine": PALESTINE_BORDERS,
        "Western Sahara": WESTERN_SAHARA_BORDERS,
    }
    missing = sorted(
        {
            neighbor
            for neighbors in regions.values()
            for neighbor in neighbors
            if neighbor not in border_map
        }
    )
    if missing:
        raise ValueError(f"Missing map neighbor(s): {missing}")

    changed = False
    for region, neighbors in regions.items():
        if border_map.get(region) != list(neighbors):
            border_map[region] = list(neighbors)
            changed = True
        for neighbor in neighbors:
            updated_neighbors = sorted(set(border_map[neighbor]) | {region})
            if border_map[neighbor] != updated_neighbors:
                border_map[neighbor] = updated_neighbors
                changed = True
    return changed
