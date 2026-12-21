"""Offline inventory, validated manual intake and optional direct HTTPS downloads."""
import argparse
import json
import os
import re
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

from requests import RequestException

from .acquire import DEFAULT, digest, manifest
try:
    from pyproj.exceptions import CRSError
    from shapely.errors import GEOSException
    from .alignment import CONFIG, _unique, resolve_aoi
    from .coverage import configured_coverage
    from .environment import extent_coverage, elevation_posts
    from .intake import check_receipt, download, inspect_original, intake, months, rainfall_name
except ImportError as exc:
    if __name__ == "__main__":
        raise SystemExit(f"UNVERIFIED: missing GIS dependency {exc.name}, see requirements.txt") from None
    raise
from .registry import CREDITS

ROOT = DEFAULT.parents[1]
FORMAT = "flood-risk/data-inventory/v1"
NAMES = {"chirps": "CHIRPS v3 monthly", "rivers": "HydroRIVERS Asia", "srtm": "NASA SRTMGL1"}
ERRORS = (ValueError, OSError, BadZipFile, KeyError, TypeError, RuntimeError, GEOSException, CRSError)


def inspect_entry(root, aoi, kind, relative, required, export=None):
    path = root/relative
    receipt = path.with_name(path.name+".download.json")
    provider, credit, license_name, terms = CREDITS[kind]
    row = dict(kind=kind, name=NAMES[kind], required=required, path=relative.as_posix(),
               provider=provider, attribution=credit, license=license_name, terms_url=terms,
               type="vector" if kind == "rivers" else "raster", source_url=None,
               version=None, retrieved=None, sha256=None, bytes=None, spatial=None,
               file_exists=path.is_file(), receipt_exists=receipt.is_file(),
               classification="UNKNOWN" if path.is_file() else "ABSENT",
               registration="NOT_REGISTERED", validation="NOT_AVAILABLE", issue=None)
    try:
        if (not path.resolve().is_relative_to(root) or path.is_symlink() or receipt.is_symlink()
                or (receipt.exists() and (not receipt.is_file() or receipt.stat().st_size > 65536))):
            raise ValueError("unsafe link or oversized receipt")
        if not path.is_file():
            if receipt.exists():
                row.update(registration="ORPHAN_RECEIPT", issue="missing original")
            return row
        row["bytes"] = path.stat().st_size
        if not 0 < row["bytes"] <= manifest()[kind]["limit"]:
            raise ValueError("invalid file size")
        row["sha256"] = digest(path)
        if not receipt.exists():
            row.update(validation="INCOMPLETE", issue="registration receipt required")
            return row
        row["registration"] = "RECEIPT_PRESENT"
        record = json.loads(receipt.read_text(encoding="utf8"), object_pairs_hook=_unique)
        job = check_receipt(kind, path, record)
        row["classification"] = record["classification"]
        row["terms_acknowledged"] = record.get("terms_acknowledged")
        row.update(version=job["version"], retrieved=record["retrieved"],
                   source_url=job.get("granule_url", job["url"]),
                   method=record.get("method", "legacy fetch"), receipt_sha256=digest(receipt),
                   supplied_sha256=record.get("expected_sha256"),
                   temporal_coverage=job["version"][-7:] if kind == "chirps" else None)
        row["checksum_match"] = row["sha256"] == record["sha256"]
        if not row["checksum_match"]:
            raise ValueError("registered SHA-256 mismatch")
        _, spatial = inspect_original(kind, path, job, record["sha256"], aoi)
        if record.get("state") == "ACQUIRED" and record.get("validation") == "UNVERIFIED":
            row.update(validation="INCOMPLETE", issue="structural receipt only, repeat full intake in a fresh root")
            return row
        if (record.get("validation") != "VALID" or record.get("state") != "REGISTERED"
                or any(record.get(k) != spatial[k] for k in ("crs", "bounds"))):
            raise ValueError("receipt validation or spatial metadata mismatch")
        if export is not None:
            if record["classification"] == "SYNTHETIC":
                raise ValueError("synthetic source excluded from export")
            _, spatial = inspect_original(kind, path, job, record["sha256"], aoi, export)
        if record["classification"] == "SYNTHETIC":
            row.update(validation="UNVERIFIED", issue="synthetic fixture excluded")
            return row
        row.update(spatial=spatial, validation="VALID", registration="REGISTERED",
                   classification=record["classification"], registered_at=record["registered_at"])
    except (ImportError, TimeoutError) as exc:
        row.update(validation="UNVERIFIED", issue=str(exc))
    except ERRORS as exc:
        row.update(validation="INVALID", issue=str(exc).replace(str(root), "<raw>"))
    return row


