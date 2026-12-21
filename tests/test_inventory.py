"""Synthetic format fixtures only. No observations, production receipts or network."""
import json
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

import geopandas as gpd
import pytest
from shapely import LineString, box

from gis.acquire import digest, manifest
from gis.alignment import AOI, geographic_area_km2, resolve_aoi
from gis.environment import extent_coverage, raster_metadata
from gis.intake import download, intake, months
from gis.inventory import build, inspect_entry, markdown, publish
from gis.registry import register

WHEN = "2024-01-01T00:00:00Z"
DATE = "2022-08"
NASA = "https://data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/SRTMGL1.003/"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr("requests.Session.request", lambda *a, **kw: pytest.fail("network"))


@pytest.fixture
def window():
    return resolve_aoi("development-window")


def inventory(tmp_path):
    return build(tmp_path/"private", DATE, "2022-09", "development-window")


def blank_grid(tmp_path, fill=0):
    """Blank test container. No physical measurements."""
    path = tmp_path/Path(manifest()["chirps"]["path"]).name
    if shutil.which("gdal_create"):
        subprocess.run(["gdal_create", "-of", "GTiff", "-outsize", "7200", "2400",
                        "-a_srs", "EPSG:4326", "-a_ullr", "-180", "60", "180", "-60",
                        "-a_nodata", "-9999", "-burn", str(fill), "-ot", "Float32", "-co", "COMPRESS=DEFLATE",
                        str(path)], check=True)
    else:
        rio = pytest.importorskip("rasterio")
        import numpy as np
        with rio.open(path, "w", driver="GTiff", width=7200, height=2400, count=1,
                      dtype="float32", transform=rio.transform.from_origin(-180, 60, .05, .05),
                      crs="EPSG:4326", nodata=-9999, compress="deflate") as ds:
            ds.write(np.full((2400, 7200), fill, dtype="float32"), 1)
    return path


def hgt(tmp_path, member="N34E071.hgt"):
    path = tmp_path/"N34E071.SRTMGL1.hgt.zip"
    with ZipFile(path, "w", ZIP_DEFLATED) as z:
        z.writestr(member, bytes(3601**2*2))
    return path, NASA+path.stem+"/"+path.name


def lines(tmp_path, *, crs=4326, bad=False, omit=None, duplicate=False):
    path = tmp_path/Path(manifest()["rivers"]["path"]).name
    shape = tmp_path/"HydroRIVERS_v10_as.shp"
    frame = gpd.GeoDataFrame({k: [1] for k in ("HYRIV_ID", "NEXT_DOWN", "LENGTH_KM",
                                       "UPLAND_SKM", "ORD_STRA")},
                     geometry=[LineString([(0, 0), (0, 0) if bad else (1, 1)])],
                     crs=crs)
    if duplicate:
        frame = frame.iloc[[0, 0]].reset_index(drop=True)
    frame.to_file(shape, index=False, engine="pyogrio")
    with ZipFile(path, "w") as z:
        for f in tmp_path.glob(shape.stem+".*"):
            if f.suffix != omit:
                z.write(f, "synthetic/"+f.name)
    return path


def test_calendar():
    assert months("2021-12", "2022-02") == ["2021-12", "2022-01", "2022-02"]


@pytest.mark.parametrize("start", ["1980-12", "2022-09", "2022-13", "", "2022-1"])
def test_invalid_range(start):
    with pytest.raises(ValueError):
        months(start, DATE)


def test_missing_and_reproducible(tmp_path):
    data = inventory(tmp_path)
    assert all(r["validation"] == "NOT_AVAILABLE" for r in data["files"])
    assert data["actual_srtm_extent"]["percent"] is None
    assert data["missing_or_invalid_tiles"] == ["N34E071"]
    publish(data, tmp_path)
    js = tmp_path/"reports/data-inventory/inventory.json"
    md = tmp_path/"docs/data-inventory-report.md"
    hashes = digest(js), digest(md)
    publish(inventory(tmp_path), tmp_path)
    assert hashes == (digest(js), digest(md))
    assert markdown(json.loads(js.read_text(encoding="utf8"))) == md.read_text(encoding="utf8")
    md.write_text("unrelated")
    with pytest.raises(FileExistsError):
        publish(data, tmp_path)
    assert md.read_text() == "unrelated"


