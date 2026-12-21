"""Offline handoff from a Swat inventory to immutable analysis and screening jobs."""
from argparse import Namespace
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from .acquire import digest
from .analysis import jobs, pipeline
from .assessment import cli as assessment
from .data import generate
from .inventory import ROOT

OK, INCOMPLETE, VALIDATION, PROCESSING, INTEGRITY = range(5)


def result_code(snapshot, analysis, assessment_status):
    rows = [r for r in snapshot["files"] if r["required"]]
    if any(r.get("checksum_match") is False for r in rows):
        return INTEGRITY
    if any(r["validation"]=="INVALID" for r in rows):
        return VALIDATION
    if analysis["status"]=="FAILED":
        return PROCESSING
    if (not snapshot["readiness"]["ready"] or analysis["status"]!="COMPLETE"
            or assessment_status!="SCREENED"):
        return INCOMPLETE
    return OK


def child_hash(name):
    return digest(jobs.paths(ROOT,name)[1]/"report.json")


def verify(job):
    report = jobs.verify(ROOT,job)
    if report["action"]!="workflow":
        raise ValueError("expected a workflow report")
    analysis_id, screen_id = job+"-24",job+"-25"
    hashes = report["child_sha256"]
    if hashes != {name:child_hash(name) for name in (analysis_id,screen_id)}:
        raise ValueError("child report digest mismatch")
    analysis = jobs.verify(ROOT,analysis_id)
    screened = jobs.verify(ROOT,screen_id)
    if (screened["context"]["source_job"]!=analysis_id
            or screened["context"]["source_report_sha256"]!=hashes[analysis_id]
            or analysis["context"]["inputs"]!=report["context"]["inputs"]
            or screened["context"]["inputs"]!=analysis["context"]["inputs"]):
        raise ValueError("workflow input references changed")
    pipeline.recheck(analysis["context"])
    # The parent digest table covers all five private inventory report pairs.
    return dict(job=job,integrity="VERIFIED",result=report["status"],
                analysis=analysis["status"],susceptibility=screened["status"],
                risk=screened["stages"]["evidence"]["statistics"]["risk"],
                report=f"reports/analysis/{job}/report.json")


def stage(status,statistics,warnings=()):
    return dict(status=status,statistics=statistics,warnings=list(warnings),errors=[])


def publish(job,ctx,snapshot,analysis,screen,code):
    products,_ = jobs.paths(ROOT,job)
    rain = snapshot["rainfall"]
    rivers = next(r for r in snapshot["files"] if r["kind"]=="rivers" and r["required"])
    context = dict(ctx,job=job,classification="Environmental workflow / offline evidence",
                   outputs=f"data/processed/analysis/{job}")
    children = {k:child_hash(k) for k in (job+"-24",job+"-25")}
    context["parameters"] = dict(analysis=ctx["parameters"],assessment=screen["context"]["parameters"]["mcda"],
                                 month=screen["context"]["parameters"]["month"],child_sha256=children)
    stages = {
        "inventory":stage("READY" if snapshot["readiness"]["ready"] else "BLOCKED",
                          dict(readiness=snapshot["readiness"], compatibility=snapshot["compatibility"],
                               rainfall={k:v for k,v in rain.items() if k!="entries"},
                               required_tiles=snapshot["required_tiles"],
                               missing_tiles=snapshot["missing_or_invalid_tiles"],
                               river_validation=rivers["validation"],river_spatial=rivers["spatial"],
                               river_terms=rivers["terms_acknowledged"])),
        "analysis":stage(analysis["status"],{k:v["status"] for k,v in analysis["stages"].items()}),
        "assessment":stage(screen["status"],dict(indicators=screen["stages"]["susceptibility"]["statistics"]["indicator_available"],
                                                 evidence=screen["stages"]["evidence"]["statistics"]),
                           screen["stages"]["susceptibility"]["warnings"])}
    report = dict(action="workflow",status=["SCREENED","INCOMPLETE","INVALID","FAILED","INTEGRITY_FAILURE"][code],
                  context=context,child_sha256=children,stages=stages,ended=jobs.now(),
                  limitations=["Verification checks recorded evidence. It cannot establish scientific accuracy.",
                               "Screening is provisional. Hazard, exposure and vulnerability require separate evidence."])
    with TemporaryDirectory(dir=products.parent) as folder:
        generate(snapshot,Path(folder))
        jobs.publish(ROOT,report,Path(folder))


def main(args, *, emit=print):
    job = args.job
    code = VALIDATION
    try:
        if args.action=="verify-workflow":
            code = INTEGRITY
            result = verify(job)
            emit(jobs.encode(result))
            return OK
        analysis_id,screen_id = job+"-24",job+"-25"
        for name in (job,analysis_id,screen_id):
            if any(os.path.lexists(p) for p in jobs.paths(ROOT,name)):
                raise FileExistsError("workflow ID already used, choose a new --job")
        request = Namespace(aoi="swat",action="run",start=args.start,end=args.end,settings=args.settings)
        params = pipeline.parameters(request)
        cfg = assessment.settings(args.assessment_config)
        if args.month and args.month not in pipeline.months(args.start,args.end):
            raise ValueError("screening month outside analysis period")
        snapshot = {}
        ctx,aoi,eligible,blocks = pipeline.inspect(request,params,analysis_id,snapshot=snapshot)
        code = PROCESSING
        analysis = pipeline.run_job(ctx,"run",aoi,eligible,blocks)
        code = INTEGRITY
        jobs.verify(ROOT,analysis_id)
        pipeline.recheck(ctx)
        code = PROCESSING
        assessment.run(Namespace(source_job=analysis_id,action="run",month=args.month),cfg,screen_id)
        code = INTEGRITY
        screen = jobs.verify(ROOT,screen_id)
        if screen["context"]["inputs"]!=ctx["inputs"]:
            raise ValueError("inventory changed between jobs")
        outcome = result_code(snapshot,analysis,screen["status"])
        code = PROCESSING
        publish(job,ctx,snapshot,analysis,screen,outcome)
        code = INTEGRITY
        emit(jobs.encode(verify(job)))
        return outcome
    except Exception as exc:
        message = str(exc) if type(exc) in (ValueError,FileExistsError) else type(exc).__name__
        if "checksum" in message.lower() or "digest" in message.lower():
            code = INTEGRITY
        emit(json.dumps(dict(status="FAILED",code=code,detail=message)))
        return code
