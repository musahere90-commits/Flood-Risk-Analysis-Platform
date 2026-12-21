"""Read-only vector diagnostics and explicit local development subsets."""
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely
from pyproj import CRS, Transformer
from shapely.geometry import box


def overlap(bounds, crs, reference, reference_crs) -> dict:
    """Compare envelopes after densifying transformed edges. No geometry edits."""
    src, dst = CRS(crs), CRS(reference_crs)
    for b in (bounds, reference):
        if not np.isfinite(b).all() or b[0] >= b[2] or b[1] >= b[3]:
            raise ValueError("invalid or wrapped bounds")
    projected = Transformer.from_crs(src, dst, always_xy=True).transform_bounds(
        *bounds, densify_pts=41, errcheck=True)
    if not np.isfinite(projected).all() or projected[0] >= projected[2]:
        raise ValueError("invalid transformed bounds")
    extent, target = box(*projected), box(*reference)
    return {"same_crs": src.equals(dst, ignore_axis_order=True),
            "intersects": extent.intersection(target).area > 0,
            "envelope_covers": extent.covers(target)}


def audit(frame: gpd.GeoDataFrame, key: str, kinds: set[str],
          expected: str = "EPSG:4326") -> dict:
    if frame.empty or frame.crs is None or key not in frame:
        raise ValueError("features, identifier and declared CRS required")
    geom = frame.geometry
    missing = geom.isna() | geom.is_empty
    invalid = ~geom.is_valid & ~missing
    ids = frame[key].astype("string").str.strip()
    bounds = None if missing.all() else [float(n) if np.isfinite(n) else None
                                         for n in frame.total_bounds]
    errors = {
        "missing": missing, "invalid": invalid,
        "wrong_type": ~geom.geom_type.isin(kinds),
        "missing_id": ids.fillna("").eq(""), "duplicate_id": ids.duplicated(False),
        "duplicate_geometry": geom.normalize().to_wkb().duplicated(False) & ~missing,
    }
    if frame.crs.is_geographic:
        b = geom.bounds
        errors["out_of_range"] = (b.minx < -180) | (b.maxx > 180) | (b.miny < -90) | (b.maxy > 90)
    report = {"features": len(frame), "crs": frame.crs.to_string(),
              "crs_match": frame.crs.equals(CRS(expected), ignore_axis_order=True),
              "bounds": bounds, "types": geom.geom_type.value_counts().to_dict(),
              "issues": {k: frame.index[mask].tolist() for k, mask in errors.items()},
              "reasons": shapely.is_valid_reason(geom[invalid].array).tolist()}
    if not any(report["issues"].values()) and kinds <= {"Polygon", "MultiPolygon"}:
        report["edge_coverage_valid"] = bool(shapely.coverage_is_valid(geom.array))
    return report


def subset_rivers(frame: gpd.GeoDataFrame, bounds: tuple, output: Path | None = None):
    """Select entire reaches intersecting an explicit WGS84 window, never clip."""
    report = audit(frame, "HYRIV_ID", {"LineString", "MultiLineString"})
    if not report["crs_match"] or any(report["issues"].values()):
        raise ValueError(f"river QA failed: {report}")
    if not overlap(frame.total_bounds, frame.crs, bounds, 4326)["intersects"]:
        raise ValueError("disjoint envelopes")
    selected = frame.loc[frame.intersects(box(*bounds))].copy()
    if selected.empty:
        raise ValueError("no intersecting reaches")
    for name in ("LENGTH_KM", "UPLAND_SKM", "ORD_STRA"):
        if (name not in selected or selected[name].isna().any()
                or not np.isfinite(selected[name]).all() or (selected[name] < 0).any()
                or (name != "UPLAND_SKM" and (selected[name] == 0).any())):
            raise ValueError(f"check river field {name}")
    if output is not None:
        if output.suffix != ".gpkg" or output.exists():
            raise ValueError("provide an unused local GeoPackage path")
        output.parent.mkdir(parents=True, exist_ok=True)
        selected.to_file(output, driver="GPKG", index=False)
    return selected
