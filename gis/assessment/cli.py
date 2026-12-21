"""Offline exploratory susceptibility. Never computes flood probabilities or loss."""
import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import pandas as pd

from ..acquire import digest
from ..analysis import features, jobs, pipeline
from ..alignment import _unique
from ..inventory import ROOT
from . import model, spatial


def settings(path):
    if path is None:
        return model.configure()
    if path.is_symlink() or not path.is_file() or path.stat().st_size>32768:
        raise ValueError("expected a small local JSON file")
    data = json.loads(path.read_text(encoding="utf8"),object_pairs_hook=_unique)
    if not isinstance(data,dict):
        raise ValueError("expected an assessment configuration object")
    return model.configure(data)


def inspect(args,cfg,job):
    src = jobs.verify(ROOT,args.source_job)
    original = src["context"]
    if original["classification"]!="PROVIDER INPUTS AND DOCUMENTED CITATIONS ONLY":
        raise ValueError("expected a Phase 2.4 production job")
    pipeline.recheck(original)
    params = original["parameters"]
    request = argparse.Namespace(aoi=original["aoi"]["key"],action="status")
    ctx,aoi,eligible,blocks = pipeline.inspect(request,params,job)
    if (ctx["aoi"]["sha256"]!=original["aoi"]["sha256"] or
            ctx["target_crs"]!=original["target_crs"]):
        raise ValueError("AOI or projection changed")
    folder,reports = jobs.paths(ROOT,args.source_job)
    month = args.month or params["end"]
    if month not in ctx["months"]:
        raise ValueError("month outside source job")
    issues = [msg for key in pipeline.PRODUCTS for msg in blocks[key]]
    issues.extend(blocks["features"])
    if src["stages"].get("features",{}).get("status")!="COMPLETE":
        issues.append("A complete Phase 2.4 feature job is required")
    if ctx["eligible_ids"]!=original["eligible_ids"] or ctx["inputs"]!=original["inputs"]:
        issues.append("Inventory differs from source job, rerun Phase 2.4")
    active = cfg["normalized"]
    row = {}
    if not issues:
        table = pd.read_csv(folder/"features/aoi-month.csv")
        features.validate(table)
        if (sorted(table.month)!=ctx["months"] or not table.job.eq(args.source_job).all()
                or not table.aoi.eq(aoi.key).all()
                or not table.sources.eq("|".join(ctx["eligible_ids"])).all()):
            raise ValueError("feature table and source job disagree")
        row = table.loc[table.month==month].iloc[0].to_dict()
        if "distance_m" in active and row["distance_coverage_pct"] < 100*cfg["minimum_coverage"]:
            issues.append("river distance coverage below configured minimum")
    values = model.values_for(row)
    missing = [key for key in active if values[key] is None]
    issues.extend("Unavailable indicator "+k for k in missing)
    history = src["stages"].get("historical",{}).get("statistics",{})
    readiness = model.readiness(history)
    ctx["coverage"].update(minimum_required_fraction=cfg["minimum_coverage"],
                           feature_distance_pct=row.get("distance_coverage_pct"),
                           requested_month=month, temporal_support=ctx["months"])
    ctx.update(classification="EXPLORATORY SUSCEPTIBILITY / PROVISIONAL UNCALIBRATED",
               source_job=args.source_job,source_report_sha256=digest(reports/"report.json"),
               source_artifacts=src["artifacts"],parameters=dict(mcda=cfg,month=month,analysis=params))
    return ctx,aoi,folder,values,issues,readiness


def verify(job):
    doc = jobs.verify(ROOT,job)
    ctx = doc["context"]
    if "source_job" not in ctx:
        raise ValueError("expected an assessment job")
    pipeline.recheck(ctx)
    jobs.verify(ROOT,ctx["source_job"])
    _,reports = jobs.paths(ROOT,ctx["source_job"])
    if digest(reports/"report.json")!=ctx["source_report_sha256"]:
        raise ValueError("source report changed")
    return dict(job=job,integrity="VERIFIED",susceptibility=doc["status"],
                risk=doc["stages"]["evidence"]["statistics"]["risk"])


