"""Read-only AOI resolution for regional, two-dimensional WGS84 geometries.

Coordinates are always x=longitude and y=latitude in degrees, including for
EPSG:4326 windows. Bounds are west, south, east, north. No reprojection,
ring reorientation, geometry repair or dataset acquisition is performed.
"""
import hashlib
import json
import math
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from pyproj import CRS, Geod
from pyproj.exceptions import CRSError
from shapely.geometry import MultiPolygon, Polygon, box, shape

from .acquire import DEFAULT, manifest

CONFIG = DEFAULT.with_name("areas-of-interest.json")
GEOD = Geod(ellps="WGS84")


@dataclass(frozen=True)
class AOI:
    key: str
    name: str
    geometry: Polygon | MultiPolygon
    crs: CRS
    declared_crs: str
    area_km2: float
    dataset: str | None = None
    feature_id: str | None = None
    reference_year: int | None = None
    provisional: bool | None = None
    sha256: str | None = None

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        """West, south, east and north in degrees from the unmodified geometry."""
        return self.geometry.bounds


def _unique(pairs):
    entries = dict(pairs)
    if len(entries) != len(pairs):
        raise ValueError("duplicate AOI configuration key")
    return entries


def _wgs84(value) -> CRS:
    if value is None or value == "":
        raise ValueError("missing AOI CRS")
    try:
        crs = CRS.from_user_input(value)
    except CRSError as exc:
        raise ValueError("invalid AOI CRS") from exc
    if not crs.equals(CRS.from_epsg(4326), ignore_axis_order=True):
        raise ValueError("expected geographic WGS84 longitude/latitude in degrees")
    return crs


