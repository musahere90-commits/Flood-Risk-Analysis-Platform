"""Transport-independent inventory queries and single-writer GIS orchestration."""
import json
import logging
import subprocess
import os
from argparse import Namespace
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from uuid import uuid4

from .. import data, inventory, workflow
from ..analysis import jobs, pipeline
from ..assessment import cli, model
from .schemas import Problem, identifier

LOG = logging.getLogger("gis.jobs")


def areas():
    return json.loads((inventory.ROOT/"data/areas-of-interest.json").read_bytes())["areas"]


def geography(key):
    from shapely.geometry import mapping, shape, box
    from ..acquire import manifest
    from hashlib import sha256
    if key not in areas():
        raise Problem(404,"UNKNOWN_AOI")
    raw = inventory.ROOT/"data/raw"
    aoi = pipeline.resolve_aoi(key, raw_root=raw)
    source = manifest()["geo2019"]
    context = []
    path = raw/source["path"]
    if path.is_file():
        content = path.read_bytes()
        if sha256(content).hexdigest()!=source["sha256"]:
            raise Problem(409,"INTEGRITY_FAILURE")
        west,south,east,north = aoi.bounds
        region = box(west-2,south-1,east+2,north+1)
        for item in json.loads(content)["features"]:
            geom = shape(item["geometry"])
            if geom.is_valid and geom.intersects(region):
                context.append(dict(name=item["properties"]["shapeName"],
                                    label=list(geom.representative_point().coords[0]),
                                    geometry=mapping(geom.simplify(.003))))
    return dict(name=aoi.name,crs=aoi.crs.to_string(),area_km2=aoi.area_km2,
                bounds=aoi.bounds,sha256=aoi.sha256,year=aoi.reference_year,
                geometry=mapping(aoi.geometry),districts=context,provisional=aoi.provisional)


def citations():
    from ..acquire import digest
    from ..analysis.vectors import citation_rows
    aoi = pipeline.resolve_aoi("swat",raw_root=inventory.ROOT/"data/raw")
    rows,_ = citation_rows(aoi,pipeline.NOTES)
    rows = rows.rename(columns={"source_url":"reference"})
    return dict(records=json.loads(rows.to_json(orient="records",date_format="iso")),
                sha256=digest(pipeline.NOTES))


def inventory_view(view, start, end, aoi="swat"):
    if aoi not in areas():
        raise Problem(404, "UNKNOWN_AOI")
    raw = inventory.ROOT/"data/raw"
    d = inventory.build(raw, start, end, aoi, boundary_root=raw)
    rows = d["files"]
    if view == "readiness":
        ready = d["readiness"]["ready"]
        return dict(application="OPERATIONAL", infrastructure="OPERATIONAL",
                    environment="READY" if ready else "DATA_UNAVAILABLE",
                    analysis="ELIGIBLE" if ready else "BLOCKED",
                    assessment="SOURCE_JOB_REQUIRED" if ready else "BLOCKED",
                    risk="RISK_ASSESSMENT_BLOCKED", interval=d["range"], **d["readiness"])
    if view == "missing":
        return dict(missing=[r["dataset_id"] for r in rows if r["required"] and not r["file_exists"]],
                    blockers=d["readiness"]["blockers"])
    if view == "coverage":
        return {k:d[k] for k in ("aoi","required_tiles","nominal","actual_srtm_extent",
                                 "valid_elevation_pixel_coverage","elevation_posts","missing_or_invalid_tiles")}
    if view == "rivers":
        return dict(files=[r for r in rows if r["kind"]=="rivers"])
    if view == "inventory":
        return d
    if view in ("quality","rainfall","compatibility"):
        return dict(data.documents(d))[view]
    for row in [d["boundary"], *rows]:
        if row["dataset_id"] == view:
            return row
    raise Problem(404, "UNKNOWN_DATASET")


def kind_of(doc):
    if doc["action"] == "workflow":
        return "workflow"
    return "assessment" if "source_job" in doc["context"] else "analysis"


