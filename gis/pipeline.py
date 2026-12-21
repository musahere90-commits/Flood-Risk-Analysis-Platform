"""Phase 2.1: validate a bounded asset, generate provenance, optionally load PostGIS."""
import argparse
import hashlib
import json
import os
import logging
import re
from datetime import date, datetime, timezone
from pathlib import Path
from zipfile import ZipFile

import geopandas as gpd
import pandas as pd
from shapely.geometry import MultiLineString, MultiPolygon, box

from . import events, raster, vector
from .acquire import DEFAULT, acquire, digest, manifest

ROOT = DEFAULT.parents[1]
NOTES = ROOT / "data/interim/kp-citations-v2.csv"
WINDOW = (71.1, 34.1, 71.9, 34.9)
SWAT = "23200576B1823729187559"
PROVIDERS = {"chirps": "UCSB Climate Hazards Center", "srtm": "NASA JPL / LP DAAC",
             "geo2019": "geoBoundaries", "rivers": "HydroSHEDS / WWF"}


def batch(kind, provider, url, version, path, sha, received, rows, parameters, crs=None):
    timestamp = datetime.fromisoformat(received.replace("Z", "+00:00"))
    if timestamp.tzinfo is None:
        raise ValueError("receipt must include timezone")
    return {
        "source": dict(name=kind, organization=provider, source_url=url,
                       rights="Local analysis only pending review. See docs/data-source-register.md"),
        "asset": dict(version=version, sha256=sha, asset_uri=path.name, acquired_at=timestamp,
                      source_crs=crs, metadata={"scope": parameters["scope"]}),
        "parameters": parameters, "rows": rows,
    }


def reviewed_notes(path: Path, *, allow_unknown=False):
    """Share source checks with analysis while retaining strict ingestion defaults."""
    receipt = json.loads(path.with_suffix(".json").read_text(encoding="utf8"))
    sha = digest(path)
    if sha != receipt["sha256"]:
        raise ValueError("inventory checksum mismatch")
    roster = events.district_names(ROOT / "docs/phase-1-pbs-2023-district-reference.md")
    notes, issues = events.review(pd.read_csv(path, dtype=str, keep_default_na=False), roster)
    if allow_unknown:
        issues["missing"] = notes.index[notes[["record_id","source","source_url","description"]]
                                        .isna().any(axis=1)].tolist()
        issues["district"] = [i for i in issues["district"] if pd.notna(notes.at[i,"district"])]
    if notes.empty or any(issues.values()):
        raise ValueError(f"failed report checks: {issues}")
    for key in ("confidence", "limitations", "flood_type"):
        if notes[key].str.strip().eq("").any():
            raise ValueError(f"missing {key}")
    if not notes.confidence.isin(["high", "moderate", "low"]).all():
        raise ValueError("unknown confidence")
    if notes.source_url.str.contains(r"@|(?i:token|signature|password|api_key)=").any():
        raise ValueError("use only public citation URLs")
    return notes, receipt, sha


def observations(path: Path):
    """Group by original publication. Cross-source matches are review leads only."""
    notes, receipt, sha = reviewed_notes(path)
    groups = notes.groupby([notes.district.str.upper(), "event_date"]).record_id.agg(list)
    candidates = [records for records in groups if len(records) > 1]
    batches = []
    for url, frame in notes.groupby("source_url"):
        if frame.source.nunique() != 1 or frame.published.nunique(dropna=False) != 1:
            raise ValueError("inconsistent publication identity")
        rows = []
        for row in frame.itertuples():
            geom = None
            if pd.notna(row.longitude):
                geom = f"SRID=4326;POINT({float(row.longitude)} {float(row.latitude)})"
            rows.append(dict(report_key=row.record_id, source_locator=url,
                             event_year=int(row.event_date[:4]),
                             event_date=date.fromisoformat(row.event_date) if row.precision == "day" else None,
                             reported_location=", ".join(filter(None, [row.district, row.location])),
                             flood_type=row.flood_type, description=row.description, geom=geom,
                             affected=int(float(row.affected)) if pd.notna(row.affected) else None,
                             impacts={"review": {"confidence": row.confidence,
                                                 "limitations": row.limitations},
                                      "district": row.district, "location": row.location}))
        item = batch("events", frame.source.iloc[0], url, receipt["version"], path, sha,
                     receipt["retrieved"], rows, {"scope": "local citation inventory, not source bytes"})
        published = frame.published.iloc[0]
        if pd.notna(published):
            item["asset"]["published"] = date.fromisoformat(published)
        batches.append(item)
    return batches, dict(sha256=sha, reports=len(notes), sources=len(batches),
                         by_district=notes.district.value_counts().to_dict(),
                         candidate_overlaps=candidates, missing_pairs=int(notes.latitude.isna().sum()),
                         missing_affected=int(notes.affected.isna().sum()),
                         missing_publication=int(notes.published.isna().sum()))


