"""All geometries, times and arrays here are artificial test inputs."""
import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import LineString, Polygon, box

from gis.events import district_names, review
from gis.raster import inspect, rain_series, terrain, validate_grid
from gis.vector import audit, overlap, subset_rivers
from gis.acquire import DEFAULT


def test_audit():
    poly = box(0, 0, 1, 1)
    bow = Polygon([(0, 0), (1, 1), (1, 0), (0, 1)])
    df = gpd.GeoDataFrame({"id": [1, 1, 3, None]}, geometry=[poly, poly, bow, None])
    with pytest.raises(ValueError):
        audit(df, "id", {"Polygon"})
    report = audit(df.set_crs(3857), "id", {"Polygon"})
    assert not report["crs_match"]
    issues = report["issues"]
    assert issues["missing"] == issues["missing_id"] == [3]
    assert issues["duplicate_id"] == issues["duplicate_geometry"] == [0, 1]
    assert issues["invalid"] == [2]


def test_transform():
    check = overlap((0, 0, 120000, 120000), 3857, (0, 0, 1, 1), 4326)
    assert check == {"same_crs": False, "intersects": True, "envelope_covers": True}
    assert not overlap((0, 0, 1, 1), 4326, (1, 1, 2, 2), 4326)["intersects"]


def test_no_observable_extent():
    frame = gpd.GeoDataFrame({"code": ["x"]}, geometry=[None], crs=4326)
    report = audit(frame, "code", {"Polygon"})
    assert report["bounds"] is None and report["issues"]["missing"] == [0]
    with pytest.raises(ValueError):
        rain_series(pd.Series([1.0]))


def test_river_window(tmp_path):
    lines = [LineString([(a, a), (a + 2, a + 2)]) for a in [0, 3]]
    df = gpd.GeoDataFrame({"HYRIV_ID": [1, 2], "ORD_STRA": [1, 2],
                           "LENGTH_KM": [3, 4], "UPLAND_SKM": [10, 20]},
                          geometry=lines, crs=4326)
    path = tmp_path / "test.gpkg"
    result = subset_rivers(df, (0, 0, 1, 1), path)
    assert len(result) == 1 and gpd.read_file(path).geometry[0].equals(lines[0])
    with pytest.raises(ValueError):
        subset_rivers(df, (0, 0, 1, 1), path)


def test_report_flags():
    names = district_names(DEFAULT.parents[1] / "docs/phase-1-pbs-2023-district-reference.md")
    record = dict(record_id="fixture", source="test", source_url="https://example.org",
                  district="Unknown", description="", event_date="2024-02-30", published="",
                  longitude="181", latitude="", affected="-1")
    _, flags = review(pd.DataFrame([record, record]), names)
    for k in ("date", "missing", "duplicate", "longitude", "coordinate_pair", "affected", "district"):
        assert flags[k] == [0, 1]
    record.update(district="Swat", event_date="2022", description="test only", longitude="", affected="")
    clean, flags = review(pd.DataFrame([record]), names)
    assert not any(flags.values())
    assert clean.precision[0] == "year" and pd.isna(clean.longitude[0])


def test_monthly():
    rain = pd.Series(1., index=pd.date_range("2024-02-01", periods=31))
    rain.iloc[0] = 50
    out = rain_series(rain)
    assert out.total_mm.iloc[0] == 78 and out.heavy_days.iloc[0] == 1
    assert out.max_daily_mm.iloc[0] == 50 and pd.isna(out.total_mm.iloc[1])
    with pytest.raises(ValueError):
        rain_series(pd.concat([rain, rain]))
    with pytest.raises(ValueError):
        rain_series(-rain)


def test_terrain():
    z = np.tile(np.arange(4.), (3, 1))
    slope, aspect = terrain(z, 1, 1)
    assert np.allclose(slope, 45) and np.allclose(aspect, 270)
    assert np.isnan(terrain(z * 0, 1, 1)[1]).all()
    z[0, 0] = np.nan
    assert np.isnan(terrain(z, 1, 1)[0][0, 0])


def test_grid():
    bounds = (71, 34, 72, 35)
    validate_grid(4326, (0.05, 0.05), bounds, "chirps", "mm")
    for crs, step, unit in [(3857, .05, "mm"), (4326, .5, "mm"), (4326, .05, "m")]:
        with pytest.raises(ValueError):
            validate_grid(crs, (step, step), bounds, "chirps", unit)


def test_rasterio_window(tmp_path):
    rio = pytest.importorskip("rasterio")
    path = tmp_path / "test.tif"
    with rio.open(path, "w", driver="GTiff", width=4, height=4, count=1, dtype="float32",
                  crs="EPSG:4326", transform=rio.transform.from_origin(71, 35, .05, .05),
                  nodata=-9999) as dst:
        grid = np.ones((4, 4), dtype="float32")
        grid[0, 0] = -9999
        dst.write(grid, 1)
    result = inspect(path, "chirps", "mm", (71, 34.8, 71.2, 35))
    assert result["missing"] == 1 and result["cell_mean"] == 1
    with pytest.raises(ValueError):
        inspect(path, "chirps", "mm", (70, 34, 72, 35))


def test_gdal_grid_on_disk(tmp_path):
    """Independent GDAL fixture. Does not exercise Rasterio."""
    import json
    import shutil
    import subprocess
    if not all(shutil.which(cmd) for cmd in ("gdal_create", "gdalinfo")):
        pytest.skip("GDAL executables unavailable")
    path = tmp_path / "synthetic.tif"
    subprocess.run(["gdal_create", "-outsize", "4", "4", "-a_srs", "EPSG:4326",
                    "-a_ullr", "71", "35", "71.2", "34.8", "-burn", "7",
                    "-a_nodata", "255", str(path)], check=True)
    info = json.loads(subprocess.check_output(["gdalinfo", "-json", "-stats", str(path)]))
    corners = info["cornerCoordinates"]
    gt = info["geoTransform"]
    validate_grid(info["coordinateSystem"]["wkt"], (gt[1], -gt[5]),
                  corners["lowerLeft"] + corners["upperRight"], "chirps", "mm")
    assert info["bands"][0]["noDataValue"] == 255
    assert info["bands"][0]["mean"] == 7