def test_repeated_full_intake_preserves_original_and_receipt(tmp_path, window):
    path = blank_grid(tmp_path)
    root = tmp_path/"synthetic"
    job = manifest()["chirps"]
    args = dict(source=job["url"],retrieved=WHEN,synthetic=True)
    receipt = intake("chirps",path,root,window,**args)
    raw = root/job["path"]
    before = [(p.stat().st_mtime_ns,digest(p)) for p in (receipt,raw)]
    assert intake("chirps",path,root,window,**args)==receipt
    with pytest.raises(FileExistsError):
        intake("chirps",path,root,window,**dict(args,retrieved="2025-01-01T00:00:00Z"))
    assert before==[(p.stat().st_mtime_ns,digest(p)) for p in (receipt,raw)]
    with raw.open("r+b") as dst:
        dst.write(b"invalid")
    with pytest.raises(FileExistsError):
        intake("chirps",path,root,window,**args)


def test_month_and_checksum(tmp_path, window):
    path = blank_grid(tmp_path)
    root = tmp_path/"private"
    kwargs = dict(retrieved=WHEN, source=manifest()["chirps"]["url"])
    with pytest.raises(ValueError, match="SHA-256"):
        intake("chirps", path, root, window, checksum="a"*64, **kwargs)
    with pytest.raises(ValueError, match="predates"):
        intake("chirps", path, root, window, source=kwargs["source"], retrieved="2020-01-01T00:00:00Z")
    receipt = intake("chirps", path, root, window, checksum=digest(path), **kwargs)
    result = inventory(tmp_path)
    assert result["missing_or_invalid_months"] == ["2022-09"]
    assert result["availability"]["chirps"] == "INCOMPLETE"
    assert result["files"][0]["spatial"]["nodata"] == -9999
    assert result["files"][0]["spatial"]["aoi_samples"]["nodata_percent"] == 0
    assert result["rainfall"]["completeness_percent"] == 50
    assert result["rainfall"]["first_available"] == DATE
    assert not result["files"][0]["ready"]
    with pytest.raises(FileExistsError):
        intake("chirps", path, root, window, **kwargs)
    raw = root/manifest()["chirps"]["path"]
    assert digest(raw) == digest(path)
    with raw.open("r+b") as f:
        f.write(b"bad")
    assert "SHA-256" in inventory(tmp_path)["files"][0]["issue"]
    assert receipt.is_file()


@pytest.mark.parametrize("step", [.05, .0500000007450581])
def test_chirps_v3_global_grid(monkeypatch, window, step):
    # Synthetic metadata reproduces both exact and August 2022 GDAL transforms.
    grid = dict(driver="GTiff", size=[7200, 2400], dtype="float32", nodata=-9999,
                transform=[-180, step, 0, 60, 0, -step], crs="EPSG:4326", unit=None,
                minimum=0, maximum=1, scale=1, offset=0)
    monkeypatch.setattr("gis.environment._decode", lambda *_: grid)
    monkeypatch.setattr("gis.environment.rainfall_samples", lambda *_: {})
    meta = raster_metadata("chirps", Path("synthetic.tif"), window)
    assert meta["bounds"] == [-180, 60 - 2400*step, -180 + 7200*step, 60]
    assert meta["resolution_degrees"] == [step, step]


def test_v2_name_rejected_before_intake(tmp_path, window):
    with pytest.raises(ValueError, match="CHIRPS v3"):
        intake("chirps", tmp_path/"chirps-v2.0.2022.08.tif", tmp_path/"private",
               window, source=manifest()["chirps"]["url"], retrieved=WHEN)


