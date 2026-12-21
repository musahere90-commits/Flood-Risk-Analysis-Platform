"""Manage Swat inputs. Only --fetch contacts providers. Reports never edit originals."""
import argparse
import json
import logging
import os
import sys
from pathlib import Path

from .acquire import DEFAULT, manifest
from .alignment import resolve_aoi
from .intake import download, months, rainfall_name
from .inventory import ERRORS, ROOT, build, publish
from .quality import verified

ACTIONS = ("status", "inventory", "validate", "readiness", "quality", "compatibility",
           "missing", "chirps", "srtm", "rivers", "report", "verify-checksums", "workflow", "verify-workflow")


def documents(data):
    common = dict(aoi=data["aoi"], range=data["range"])
    records = [data["boundary"], *data["files"]]
    quality = {r["dataset_id"]: dict(quality=r["quality"], checks=r["checks"],
                                     issue=r.get("issue"), warnings=r.get("warnings", []))
               for r in records}
    for name, details in (
        ("quality", dict(datasets=quality, elevation=data["elevation_posts"],
                         footprint=data["actual_srtm_extent"], nominal=data["nominal"],
                         duplicate_tiles=data["duplicate_tiles"])),
        ("readiness", dict(**data["readiness"], compatibility=data["compatibility"])),
        ("rainfall", data["rainfall"]),
        ("compatibility", data["compatibility"]),
    ):
        yield name, dict(format=f"flood-risk/data-{name}/v1", **common, **details)


def render(doc):
    name = doc["format"].split("/")[1].removeprefix("data-")
    lines = [f"# {name.title()} report", "",
             f"Swat, provisional 2019 boundary. Rainfall request {doc['range'][0]} to {doc['range'][1]}.", ""]
    if name == "quality":
        lines += ["| Dataset | Quality | Evidence |", "|---|---|---|"]
        for key, r in doc["datasets"].items():
            evidence = ", ".join(f"{k} {v}" for k,v in r["checks"].items())
            notes = r["warnings"] + ([r["issue"]] if r["issue"] else [])
            lines.append(f"| {key} | {r['quality']} | {evidence} {' '.join(notes)} |")
        p, e = doc["elevation"], doc["footprint"]
        lines += ["", f"Nominal elevation coverage **{doc['nominal']}**. Actual footprint **{e['status']}**.",
                  f"Missing footprint (%) {e['missing_percent']} / missing area (km2) {e['missing_km2']}.",
                  f"Valid posts (%) {p['percent']} / NoData (%) {p['nodata_percent']}.",
                  "Unknown measurements do not establish zero coverage."]
        if "by_tile" in p:
            lines.extend(["",f"Duplicate AOI posts excluded at tile edges {p['shared_posts_excluded']}."])
            for t,row in p["by_tile"].items():
                lines.append(f"- {t} has {row['valid']} valid posts of {row['total']} after edge assignment.")
    elif name == "rainfall":
        lines += [f"Scope **{doc['scope']}**. Expected {doc['expected']}, acquired {doc['acquired']}, "
                  f"valid {doc['valid']}. Completeness {doc['completeness_percent']:.2f}%.",
                  "", "| Month | Original present | Validation | Eligible |", "|---|---|---|---|"]
        for e in doc["entries"]:
            lines.append(f"| {e['month']} | {e['acquired']} | {e['validation']} | {e['valid']} |")
        if "spatially_assessed" in doc:
            lines.extend(["", f"AOI samples assessed in {doc['spatially_assessed']} months. "
                          f"Complete spatial coverage in {doc['spatially_complete']} months.",
                          f"Minimum measured spatial coverage (%) {doc['minimum_observed_spatial_percent']}. "
                          f"Complete interval with full spatial evidence {doc['complete_interval']}."])
    else:
        if name == "readiness":
            lines += ["**READY**" if doc["ready"] else "**NOT READY**", "", doc["scope"], ""]
            lines.extend(f"- {k} requires review ({', '.join(v)})" for k,v in doc["blockers"].items())
        c = doc.get("compatibility", doc)
        lines += ["", f"Compatibility **{c['status']}**.", "",
                  f"Verified CRS match {c['crs_match']}. Verified AOI overlap {c['overlap']}.",
                  "Missing or unverified inputs - " + (", ".join(c["missing_or_unverified"]) or "none"),
                  "", c["temporal_context"], "", c["strategy"]]
    return "\n".join(lines).replace(" None", " unknown") + "\n"


def generate(data, project=ROOT):
    for check_only in (True, False):
        publish(data, project, check_only=check_only)
        for name, doc in documents(data):
            publish(doc, project, name=name, render=render, check_only=check_only)


