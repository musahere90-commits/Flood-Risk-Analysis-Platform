"""Step 3.3 only. The Swat test uses the pinned original; other shapes are synthetic."""
import hashlib
import json

import pytest
from pyproj import CRS, Geod
from shapely.geometry import MultiPolygon, Point, Polygon, box, mapping

from gis import alignment as a
from gis.acquire import manifest

SWAT_ID = "23200576B1823729187559"


def test_load_configuration():
    config = a.load_aoi_config()
    assert config["default_aoi"] == "swat"
    assert config["areas"]["swat"]["id_value"] == SWAT_ID


def test_original_swat_and_source_preservation():
    job = manifest()["geo2019"]
    root = a.CONFIG.parent / "raw"
    path = root / job["path"]
    if not path.is_file():
        pytest.skip("original provisional GeoJSON not available")
    original = path.read_bytes()
    assert hashlib.sha256(original).hexdigest() == job["sha256"]
    record = a.resolve_aoi(raw_root=root)
    assert record.key == "swat" and record.name == "Swat"
    assert record.dataset == "geo2019" and record.feature_id == SWAT_ID
    assert record.reference_year == 2019 and record.provisional is True
    assert record.sha256 == job["sha256"]
    doc = json.loads(original)
    assert record.declared_crs == doc["crs"]["properties"]["name"]
    assert record.crs == CRS("OGC:CRS84")
    assert [axis.unit_name for axis in record.crs.axis_info] == ["degree", "degree"]
    feature, = [f for f in doc["features"] if f["properties"]["shapeID"] == SWAT_ID]
    assert feature["properties"]["shapeName"] == record.name
    geom = record.geometry
    assert geom.geom_type == "Polygon" and geom.is_valid and not geom.is_empty
    assert json.loads(json.dumps(mapping(geom))) == feature["geometry"]
    assert record.bounds == pytest.approx((72.11026182, 34.53656639, 72.82688135, 35.85031503),
                                           abs=1e-8, rel=0)
    reference, _ = Geod(ellps="WGS84").geometry_area_perimeter(geom)
    assert record.area_km2 == pytest.approx(abs(reference) / 1e6, rel=1e-12)
    assert path.read_bytes() == original


def test_development_window_does_not_need_source(tmp_path):
    window = a.resolve_aoi("development-window", raw_root=tmp_path)
    assert window.bounds == (71.1, 34.1, 71.9, 34.9)
    assert window.crs.to_epsg() == 4326 and window.dataset is None
    assert window.geometry.is_valid and window.area_km2 > 0


def test_unknown_aoi():
    with pytest.raises(ValueError, match="unknown AOI"):
        a.resolve_aoi("not-configured")


def test_missing_config(tmp_path):
    with pytest.raises(FileNotFoundError, match="configuration"):
        a.resolve_aoi(config_path=tmp_path / "absent.json")


def test_missing_source(tmp_path):
    with pytest.raises(FileNotFoundError, match="missing AOI source dataset"):
        a.resolve_aoi("swat", raw_root=tmp_path)


def test_source_hash_mismatch(tmp_path):
    file = tmp_path / manifest()["geo2019"]["path"]
    file.parent.mkdir(parents=True)
    file.write_bytes(b"synthetic corrupt input")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        a.resolve_aoi(raw_root=tmp_path)
    assert file.read_bytes() == b"synthetic corrupt input"