@pytest.mark.parametrize("fill", [0, -1, -9999])
def test_untagged_chirps_fill(tmp_path, window, fill):
    if not shutil.which("gdal_rasterize") or not shutil.which("gdal_translate"):
        pytest.skip("GDAL utilities required for synthetic untagged TIFF")
    path = blank_grid(tmp_path, fill)
    untagged = tmp_path/"synthetic.tif"
    subprocess.run(["gdal_translate", "-q", "-a_nodata", "none", "-co", "COMPRESS=DEFLATE",
                    str(path), str(untagged)], check=True)
    polygon = tmp_path/"synthetic.geojson"
    polygon.write_text(json.dumps(box(-10, -10, 10, 10).__geo_interface__))
    subprocess.run(["gdal_rasterize", "-q", "-burn", "-9999", str(polygon), str(untagged)],
                   check=True)
    if fill:
        with pytest.raises(ValueError, match="invalid pixel range"):
            raster_metadata("chirps", untagged, window)
    else:
        meta = raster_metadata("chirps", untagged, window)
        assert meta["nodata"] == -9999 and meta["minimum"] == meta["maximum"] == 0
        assert "untagged" in meta["nodata_source"]


@pytest.mark.parametrize("key,value", [("crs", "EPSG:3857"), ("nodata", None),
                                       ("size", [7200, 2000]),
                                       ("transform", [-180,.05,0,50,0,-.05]),
                                       ("transform", [-179.999999,.05,0,60,0,-.05]),
                                       ("transform", [-180,.05000001,0,60,0,-.05]),
                                       ("transform", [-180,.05,0,60,0,-.04]),
                                       ("transform", [-180,.05,1e-10,60,0,-.05]),
                                       ("size", [10, 20]), ("dtype", "byte"),
                                       ("minimum", -1), ("maximum", 10001), ("transform", [1,.05,0,60,0,-.05])])
def test_bad_grid(monkeypatch, window, key, value):
    grid = dict(driver="GTiff", size=[7200,2400], dtype="float32", nodata=-9999,
                transform=[-180,.05,0,60,0,-.05], crs="EPSG:4326", unit=None,
                minimum=0, maximum=0, scale=1, offset=0)
    grid[key] = value
    monkeypatch.setattr("gis.environment._decode", lambda *_: grid)
    with pytest.raises(ValueError):
        raster_metadata("chirps", Path("synthetic.tif"), window)


def test_hgt_and_receipt(tmp_path, window):
    path, url = hgt(tmp_path)
    receipt = intake("srtm", path, tmp_path/"private", window, source=url, retrieved=WHEN)
    result = inventory(tmp_path)
    assert result["actual_srtm_extent"]["percent"] == 100
    assert result["valid_elevation_pixel_coverage"] == "COMPLETE"
    assert result["elevation_posts"]["percent"] == 100
    meta = next(r["spatial"] for r in result["files"] if r["kind"] == "srtm")
    assert meta["post_bounds"] == pytest.approx([71,34,72,35])
    assert meta["nodata"] == -32768 and meta["dtype"] == "int16"
    original = json.loads(receipt.read_text())
    for field in ["retrieved", "license", "source_url", "sha256", "provider"]:
        receipt.write_text(json.dumps({k:v for k,v in original.items() if k != field}))
        current = inventory(tmp_path)
        assert current["actual_srtm_extent"]["percent"] is None
        assert current["missing_or_invalid_tiles"] == ["N34E071"]


@pytest.mark.parametrize("corrupt", [False, True])
def test_wrong_member_or_corrupt(tmp_path, window, corrupt):
    path, url = hgt(tmp_path, "N35E072.hgt")
    if corrupt:
        path.write_bytes(b"invalid")
    with pytest.raises(ValueError):
        intake("srtm", path, tmp_path/"private", window, source=url, retrieved=WHEN)


def test_footprint_union(window):
    b = [71,34,71.5,35]
    partial = extent_coverage(window, [b, b])
    assert partial["status"] == "PARTIAL" and partial["percent"] == pytest.approx(50, abs=.01)
    assert extent_coverage(window, [b, [71.5,34,72,35]])["status"] == "COMPLETE"


