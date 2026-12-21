"""Run with python -m gis from the repository root."""
import argparse
import json
import logging
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from .acquire import DEFAULT, acquire, digest, manifest, register_tile


def main():
    if sys.argv[1:2] == ["assessment"]:
        try:
            from .assessment.cli import main as assess
        except ImportError as exc:
            raise SystemExit(f"BLOCKED: missing GIS dependency {exc.name}") from None
        raise SystemExit(assess(sys.argv[2:]))
    if sys.argv[1:2] == ["analysis"]:
        try:
            from .analysis.pipeline import main as analysis_main
        except ImportError as exc:
            raise SystemExit(f"BLOCKED: missing GIS dependency {exc.name}") from None
        raise SystemExit(analysis_main(sys.argv[2:]))
    if sys.argv[1:2] == ["data"]:
        try:
            from .data import main as data_main
        except ImportError as exc:
            raise SystemExit(f"UNVERIFIED: missing dependency {exc.name}") from None
        raise SystemExit(data_main(sys.argv[2:]))
    if sys.argv[1:2] == ["intake"]:
        try:
            from .inventory import main as inventory_main
        except ImportError as exc:
            raise SystemExit(f"UNVERIFIED: missing GIS dependency {exc.name}") from None
        return inventory_main(["register", *sys.argv[2:]])
    parser = argparse.ArgumentParser(description=__doc__, epilog="Assessment: python -m gis assessment --help. Analysis: python -m gis analysis --help. Management: python -m gis data --help. Full validation: python -m gis intake --help")
    sub = parser.add_subparsers(dest="action", required=True)
    manual = sub.add_parser("register", help="legacy structural check only, use intake for registration")
    manual.add_argument("kind", choices=["chirps", "srtm", "rivers"])
    manual.add_argument("--file", required=True, type=Path)
    manual.add_argument("--source", required=True, help="original unsigned HTTPS file URL")
    manual.add_argument("--retrieved", required=True, help="actual ISO acquisition time with offset")
    manual.add_argument("--sha256", help="optional expected SHA-256")
    manual.add_argument("--root", type=Path, default=Path(os.getenv("FLOOD_RAW", "data/raw")))
    manual.add_argument("--accept-terms", action="store_true", help="acknowledge HydroSHEDS terms")
    tile = sub.add_parser("register-tile")
    tile.add_argument("--retrieved", required=True)
    tile.add_argument("--source", required=True)
    tile.add_argument("--sha256", required=True)
    fetch = sub.add_parser("fetch")
    fetch.add_argument("name")
    fetch.add_argument("--manifest", type=Path, default=DEFAULT)
    fetch.add_argument("--root", type=Path, default=Path(os.getenv("FLOOD_RAW", "data/raw")))
    fetch.add_argument("--accept-terms", action="store_true")
    for kind in ("vector", "events", "raster", "rivers", "rain-series"):
        cmd = sub.add_parser(kind)
        cmd.add_argument("path", type=Path)
        cmd.add_argument("--run", help="new local run folder under data/processed")
        if kind in ("rivers", "raster"):
            cmd.add_argument("--bounds", nargs=4, type=float, required=True)
        if kind == "vector":
            cmd.add_argument("--key", required=True)
        if kind == "rivers":
            cmd.add_argument("--export", help="unused local GeoPackage filename")
        if kind == "raster":
            cmd.add_argument("--product", choices=["srtm", "chirps"], required=True)
            cmd.add_argument("--unit", choices=["m", "mm"], required=True)
        if kind == "rain-series":
            cmd.add_argument("--frequency", choices=["D", "MS"], required=True)
    args = parser.parse_args()
    logging.basicConfig(level=os.getenv("FLOOD_LOG", "INFO"))
    if args.action == "register":
        from .registry import register
        try:
            receipt = register(args.kind, args.file, args.root, source=args.source,
                               retrieved=args.retrieved, checksum=args.sha256,
                               terms=args.accept_terms)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        print(receipt, json.loads(receipt.read_text(encoding="utf8"))["sha256"])
        return
    if args.action == "register-tile":
        print(register_tile(Path(os.getenv("FLOOD_RAW", "data/raw")), args.retrieved,
                            args.source, args.sha256))
        return
    if args.action == "fetch":
        job = manifest(args.manifest)[args.name]
        path = acquire(job, args.root, terms=args.accept_terms)
        print(path, digest(path))
        return

    import pandas as pd
    from . import events, raster, vector

    path = args.path
    if args.run and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", args.run):
        parser.error("use a simple new run name")
    sha = digest(path)
    failed = False
    if args.action in ("vector", "rivers"):
        import geopandas as gpd
        frame = gpd.read_file(path)
        if args.action == "vector":
            result = vector.audit(frame, args.key, {"Polygon", "MultiPolygon"})
            failed = (not result["crs_match"] or any(result["issues"].values())
                      or result.get("edge_coverage_valid") is False)
        else:
            output = None
            if args.export:
                if Path(args.export).name != args.export:
                    raise ValueError("provide a filename only")
                output = Path("data/processed") / args.export
            reach = vector.subset_rivers(frame, tuple(args.bounds), output)
            result = {"total": len(frame), "selected": len(reach), "bounds": args.bounds,
                      "output": str(output) if output else None}
    elif args.action == "events":
        roster = events.district_names(DEFAULT.parents[1] / "docs/phase-1-pbs-2023-district-reference.md")
        frame = pd.read_csv(path, dtype="string", keep_default_na=False)
        cleaned, issues = events.review(frame, roster)
        failed = any(issues.values())
        result = {"reports": len(frame), "issues": issues, "missing": cleaned.isna().sum().to_dict()}
    elif args.action == "rain-series":
        frame = pd.read_csv(path, dtype={"date": str})
        summary = raster.rain_series(frame.set_index("date")["mm"], args.frequency)
        result = json.loads(summary.to_json(date_format="iso", orient="index"))
    else:
        result = raster.inspect(path, args.product, args.unit, args.bounds, args.product == "srtm")
    report = json.dumps({"file": str(path), "sha256": sha, "result": result,
                         "executed_utc": datetime.now(timezone.utc).isoformat(),
                         "command": sys.argv[1:], "qa_failed": failed},
                        indent=2, allow_nan=False)
    if args.run:
        folder = Path("data/processed") / args.run
        folder.mkdir(parents=True, exist_ok=False)
        with (folder / "report.json").open("x", encoding="utf8") as stream:
            stream.write(report)
        if not failed and args.action == "events":
            cleaned.to_csv(folder / "reviewed.csv", mode="x", index=False)
        if args.action == "rain-series":
            summary.to_csv(folder / "monthly.csv", mode="x", index_label="month")
    print(report)
    if failed:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
