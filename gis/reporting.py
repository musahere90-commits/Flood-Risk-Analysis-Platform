"""Offline Phase 2.2 evidence. Run from the repository root with python -m gis.reporting."""
import argparse
import json
import platform
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy
import pyproj
import shapely

from .acquire import DEFAULT, digest, manifest
from .alignment import CONFIG, geographic_area_km2, load_aoi_config
from .coverage import Coverage, Selection, configured_coverage

ROOT = CONFIG.parents[1]
MARKDOWN = Path("docs/geographic-validation-report.md")
EVIDENCE = Path("reports/geographic-validation/coverage.json")
COMMAND = "python -m gis.reporting"
FORMAT = "flood-risk/geographic-validation/v1"


def _result(coverage: Coverage) -> dict:
    """Retain unknowns. Measure only the gap returned by the coverage utility."""
    gap = coverage.uncovered
    missing = None
    if gap is not None:
        missing = 0.0 if gap.is_empty else geographic_area_km2(gap, "OGC:CRS84")
    return {
        "classification": coverage.status,
        "intersection_type": (coverage.intersection.geom_type
                              if coverage.intersection is not None else None),
        "intersection_empty": (coverage.intersection.is_empty
                               if coverage.intersection is not None else None),
        "intersection_km2": coverage.area_km2,
        "coverage_percent": coverage.percent,
        "uncovered_geometry_empty": gap.is_empty if gap is not None else None,
        "uncovered_km2": missing,
    }


def _area(selection: Selection) -> dict:
    aoi = selection.aoi
    geometry = aoi.geometry
    parts = shapely.get_parts(geometry)
    return {
        "key": aoi.key, "name": aoi.name, "dataset": aoi.dataset,
        "feature_id": aoi.feature_id, "reference_year": aoi.reference_year,
        "provisional": aoi.provisional, "area_km2": aoi.area_km2,
        "bounds": list(aoi.bounds),
        "geometry": {"type": geometry.geom_type, "valid": geometry.is_valid,
                     "validity_reason": shapely.is_valid_reason(geometry),
                     "empty": geometry.is_empty, "components": len(parts),
                     "interior_rings": sum(len(p.interiors) for p in parts),
                     "coordinate_positions": int(shapely.get_num_coordinates(geometry))},
        "crs": {"declared": aoi.declared_crs, "resolved": aoi.crs.to_string(),
                "coordinate_order": ["longitude", "latitude"], "units": "degrees"},
        "tiles": {tile.tile_id: {"bounds": list(tile.footprint.bounds),
                                 **_result(tile.coverage)} for tile in selection.tiles},
        "combined": _result(selection.combined),
    }