@pytest.mark.parametrize("case,message", [
    ("missing", "missing district"), ("duplicate", "ambiguous"),
    ("mismatch", "name mismatch"), ("unclosed", "unclosed"),
    ("no_geometry", "missing AOI geometry"), ("no_crs", "source CRS"),
])
def test_synthetic_district_errors(case, message, tmp_path, monkeypatch):
    # Synthetic local dataset and matching temporary metadata only.
    entry = a.load_aoi_config()["areas"]["swat"]
    feature = {"type": "Feature", "properties": {"shapeID": entry["id_value"], "shapeName": "Swat"},
               "geometry": json.loads(json.dumps(mapping(box(0, 0, 1, 1))))}
    doc = {"type": "FeatureCollection", "features": [feature],
           "crs": {"type": "name", "properties": {"name": "OGC:CRS84"}}}
    if case == "missing":
        feature["properties"]["shapeID"] = "different"
    elif case == "duplicate":
        doc["features"].append(dict(feature, properties={"shapeID": SWAT_ID, "shapeName": "other"}))
    elif case == "mismatch":
        feature["properties"]["shapeName"] = "other"
    elif case == "unclosed":
        feature["geometry"]["coordinates"][0].pop()
    elif case == "no_geometry":
        feature["geometry"] = None
    elif case == "no_crs":
        del doc["crs"]
    file = tmp_path / "synthetic.geojson"
    file.write_text(json.dumps(doc), encoding="utf8")
    metadata = {"path": file.name, "sha256": hashlib.sha256(file.read_bytes()).hexdigest()}
    monkeypatch.setattr(a, "manifest", lambda: {"geo2019": metadata})
    with pytest.raises(ValueError, match=message):
        a.resolve_aoi(raw_root=tmp_path)


def test_synthetic_equatorial_square():
    square = box(0, 0, 1, 1)
    assert a.geographic_area_km2(square, 4326) == pytest.approx(12308.77836, abs=0.00001)
    assert a.geographic_area_km2(square.reverse(), "OGC:CRS84") == pytest.approx(
        a.geographic_area_km2(square, 4326))


def test_synthetic_hole_and_disconnected_parts():
    outer, inner = box(0, 0, 4, 4), box(1, 1, 2, 2)
    other = box(6, 0, 7, 1).reverse()
    # The hole deliberately has the shell's winding. The second polygon is reversed.
    hollow = Polygon(outer.exterior, [inner.exterior])
    multi = MultiPolygon([hollow, other])
    before = multi.wkb
    geod = Geod(ellps="WGS84")

    def km2(poly):
        return abs(geod.geometry_area_perimeter(poly)[0]) / 1e6

    assert a.geographic_area_km2(hollow, 4326) == pytest.approx(km2(outer) - km2(inner))
    assert a.geographic_area_km2(multi, 4326) == pytest.approx(km2(outer) - km2(inner) + km2(other))
    assert multi.wkb == before


@pytest.mark.parametrize("geom,reason", [
    (None, "missing"), (Polygon(), "empty"), (MultiPolygon(), "empty"),
    (Point(0, 0), "Polygon"), (Polygon([(0, 0), (1, 1), (1, 0), (0, 1)]), "invalid"),
    (MultiPolygon([box(0, 0, 2, 2), box(1, 1, 3, 3)]), "invalid"),
    (box(179, 0, 181, 1), "range"), (box(-181, 0, -179, 1), "range"),
    (box(0, -91, 1, -89), "range"), (box(0, 89, 1, 91), "range"),
    (box(-179, 0, 179, 1), "antimeridian"),
])
def test_synthetic_bad_geometry(geom, reason):
    with pytest.raises(ValueError, match=reason):
        a.geographic_area_km2(geom, 4326)


@pytest.mark.parametrize("value", [float("inf"), float("-inf"), float("nan")])
def test_synthetic_nonfinite(value):
    import numpy as np
    with np.errstate(invalid="ignore"):
        polygon = Polygon([(0, 0), (1, value), (1, 1), (0, 0)])
    with pytest.raises(ValueError, match="non-finite"):
        a.validate_geometry(polygon, 4326)


@pytest.mark.parametrize("crs", [None, "", "EPSG:3857", "EPSG:4269", "invalid-crs"])
def test_synthetic_crs_rejected(crs):
    with pytest.raises(ValueError, match="CRS|WGS84"):
        a.validate_geometry(box(0, 0, 1, 1), crs)
