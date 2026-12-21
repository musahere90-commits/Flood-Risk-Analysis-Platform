"""Read-only product checks after structural verification by gis.registry."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from pyproj import CRS
from shapely import box, union_all

from .alignment import AOI
from .coverage import _measure, tile_footprint
from .raster import validate_grid



def extent_coverage(aoi: AOI, bounds: list) -> dict:
    """Union decoded grid envelopes. No inference about valid pixels."""
    if not bounds:
        return dict(status="UNVERIFIED", percent=None, area_km2=None)
    footprint = union_all([box(*b) for b in bounds])
    result = _measure(aoi, aoi.geometry.intersection(footprint), footprint)
    return dict(status=result.status, percent=result.percent, area_km2=result.area_km2)


def _decode(uri: str, driver: str) -> dict:
    """Scan every band block. Disable persistent statistics and auxiliary files."""
    try:
        import rasterio
    except ImportError:
        tool = shutil.which("gdalinfo")
        if not tool:
            raise ImportError("requires Rasterio or GDAL gdalinfo")
        try:
            proc = subprocess.run([tool, "-json", "-if", driver, "-mm", uri],
                                  env=dict(os.environ, GDAL_PAM_ENABLED="NO",
                                           GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"),
                                  capture_output=True, timeout=180)
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError("GDAL scan timed out") from exc
        if proc.returncode or b"ERROR" in proc.stderr:
            raise ValueError("GDAL failed to decode raster")
        data = json.loads(proc.stdout)
        if len(data["bands"]) != 1:
            raise ValueError("expected one band")
        band = data["bands"][0]
        return dict(driver=data["driverShortName"], size=data["size"],
                    transform=data.get("geoTransform"), crs=data.get("coordinateSystem", {}).get("wkt"),
                    dtype=band["type"].lower(), nodata=band.get("noDataValue"),
                    unit=band.get("unit"), minimum=band.get("computedMin"),
                    maximum=band.get("computedMax"), scale=band.get("scale", 1),
                    offset=band.get("offset", 0))
    with rasterio.Env(GDAL_PAM_ENABLED="NO", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open(uri, driver=driver) as ds:
            if ds.count != 1:
                raise ValueError("expected one band")
            low, high = np.inf, -np.inf
            for _, window in ds.block_windows(1):
                values = ds.read(1, window=window, masked=True).compressed()
                if values.size:
                    if not np.isfinite(values).all():
                        raise ValueError("nonfinite pixels")
                    low, high = min(low, float(values.min())), max(high, float(values.max()))
            return dict(driver=ds.driver, size=[ds.width, ds.height],
                        transform=ds.transform.to_gdal(), crs=ds.crs.to_wkt() if ds.crs else None,
                        dtype=ds.dtypes[0], nodata=ds.nodata, unit=ds.units[0],
                        minimum=low, maximum=high, scale=ds.scales[0], offset=ds.offsets[0])


def _chirps_untagged_range(path: Path) -> tuple[float, float]:
    """Rescan an untagged v3 grid, excluding only the observed -9999 fill.

    The original minimum can hide other negative values. Never just reset it.
    """
    low, high = np.inf, -np.inf

    def inspect(block):
        nonlocal low, high
        values = block[block != -9999]
        if values.size:
            if not np.isfinite(values).all():
                raise ValueError("nonfinite pixels")
            low = min(low, float(values.min()))
            high = max(high, float(values.max()))

    try:
        import rasterio
    except ImportError:
        # ENVI uses native byte order. Read one Float32 stripe at a time.
        tool = shutil.which("gdal_translate")
        if not tool:
            raise ImportError("untagged CHIRPS requires Rasterio or gdal_translate")
        with TemporaryDirectory() as tmp:
            raw = Path(tmp)/"pixels.bin"
            # TRUE skips directory enumeration but lets ENVI reopen its own .hdr.
            proc = subprocess.run([tool, "-q", "-if", "GTiff", "-oo", "GEOREF_SOURCES=INTERNAL",
                                   "-of", "ENVI", str(path.resolve()), str(raw)],
                                  env=dict(os.environ, GDAL_PAM_ENABLED="NO",
                                           GDAL_DISABLE_READDIR_ON_OPEN="TRUE"),
                                  capture_output=True, timeout=180)
            if proc.returncode or b"ERROR" in proc.stderr or raw.stat().st_size != 7200*2400*4:
                raise ValueError("failed to decode CHIRPS fill values")
            with raw.open("rb") as stream:
                for _ in range(0, 2400, 60):
                    inspect(np.fromfile(stream, dtype=np.float32, count=7200*60))
    else:
        with rasterio.Env(GDAL_PAM_ENABLED="NO", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
            with rasterio.open(path, driver="GTiff") as ds:
                for _, window in ds.block_windows(1):
                    inspect(ds.read(1, window=window))
    return low, high


def raster_metadata(kind: str, path: Path, aoi: AOI) -> dict:
    rain = kind == "chirps"
    driver = "GTiff" if rain else "SRTMHGT"
    uri = path.resolve().as_posix()
    if not rain:
        uri = f"/vsizip/{uri}/{path.name[:7]}.hgt"
    info = _decode(uri, driver)
    unit = "mm" if rain else "m"
    if (info["driver"] != driver or info["size"] != ([7200, 2400] if rain else [3601, 3601])
            or info["dtype"] != ("float32" if rain else "int16")
            or info["scale"] != 1 or info["offset"] != 0
            or info["unit"] not in (None, "", unit)):
        raise ValueError("unexpected raster driver, dimensions, type, scale or unit")
    if not info["transform"] or not info["crs"]:
        raise ValueError("missing raster transform or CRS")
    x, dx, rx, y, ry, dy = info["transform"]
    w, h = info["size"]
    bounds = [x, y + h*dy, x + w*dx, y]
    validate_grid(info["crs"], (dx, -dy), bounds, kind, unit)
    if rx or ry:
        raise ValueError("rotated grid")
    # HGT posts lie on degree boundaries. Pixel edges extend half a cell farther.
    posts = [x + dx/2, bounds[1] - dy/2, bounds[2] - dx/2, y + dy/2]
    expected = [-180, -60, 180, 60] if rain else tile_footprint(path.name[:7]).bounds
    # CHIRPS v3 may encode the step as Float32(0.05). Its accumulated
    # rounding affects only the far edges, never the west/north origin.
    tolerance = 1e-7
    if rain:
        encoded = float(np.float32(.05))
        if not any(np.allclose([dx, -dy], step, atol=1e-12, rtol=0)
                   for step in (.05, encoded)):
            raise ValueError("unexpected CHIRPS v3 resolution")
        tolerance += np.array([0, h, w, 0]) * (abs(encoded - .05) + 1e-12)
    if not np.allclose(bounds if rain else posts, expected, atol=tolerance, rtol=0):
        raise ValueError("grid extent disagrees with product or tile ID")
    nd = info["nodata"]
    if rain and nd is None and info["minimum"] == -9999:
        info["minimum"], info["maximum"] = _chirps_untagged_range(path)
        info["nodata"] = nd = -9999
        info["nodata_source"] = "CHIRPS v3 observed fill (untagged)"
    if not isinstance(nd, (int, float)) or not np.isfinite(nd) or (nd >= 0 if rain else nd != -32768):
        raise ValueError("missing or incompatible nodata")
    lo, hi = info["minimum"], info["maximum"]
    if (lo is None or hi is None or not np.isfinite([lo, hi]).all() or lo > hi
            or (lo < 0 or hi > 10000 if rain else lo < -500 or hi > 9000)):
        raise ValueError("empty grid or invalid pixel range")
    samples = rainfall_samples(path, aoi, nd) if rain else None
    return dict(info, aoi_samples=samples, crs=CRS(info["crs"]).to_string(), bounds=bounds,
                resolution_degrees=[dx, -dy], product_unit=unit,
                georeferencing="GeoTIFF" if rain else "HGT convention and member name",
                post_bounds=None if rain else posts, footprint=extent_coverage(aoi, [bounds]))


def rainfall_samples(path, aoi, nodata, consume=None, *, cells=None):
    """Read only native cell centres in the AOI window, in bounded stripes."""
    from shapely import intersects_xy
    west, south, east, north = aoi.geometry.bounds
    x = np.arange(7200)*.05 - 179.975
    y = 59.975 - np.arange(2400)*.05
    cols = np.flatnonzero((x >= west) & (x <= east))
    rows = np.flatnonzero((y >= south) & (y <= north))
    total = void = 0
    if not len(cols) or not len(rows):
        return dict(total=0, nodata_percent=None)
    try:
        import rasterio
    except ImportError:
        rasterio = None
        tool = shutil.which("gdal_translate")
        if not tool:
            return dict(total=None, nodata_percent=None)
    for start in range(0, len(rows), 64):
        band = rows[start:start+64]
        mask = intersects_xy(aoi.geometry, x[cols][None, :], y[band][:, None])
        if rasterio:
            with rasterio.Env(GDAL_PAM_ENABLED="NO", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
                with rasterio.open(path, driver="GTiff") as ds:
                    values = ds.read(1, window=((band[0], band[-1]+1), (cols[0], cols[-1]+1)))
        else:
            with TemporaryDirectory() as tmp:
                out = Path(tmp)/"samples.xyz"
                args = [tool, "-q", "-of", "XYZ", "-ot", "Float32", "-srcwin",
                        str(cols[0]), str(band[0]), str(len(cols)), str(len(band)), str(path), str(out)]
                try:
                    result = subprocess.run(args, timeout=90, capture_output=True,
                                            env=dict(os.environ, GDAL_PAM_ENABLED="NO",
                                                     GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"))
                except subprocess.TimeoutExpired:
                    raise TimeoutError("rainfall AOI scan timed out") from None
                if result.returncode:
                    raise ValueError("rainfall AOI window unreadable")
                values = np.loadtxt(out, usecols=2, dtype=np.float32).reshape(mask.shape)
        valid = mask & (values != nodata)
        if consume is not None:
            consume(values[valid])
        if cells is not None:
            i,j = np.nonzero(valid)
            cells.extend(zip(x[cols[j]].round(6).tolist(),y[band[i]].round(6).tolist(),
                             values[valid].tolist()))
        total += int(mask.sum())
        void += int(np.count_nonzero(mask & (values == nodata)))
    return dict(total=total, nodata=void, nodata_percent=100*void/total if total else None)


def elevation_posts(path: Path, aoi: AOI, tiles: set[str], evidence=None) -> tuple[int, int]:
    """Count covered HGT sample centres once, assigning shared edges east and north."""
    from shapely import intersects_xy, prepare

    west, south, east, north = tile_footprint(path.name[:7]).bounds
    origins = {tile_footprint(tile).bounds[:2] for tile in tiles}
    prepare(aoi.geometry)
    xs = west + np.arange(3601) / 3600
    ys = north - np.arange(3601) / 3600
    valid = total = shared = 0
    with ZipFile(path) as archive, archive.open(path.name[:7]+".hgt") as stream:
        for start in range(0, 3601, 128):
            y = ys[start:start+128]
            grid = np.frombuffer(stream.read(len(y)*3601*2), dtype=">i2").reshape(len(y), 3601)
            mask = intersects_xy(aoi.geometry, xs[None, :], y[:, None])
            before = int(mask.sum())
            for ox, oy in origins:
                if (oy, ox) <= (south, west) or abs(ox-west) > 1 or abs(oy-south) > 1:
                    continue
                shared_x = (xs >= ox) & (xs <= ox+1)
                shared_y = (y >= oy) & (y <= oy+1)
                mask[np.ix_(shared_y, shared_x)] = False
            shared += before - int(mask.sum())
            total += int(mask.sum())
            valid += int(np.count_nonzero(mask & (grid != -32768)))
    if evidence is not None:
        evidence.update(valid=valid, total=total, nodata=total-valid, shared_posts_excluded=shared,
                        valid_percent=100*valid/total if total else None)
    return valid, total


def river_metadata(path: Path, aoi: AOI, output: Path | None = None) -> dict:
    """Scan all records in bounded batches. Keep whole intersecting reaches only."""
    import pyogrio
    from .vector import audit

    with ZipFile(path) as archive, TemporaryDirectory() as temp:
        stem = next(n[:-4] for n in archive.namelist()
                    if Path(n).name.lower() == "hydrorivers_v10_as.shp")
        files = {n.lower(): n for n in archive.namelist()}
        # Only copy validated sidecars to fixed, private filenames.
        for ext in ("shp", "shx", "prj", "dbf"):
            with archive.open(files[stem.lower()+"."+ext]) as src, \
                    (Path(temp)/("network."+ext)).open("xb") as dst:
                shutil.copyfileobj(src, dst)
        shp = Path(temp)/"network.shp"
        info = pyogrio.read_info(shp)
        n = info["features"]
        if n <= 0 or n*8+100 != shp.with_suffix(".shx").stat().st_size:
            raise ValueError("inconsistent or empty river layer")
        selected, seen, types, extents = [], set(), set(), []
        geometry_hashes = set()
        hit_count = outlets = self_links = 0
        for start in range(0, n, 50000):
            batch = pyogrio.read_dataframe(shp, skip_features=start, max_features=50000)
            qa = audit(batch, "HYRIV_ID", {"LineString", "MultiLineString"})
            if (len(batch) != min(50000, n-start) or not qa["crs_match"]
                    or any(qa["issues"].values()) or not np.isfinite(qa["bounds"]).all()
                    or seen.intersection(batch.HYRIV_ID)):
                raise ValueError(f"invalid river geometry, ID, CRS or bounds at batch {start}")
            for field in ("HYRIV_ID", "NEXT_DOWN", "LENGTH_KM", "UPLAND_SKM", "ORD_STRA"):
                values = batch[field].to_numpy()
                if (values.dtype.kind not in "iuf" or not np.isfinite(values).all()
                        or (values < 0).any()
                        or (field in {"HYRIV_ID", "ORD_STRA"} and (values == 0).any())
                        or (field in {"HYRIV_ID", "NEXT_DOWN", "ORD_STRA"} and (values % 1).any())):
                    raise ValueError(f"invalid numeric field {field} at batch {start}")
            for wkb in batch.geometry.normalize().to_wkb():
                key = hashlib.sha256(wkb).digest()
                if key in geometry_hashes:
                    raise ValueError("duplicate river geometry across batches")
                geometry_hashes.add(key)
            seen.update(batch.HYRIV_ID)
            extents.append(qa["bounds"])
            types.update(qa["types"])
            hits = batch.loc[batch.intersects(aoi.geometry)]
            hit_count += len(hits)
            outlets += int((batch.NEXT_DOWN == 0).sum())
            self_links += int((batch.NEXT_DOWN == batch.HYRIV_ID).sum())
            if output is not None and not hits.empty:
                selected.append(hits.copy())
        bounds = [fn(values) for fn, values in zip((min, min, max, max), zip(*extents))]
        if (not np.allclose(bounds, info["total_bounds"], rtol=0, atol=1e-7)
                or not np.isfinite(bounds).all() or not -180 <= bounds[0] < bounds[2] <= 180
                or not -90 <= bounds[1] < bounds[3] <= 90):
            raise ValueError("invalid vector extent")
        if output is not None:
            if not selected:
                raise ValueError("no intersecting reaches to export")
            if output.suffix != ".gpkg" or os.path.lexists(output):
                raise FileExistsError("provide an unused .gpkg path")
            output.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=output.parent) as folder:
                stage = Path(folder)/"reaches.gpkg"
                for i, frame in enumerate(selected):
                    pyogrio.write_dataframe(frame, stage, append=i > 0, promote_to_multi=True)
                os.link(stage, output)
        return dict(crs=info["crs"], bounds=bounds, geometry_types=sorted(types),
                    attributes=list(info["fields"]), features=n, geometry_valid=True,
                    network_checks=dict(outlets_or_unlinked=outlets, self_links=self_links,
                                        aoi_intersects=hit_count>0, hydrologic_completeness="UNVERIFIED"),
                    unique_identifiers=len(seen), unique_intersecting_identifiers=hit_count,
                    intersecting_reaches=hit_count, resolution_degrees=None,
                    nodata=None)