def report(job, deep=False):
    identifier(job)
    try:
        if not jobs.paths(inventory.ROOT,job)[1].exists():
            raise Problem(404, "REPORT_UNAVAILABLE")
        doc = jobs.verify(inventory.ROOT,job)
        if deep:
            kind = kind_of(doc)
            if kind == "workflow":
                workflow.verify(job)
            elif kind == "assessment":
                cli.verify(job)
            else:
                pipeline.recheck(doc["context"])
        return doc
    except Problem:
        raise
    except Exception:
        raise Problem(409, "INTEGRITY_FAILURE")


def execute(req):
    args = Namespace(**dict({"action":"run","settings":None,"assessment_config":None,"month":None}, **req))
    if args.kind == "analysis":
        ctx, aoi, eligible, reasons = pipeline.inspect(args, pipeline.parameters(args), args.job)
        pipeline.run_job(ctx,"run",aoi,eligible,reasons)
    elif args.kind == "assessment":
        cli.run(args, model.configure(req.get("configuration",{})), args.job)
    else:
        args.action = "workflow"
        code = workflow.main(args, emit=lambda _: None)
        if code == workflow.INTEGRITY:
            raise Problem(409, "INTEGRITY_FAILURE")
        if code > workflow.INCOMPLETE and not jobs.paths(inventory.ROOT,args.job)[1].exists():
            raise Problem(422 if code == workflow.VALIDATION else 500,
                          "VALIDATION_FAILURE" if code == workflow.VALIDATION else "PROCESSING_FAILURE")
    return report(args.job, True)["status"]