def load_aoi_config(path: Path = CONFIG) -> dict:
    """Check the version 1 AOI definitions without opening any source data."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"missing AOI configuration: {path}")
    config = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique)
    if (not isinstance(config, dict) or type(config.get("schema_version")) is not int
            or config["schema_version"] != 1):
        raise ValueError("expected AOI schema version 1")
    areas = config.get("areas")
    default = config.get("default_aoi")
    if not isinstance(areas, dict) or not isinstance(default, str) or default not in areas:
        raise ValueError("missing or unknown default AOI")
    for key, entry in areas.items():
        if (not key.strip() or not isinstance(entry, dict)
                or not isinstance(entry.get("name"), str) or not entry["name"].strip()):
            raise ValueError(f"invalid AOI entry: {key}")
        if entry.get("type") == "district":
            if (entry.get("dataset") != "geo2019" or entry.get("reference_year") != 2019
                    or entry.get("provisional") is not True or entry.get("id_field") != "shapeID"
                    or entry.get("name_field") != "shapeName"):
                raise ValueError(f"{key}: expected provisional geo2019 district metadata")
            for field in ("id_value", "expected_name"):
                if not isinstance(entry.get(field), str) or not entry[field].strip():
                    raise ValueError(f"{key}: missing {field}")
        elif entry.get("type") == "bbox":
            _wgs84(entry.get("crs"))
            b = entry.get("bounds")
            if (not isinstance(b, list) or len(b) != 4
                    or not all(type(v) in (float, int) and math.isfinite(v) for v in b)
                    or not -180 <= b[0] < b[2] <= 180 or not -90 <= b[1] < b[3] <= 90):
                raise ValueError(f"{key}: invalid west/south/east/north bounds")
        else:
            raise ValueError(f"{key}: unsupported AOI type")
    return config


def validate_geometry(geometry, crs) -> None:
    """Reject malformed or unsupported AOIs without changing the supplied object."""
    _wgs84(crs)
    if geometry is None:
        raise ValueError("missing AOI geometry")
    if not isinstance(geometry, (Polygon, MultiPolygon)):
        raise ValueError("expected Polygon or MultiPolygon")
    if geometry.is_empty or any(part.is_empty for part in shapely.get_parts(geometry)):
        raise ValueError("empty AOI geometry or component")
    if shapely.get_coordinate_dimension(geometry) != 2:
        raise ValueError("expected two-dimensional AOI coordinates")
    xy = shapely.get_coordinates(geometry)
    if not np.isfinite(xy).all():
        raise ValueError("non-finite AOI coordinate")
    if (np.abs(xy) > [180, 90]).any():
        raise ValueError("AOI coordinate outside longitude/latitude range")
    if np.ptp(xy[:, 0]) >= 180:
        raise ValueError("wide or antimeridian-crossing AOIs are unsupported")
    if not geometry.is_valid:
        raise ValueError(f"invalid AOI geometry: {shapely.is_valid_reason(geometry)}")


def geographic_area_km2(geometry: Polygon | MultiPolygon, crs) -> float:
    """WGS84 ellipsoid area with geodesic edges and orientation-independent holes."""
    validate_geometry(geometry, crs)

    def ring_area(ring):
        return abs(GEOD.polygon_area_perimeter(*ring.xy)[0])

    def component_area(polygon):
        return ring_area(polygon.exterior) - math.fsum(ring_area(h) for h in polygon.interiors)

    parts = [component_area(p) for p in shapely.get_parts(geometry)]
    if any(not math.isfinite(area) or area <= 0 for area in parts):
        raise ValueError("non-positive or undefined ellipsoidal area")
    return math.fsum(parts) / 1_000_000


def _district_geometry(features, entry):
    """Match the ID uniquely before checking the name, so duplicates cannot hide."""
    matches = []
    for feature in features:
        props = feature.get("properties") or {}
        if props.get(entry["id_field"]) == entry["id_value"]:
            matches.append(feature)
    if not matches:
        raise ValueError(f"missing district ID {entry['id_value']}")
    if len(matches) > 1:
        raise ValueError(f"ambiguous district ID {entry['id_value']}")
    selected = matches[0]
    if selected["properties"].get(entry["name_field"]) != entry["expected_name"]:
        raise ValueError(f"district name mismatch for {entry['id_value']}")
    raw = selected.get("geometry")
    if raw is None:
        raise ValueError("missing AOI geometry")
    if raw.get("type") not in ("Polygon", "MultiPolygon"):
        raise ValueError("expected Polygon or MultiPolygon")
    coords = raw.get("coordinates")
    if not coords:
        raise ValueError("empty AOI geometry")
    # Shapely constructors can implicitly close a ring. Reject it before conversion.
    for polygon in ([coords] if raw["type"] == "Polygon" else coords):
        if not polygon:
            raise ValueError("empty AOI component")
        for ring in polygon:
            if len(ring) < 4 or ring[0] != ring[-1]:
                raise ValueError("unclosed or undersized source ring")
            for point in ring:
                if len(point) != 2 or not all(type(x) in (float, int) and math.isfinite(x) for x in point):
                    raise ValueError("expected finite two-dimensional source coordinates")
    return shape(raw)


def resolve_aoi(key: str | None = None, *, config_path: Path = CONFIG,
                raw_root: Path | None = None) -> AOI:
    """Resolve a configured AOI locally. Only district selection needs the pinned GeoJSON."""
    config = load_aoi_config(config_path)
    key = config["default_aoi"] if key is None else key
    if key not in config["areas"]:
        raise ValueError(f"unknown AOI: {key}")
    entry = config["areas"][key]
    source = {}
    if entry["type"] == "bbox":
        declared = entry["crs"]
        geometry = box(*entry["bounds"])
    else:
        dataset = entry["dataset"]
        job = manifest().get(dataset)
        if not job or not job.get("sha256"):
            raise ValueError(f"missing dataset or checksum in manifest: {dataset}")
        root = Path(raw_root) if raw_root is not None else Path(os.getenv("FLOOD_RAW", DEFAULT.parent / "raw"))
        path = root / job["path"]
        if not path.is_file():
            raise FileNotFoundError(f"missing AOI source dataset {dataset}: {path}")
        data = path.read_bytes()
        checksum = hashlib.sha256(data).hexdigest()
        if checksum != job["sha256"]:
            raise ValueError(f"AOI source SHA-256 mismatch: {path}")
        document = json.loads(data)
        if document.get("type") != "FeatureCollection" or not isinstance(document.get("features"), list):
            raise ValueError("expected a GeoJSON FeatureCollection")
        declaration = document.get("crs") or {}
        if declaration.get("type") != "name":
            raise ValueError("missing or unsupported source CRS declaration")
        declared = declaration.get("properties", {}).get("name")
        geometry = _district_geometry(document["features"], entry)
        source = dict(dataset=dataset, feature_id=entry["id_value"], sha256=checksum,
                      reference_year=entry["reference_year"], provisional=entry["provisional"])
    crs = _wgs84(declared)
    return AOI(key, entry["name"], geometry, crs, declared,
               geographic_area_km2(geometry, crs), **source)
