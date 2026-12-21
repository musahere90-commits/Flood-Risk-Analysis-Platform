"""Offline evidence and readiness policies for the configured study area."""
from pathlib import Path

from pyproj import CRS

from .intake import months, rainfall_name


def verdict(value):
    return "NOT_ASSESSED" if value is None else "PASS" if value else "FAIL"


def rain_series(data):
    requested = months(*data["range"])
    files = {Path(r["path"]).name: r for r in data["files"] if r["kind"] == "chirps"}
    entries = []
    for date in requested:
        r = files[rainfall_name(date)]
        sample = ((r["spatial"] or {}).get("aoi_samples") or {}) if verified(r) else {}
        total, missing = sample.get("total"), sample.get("nodata")
        valid_count = total-missing if total and missing is not None else None
        entries.append(dict(aoi_cells=total, aoi_valid_cells=valid_count, aoi_nodata=missing,
                            spatial_percent=100*valid_count/total if valid_count is not None else None,
                            month=date, path=r["path"], dataset_id=r["dataset_id"],
                            source_url=r["source_url"], retrieved=r["retrieved"], bytes=r["bytes"],
                            registration=r["registration"], acquired=r["file_exists"] and
                            r["classification"] != "SYNTHETIC", sha256=r["sha256"],
                            valid=verified(r), validation=r["validation"], receipt=r["receipt"],
                            classification=r["classification"]))
    valid = [e["month"] for e in entries if e["valid"]]
    acquired = [e["month"] for e in entries if e["acquired"]]
    coverage = [e["spatial_percent"] for e in entries if e["spatial_percent"] is not None]
    return dict(spatially_assessed=len(coverage), spatially_complete=sum(c == 100 for c in coverage),
                minimum_observed_spatial_percent=min(coverage,default=None),
                complete_interval=len(valid)==len(requested) and len(coverage)==len(requested)
                                  and min(coverage,default=0)==100,
                expected=len(entries), acquired=len(acquired), valid=len(valid),
                first_available=acquired[0] if acquired else None,
                last_available=acquired[-1] if acquired else None,
                missing=[m for m in requested if m not in acquired],
                gaps=[m for m in requested if m not in valid],
                invalid=[e["month"] for e in entries if e["validation"] == "INVALID"],
                duplicates=sorted(set(data["duplicate_months"]) & set(requested)),
                completeness_percent=100*len(valid)/len(entries), scope=data["rainfall_scope"],
                entries=entries)


def verified(row):
    return (row["validation"] == "VALID" and row["registration"] == "REGISTERED"
            and row["classification"] == "PROVIDER_DECLARED" and row["file_exists"]
            and row["receipt_exists"] and bool(row["sha256"] and row["spatial"]))


def assess(row, data):
    s = row["spatial"] or {}
    kind = row["kind"]
    ok = verified(row)
    present = row["file_exists"]
    checks = dict(original=verdict(present), registration=verdict(ok),
                  integrity=verdict(True if ok else row.get("checksum_match")),
                  metadata=verdict(True if ok else None),
                  provenance=verdict(True if ok else None),
                  licensing="LICENSE_REVIEW_REQUIRED" if kind == "rivers" and not ok else
                  verdict(True if ok else None),
                  spatial=verdict(True if ok else None),
                  duplicates=verdict(False if "duplicate" in (row["issue"] or "") else True if ok else None))
    blocks = []
    if not ok:
        blocks.append("SYNTHETIC" if row["classification"] == "SYNTHETIC" else row["validation"])
    if kind == "rivers":
        checks["geometry"] = verdict(s.get("geometry_valid") if ok else None)
        checks["overlap"] = verdict(s["intersecting_reaches"] > 0 if ok else None)
        if not ok:
            blocks.append("LICENSE_REVIEW_REQUIRED")
    else:
        checks["resolution"] = verdict(bool(s.get("resolution_degrees")) if ok else None)
        if kind == "chirps":
            percent = (s.get("aoi_samples") or {}).get("nodata_percent")
            checks["overlap"] = verdict(s["footprint"]["status"] == "COMPLETE" if ok else None)
            series = data["rainfall"]
            checks["temporal"] = verdict(not series["gaps"]) if row["required"] else "NOT_ASSESSED"
            if series["expected"] == 1:
                blocks.append("single month demonstration")
        else:
            percent = data["elevation_posts"]["nodata_percent"] if row["required"] else None
            checks["overlap"] = verdict(data["actual_srtm_extent"]["status"] == "COMPLETE" if ok else None)
        checks["nodata"] = verdict(percent == 0 if percent is not None else None)
    if ok and not CRS(s["crs"]).equals(CRS(4326), ignore_axis_order=True):
        checks["spatial"] = "FAIL"
    if not row["required"]:
        blocks.append("outside request")
    if ok:
        blocks.extend(k for k,v in checks.items() if v != "PASS")
    quality = ("FAIL" if row["validation"] == "INVALID" or ok and "FAIL" in checks.values()
               else "NOT_ASSESSED" if not ok or "NOT_ASSESSED" in checks.values()
               else "WARNING" if blocks else "PASS")
    state = ("READY_FOR_ANALYSIS" if not blocks else "REGISTERED" if ok
             else "UNVERIFIED" if row["classification"] == "SYNTHETIC" else row["validation"])
    milestones = ["DISCOVERED"]
    if present and row["classification"] != "SYNTHETIC" and row["sha256"]:
        milestones.append("ACQUIRED")
    if ok:
        milestones.extend(["REGISTERED", "VALIDATED"])
        if not blocks:
            milestones.append("READY_FOR_ANALYSIS")
    row.update(milestones=milestones,state=state, ready=not blocks, checks=checks, quality=quality, blockers=blocks)