def build_evidence(*, config_path: Path = CONFIG, raw_root: Path | None = None) -> dict:
    """Resolve the two named study areas against local, checksum-pinned input."""
    config = load_aoi_config(config_path)
    jobs = manifest()
    candidates = config.get("candidate_tiles")
    ids = candidates.get("srtm") if isinstance(candidates, dict) else None
    if not isinstance(ids, list) or not ids:
        raise ValueError("missing or invalid candidate_tiles.srtm list")
    if not all(isinstance(i, str) for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("expected distinct SRTM identifiers in the report configuration")
    if not jobs.get("srtm", {}).get("version"):
        raise ValueError("missing SRTM product version")
    selections = {}
    for key, kind in (("development-window", "bbox"), ("swat", "district")):
        if config["areas"].get(key, {}).get("type") != kind:
            raise ValueError(f"expected {kind} AOI: {key}")
        selections[key] = configured_coverage(key, config_path=config_path, raw_root=raw_root)
    district = selections["swat"].aoi
    job = jobs[district.dataset]
    if district.sha256 != job["sha256"]:
        raise ValueError("boundary source differs from the manifest")
    return {
        "format": FORMAT, "generated_utc_date": datetime.now(timezone.utc).date().isoformat(),
        "command": COMMAND,
        "configuration": {"schema_version": config["schema_version"],
                          "default_aoi": config["default_aoi"],
                          "aoi_sha256": digest(config_path), "manifest_sha256": digest(DEFAULT)},
        "boundary_source": {
            "name": "geoBoundaries gbOpen Pakistan ADM2", "dataset_id": job["version"],
            "source_reference": job["url"], "raw_relative_path": job["path"],
            "sha256": district.sha256, "manifest_sha256_match": True,
            "original_retrieval_date": None,
        },
        "nominal_grid": {"product": jobs["srtm"]["version"], "tile_ids": ids,
                         "crs": "OGC:CRS84", "cell_degrees": [1, 1],
                         "bounds_order": ["west", "south", "east", "north"]},
        "areas": {key: _area(selections[key]) for key in ("swat", "development-window")},
        "warnings": [
            f"The {district.reference_year} Swat boundary is provisional. Its area does not establish Census 2023 geography.",
            "Nominal grid coverage gives no evidence of elevation availability or valid pixels.",
        ],
        "raster_evidence": {
            "downloaded_files": "UNVERIFIED", "registered_files": "UNVERIFIED",
            "actual_raster_coverage": "UNVERIFIED", "valid_elevation_pixel_coverage": "UNVERIFIED",
            "actual_coverage_percent": None, "valid_pixel_coverage_percent": None,
        },
        "methods": [
            "Match the configured feature ID uniquely and check the source name, CRS, validity and SHA-256. Preserve every source coordinate.",
            "Construct one-degree cells from their southwest corners. Intersect each with the actual AOI, including holes, then union the intersections to avoid double counting.",
            "Use Shapely for topology in longitude and latitude. Measure geodesic edges on the WGS84 ellipsoid with PyProj, subtract holes and sum polygon components. Divide covered area by AOI area and multiply by 100.",
            "Require the footprint union to cover the AOI and both geometric differences to be empty for COMPLETE. Use the original area in that case. Added edge vertices can slightly change geodesic measurements, so individual percentages may differ from the combined result by rounding or segmentation.",
        ],
        "software": {"Python": platform.python_version(), "NumPy": numpy.__version__,
                     "Shapely": shapely.__version__, "GEOS": shapely.geos_version_string,
                     "PyProj": pyproj.__version__, "PROJ": pyproj.proj_version_str},
    }


def _number(value, places=6):
    return "Unknown" if value is None else f"{value:,.{places}f}"


def _table(area: dict) -> str:
    lines = ["| Nominal footprint | Bounds (°) | Intersection (km²) | AOI covered (%) | Class |",
             "|---|---|---:|---:|---|"]
    for tile, c in [*area["tiles"].items(), ("Combined union", area["combined"])]:
        bounds = ", ".join(f"{v:g}" for v in c["bounds"]) if "bounds" in c else "—"
        lines.append(f"| {tile} | {bounds} | {_number(c['intersection_km2'])} | "
                     f"{_number(c['coverage_percent'])} | {c['classification']} |")
    return "\n".join(lines)


def render_markdown(data: dict) -> str:
    """Render only from the JSON-compatible evidence, without reading data or computing areas."""
    source, config = data["boundary_source"], data["configuration"]
    lines = ["# Swat district and the nominal SRTM grid", "",
             f"Phase 2.2 · Generated {data['generated_utc_date']} UTC · {data['nominal_grid']['product']}",
             "", "**" + " ".join(data["warnings"]) + "**", "",
             "Coordinates use longitude first, then latitude, in degrees. Bounds follow west, south, east, north."]
    for key, area in data["areas"].items():
        g, crs, union = area["geometry"], area["crs"], area["combined"]
        hits = ", ".join(k for k, v in area["tiles"].items()
                         if v["classification"] in ("PARTIAL", "COMPLETE"))
        bounds = ", ".join(map(str, area["bounds"]))
        lines.extend(["", f"## {area['name']}", "",
                      f"**{union['classification']} nominal coverage** · Positive-area intersections: "
                      f"{hits or 'none established'}. Uncovered area: {_number(union['uncovered_km2'])} km². "
                      f"Uncovered geometry empty: {union['uncovered_geometry_empty']}.", ""])
        if area["feature_id"]:
            lines.extend([f"Source: {source['name']} ({source['dataset_id']}), "
                          f"feature `{area['feature_id']}`, provisional {area['reference_year']}.", ""])
        lines.extend([f"- Geometry: {g['type']}, {g['validity_reason']}. Components: {g['components']}. "
                      f"Interior rings: {g['interior_rings']}. Coordinate positions: {g['coordinate_positions']}.",
                      f"- Declared CRS: `{crs['declared']}`. Resolved as `{crs['resolved']}`.",
                      f"- Bounds: `{bounds}`.",
                      f"- WGS84 ellipsoidal area: **{_number(area['area_km2'])} km²**.",
                      "", _table(area)])
    lines.extend(["", "## What remains unverified", "",
                  "No raster or registration receipt is inspected by this command. Unknown coverage is not zero coverage.",
                  "", "| Property | Evidence |", "|---|---|"])
    for field, status in data["raster_evidence"].items():
        if status is not None:
            lines.append(f"| {field.replace('_', ' ').capitalize()} | {status} |")
    lines.extend(["", "## Calculation method", ""])
    lines.extend(f"{i}. {method}" for i, method in enumerate(data["methods"], 1))
    lines.extend(["", "## Provenance and reproduction", "",
                  f"- [AOI configuration](../data/areas-of-interest.json) version {config['schema_version']}, "
                  f"default `{config['default_aoi']}`. SHA-256 `{config['aoi_sha256']}`.",
                  f"- [Dataset manifest](../data/datasets.json) SHA-256 `{config['manifest_sha256']}`.",
                  f"- [Boundary source reference]({source['source_reference']}). Original retrieval date unknown.",
                  f"- Local GeoJSON SHA-256 `{source['sha256']}` matches the manifest.",
                  "- " + " · ".join(f"{name} {version}" for name, version in data["software"].items()),
                  "", f"From the repository root, use an environment with the [project dependencies](../requirements.txt). "
                  f"Keep the unchanged file at `data/raw/{source['raw_relative_path']}` or set "
                  "`FLOOD_RAW` to the corresponding local raw root. Run offline with", "",
                  "```text", data["command"], "```", "",
                  f"This regenerates this document and the [full-precision JSON](../{EVIDENCE.as_posix()}). "
                  "The generation date and software versions reflect the current run.", ""])
    return "\n".join(lines)


def generate(root: Path = ROOT) -> None:
    """Validate both destinations before replacing a previously generated pair."""
    root = root.resolve()
    md, js = root / MARKDOWN, root / EVIDENCE
    for path in (md, js):
        if path.is_symlink() or path.resolve() != path:
            raise ValueError(f"refusing redirected report path: {path}")
    if md.exists() or js.exists():
        if not (md.is_file() and js.is_file()):
            raise FileExistsError("incomplete existing report pair, inspect before regenerating")
        old = json.loads(js.read_text(encoding="utf8"))
        if (not isinstance(old, dict) or old.get("format") != FORMAT
                or md.read_text(encoding="utf8") != render_markdown(old)):
            raise FileExistsError("refusing to replace unrelated or edited reports")
    evidence = build_evidence()
    content = json.dumps(evidence, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    outputs = {js: content, md: render_markdown(json.loads(content))}
    staged = {}
    try:
        for path, value in outputs.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
                staged[path] = Path(temporary.name)
                temporary.write(value.encode("utf8"))
        for path, temp in staged.items():
            temp.replace(path)
    finally:
        for temp in staged.values():
            temp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=f"Regenerate geographic validation outputs {MARKDOWN} and {EVIDENCE}."
    )
    parser.parse_args(argv)
    try:
        generate()
    except (ValueError, OSError, KeyError) as exc:
        raise SystemExit(f"Geographic validation failed: {exc}") from exc
    print(MARKDOWN, EVIDENCE, sep="\n")


if __name__ == "__main__":
    main()