def build(root: Path, start: str, end: str, key=None, config=CONFIG, boundary_root=None) -> dict:
    selection = configured_coverage(key, config_path=config, raw_root=boundary_root)
    aoi = selection.aoi
    dates = months(start, end)
    tiles = [t.tile_id for t in selection.tiles if t.coverage.status in ("PARTIAL", "COMPLETE")]
    jobs = manifest()
    wanted = {"chirps": {rainfall_name(m) for m in dates},
              "srtm": {t+".SRTMGL1.hgt.zip" for t in tiles},
              "rivers": {Path(jobs["rivers"]["path"]).name}}
    root = root.resolve()
    rows = []
    for kind, names in wanted.items():
        folder = Path(jobs[kind]["path"]).parent
        if not (root/folder).resolve().is_relative_to(root):
            raise ValueError("raw folder escapes root")
        found = {p.name.removesuffix(".download.json") for p in (root/folder).glob("*")
                 if p.name.lower().endswith((".zip", ".tif", ".tiff", ".download.json"))}
        for name in sorted(names | found):
            rows.append(inspect_entry(root, aoi, kind, folder/name, name in names))
    tile_paths = {}
    for row in rows:
        if row["kind"] == "srtm" and row["file_exists"]:
            match = re.match(r"([NS][0-9]{2}[EW][0-9]{3})\b", Path(row["path"]).name, re.I)
            if match:
                tile_paths.setdefault(match[1].upper(), []).append(row)
    duplicate_tiles = sorted(t for t, group in tile_paths.items() if len(group) > 1)
    for tile in duplicate_tiles:
        for row in tile_paths[tile]:
            row.update(validation="INVALID", registration="NOT_REGISTERED", issue="duplicate elevation tile")
    month_paths = {}
    for row in rows:
        if row["kind"] == "chirps" and row["file_exists"]:
            match = re.match(r"chirps-v3\.0\.([0-9]{4})\.(0[1-9]|1[0-2])\b", Path(row["path"]).name, re.I)
            if match:
                month_paths.setdefault("-".join(match.groups()), []).append(row)
    duplicates = sorted(m for m, group in month_paths.items() if len(group) > 1)
    for month in duplicates:
        for row in month_paths[month]:
            row.update(validation="INVALID", registration="NOT_REGISTERED", issue="duplicate rainfall month")
    by_hash = {}
    for row in rows:
        if row["registration"] == "REGISTERED":
            by_hash.setdefault(row["sha256"], []).append(row)
    for group in by_hash.values():
        if len(group) > 1:
            for row in group:
                row.update(validation="INVALID", registration="NOT_REGISTERED", issue="duplicate registered bytes")
    valid = [r for r in rows if r["validation"] == "VALID" and r["classification"] != "SYNTHETIC"]
    counts = dict(valid=0, total=0, percent=None, by_tile={}, shared_posts_excluded=None)
    elevation = [r for r in valid if r["kind"] == "srtm" and r["required"]]
    pixel_status = "UNVERIFIED"
    present_tiles = {Path(r["path"]).name[:7] for r in elevation}
    for row in elevation:
        tile = Path(row["path"]).name[:7]
        evidence = counts["by_tile"][tile] = {}
        n, total = elevation_posts(root/row["path"], aoi, present_tiles, evidence)
        counts["valid"] += n
        counts["total"] += total
    if elevation:
        counts["shared_posts_excluded"] = sum(t["shared_posts_excluded"] for t in counts["by_tile"].values())
    if tiles and len(elevation) == len(tiles) and selection.combined.status == "COMPLETE":
        if counts["total"]:
            counts["percent"] = 100 * counts["valid"] / counts["total"]
            pixel_status = ("COMPLETE" if counts["valid"] == counts["total"] else
                            "PARTIAL" if counts["valid"] else "NONE")
    present = {Path(r["path"]).name for r in valid}
    actual = extent_coverage(aoi, [r["spatial"]["bounds"] for r in valid if r["kind"] == "srtm"])
    from .quality import enrich
    result = dict(format=FORMAT, duplicate_tiles=duplicate_tiles, aoi=dict(key=aoi.key, name=aoi.name, feature=aoi.feature_id,
                                       provisional=aoi.provisional, year=aoi.reference_year,
                                       sha256=aoi.sha256, bounds=aoi.geometry.bounds),
                range=[start, end], required_tiles=tiles, nominal=selection.combined.status,
                missing_or_invalid_months=[m for m in dates if rainfall_name(m) not in present],
                missing_or_invalid_tiles=[t for t in tiles if t+".SRTMGL1.hgt.zip" not in present],
                actual_srtm_extent=actual, valid_elevation_pixel_coverage=pixel_status,
                elevation_posts=counts, duplicate_months=duplicates,
                rainfall_scope="single-month demonstration" if start == end else "requested interval only",
                limitations=["Transfers require direct HTTPS access. See the download manifest for prior failures.",
                             "A complete requested interval does not establish full historical coverage.",
                             "NASA downloads require authorized access. HydroRIVERS requires terms review.",
                             "Provider declarations and local digests do not independently authenticate origin."]
                            + (["CHIRPS automatic transfer disabled pending URL verification."]
                               if jobs["chirps"]["mode"] == "manual" else []),
                availability={k: "VALID" if wanted[k] and wanted[k] <= present else
                              "INCOMPLETE" if wanted[k] & present else "UNVERIFIED" for k in wanted},
                profiles={k: dict(version="3.0 monthly" if k == "chirps" else jobs[k]["version"],
                                  reference_url=jobs[k]["url"], provider=CREDITS[k][0],
                                  license=CREDITS[k][2]) for k in wanted}, files=rows)
    return enrich(result, aoi, jobs, boundary_root or Path(os.getenv("FLOOD_RAW", DEFAULT.parent/"raw")))