class Manager:
    """One process, one worker. Immutable start and finish markers survive restart."""
    def __init__(self, capacity=2):
        self.root = inventory.ROOT
        self.folder = self.root/"data/processed/api-jobs"
        if self.folder.resolve() != self.folder.absolute():
            raise ValueError("unsafe state directory")
        self.capacity = capacity
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.lock = Lock()
        self.active = {}
        self.queued = {}

    def check_folder(self):
        expected = self.root.resolve()/self.folder.relative_to(self.root)
        if self.folder.resolve()!=expected:
            raise Problem(409,"INTEGRITY_FAILURE")

    def save(self, record, suffix):
        self.check_folder()
        if self.folder.is_symlink():
            raise Problem(409,"INTEGRITY_FAILURE")
        self.folder.mkdir(parents=True, exist_ok=True)
        tmp = self.folder/uuid4().hex
        with tmp.open("x",encoding="utf8") as f:
            json.dump(record,f)
        try:
            os.link(tmp,self.folder/(record["job"]+suffix))
        finally:
            tmp.unlink()

    def submit(self, req):
        job = req["job"]
        if req["kind"] == "assessment":
            src = report(req["source_job"], True)
            ctx = src["context"]
            if (kind_of(src)!="analysis" or ctx["aoi"]["key"]!="swat" or
                    ctx["classification"]!="PROVIDER INPUTS AND DOCUMENTED CITATIONS ONLY"):
                raise Problem(422,"INVALID_SOURCE")
            if "month" in req and req["month"] not in ctx["months"]:
                raise Problem(422,"INVALID_MONTH")
            req.update(start=ctx["parameters"]["start"],end=ctx["parameters"]["end"])
        names = [job]
        if req["kind"] == "workflow":
            names.extend([job+"-24",job+"-25"])
        with self.lock:
            if req["kind"]=="monitor" and any(j["kind"]=="monitor" for j in self.active.values()):
                raise Problem(429,"CHECK_PENDING")
            for name in names:
                if (any(os.path.lexists(p) for p in jobs.paths(self.root,name))
                        or (self.folder/(name+".json")).exists()
                        or any(name.casefold() in state["reserved"] for state in self.active.values())):
                    raise Problem(409,"DUPLICATE_JOB")
            if len(self.active)>=self.capacity:
                raise Problem(429,"JOB_CAPACITY")
            record = dict(req,created=jobs.now(),status="QUEUED",reserved=[n.casefold() for n in names])
            try:
                self.save(record,".json")
            except FileExistsError:
                raise Problem(409,"DUPLICATE_JOB")
            self.active[job] = record
            try:
                self.queued[job]=self.pool.submit(self.work,req)
            except RuntimeError:
                self.active.pop(job)
                self.save(dict(record,status="FAILED",error="EXECUTOR_UNAVAILABLE",ended=jobs.now()),".done")
                raise Problem(503,"EXECUTOR_UNAVAILABLE")
            return dict(record)

    def cancel_ml(self,job):
        return self.cancel_queued(job,"ml")

    def cancel_queued(self,job,kind):
        identifier(job)
        with self.lock:
            record=self.active.get(job)
            queued=self.queued.get(job)
            if not record or record["kind"]!=kind or not queued or not queued.cancel():
                raise Problem(409,"NOT_CANCELLABLE")
            self.queued.pop(job)
            self.active.pop(job)
            result=dict(record,status="CANCELLED",ended=jobs.now())
            self.save(result,".done")
            LOG.info(json.dumps(dict(job=job,status="CANCELLED",kind=kind)))
            return result

    def work(self, req):
        job = req["job"]
        with self.lock:
            self.queued.pop(job,None)
            record = dict(self.active[job],status="RUNNING",started=jobs.now())
            self.active[job] = record
        try:
            if req["kind"]=="monitor":
                from . import monitor
                record.update(status="FINISHED",outcome=monitor.check(self,req))
            elif req["kind"]=="ml":
                from . import modelling
                try:
                    status=modelling.run(self.root,req)
                except subprocess.TimeoutExpired as exc:
                    raise Problem(503,"ML_TRAINING_TIMEOUT") from exc
                except (KeyError,ValueError,OSError,TypeError) as exc:
                    raise Problem(409,"ML_INPUT_OR_INTEGRITY_FAILURE") from exc
                record.update(status="FINISHED",outcome=status,
                              resource=modelling.OPERATIONS[req["operation"]])
            else:
                status = execute(req)
                record.update(outcome=status,status="FAILED" if status in ("FAILED","INTEGRITY_FAILURE","INVALID")
                          else "FINISHED",report="/api/v1/reports/"+job)
            if record["status"]=="FAILED":
                record["error"]=status
        except Exception as exc:
            record.update(status="FAILED",error=exc.code if isinstance(exc,Problem) else "PROCESSING_FAILURE")
        record["ended"]=jobs.now()
        with self.lock:
            try:
                self.save(record,".done")
            except (OSError, Problem):
                LOG.error(json.dumps(dict(job=job,error="FINALIZATION_FAILED")))
                return
            finally:
                self.active.pop(job)
        LOG.info(json.dumps({k:record.get(k) for k in ("job","kind","operation","status","outcome","error")}))

    def names(self, reports=False):
        # The source repository includes compact historical reports but deliberately
        # excludes their private processing products. They are documentation, not
        # runnable/published local jobs. Direct report verification still checks
        # both the report digests and the required product tree.
        ids = {
            p.parent.name for p in (self.root/"reports/analysis").glob("*/checksums.sha256")
            if (self.root/"data/processed/analysis"/p.parent.name).is_dir()
        }
        if not reports:
            ids.update(p.stem for p in self.folder.glob("*.json"))
        return sorted(ids)

    def status(self, job):
        identifier(job)
        self.check_folder()
        with self.lock:
            if job in self.active:
                return dict(self.active[job])
            for suffix in (".done",".json"):
                path = self.folder/(job+suffix)
                if path.is_symlink() or path.resolve()!=self.folder.resolve()/path.name:
                    raise Problem(409,"INTEGRITY_FAILURE")
                if path.is_file():
                    if path.stat().st_size>65536:
                        raise Problem(409,"INTEGRITY_FAILURE")
                    try:
                        rec = json.loads(path.read_bytes())
                        if not isinstance(rec,dict) or rec.get("job")!=job:
                            raise ValueError()
                    except (ValueError, RecursionError):
                        raise Problem(409,"INTEGRITY_FAILURE")
                    if suffix==".json":
                        rec["status"]="INTERRUPTED_OR_UNKNOWN"
                    return rec
        if job not in self.names(True):
            raise Problem(404,"UNKNOWN_JOB")
        doc = report(job)
        ctx = doc["context"]
        return dict(job=job,kind=kind_of(doc),created=ctx["started"],ended=doc["ended"],
                    aoi=ctx["aoi"]["key"],interval=ctx["months"],status="PUBLISHED",
                    outcome=doc["status"],report="/api/v1/reports/"+job)
