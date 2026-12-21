"""Nominal footprint tests. Only the Swat integration test uses a real source."""
from dataclasses import replace
import json

import pytest
from pyproj import CRS, Geod
from shapely import union_all
from shapely.geometry import MultiPolygon, Polygon, box

from gis import coverage as cov
from gis.acquire import digest, manifest
from gis.alignment import AOI, CONFIG, geographic_area_km2, load_aoi_config

TILES = ["N34E071", "N34E072", "N35E072"]


def synthetic(geometry):
    """Controlled unit-test fixture only, unrelated to any administrative district."""
    crs = CRS("OGC:CRS84")
    return AOI("fixture", "Synthetic", geometry, crs, "OGC:CRS84",
               geographic_area_km2(geometry, crs))


def test_actual_swat():
    root = CONFIG.parent / "raw"
    job = manifest()["geo2019"]
    source = root / job["path"]
    if not source.exists():
        pytest.skip("original provisional GeoJSON unavailable")
    before = digest(CONFIG)
    selection = cov.configured_coverage(raw_root=root)
    aoi = selection.aoi
    assert aoi.key == "swat" and aoi.provisional and aoi.reference_year == 2019
    assert aoi.feature_id == "23200576B1823729187559"
    assert selection.requested == tuple(TILES)
    west, south, north = selection.tiles
    assert west.coverage.status == "NO_OVERLAP"
    assert west.coverage.intersection.is_empty
    assert west.coverage.percent == west.coverage.area_km2 == 0
    assert south.coverage.status == north.coverage.status == "PARTIAL"
    for tile in (south, north):
        result = tile.coverage
        assert 0 < result.percent < 100
        assert result.intersection.equals(aoi.geometry.intersection(tile.footprint))
        measured, _ = Geod(ellps="WGS84").geometry_area_perimeter(result.intersection)
        assert result.area_km2 == pytest.approx(abs(measured) / 1e6, rel=1e-12)
        assert result.percent == pytest.approx(100 * result.area_km2 / aoi.area_km2)
    combined = selection.combined
    assert combined.status == "COMPLETE"
    assert combined.uncovered.is_empty
    assert aoi.geometry.difference(combined.intersection).is_empty
    assert combined.percent == 100 and combined.area_km2 == aoi.area_km2
    assert cov.calculate_coverage(aoi, TILES[1:]).combined.status == "COMPLETE"
    assert digest(source) == job["sha256"] and digest(CONFIG) == before


def test_original_development_window():
    selection = cov.configured_coverage("development-window")
    assert [t.coverage.status for t in selection.tiles] == ["COMPLETE", "NO_OVERLAP", "NO_OVERLAP"]


@pytest.mark.parametrize("name,bounds", [
    ("N34E071", (71, 34, 72, 35)), ("N34E072", (72, 34, 73, 35)),
    ("N35E072", (72, 35, 73, 36)), ("S01W001", (-1, -1, 0, 0)),
    ("N00E000", (0, 0, 1, 1)), ("S56W180", (-180, -56, -179, -55)),
    ("N59E179", (179, 59, 180, 60)),
])
def test_nominal_bounds(name, bounds):
    assert cov.tile_footprint(name).bounds == bounds


@pytest.mark.parametrize("bad", [
    "N34E71", "n34e071", "N34E071.hgt", "N60E000", "S57W001", "N00E180",
    "S00E000", "N00W000", "N00W181", "", None, 12, "N34E071\n",
])
def test_invalid_id(bad):
    with pytest.raises(ValueError, match="SRTM"):
        cov.calculate_coverage(synthetic(box(0, 0, 1, 1)), ["N00E000", bad])


@pytest.mark.parametrize("ids", [None, [], ()])
def test_missing_selection(ids):
    result = cov.calculate_coverage(synthetic(box(0, 0, 1, 1)), ids)
    assert not result.tiles
    assert result.combined.status == "UNVERIFIED"
    assert result.combined.area_km2 is result.combined.percent is None


def test_config_is_source_of_selection(tmp_path):
    config = load_aoi_config()
    config["default_aoi"] = "development-window"
    path = tmp_path / "test-config.json"
    config["candidate_tiles"]["srtm"] = ["N34E072"]
    path.write_text(json.dumps(config))
    assert cov.configured_coverage(config_path=path).combined.status == "NO_OVERLAP"
    del config["candidate_tiles"]
    path.write_text(json.dumps(config))
    assert cov.configured_coverage(config_path=path).combined.status == "UNVERIFIED"


