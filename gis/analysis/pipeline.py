"""Offline GIS jobs. Produce descriptive measurements only from verified inputs."""
import argparse
import json
import math
import os
import platform
import re
import time
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from ..acquire import digest
from ..alignment import CONFIG, resolve_aoi
from ..intake import months
from ..inventory import ROOT, build
from ..pipeline import NOTES
from ..quality import verified
from . import features, jobs, rainfall, terrain, vectors
from .spatial import gdal, project

PRODUCTS = {"rainfall":"chirps","terrain":"srtm","rivers":"rivers"}
STAGES = (*PRODUCTS,"historical","features")
DEFAULTS = dict(terrain_m=30,river_m=250,max_distance_m=10000,
                elevation_breaks=[500,1500,3000],slope_breaks=[5,15,30],
                distance_breaks=[250,500,1000,2500],
                seasons={"Jun-Sep":[6,7,8,9]},baseline=None,minimum_years=3)


def parameters(args):
    p = dict(DEFAULTS,start=args.start,end=args.end)
    if args.settings:
        path = args.settings
        if path.is_symlink() or not path.is_file() or path.stat().st_size>32768:
            raise ValueError("expected a small local settings JSON")
        overrides = json.loads(path.read_text(encoding="utf8"))
        if not isinstance(overrides,dict) or overrides.keys()-DEFAULTS.keys():
            raise ValueError("unknown analysis parameters")
        p.update(overrides)
    dates = months(p["start"],p["end"])
    for k in ("terrain_m","river_m","max_distance_m"):
        if not isinstance(p[k],(int,float)) or not math.isfinite(p[k]) or p[k]<=0:
            raise ValueError("positive finite grid parameters required")
    if p["terrain_m"] < 30:
        raise ValueError("terrain spacing must be at least 30 m")
    for k in ("elevation_breaks","slope_breaks","distance_breaks"):
        b = p[k]
        if (not isinstance(b,list) or not 1<=len(b)<=50 or b!=sorted(set(b))
                or not all(math.isfinite(v) for v in b)):
            raise ValueError("class breaks must be strictly increasing finite numbers")
    if (p["distance_breaks"][0]<0 or p["slope_breaks"][0]<0 or p["slope_breaks"][-1]>90):
        raise ValueError("distance and slope thresholds must be in their physical range")
    if not isinstance(p["seasons"],dict):
        raise ValueError("expected named month arrays")
    for label,group in p["seasons"].items():
        if (not re.fullmatch("[A-Za-z0-9_-]{1,32}",label) or not group
                or any(type(m)!=int or not 1<=m<=12 for m in group)
                or len(set(group))!=len(group)
                or group!=sorted(group,key=lambda m:(m-group[0])%12)):
            raise ValueError("use distinct months ordered from the start of each season")
    if type(p["minimum_years"])!=int or p["minimum_years"]<2:
        raise ValueError("baseline needs at least two annual samples per calendar month")
    if p["baseline"] is not None:
        if not isinstance(p["baseline"],list) or len(p["baseline"])!=2 or not set(months(*p["baseline"]))<=set(dates):
            raise ValueError("baseline must be a two-month range within the request")
    return p


def versions():
    result = {"python":platform.python_version()}
    for name in ("numpy","pandas","pyproj","shapely","geopandas","pyogrio"):
        try:
            result[name] = version(name)
        except PackageNotFoundError:
            result[name] = None
    try:
        result["GDAL"] = gdal("gdalinfo","--version").decode().strip()
    except (OSError,ValueError,TimeoutError):
        result["GDAL"] = None
    return result