@pytest.mark.parametrize("options", [dict(crs=3857), dict(bad=True), dict(omit=".prj")])
def test_river_rejected(tmp_path, window, options):
    with pytest.raises(ValueError):
        intake("rivers", lines(tmp_path, **options), tmp_path/"private", window,
               source=manifest()["rivers"]["url"], retrieved=WHEN, terms=True)


def test_river_extract(tmp_path):
    shape = box(.1,.1,.2,.2)
    aoi = AOI("fixture", "Synthetic", shape, 4326, "EPSG:4326", geographic_area_km2(shape,4326))
    job = manifest()["rivers"]
    path = lines(tmp_path)
    root = tmp_path/"private"
    intake("rivers", path, root, aoi, source=job["url"], retrieved=WHEN, terms=True)
    out = tmp_path/"synthetic.gpkg"
    row = inspect_entry(root, aoi, "rivers", Path(job["path"]), True, out)
    assert row["validation"] == "VALID", row
    assert row["spatial"]["intersecting_reaches"] == 1
    assert len(gpd.read_file(out)) == 1
    before = digest(out)
    assert inspect_entry(root, aoi, "rivers", Path(job["path"]), True, out)["validation"] == "INVALID"
    assert digest(out) == before
    assert inventory(tmp_path)["files"][-1]["spatial"]["intersecting_reaches"] == 0


def test_transfer_mock(tmp_path, window, monkeypatch):
    path, url = hgt(tmp_path)
    monkeypatch.setenv("EARTHDATA_TOKEN", "fixture-only")
    def copy(client, job, dest):
        assert client.headers["Authorization"] == "Bearer fixture-only"
        assert job["url"] == url
        shutil.copyfile(path, dest)
    monkeypatch.setattr("gis.intake._transfer", copy)
    receipt = download("srtm", url, tmp_path/"private", window)
    assert "fixture-only" not in receipt.read_text()
    assert json.loads(receipt.read_text())["method"] == "https"
    with pytest.raises(FileExistsError):
        download("srtm", url, tmp_path/"private", window)
    with pytest.raises(ValueError):
        download("srtm", url.replace("nasa.gov","example.invalid"), tmp_path/"private", window)


def test_review_and_credentials(tmp_path, window, monkeypatch):
    monkeypatch.delenv("EARTHDATA_TOKEN", raising=False)
    with pytest.raises(PermissionError):
        download("srtm", hgt(tmp_path)[1], tmp_path/"private", window)
    with pytest.raises(PermissionError):
        download("rivers", manifest()["rivers"]["url"], tmp_path/"private", window)


def test_changed_after_inspection(tmp_path):
    path, url = hgt(tmp_path)
    with pytest.raises(ValueError, match="changed after"):
        register("srtm", path, tmp_path/"private", source=url, retrieved=WHEN,
                 inspected_sha256="a"*64)


def test_nodata_only(tmp_path, window):
    with pytest.raises(ValueError):
        raster_metadata("chirps", blank_grid(tmp_path, -9999), window)


def test_missing_decoder_and_orphan(tmp_path, window, monkeypatch):
    path, url = hgt(tmp_path)
    root = tmp_path/"private"
    receipt = register("srtm", path, root, source=url, retrieved=WHEN)
    def missing(*args):
        raise ImportError("decoder unavailable")
    monkeypatch.setattr("gis.environment._decode", missing)
    result = inventory(tmp_path)
    assert result["files"][2]["validation"] == "UNVERIFIED"
    assert result["actual_srtm_extent"]["percent"] is None
    (receipt.parent/path.name).rename(tmp_path/"fixture-only")
    assert inventory(tmp_path)["files"][2]["registration"] == "ORPHAN_RECEIPT"


def test_unregistered_and_conflict(tmp_path, window):
    path, url = hgt(tmp_path)
    root = tmp_path/"private"
    raw = root/manifest()["srtm"]["path"]
    raw.parent.mkdir(parents=True)
    shutil.copyfile(path, raw)
    assert inventory(tmp_path)["files"][2]["validation"] == "INCOMPLETE"
    with pytest.raises(FileExistsError):
        intake("srtm", path, root, window, source=url, retrieved=WHEN)
    assert digest(raw) == digest(path)


