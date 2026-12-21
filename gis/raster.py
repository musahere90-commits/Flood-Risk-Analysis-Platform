"""Single-band inspection. Work in native cells, never mask with provisional districts."""
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import CRS, Geod

from .vector import overlap


def validate_grid(crs, resolution, bounds, product: str, unit: str) -> None:
    expected = {"chirps": (0.05, "mm"), "srtm": (1 / 3600, "m")}
    step, units = expected[product]
    if not crs or not CRS(crs).equals(CRS(4326), ignore_axis_order=True):
        raise ValueError("WGS84 geographic CRS required")
    if unit != units or not np.allclose(resolution, (step, step), rtol=1e-6, atol=1e-10):
        raise ValueError("unexpected units or resolution")
    if not overlap((-180.001, -90.001, 180.001, 90.001), 4326, bounds, 4326)["envelope_covers"]:
        raise ValueError("impossible geographic extent")


def terrain(z: np.ndarray, dx, dy) -> tuple[np.ndarray, np.ndarray]:
    """Slope degrees and downslope azimuth clockwise from grid north, row 0 north."""
    if min(z.shape) < 3 or np.any(np.asarray(dx) <= 0) or np.any(np.asarray(dy) <= 0):
        raise ValueError("need a 3x3 grid and positive metre spacing")
    south, east = np.gradient(z.astype(float))
    south, east = south / dy, east / dx
    grade = np.hypot(south, east)
    slope = np.degrees(np.arctan(grade))
    aspect = np.degrees(np.arctan2(-east, south)) % 360
    slope[~np.isfinite(z)] = np.nan
    aspect[(grade == 0) | ~np.isfinite(slope)] = np.nan
    return slope, aspect


def rain_series(series: pd.Series, frequency: str = "D", heavy_mm: float = 50) -> pd.DataFrame:
    """Single site or fixed footprint. Suppress totals for incomplete months."""
    if frequency not in ("D", "MS") or not np.isfinite(heavy_mm) or heavy_mm <= 0:
        raise ValueError("use D or MS and a positive threshold")
    if pd.api.types.is_numeric_dtype(series.index.dtype):
        raise ValueError("rainfall requires dates, not row numbers")
    dates = pd.DatetimeIndex(pd.to_datetime(series.index, errors="raise"))
    if (series.empty or dates.hasnans or dates.has_duplicates or not dates.equals(dates.normalize())
            or (frequency == "MS" and not dates.is_month_start.all())):
        raise ValueError("invalid observation dates")
    values = pd.Series(series.to_numpy(dtype=float), index=dates).sort_index()
    if (values < 0).any() or np.isinf(values).any():
        raise ValueError("invalid precipitation")
    groups = values.resample("MS")
    count = groups.count()
    complete = count == (count.index.days_in_month if frequency == "D" else 1)
    out = pd.DataFrame({"observed": count, "complete": complete,
                        "total_mm": groups.sum(min_count=1).where(complete)})
    if frequency == "D":
        out["max_daily_mm"] = groups.max().where(complete)
        out["heavy_days"] = (values >= heavy_mm).resample("MS").sum().where(complete)
    return out


def inspect(path: Path | str, product: str, unit: str, bounds=None, derive=False,
            *, cells: list | None = None) -> dict:
    """Read an optional WGS84 rectangular sample, never write the source."""
    import rasterio
    from rasterio.windows import from_bounds, Window

    with rasterio.open(path) as ds:
        if ds.count != 1 or ds.transform.b or ds.transform.d or ds.transform.e >= 0 or ds.transform.a <= 0:
            raise ValueError("expected north-up single band")
        if ds.units[0] and ds.units[0] != unit:
            raise ValueError("file unit disagrees with declared unit")
        validate_grid(ds.crs, ds.res, ds.bounds, product, unit)
        win = Window(0, 0, ds.width, ds.height)
        if bounds is not None:
            if not overlap(ds.bounds, ds.crs, bounds, 4326)["envelope_covers"]:
                raise ValueError("incomplete window coverage")
            raw = from_bounds(*bounds, transform=ds.transform)
            rows, cols = raw.toslices()
            win = Window.from_slices(rows, cols).intersection(win)
        if win.width * win.height > 16_000_000:
            raise ValueError("select a smaller window")
        z = ds.read(1, window=win, masked=True).astype("float64").filled(np.nan)
        z = z * ds.scales[0] + ds.offsets[0]
        valid = np.isfinite(z)
        if not valid.any() or np.isinf(z).any():
            raise ValueError("empty or infinite values")
        lo, hi = float(np.nanmin(z)), float(np.nanmax(z))
        if (product == "chirps" and lo < 0) or (product == "srtm" and (lo < -500 or hi > 9000)):
            raise ValueError("out-of-range values")
        report = dict(crs=ds.crs.to_string(), resolution=ds.res, unit=unit,
                      file_unit=ds.units[0], driver=ds.driver,
                      bounds=tuple(ds.bounds), shape=ds.shape, dtype=ds.dtypes[0],
                      nodata=str(ds.nodata), transform=tuple(ds.transform),
                      window=ds.window_bounds(win), scale=ds.scales[0], offset=ds.offsets[0],
                      missing=int((~valid).sum()), valid=int(valid.sum()),
                      minimum=lo, maximum=hi, cell_mean=float(np.nanmean(z)))
        if cells is not None:
            if product != "chirps" or z.size > 100_000:
                raise ValueError("only small CHIRPS windows support cell export")
            for row, col in np.ndindex(z.shape):
                r, c = int(win.row_off) + row, int(win.col_off) + col
                x, y = ds.transform * (c + 0.5, r + 0.5)
                cells.append({"cell_id": f"{r}:{c}", "geom": f"SRID=4326;POINT({x} {y})",
                              "amount_mm": float(z[row, col]) if valid[row, col] else None})
        if derive:
            if product != "srtm":
                raise ValueError("terrain requires SRTM")
            grid = ds.window_transform(win)
            lat = grid.f + (np.arange(z.shape[0]) + 0.5) * grid.e
            zero = np.zeros_like(lat)
            geod = Geod(ellps="WGS84")
            dx = geod.inv(zero, lat, zero + grid.a, lat)[2]
            dy = geod.inv(zero, lat, zero, lat + grid.e)[2]
            slope, aspect = terrain(z, dx[:, None], dy[:, None])
            if not np.isfinite(slope).any():
                raise ValueError("insufficient terrain neighbours")
            report.update(mean_slope_deg=float(np.nanmean(slope)),
                          aspect_octants=np.histogram((aspect + 22.5) % 360,
                                                      bins=np.arange(0, 361, 45))[0].tolist())
        return report