def inspect(args,p,job,*,snapshot=None):
    started = jobs.now()
    raw = ROOT/"data/raw"
    if raw.resolve()!=raw.absolute():
        raise ValueError("linked raw root")
    aoi = resolve_aoi(args.aoi,config_path=CONFIG,raw_root=raw)
    _,crs = project(aoi)
    d = build(raw,p["start"],p["end"],aoi.key,CONFIG,raw)
    if snapshot is not None:
        snapshot.update(d)
    rows = [r for r in d["files"] if r["required"]]
    inputs = [{k:r.get(k) for k in ("dataset_id","path","state","sha256","crs","resolution",
               "receipt_sha256","version","source_url","attribution","license","retrieved","classification",
               "provider","kind","original_filename","bytes","terms_acknowledged","validation","registration",
               "temporal_coverage","bounds","nodata","quality","method","spatial","ready")}
              for r in rows]
    if "boundary" in d:
        inputs.append(d["boundary"])
    notes = NOTES.with_suffix(".json")
    good = (all(f.is_file() and f.resolve()==f.absolute() for f in (NOTES,notes)))
    sha = digest(NOTES) if good else None
    if good:
        try:
            good = sha == json.loads(notes.read_text(encoding="utf8"))["sha256"]
        except (KeyError,ValueError,TypeError):
            good = False
    inputs.append(dict(dataset_id="kp-citations-v2",path=NOTES.relative_to(ROOT).as_posix(),
                       sha256=sha,state="CHECKSUM_MATCHED" if good else "UNVERIFIED",
                       receipt_sha256=digest(notes) if good else None,classification="CITATION_NOTES"))
    eligible = [r for r in rows if verified(r)]
    reasons = {k:[] for k in STAGES}
    for r in rows:
        stage = next(k for k,v in PRODUCTS.items() if v==r["kind"])
        if not verified(r):
            reasons[stage].append(r["path"]+" "+", ".join(r["blockers"]))
    if d["aoi"]["sha256"] != aoi.sha256:
        raise ValueError("AOI changed during inspection")
    if not d["required_tiles"] or d["nominal"]!="COMPLETE":
        reasons["terrain"].append("incomplete configured tile coverage")
    if good and getattr(args,"action",None) in ("validate","status"):
        try:
            vectors.reviewed_notes(NOTES,allow_unknown=True)
        except (ValueError,KeyError,OSError):
            reasons["historical"].append("invalid citation inventory")
    if not good:
        reasons["historical"].append("missing or unverified citation notes")
    if not d["readiness"]["ready"]:
        reasons["features"].append("input readiness gate failed: "+", ".join(d["readiness"]["blockers"]))
    ctx = dict(job=job,started=started,classification="PROVIDER INPUTS AND DOCUMENTED CITATIONS ONLY",
               aoi=d["aoi"],aoi_source=aoi.dataset or "configured bbox",source_crs=aoi.declared_crs,
               target_crs=crs.to_string(),parameters=p,software=versions(),inputs=inputs,
               config_sha256=digest(CONFIG),outputs=f"data/processed/analysis/{job}",
               eligible_ids=[r["dataset_id"] for r in eligible]+([aoi.dataset] if aoi.dataset else [])
                            +(["kp-citations-v2"] if good else []),
               months=months(p["start"],p["end"]),compatibility=d["compatibility"],
               coverage=dict(nominal=d["nominal"],footprint=d["actual_srtm_extent"],
                             elevation_posts=d["elevation_posts"],rainfall_gaps=d["rainfall"]["gaps"]))
    return ctx,aoi,eligible,reasons


def recheck(ctx):
    if digest(CONFIG)!=ctx["config_sha256"]:
        raise ValueError("AOI configuration changed")
    for item in ctx["inputs"]:
        if item["dataset_id"] not in ctx["eligible_ids"]:
            continue
        historical = item["dataset_id"]=="kp-citations-v2"
        base = ROOT/("data/interim" if historical else "data/raw")
        path = NOTES if historical else base/item["path"]
        if path.resolve()!=path.absolute() or not path.resolve().is_relative_to(base.resolve()) or digest(path)!=item["sha256"]:
            raise ValueError("source path or checksum changed")
        if item.get("receipt_sha256"):
            receipt = path.with_suffix(".json") if historical else Path(str(path)+".download.json")
            if receipt.is_symlink() or digest(receipt)!=item["receipt_sha256"]:
                raise ValueError("registration evidence changed")


def processors(ctx,aoi,eligible):
    raw = ROOT/"data/raw"
    params = ctx["parameters"]
    rain = [(r["temporal_coverage"],raw/r["path"],r["nodata"]) for r in eligible if r["kind"]=="chirps"]
    dem = [raw/r["path"] for r in eligible if r["kind"]=="srtm"]
    streams = [raw/r["path"] for r in eligible if r["kind"]=="rivers"]
    return dict(rainfall=lambda out,_: rainfall.analyze(aoi,rain,params,out),
                terrain=lambda out,_: terrain.analyze(aoi,dem,params,out),
                rivers=lambda out,_: vectors.rivers(aoi,streams[0],params,out),
                historical=lambda out,_: vectors.historical(aoi,NOTES,out),
                features=lambda out,results: features.combine(ctx,results,out))