def test_duplicate_river_records(tmp_path, window):
    with pytest.raises(ValueError, match="geometry"):
        intake("rivers", lines(tmp_path, duplicate=True), tmp_path/"private", window,
               source=manifest()["rivers"]["url"], retrieved=WHEN, terms=True)
    assert not list(tmp_path.rglob("*.download.json"))


def test_synthetic_exclusion_and_receipt_binding(tmp_path, window):
    path, url = hgt(tmp_path)
    receipt = intake("srtm", path, tmp_path/"private", window, source=url, retrieved=WHEN,
                     synthetic=True)
    result = inventory(tmp_path)
    assert result["files"][2]["classification"] == "SYNTHETIC"
    assert result["availability"]["srtm"] == "UNVERIFIED"
    assert result["actual_srtm_extent"]["percent"] is None
    record = json.loads(receipt.read_text())
    for key in ("bounds", "crs", "validation", "state", "classification", "dataset_id"):
        receipt.write_text(json.dumps({k:v for k,v in record.items() if k != key}))
        row = inventory(tmp_path)["files"][2]
        assert row["validation"] == "INVALID" and row["registration"] != "REGISTERED"


def test_interrupted_download_is_private(tmp_path, window, monkeypatch):
    path, url = hgt(tmp_path)
    root = tmp_path/"private"
    monkeypatch.setenv("EARTHDATA_TOKEN", "synthetic-secret")

    def interrupt(client, job, dest):
        dest.write_bytes(b"partial synthetic fixture")
        raise OSError("synthetic-secret")

    monkeypatch.setattr("gis.intake._transfer", interrupt)
    with pytest.raises(ConnectionError, match="DOWNLOAD_FAILED") as error:
        download("srtm", url, root, window)
    assert "synthetic-secret" not in str(error.value)
    assert not any(p.is_file() for p in root.rglob("*"))


def test_duplicate_calendar_labels(tmp_path):
    raw = tmp_path/"private"/manifest()["chirps"]["path"]
    raw.parent.mkdir(parents=True)
    raw.write_bytes(b"synthetic")
    raw.with_name(raw.stem+" (1).tif").write_bytes(b"synthetic copy")
    result = inventory(tmp_path)
    assert result["duplicate_months"] == [DATE]
    assert result["missing_or_invalid_months"] == [DATE, "2022-09"]
    assert result["files"][0]["validation"] == "INVALID"


def test_missing_original_and_unconfirmed_endpoint(tmp_path, window, monkeypatch):
    job = manifest()["chirps"]
    with pytest.raises(FileNotFoundError, match="NOT_AVAILABLE"):
        intake("chirps", tmp_path/Path(job["path"]).name, tmp_path/"private", window,
               source=job["url"], retrieved=WHEN)
    monkeypatch.setattr("gis.intake._product", lambda *args: dict(job, mode="manual"))
    with pytest.raises(PermissionError, match="UNVERIFIED"):
        download("chirps", job["url"], tmp_path/"private", window)


def test_synthetic_void_and_shared_edge(tmp_path):
    from gis.environment import elevation_posts
    shape = box(71.9999, 34.4999, 72.0001, 34.5001)
    area = AOI("fixture", "Synthetic", shape, 4326, "EPSG:4326", geographic_area_km2(shape,4326))
    left, _ = hgt(tmp_path)
    right = tmp_path/"N34E072.SRTMGL1.hgt.zip"
    with ZipFile(right, "w", ZIP_DEFLATED) as archive:
        archive.writestr("N34E072.hgt", bytes([128, 0]) * 3601**2)
    tiles = {"N34E071", "N34E072"}
    assert elevation_posts(left, area, tiles) == (0, 0)
    assert elevation_posts(right, area, tiles) == (0, 1)


def test_extra_hgt_member_rejected(tmp_path, window):
    path, url = hgt(tmp_path)
    with ZipFile(path, "a") as archive:
        archive.writestr("other.hgt", b"synthetic")
    with pytest.raises(ValueError, match="identity"):
        intake("srtm", path, tmp_path/"private", window, source=url, retrieved=WHEN)