def boundaries(root):
    path = acquire(manifest()["geo2019"], root)
    frame = gpd.read_file(path)
    qa = vector.audit(frame, "shapeID", {"Polygon", "MultiPolygon"})
    if not qa["crs_match"] or any(qa["issues"].values()) or not qa.get("edge_coverage_valid"):
        raise ValueError(f"boundary audit failed: {qa}")
    return path, frame, qa


def reaches(frame, areas):
    """One explicit development polygon, never a province-wide approximation."""
    swat = areas.loc[(areas.shapeID == SWAT) & (areas.shapeName == "Swat")]
    if len(swat) != 1:
        raise ValueError("provisional Swat feature missing or ambiguous")
    hits = vector.subset_rivers(frame, tuple(swat.total_bounds))
    hits = hits.loc[hits.intersects(swat.geometry.iloc[0])]
    if hits.empty or hits.HYRIV_ID.isna().any():
        raise ValueError("no identifiable intersecting reaches")
    if ("NEXT_DOWN" not in hits or hits.NEXT_DOWN.isna().any()
            or (hits.ORD_STRA % 1 != 0).any()):
        raise ValueError("check downstream links and stream order")
    rows = []
    for row in hits.itertuples():
        geom = row.geometry
        if geom.geom_type == "LineString":
            geom = MultiLineString([geom])
        rows.append(dict(reach_code=str(row.HYRIV_ID), downstream_code=str(row.NEXT_DOWN),
                         strahler=int(row.ORD_STRA), upstream_km2=float(row.UPLAND_SKM),
                         length_km=float(row.LENGTH_KM), geom="SRID=4326;" + geom.wkt))
    return rows


