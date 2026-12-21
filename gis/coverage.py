"""Nominal SRTM grid coverage only. No raster files are opened.

All coordinates are WGS84 (longitude, latitude) in degrees. Bounds are
(west, south, east, north). A tile ID identifies its southwest grid corner.
A result describes geometry only, never raster availability or valid pixels.
"""
from dataclasses import dataclass
import math
from pathlib import Path
import re
from typing import Iterable, Literal

from shapely import union_all
from shapely.geometry import Polygon, box
from shapely.geometry.base import BaseGeometry

from .alignment import (AOI, CONFIG, geographic_area_km2, load_aoi_config,
                        resolve_aoi, validate_geometry)

Status = Literal["NO_OVERLAP", "TOUCH_ONLY", "PARTIAL", "COMPLETE", "UNVERIFIED"]


@dataclass(frozen=True)
class Coverage:
    status: Status
    intersection: BaseGeometry | None
    uncovered: BaseGeometry | None
    area_km2: float | None
    percent: float | None


@dataclass(frozen=True)
class TileCoverage:
    tile_id: str
    footprint: Polygon
    coverage: Coverage


@dataclass(frozen=True)
class Selection:
    aoi: AOI
    requested: tuple[str, ...]
    tiles: tuple[TileCoverage, ...]
    combined: Coverage


def tile_footprint(tile_id: str) -> Polygon:
    """Return the nominal 1° cell within the SRTM latitude band [-56, 60]."""
    match = (re.fullmatch(r"([NS])([0-9]{2})([EW])([0-9]{3})", tile_id)
             if isinstance(tile_id, str) else None)
    if not match or tile_id.startswith("S00") or tile_id.endswith("W000"):
        raise ValueError(f"invalid SRTM tile ID: {tile_id!r}")
    ns, lat, ew, lon = match.groups()
    west = int(lon) * (1 if ew == "E" else -1)
    south = int(lat) * (1 if ns == "N" else -1)
    if not (-180 <= west < 180 and -56 <= south < 60):
        raise ValueError(f"tile outside nominal SRTM grid: {tile_id}")
    cell = box(west, south, west + 1, south + 1)
    validate_geometry(cell, "OGC:CRS84")
    return cell


def _polygon_areas(geometry, crs):
    """Ignore zero-area lines and points, including mixed boundary contacts."""
    if geometry.is_empty:
        return
    if geometry.geom_type in {"Polygon", "MultiPolygon"}:
        yield geographic_area_km2(geometry, crs)
    elif geometry.geom_type == "GeometryCollection":
        for part in geometry.geoms:
            yield from _polygon_areas(part, crs)


def _measure(aoi: AOI, intersection: BaseGeometry, footprint: BaseGeometry) -> Coverage:
    """Classify by topology before computing an unrounded geodesic percentage."""
    if intersection.is_empty:
        return Coverage("NO_OVERLAP", intersection, aoi.geometry, 0.0, 0.0)
    if not footprint.relate_pattern(aoi.geometry, "T********"):
        return Coverage("TOUCH_ONLY", intersection, aoi.geometry, 0.0, 0.0)

    # Test against the uncut footprint union. Clipping can insert floating-point
    # vertices on the AOI edge, changing equality predicates and geodesic lengths.
    gap = aoi.geometry.difference(footprint)
    if (gap.is_empty and footprint.covers(aoi.geometry)
            and aoi.geometry.difference(intersection).is_empty):
        return Coverage("COMPLETE", intersection, gap, aoi.area_km2, 100.0)

    area = math.fsum(_polygon_areas(intersection, aoi.crs))
    if area > aoi.area_km2:
        # For near-total coverage the residual can be more accurate than the
        # re-segmented shell. Never upgrade a partial result based on area.
        area = aoi.area_km2 - math.fsum(_polygon_areas(gap, aoi.crs))
    if gap.is_empty or not 0 < area <= aoi.area_km2:
        return Coverage("UNVERIFIED", intersection, gap, None, None)
    return Coverage("PARTIAL", intersection, gap, area, 100.0 * (area / aoi.area_km2))


def calculate_coverage(aoi: AOI, tile_ids: Iterable[str] | None) -> Selection:
    """Retain requested IDs, evaluate duplicates once, and union actual clips.

    Absent or empty selections are unverified, with unknown areas. Malformed IDs
    fail the entire selection. No source geometry or configuration is mutated.
    """
    if not isinstance(aoi, AOI):
        raise ValueError("expected a resolved AOI")
    measured = geographic_area_km2(aoi.geometry, aoi.crs)
    if not math.isclose(aoi.area_km2, measured, rel_tol=1e-12):
        raise ValueError("AOI area is inconsistent with its geometry")
    if isinstance(tile_ids, (str, bytes)):
        raise ValueError("expected a collection of tile IDs")
    requested = tuple(tile_ids) if tile_ids is not None else ()
    if not requested:
        return Selection(aoi, requested, (), Coverage("UNVERIFIED", None, None, None, None))

    unique = {}
    for tile_id in requested:
        if not isinstance(tile_id, str):
            raise ValueError(f"invalid SRTM tile ID: {tile_id!r}")
        if tile_id in unique:
            continue
        cell = tile_footprint(tile_id)
        clip = aoi.geometry.intersection(cell)
        unique[tile_id] = TileCoverage(tile_id, cell, _measure(aoi, clip, cell))

    tiles = tuple(unique.values())
    merged = union_all([tile.coverage.intersection for tile in tiles])
    footprint = union_all([tile.footprint for tile in tiles])
    return Selection(aoi, requested, tiles, _measure(aoi, merged, footprint))


def configured_coverage(key: str | None = None, *, config_path: Path = CONFIG,
                        raw_root: Path | None = None) -> Selection:
    """Resolve the named or default AOI and evaluate its configured candidates."""
    config = load_aoi_config(config_path)
    candidates = config.get("candidate_tiles", {})
    if not isinstance(candidates, dict):
        raise ValueError("expected a candidate_tiles object")
    ids = candidates.get("srtm")
    if ids is not None and not isinstance(ids, list):
        raise ValueError("expected an SRTM tile ID list")
    aoi = resolve_aoi(key, config_path=config_path, raw_root=raw_root)
    return calculate_coverage(aoi, ids)