def markdown(data: dict) -> str:
    aoi = data["aoi"]
    lines = ["# Environmental data inventory", "", f"<!-- {FORMAT} -->", "",
             f"AOI **{aoi['name']}** · {aoi['key']} · provisional {aoi['provisional']} · "
             f"reference year {aoi['year']} · bounds {list(aoi['bounds'])}.",
             "", "Coordinates are WGS84 longitude and latitude in degrees. Bounds run west, south, east, north.",
             "", f"Requested CHIRPS months from {data['range'][0]} through {data['range'][1]}.",
             "", "## Product availability", ""]
    if "boundary" in data:
        b = data["boundary"]
        lines.extend([f"- [{b['name']}]({b['source_url']}) - {b['version']} - {b['provider']} - {b['license']}",
                      f"  - {b['path']} - {b['bytes']} bytes - {b['crs']} - {b['validation']} - {b['registration']}",
                      f"  - SHA-256 `{b['sha256']}` - {b['quality']} - {b['scope']}. Acquisition time unknown.",
                      "  - Existing pinned source. No download receipt."])
    for k, p in data["profiles"].items():
        lines.append(f"- [{NAMES[k]}]({p['reference_url']}) · {p['version']} · {p['provider']} · "
                     f"{p['license']} · **{data['availability'][k]}**")
    actual = data["actual_srtm_extent"]
    lines += ["", "Links identify manifest references. Only an individual receipt establishes a recorded acquisition.",
              "", "Missing or invalid months · " + (", ".join(data["missing_or_invalid_months"]) or "none"),
              "", "Missing or invalid tiles · " + (", ".join(data["missing_or_invalid_tiles"]) or "none"),
              "", f"Configured nominal SRTM coverage **{data['nominal']}**. "
              f"Decoded raster extent **{actual['status']}**"
              + (f" ({actual['percent']}%, {actual['area_km2']} km²)." if actual["percent"] is not None else "."),
              *([] if "elevation_posts" in data else
                ["Valid elevation-pixel coverage remains **UNVERIFIED**. Grid envelopes can contain voids."]),
              "", "## Local evidence", "",
              "Paths are relative to the raw root. Missing rows show expected destinations. "
              "VALID requires a matching receipt and product checks. Local hashes alone cannot authenticate a publisher."]
    if "elevation_posts" in data:
        posts = data["elevation_posts"]
        lines += ["", f"Rainfall scope - {data['rainfall_scope']}.",
                  "", "Duplicate months - " + (", ".join(data["duplicate_months"]) or "none"),
                  "", f"Valid elevation posts - **{data['valid_elevation_pixel_coverage']}**"
                  + (f" ({posts['valid']} of {posts['total']}, {posts['percent']:.4f}%)."
                     if posts["percent"] is not None else " (no complete sample count)."),
                  "", *data["limitations"], "",
                  "| Original | File | Receipt | Validation | Registration | Classification |",
                  "|---|---|---|---|---|---|"]
        for r in data["files"]:
            lines.append(f"| {Path(r['path']).name} | {'Yes' if r['file_exists'] else 'No'} | "
                         f"{'Yes' if r['receipt_exists'] else 'No'} | {r['validation']} | "
                         f"{r['registration']} | {r['classification']} |")
    for r in data["files"]:
        lines += ["", f"### {r['name']} · {r['type']} · {r['validation']}", "",
                  f"- Path `{r['path']}` · {r['registration']} · required {r['required']}",
                  f"- {r['attribution']} · [terms]({r['terms_url']})"]
        if "quality" in r:
            lines.append(f"- Quality {r['quality']} / {r['state']} / ready {r['ready']} / "
                         f"requirements {', '.join(r['blockers']) or 'none'}")
        if r["sha256"]:
            lines.append(f"- SHA-256 `{r['sha256']}` · {r['bytes']} bytes")
        if r["source_url"]:
            lines.append(f"- [Source]({r['source_url']}) · {r['version']} · retrieved {r['retrieved']}")
        if r["issue"]:
            lines.append(f"- Check failed · {r['issue']}")
        if r["spatial"]:
            s = r["spatial"]
            lines.append(f"- {s['crs']} · bounds {s['bounds']}")
            if r["kind"] == "rivers":
                lines.append(f"- {s['intersecting_reaches']} of {s['features']} reaches intersect. "
                             f"Fields {', '.join(s['attributes'])}.")
            else:
                lines.append(f"- Resolution {s['resolution_degrees']}° · nodata {s['nodata']} · "
                             f"{s['dtype']} · extent {s['footprint']['status']}")
    return "\n".join(lines) + "\n\nSee [acquisition and regeneration instructions](phase-2-3.md).\n"