@pytest.mark.parametrize("bounds,status", [
    ((2, 0, 3, 1), "NO_OVERLAP"), ((1, 0, 2, 1), "TOUCH_ONLY"),
    ((1, 1, 2, 2), "TOUCH_ONLY"), ((0, 0, 2, 1), "PARTIAL"),
    ((0, 0, 1, 1), "COMPLETE"), ((.1, .1, .8, .8), "COMPLETE"),
])
def test_relationships(bounds, status):
    aoi = synthetic(box(*bounds))
    selection = cov.calculate_coverage(aoi, ["N00E000"])
    assert selection.tiles[0].coverage.status == selection.combined.status == status
    if status in {"TOUCH_ONLY", "NO_OVERLAP"}:
        assert selection.combined.area_km2 == selection.combined.percent == 0
        assert selection.combined.intersection.is_empty == (status == "NO_OVERLAP")
        assert selection.combined.uncovered.equals(aoi.geometry)


def test_nearly_complete_is_partial():
    aoi = synthetic(box(0, 0, 1.0000001, 1))
    result = cov.calculate_coverage(aoi, ["N00E000"]).combined
    assert round(result.percent, 2) == 100
    assert result.status == "PARTIAL" and not result.uncovered.is_empty


def test_hole_and_disconnected_components():
    shell = box(-1, -1, 2, 2)
    hole = box(-.1, -.1, 1.1, 1.1)
    ring = Polygon(shell.exterior, [hole.exterior])
    island = box(3, 0, 4, 1)
    aoi = synthetic(MultiPolygon([ring, island]))
    before = aoi.geometry.wkb
    result = cov.calculate_coverage(aoi, ["N00E000", "N00E003"])
    assert result.tiles[0].coverage.status == "NO_OVERLAP"
    assert result.combined.status == "PARTIAL"
    assert result.combined.uncovered.equals(ring)
    assert result.combined.area_km2 == pytest.approx(geographic_area_km2(island, 4326))
    assert aoi.geometry.wkb == before


def test_mixed_line_and_polygon_contact():
    aoi = synthetic(MultiPolygon([box(.1, .1, .4, .4), box(1, .6, 2, .8)]))
    result = cov.calculate_coverage(aoi, ["N00E000"]).combined
    assert result.intersection.geom_type == "GeometryCollection"
    assert result.status == "PARTIAL"
    assert result.area_km2 == pytest.approx(geographic_area_km2(aoi.geometry.geoms[0], 4326))


def test_duplicates_do_not_inflate_partial_area():
    aoi = synthetic(box(0, 0, 3, 1))
    ids = ["N00E000", "N00E001", "N00E000"]
    selection = cov.calculate_coverage(aoi, ids)
    assert len(selection.tiles) == 2 and list(selection.requested) == ids
    assert selection.combined.status == "PARTIAL"
    assert selection.combined.intersection.equals(box(0, 0, 2, 1))
    assert selection.combined.area_km2 == cov.calculate_coverage(aoi, ids[:2]).combined.area_km2


def test_overlapping_synthetic_clips_use_union(monkeypatch):
    # Simulate overlapping inputs to exercise union logic beyond the regular tile grid.
    footprints = {"N00E000": box(0, 0, 1, 1), "N00E001": box(.5, 0, 1.5, 1)}
    monkeypatch.setattr(cov, "tile_footprint", footprints.__getitem__)
    aoi = synthetic(box(0, 0, 2, 1))
    selection = cov.calculate_coverage(aoi, list(footprints))
    expected = geographic_area_km2(union_all(list(footprints.values())), aoi.crs)
    assert selection.combined.area_km2 == pytest.approx(expected)
    assert selection.combined.percent == pytest.approx(expected / aoi.area_km2 * 100)
    assert selection.combined.area_km2 < sum(t.coverage.area_km2 for t in selection.tiles)


def test_missing_invalid_and_stale_aoi():
    aoi = synthetic(box(0, 0, 1, 1))
    for bad in (None, replace(aoi, geometry=Polygon()), replace(aoi, area_km2=0),
                replace(aoi, crs=None), replace(aoi, geometry=box(180, 0, 181, 1))):
        with pytest.raises(ValueError):
            cov.calculate_coverage(bad, ["N00E000"])
    with pytest.raises(ValueError, match="collection"):
        cov.calculate_coverage(aoi, "N00E000")