def execute(ctx,action,reasons,handlers,staging):
    stages, results = {}, {}
    selected = STAGES if action in ("features","run","report") else [action]
    for name in selected:
        start = time.monotonic()
        warnings = list(reasons[name])
        stage = dict(started=jobs.now(),warnings=warnings,errors=[],statistics={},outputs=[])
        stages[name] = stage
        partial = name=="rainfall" and len(ctx["months"])>len(warnings)>0
        if name=="features" and (warnings or not all(k in results for k in PRODUCTS)):
            stage.update(status="BLOCKED",statistics={"schema_only":features.SCHEMA})
            warnings.append("combined environmental evidence unavailable")
        elif warnings and not partial:
            stage["status"] = "DATA_UNAVAILABLE" if any("NOT_AVAILABLE" in w or "missing" in w for w in warnings) else "BLOCKED"
        else:
            try:
                with TemporaryDirectory(dir=staging.parent) as tmp:
                    folder = Path(tmp)
                    stats = handlers[name](folder,results)
                    jobs.encode(stats)
                    files = jobs.checks(folder)
                    if not files:
                        raise ValueError("no processing artifacts")
                    destination = staging/name
                    destination.mkdir()
                    for rel in files:
                        os.link(folder/rel,destination/rel)
                    stage.update(statistics=stats,outputs=sorted(name+"/"+f for f in files))
                    results[name] = stats
                stage["status"] = "PARTIALLY_COMPLETE" if partial else "COMPLETE"
                if name=="historical" and stats.get("source_conflicts"):
                    warnings.append("conflicting source publication metadata")
                if name=="historical" and stats.get("overlap_review"):
                    warnings.append("possible overlapping accounts, no independent event count")
                if name=="rainfall":
                    if any(r["status"]!="COMPLETE" for r in stats["annual"]+stats["seasonal"]):
                        warnings.append("incomplete periods excluded from complete totals")
                    if not any(r["status"]=="AVAILABLE" for r in stats["anomalies"]):
                        warnings.append("no qualified anomaly baseline or observation")
            except Exception as exc:
                stage["status"] = "FAILED"
                stage["errors"].append(type(exc).__name__ + ": " +
                    (str(exc) if type(exc) in (ValueError,ImportError,TimeoutError) else "processing error"))
        stage.update(ended=jobs.now(),duration_seconds=round(time.monotonic()-start,4))
    states = {s["status"] for s in stages.values()}
    status = ("FAILED" if "FAILED" in states else "COMPLETE" if states=={"COMPLETE"}
              else "PARTIALLY_COMPLETE" if results else "DATA_UNAVAILABLE" if states=={"DATA_UNAVAILABLE"}
              else "BLOCKED")
    return dict(status=status,context=ctx,action=action,ended=jobs.now(),stages=stages,
                processing_seconds=round(sum(s["duration_seconds"] for s in stages.values()),4),
                limitations=["No inference of flood probability, damage or event independence.",
                             "Unavailable measurements have no computed statistics.",
                             "Reference boundaries and dated evidence may represent different periods."])


def run_job(ctx,action,aoi,eligible,reasons):
    """Publish a freshly inspected analysis under an exclusive job ID."""
    paths = jobs.paths(ROOT,ctx["job"])
    if any(os.path.lexists(path) for path in paths):
        raise FileExistsError("job already exists, choose a new --job")
    paths[0].parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=paths[0].parent) as temp:
        staging = Path(temp)/"products"
        staging.mkdir()
        report = execute(ctx,action,reasons,processors(ctx,aoi,eligible),staging)
        recheck(ctx)
        jobs.publish(ROOT,report,staging)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m gis analysis",description=__doc__)
    parser.add_argument("action",choices=("status","validate",*STAGES,"run","report","verify"))
    parser.add_argument("--job",help="new run ID, or existing ID for verify")
    parser.add_argument("--aoi",help="configured AOI key")
    parser.add_argument("--settings",type=Path,help="local JSON parameter overrides")
    parser.add_argument("--start",default="2022-08")
    parser.add_argument("--end",default="2022-08")
    args = parser.parse_args(argv)
    job = args.job or "run-"+uuid4().hex[:12]
    try:
        paths = jobs.paths(ROOT,job)
        if args.action=="verify":
            if not args.job:
                raise ValueError("verify requires --job")
            report = jobs.verify(ROOT,job)
            recheck(report["context"])
            print(jobs.encode(dict(job=job,integrity="VERIFIED",analysis=report["status"])))
            return 0
        ctx,aoi,eligible,reasons = inspect(args,parameters(args),job)
        if args.action in ("status","validate"):
            state = "BLOCKED" if any(reasons.values()) else "COMPLETE"
            print(jobs.encode(dict(status=state,aoi=ctx["aoi"],inputs=reasons,coverage=ctx["coverage"])))
            return int(args.action=="validate" and state!="COMPLETE")
        report = run_job(ctx,args.action,aoi,eligible,reasons)
        print(jobs.encode(dict(job=job,status=report["status"],report=f"reports/analysis/{job}/report.json",
                               stages={k:dict(status=v["status"],warnings=v["warnings"],errors=v["errors"])
                                       for k,v in report["stages"].items()})))
        return 0 if report["status"]=="COMPLETE" else 2 if report["status"]=="FAILED" else 1
    except Exception as exc:
        print(jobs.encode(dict(status="FAILED",error=type(exc).__name__,
              detail=str(exc) if type(exc) in (ValueError,FileExistsError) else "check inputs, tools and job paths")))
        return 2