def run(args,cfg,job):
    ctx,aoi,folder,values,issues,evidence = inspect(args,cfg,job)
    status = "DATA_UNAVAILABLE" if issues else "ELIGIBLE"
    info = dict(status=status,month=ctx["parameters"]["month"],issues=issues,
                indicator_available={k:v is not None for k,v in values.items()},evidence=evidence)
    if args.action=="readiness":
        return info,int(bool(issues))
    products,reports = jobs.paths(ROOT,job)
    if any(os.path.lexists(p) for p in (products,reports)):
        raise FileExistsError("existing job, use a new ID")
    products.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=products.parent) as tmp:
        stage = Path(tmp)
        stats = dict(values=values,definitions=model.INDICATORS,aoi=None,spatial=None,
                     indicator_available=info["indicator_available"],
                     intensity="UNAVAILABLE: monthly depth cannot resolve storm intensity",
                     sensitivity="NOT_ASSESSED" if issues else "ONE_WEIGHT_AT_A_TIME")
        if not issues:
            stats["aoi"] = model.summary(values,cfg)
            status = stats["aoi"]["status"]
            if args.action=="run":
                stats["spatial"] = spatial.screen(folder,ctx["parameters"]["analysis"],aoi,values,cfg,stage)
                status = stats["spatial"]["status"]
                if status!="SCREENED":
                    issues.append("Map withheld: "+status)
        info.update(job=job,status=status)
        report = dict(context=ctx,status=status,action=args.action,ended=jobs.now(),
            stages=dict(susceptibility=dict(status=status,statistics=stats,warnings=issues,errors=[]),
                        evidence=dict(status=evidence["risk"],statistics=evidence,warnings=[],errors=[])),
            limitations=["Uncalibrated physical screening only. The index is neither a probability nor an expected loss.",
                         "Monthly rainfall does not resolve storm intensity. AOI rainfall and network density are spatial constants.",
                         "Weight perturbations describe sensitivity only. Source errors and model uncertainty remain unquantified.",
                         "Provisional boundary, static terrain and river data, and possible network edge effects.",
                         "Citation observations are not independent validation labels. No accuracy claim."])
        pipeline.recheck(ctx)
        jobs.verify(ROOT,args.source_job)
        _,source_reports = jobs.paths(ROOT,args.source_job)
        if digest(source_reports/"report.json") != ctx["source_report_sha256"]:
            raise ValueError("source job changed during screening")
        jobs.publish(ROOT,report,stage)
    return info,int(status!="SCREENED")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m gis assessment",description=__doc__)
    parser.add_argument("action",choices=["readiness","validate","run","sensitivity","verify"])
    parser.add_argument("--source-job",default="swat-2-4",help="verified Phase 2.4 analysis ID")
    parser.add_argument("--job",help="new assessment ID or existing ID for verify")
    parser.add_argument("--month",help="YYYY-MM in source interval, defaults to final month")
    parser.add_argument("--config",type=Path)
    args = parser.parse_args(argv)
    try:
        if args.action=="verify":
            if not args.job:
                parser.error("verify requires --job")
            print(jobs.encode(verify(args.job)))
            return 0
        cfg = settings(args.config)
        if args.action=="validate":
            print(jobs.encode(cfg))
            return 0
        output,code = run(args,cfg,args.job or "assessment-"+uuid4().hex[:12])
        print(jobs.encode(output))
        return code
    except FileNotFoundError:
        print(jobs.encode(dict(status="DATA_UNAVAILABLE",detail="Missing job, file or GIS tool. Check Phase 2.4 inputs.")))
        return 1
    except Exception as exc:
        print(jobs.encode(dict(status="BLOCKED",error=type(exc).__name__,
              detail=str(exc) if type(exc) in (ValueError,FileExistsError) else "check configuration, jobs and integrity")))
        return 2