def prepare(kind, root, accept_terms=False):
    job = manifest()[kind]
    if kind == "rivers" and not accept_terms:
        raise PermissionError("read the HydroSHEDS license before enabling local use")
    parameters = {"scope": job["version"]}
    if kind == "geo2019":
        path, frame, qa = boundaries(root)
        parameters["scope"] = "2019 national development polygons. Timestamp is local intake only."
        rows = []
        for row in frame.itertuples():
            geom = row.geometry
            if geom.geom_type == "Polygon":
                geom = MultiPolygon([geom])
            rows.append(dict(source_code=row.shapeID, name=row.shapeName, reference_year=2019,
                             provisional=True, geom="SRID=4326;" + geom.wkt))
        received = datetime.now(timezone.utc).isoformat()
    else:
        path = acquire(job, root, terms=accept_terms)
        receipt = json.loads(path.with_name(path.name + ".download.json").read_text(encoding="utf8"))
        from .intake import check_receipt
        check_receipt(kind, path, receipt)
        if (receipt.get("state") != "REGISTERED" or receipt.get("validation") != "VALID"
                or receipt.get("classification") != "PROVIDER_DECLARED"):
            raise ValueError("full environmental intake required before processing")
        received = receipt["retrieved"]
        if kind == "rivers":
            base, areas, _ = boundaries(root)
            parameters.update(boundary_sha256=digest(base), feature=SWAT)
            network = gpd.read_file(path)
            rows = reaches(network, areas)
            qa = {"inspected": len(network), "intersections": len(rows), "crs": str(network.crs),
                  "scope": "whole reaches intersecting provisional 2019 Swat"}
        elif kind == "chirps":
            parameters.update(window=WINDOW)
            rows = []
            qa = raster.inspect(path, kind, "mm", WINDOW, cells=rows)
            if (qa["shape"] != (2400, 7200) or qa["driver"] != "GTiff"
                    or any(abs(x - y) > 1e-5 for x, y in zip(qa["bounds"], (-180, -60, 180, 60)))):
                raise ValueError("unexpected global CHIRPS v3 grid")
            for cell in rows:
                cell.update(period_start=date(2022, 8, 1), cadence="month")
        elif kind == "srtm":
            job["url"] = receipt["granule_url"]
            parameters.update(window=WINDOW)
            with ZipFile(path) as archive:
                if archive.namelist().count("N34E071.hgt") != 1:
                    raise ValueError("expected NASA tile N34E071.hgt")
            qa = raster.inspect(f"/vsizip/{path.resolve().as_posix()}/N34E071.hgt",
                                kind, "m", WINDOW, derive=True)
            if (qa["shape"] != (3601, 3601) or qa["dtype"] != "int16"
                    or qa["nodata"] not in {"-32768.0", "-32768"}):
                raise ValueError("unexpected SRTMGL1 layout or nodata")
            rows = [dict(tile_id="N34E071", vertical_datum="EGM96", step_degrees=1 / 3600,
                         nodata=-32768, geom="SRID=4326;" + box(*qa["bounds"]).wkt)]
        else:
            raise ValueError("unsupported product")
    checksum = digest(path)
    expected = job["sha256"] if kind == "geo2019" else receipt["sha256"]
    if checksum != expected:
        raise ValueError("input changed during processing")
    qa.update(sha256=checksum, input=path.name, intake=received)
    return [batch(kind, PROVIDERS[kind], job["url"], job["version"], path,
                  qa["sha256"], received, rows, parameters, qa["crs"])], qa


def execute(kind, run, root, *, notes=NOTES, database=False, accept_terms=False):
    if not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,79}", run):
        raise ValueError("provide a simple new run name")
    folder = ROOT / "data/processed" / run
    folder.mkdir(parents=True, exist_ok=False)
    code = hashlib.sha256()
    for directory in (ROOT / "gis", ROOT / "backend/app/database"):
        for file in sorted(directory.glob("*.py")):
            code.update(file.read_bytes())
    report = dict(kind=kind, started=datetime.now(timezone.utc).isoformat(),
                  revision=code.hexdigest(), database="not requested" if not database else "pending")
    try:
        batches, qa = observations(notes) if kind == "events" else prepare(kind, root, accept_terms)
        report.update(qa=qa, rows=sum(len(b["rows"]) for b in batches),
                      sources=[b["source"]["source_url"] for b in batches],
                      parameters=batches[0]["parameters"])
        json.dumps(report, allow_nan=False)
        report["status"] = "validated locally"
        if database:
            from backend.app.database.ingest import ingest
            report["database"] = ingest(kind, batches, report["revision"], qa)
            report["status"] = "database transaction committed"
    except Exception as exc:
        report.update(status="failed", error_type=type(exc).__name__)
        raise
    finally:
        report["finished"] = datetime.now(timezone.utc).isoformat()
        with (folder / "integration.json").open("x", encoding="utf8") as stream:
            json.dump(report, stream, indent=2, allow_nan=False)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["events", "geo2019", "chirps", "srtm", "rivers"])
    parser.add_argument("--run", required=True)
    parser.add_argument("--notes", type=Path, default=NOTES)
    parser.add_argument("--database", action="store_true")
    parser.add_argument("--accept-terms", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=os.getenv("FLOOD_LOG", "INFO"))
    print(json.dumps(execute(args.kind, args.run, Path(os.getenv("FLOOD_RAW", "data/raw")),
                             notes=args.notes, database=args.database,
                             accept_terms=args.accept_terms), indent=2))