def publish(data: dict, project=ROOT, *, name="inventory", render=markdown, check_only=False) -> None:
    js = project/f"reports/data-{name}/{name}.json"
    md = project/f"docs/data-{name}-report.md"
    for path in (js, md):
        if path.resolve() != project.resolve()/path.relative_to(project) or path.is_symlink():
            raise ValueError("unsafe report path")
        path.parent.mkdir(parents=True, exist_ok=True)
    if js.exists() or md.exists():
        old = json.loads(js.read_text(encoding="utf8"))
        if (old.get("format") != data["format"] or md.read_text(encoding="utf8") != render(old)
                or js.read_text(encoding="utf8") != json.dumps(old, indent=2, allow_nan=False)+"\n"):
            raise FileExistsError("preserve unrelated or edited reports")
    if check_only:
        return
    with TemporaryDirectory(dir=project) as tmp:
        for path, value in [(js, json.dumps(data, indent=2, allow_nan=False)+"\n"), (md, render(data))]:
            scratch = Path(tmp)/path.name
            scratch.write_text(value, encoding="utf8", newline="\n")
            scratch.replace(path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(os.getenv("FLOOD_RAW", DEFAULT.parent/"raw")))
    parser.add_argument("--aoi")
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--boundary-root", type=Path)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("report", "fetch-months"):
        cmd = sub.add_parser(action)
        cmd.add_argument("--start", required=True)
        cmd.add_argument("--end", required=True)
    for action in ("register", "fetch"):
        cmd = sub.add_parser(action)
        cmd.add_argument("kind", choices=CREDITS)
        cmd.add_argument("--source", "--source-url", required=True)
        cmd.add_argument("--sha256")
        cmd.add_argument("--accept-terms", action="store_true")
        if action == "register":
            cmd.add_argument("--file", type=Path, required=True)
            cmd.add_argument("--retrieved", required=True)
    cmd = sub.add_parser("extract")
    cmd.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        if args.action == "report":
            data = build(args.root, args.start, args.end, args.aoi, args.config, args.boundary_root)
            publish(data)
            print(data["availability"])
            if any(r["validation"] == "INVALID" for r in data["files"]):
                raise SystemExit(1)
            return
        aoi = resolve_aoi(args.aoi, config_path=args.config, raw_root=args.boundary_root)
        if args.action == "fetch-months":
            prefix = manifest()["chirps"]["url"].rsplit("/", 1)[0]
            for date in months(args.start, args.end):
                print(download("chirps", prefix+"/"+rainfall_name(date), args.root, aoi))
        elif args.action == "fetch":
            print(download(args.kind, args.source, args.root, aoi,
                           terms=args.accept_terms, checksum=args.sha256))
        elif args.action == "register":
            print(intake(args.kind, args.file, args.root, aoi, source=args.source,
                         retrieved=args.retrieved, checksum=args.sha256, terms=args.accept_terms))
        else:
            if args.output.resolve().is_relative_to(args.root.resolve()):
                raise ValueError("keep extracts outside raw storage")
            result = inspect_entry(args.root.resolve(), aoi, "rivers", Path(manifest()["rivers"]["path"]),
                                   True, args.output)
            if result["validation"] != "VALID":
                raise ValueError(result["issue"] or result["validation"])
            print(result["spatial"]["intersecting_reaches"])
    except ERRORS + (ImportError, RequestException) as exc:
        if isinstance(exc, RequestException):
            parser.error("DOWNLOAD_FAILED, check provider access")
        status = "UNVERIFIED" if isinstance(exc, (ImportError, TimeoutError)) else "INVALID"
        if isinstance(exc, (PermissionError, ConnectionError, FileExistsError, FileNotFoundError)):
            parser.error(str(exc))
        parser.error(f"{status}: {exc}")


if __name__ == "__main__":
    main()