def fetch(args):
    kind = args.action
    job = manifest()[kind]
    aoi = resolve_aoi("swat", raw_root=args.boundary_root)
    if kind == "chirps":
        current = build(args.root,args.start,args.end,"swat",boundary_root=args.boundary_root)
        urls = []
        for entry in current["rainfall"]["entries"]:
            if entry["valid"]:
                logging.info("Already verified %s",entry["month"])
                continue
            if entry["validation"]!="NOT_AVAILABLE" or entry["receipt"]:
                raise ValueError("inspect invalid, duplicate or unregistered month "+entry["month"])
            urls.append(job["url"].rsplit("/",1)[0]+"/"+rainfall_name(entry["month"]))
    elif kind == "rivers":
        if not args.accept_terms:
            raise PermissionError("LICENSE_REVIEW_REQUIRED: review the HydroSHEDS license first")
        urls = [job["url"]]
    else:
        if not args.source:
            raise ValueError("supply --source for each authorized Swat granule")
        urls = args.source
        allowed = {t+".SRTMGL1.hgt.zip" for t in ("N34E072", "N35E072")}
        if len(set(urls)) != len(urls) or any(u.rsplit("/",1)[-1] not in allowed for u in urls):
            raise ValueError("expected distinct original Swat tile URLs")
    for url in urls:
        print(download(kind, url, args.root, aoi, terms=args.accept_terms))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["register"]:
        from .inventory import main as intake_cli
        return intake_cli(argv)
    parser = argparse.ArgumentParser(prog="python -m gis data",description=__doc__,
        epilog="Manual intake: python -m gis data register --help")
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("--root", type=Path, default=Path(os.getenv("FLOOD_RAW", DEFAULT.parent/"raw")))
    parser.add_argument("--boundary-root", type=Path, default=DEFAULT.parent/"raw")
    parser.add_argument("--start", default="2022-08", help="first rainfall month YYYY-MM")
    parser.add_argument("--end", default="2022-08", help="last rainfall month YYYY-MM")
    parser.add_argument("--fetch", action="store_true", help="explicitly acquire the selected product")
    parser.add_argument("--source", action="append", help="unsigned protected NASA granule URL, repeat per tile")
    parser.add_argument("--accept-terms", action="store_true", help="acknowledge HydroSHEDS terms")
    parser.add_argument("--job",help="exclusive workflow name, required for workflow or verify-workflow")
    parser.add_argument("--settings",type=Path,help="Phase 2.4 JSON settings for workflow")
    parser.add_argument("--assessment-config",type=Path,help="Phase 2.5 MCDA configuration")
    parser.add_argument("--month",help="screening month within workflow interval, default final month")
    args = parser.parse_args(argv)
    if args.action in ("workflow","verify-workflow"):
        if not args.job or args.fetch or args.source or args.accept_terms:
            parser.error("offline workflows require --job and take no transfer options")
        if any(p.resolve()!=(ROOT/"data/raw").resolve() for p in (args.root,args.boundary_root)):
            parser.error("analysis uses repository data/raw, unset FLOOD_RAW")
        from .workflow import main as workflow_main
        return workflow_main(args)
    if any((args.job,args.settings,args.assessment_config,args.month)):
        parser.error("workflow flags require workflow or verify-workflow")
    if args.source and (not args.fetch or args.action != "srtm"):
        parser.error("--source is only for srtm --fetch")
    action = args.action
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        months(args.start, args.end)
        if args.fetch:
            if action not in ("chirps","srtm","rivers"):
                parser.error("--fetch requires chirps, srtm or rivers")
            fetch(args)
        data = build(args.root, args.start, args.end, "swat", boundary_root=args.boundary_root)
        rows = [r for r in data["files"] if r["required"]]
        if action in ("report","inventory"):
            generate(data)
            print("Published inventory, quality, rainfall, compatibility and readiness reports.")
        if action in ("validate","verify-checksums"):
            for r in [data["boundary"], *data["files"]]:
                print(r["dataset_id"], r["validation"], r["sha256"] or "no digest", r.get("issue") or "")
            return int(any(not verified(r) for r in data["files"]))
        output = {"status": dict(products=data["availability"], boundary=data["boundary"]["quality"],
                                 ready=data["readiness"]["ready"]),
                  "missing": [r["path"] for r in rows if not r["file_exists"]],
                  "chirps": data["rainfall"],
                  "srtm": dict(tiles=data["required_tiles"], missing=data["missing_or_invalid_tiles"],
                               duplicates=data["duplicate_tiles"], nominal=data["nominal"],
                               footprint=data["actual_srtm_extent"], posts=data["elevation_posts"]),
                  "rivers": next(r for r in rows if r["kind"]=="rivers")}
        output.update(dict(documents(data)))
        print(json.dumps(output.get(action, output["status"]), indent=2, allow_nan=False))
        if action == "readiness":
            return int(not data["readiness"]["ready"])
        if action in ("chirps","srtm","rivers"):
            return int(data["availability"][action] != "VALID")
        return int(any(r["validation"] == "INVALID" for r in data["files"]))
    except FileNotFoundError:
        print("NOT_AVAILABLE - check boundary, input or report paths")
    except (PermissionError, ConnectionError, FileExistsError) as exc:
        print(str(exc))
    except ERRORS + (ImportError,) as exc:
        print("CHECK FAILED", type(exc).__name__, str(exc))
    return 2