def compatibility(data):
    rows = [r for r in data["files"] if r["required"]]
    missing = [r["dataset_id"] for r in rows if not verified(r)]
    boundary = data.get("boundary")
    if not boundary or not boundary["ready"]:
        missing.append("geo2019")
    crs = overlap = None
    grids = {}
    temporal = not data["rainfall"]["gaps"] and data["rainfall"]["expected"] > 1
    if missing:
        result = "UNVERIFIED"
    else:
        crs = all(CRS(r["spatial"]["crs"]).equals(CRS(4326), ignore_axis_order=True) for r in rows)
        overlap = all(r["checks"]["overlap"] == "PASS" for r in rows)
        grids = {r["dataset_id"]: r["spatial"]["resolution_degrees"]
                 for r in rows if r["type"] == "raster"}
        if not crs or not overlap or not temporal:
            result = "INCOMPATIBLE"
        elif (len({tuple(round(v, 10) for v in res) for res in grids.values()}) > 1
              or any(not r["ready"] for r in rows)):
            result = "COMPATIBLE_WITH_PREPROCESSING"
        else:
            result = "COMPATIBLE"
    return dict(status=result, evidence={r["dataset_id"]:dict(
                    ready=r["ready"], reasons=r["blockers"], version=r["version"],
                    provenance=r["checks"]["provenance"], overlap=r["checks"]["overlap"],
                    nodata=r["checks"].get("nodata"), source_nodata=r.get("nodata"))
                    for r in rows},
                missing_or_unverified=missing, crs_match=crs, overlap=overlap,
                rainfall_interval_complete=temporal, resolution_degrees=grids,
                temporal_context="Static elevation (2000 mission), river reference and provisional 2019 AOI. "
                                 "No contemporaneous river observations inferred.",
                strategy="Aggregate at native rainfall support. Preserve fine terrain and river features separately.")


def enrich(data, aoi, jobs, boundary_root):
    posts = data["elevation_posts"]
    posts["nodata_percent"] = None if posts["percent"] is None else 100-posts["percent"]
    posts["nodata"] = None if posts["percent"] is None else posts["total"]-posts["valid"]
    extent = data["actual_srtm_extent"]
    extent["missing_km2"] = None if extent["area_km2"] is None else max(0, aoi.area_km2-extent["area_km2"])
    extent["missing_percent"] = None if extent["percent"] is None else 100-extent["percent"]
    data["aoi"]["area_km2"] = aoi.area_km2
    if aoi.dataset == "geo2019":
        job = jobs[aoi.dataset]
        path = boundary_root/job["path"]
        pins = (Path(__file__).resolve().parents[1]/"data/checksums.sha256").read_text(encoding="utf8").splitlines()
        if [aoi.sha256, "data/raw/"+job["path"]] not in [line.split() for line in pins]:
            raise ValueError("boundary pin missing or inconsistent in checksums.sha256")
        if path.is_symlink() or not path.resolve().is_relative_to(boundary_root.resolve()):
            raise ValueError("unsafe boundary source")
        data["boundary"] = dict(dataset_id="geo2019", category="boundary", name="geoBoundaries PAK ADM2",
            provider="William & Mary geoLab", version=job["version"], path=job["path"], file_exists=True,
            original_filename=path.name, source_url=job["url"], retrieved=None, bytes=path.stat().st_size,
            sha256=aoi.sha256, crs="EPSG:4326", bounds=list(aoi.geometry.bounds), temporal_coverage=2019,
            resolution=None, nodata=None, license="Public Domain per catalog, review underlying source",
            attribution="geoBoundaries / Wikipedia", receipt=None, receipt_exists=False,
            registration="PINNED_MANIFEST", classification="PINNED_SOURCE", validation="VALID",
            quality="WARNING", checks=dict(integrity="PASS", geometry="PASS", provenance="WARNING",
                                            licensing="WARNING", registration="PASS"),
            state="READY_FOR_ANALYSIS", ready=True, scope="provisional local reference only",
            blockers=[], warnings=["Original retrieval timestamp unknown", "2019 provisional geography"])
    for r in data["files"]:
        name = Path(r["path"]).name
        s = r["spatial"] or {}
        r.update(dataset_id=r["kind"]+"/"+name, original_filename=name,
                 method=r.get("method"), temporal_coverage=r.get("temporal_coverage"),
                 terms_acknowledged=r.get("terms_acknowledged"),
                 category={"chirps":"rainfall", "srtm":"elevation", "rivers":"river network"}[r["kind"]],
                 receipt=r["path"]+".download.json" if r["receipt_exists"] else None,
                 crs=s.get("crs"), bounds=s.get("bounds"), resolution=s.get("resolution_degrees"),
                 nodata=s.get("nodata"), reference_url=jobs[r["kind"]]["url"],
                 expected_version=data["profiles"][r["kind"]]["version"])
    data["rainfall"] = rain_series(data)
    for r in data["files"]:
        assess(r, data)
    data["compatibility"] = compatibility(data)
    blockers = {r["dataset_id"]: r["blockers"] for r in data["files"] if r["required"] and not r["ready"]}
    if not data.get("boundary"):
        blockers["geo2019"] = ["Swat boundary not selected"]
    if data["compatibility"]["status"] not in ("COMPATIBLE", "COMPATIBLE_WITH_PREPROCESSING"):
        blockers["alignment"] = [data["compatibility"]["status"]]
    data["readiness"] = dict(ready=not blockers, blockers=blockers,
        scope="Input readiness only. Select and justify a historical interval before modelling.")
    return data
