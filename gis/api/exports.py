"""Session snapshots. Access serialized by the API's single reader."""
import csv
import io
import json
import re
from datetime import datetime, timezone
from hashlib import sha256
from uuid import uuid4

from .paper import brief
from . import analytics, products, modelling, monitor
from .schemas import Problem, public
from ..alignment import _unique

TYPES = ("rainfall", "history", "spatial", "quality", "workflow", "research", "readiness")+modelling.REPORTS+monitor.REPORTS
MIME = {"tif":"image/tiff","pdf":"application/pdf", "json": "application/json", "csv": "text/csv"}


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()


def cell(value):
    if isinstance(value, (dict, list)):
        value = encode(value).decode()
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def spreadsheet(rows):
    out = io.StringIO(newline="")
    fields = list(dict.fromkeys(k for row in rows for k in row))
    writer = csv.writer(out)
    if fields:
        writer.writerow(fields)
        writer.writerows([cell(row.get(k)) for k in fields] for row in rows)
    return out.getvalue().encode("utf-8-sig")


def project(manager, kind, dates):
    if kind in monitor.REPORTS:
        return monitor.report(manager,kind,dates)
    if kind == "workflow":
        ids = manager.names()
        if len(ids) > 100:
            raise Problem(413, "TOO_MANY_JOBS")
        keys = ("job","kind","created","ended","aoi","status","outcome","report")
        rows = [{k: record.get(k) for k in keys} for record in map(manager.status, ids)]
        return rows, {"source": "jobs", "scope": "All job types, execution metadata only"}
    if kind == "history":
        data = analytics.dispatch("history", {})["summary"]
        return [dict(district=k, observations=len(v), record_ids=v)
                for k,v in data["districts"].items()], data
    if kind in ("quality","readiness"):
        data = analytics.dispatch("quality", dates)
        return data["inputs"], data
    if kind == "spatial":
        summary = analytics.dispatch("summary", dates)
        data = dict(summary["comparisons"], inputs=summary["quality"]["inputs"])
        return [dict(month=m["month"], dataset_id=m["dataset_id"], area=area, **sample)
                for m in data["monthly"] for area,sample in m.items()
                if isinstance(sample, dict) and "valid" in sample], data
    if kind == "research":
        data = analytics.dispatch("summary", dates)
        return data["insights"], data
    summary = analytics.dispatch("summary", dates)
    data = dict(summary["rainfall"], boundary=summary["boundary"])
    return [dict(month=m["month"], status=m["status"], valid=m.get("valid"),
                 missing=m.get("missing"), coverage_pct=m.get("spatial_percent"),
                 **{k+"_mm": m.get(k) for k in ("minimum","maximum","mean","median","stddev")},
                 source=m.get("source")) for m in data["monthly"]], data


def create(manager, body):
    try:
        params = json.loads(body, object_pairs_hook=_unique)
        if not isinstance(params, dict) or params.get("type") not in TYPES:
            raise ValueError
        kind = params.pop("type")
        if kind in modelling.REPORTS:
            if set(params)!={"id"} or not isinstance(params["id"],str) or not re.fullmatch(modelling.KEY,params["id"]):
                raise ValueError
        elif params and (kind in ("history","workflow") or set(params) != {"start","end"}
                       or not all(isinstance(v,str) for v in params.values())):
            raise ValueError
    except (ValueError, RecursionError):
        raise Problem(422, "INVALID_EXPORT")
    ml = kind in modelling.REPORTS
    rows,evidence = modelling.report(manager,kind,params["id"]) if ml else project(manager,kind,params)
    meta = dict(id=uuid4().hex, category=kind, generated=datetime.now(timezone.utc).isoformat(),
                schema="floodscope.research.v1", period=[evidence["period"]] if ml else evidence["interval"] if kind in monitor.REPORTS else None if kind in ("history","workflow")
                else list(analytics.interval(params)), records=len(rows))
    doc = public(dict(meta, rows=rows, evidence=evidence,
                      scope="Provisional Swat where applicable. See evidence for geographic support.",
                      limitations="Research only. Spatial evaluation does not establish probability, causation or forecast skill." if ml else "Monthly rain cannot establish storm intensity. Citations may overlap. Integrity does not establish flood risk."))
    products.bounded(doc)
    files = {"json": encode(doc)}
    try:
        files["pdf"] = brief(doc,sha256(files["json"]).hexdigest())
    except ValueError:
        raise Problem(413,"EXPORT_TOO_LARGE")
    if rows:
        files["csv"] = spreadsheet(doc["rows"])
    if any(len(b)>products.LIMIT for b in files.values()):
        raise Problem(413,"EXPORT_TOO_LARGE")
    meta["digests"] = {k:sha256(b).hexdigest() for k,b in files.items()}
    store = manager.snapshots
    if len(store)>=12:
        store.pop(next(iter(store)))
    store[meta["id"]] = (meta, files)
    return meta


def read(manager, route):
    if route == "exports":
        return dict(types=TYPES, reports=[m for m,_ in manager.snapshots.values()])
    match = re.fullmatch(r"exports/([0-9a-f]{32})(?:/(verify|json|csv|pdf))?",route)
    if not match or match[1] not in manager.snapshots:
        raise Problem(404,"UNKNOWN_EXPORT")
    meta, files = manager.snapshots[match[1]]
    if {k:sha256(b).hexdigest() for k,b in files.items()} != meta["digests"]:
        raise Problem(409,"INTEGRITY_FAILURE")
    fmt = match[2]
    if not fmt:
        return products.bounded(dict(document=json.loads(files["json"]), metadata=meta))
    if fmt == "verify":
        return dict(meta, integrity="VERIFIED")
    if fmt not in files:
        raise Problem(404,"NO_ROWS")
    return (fmt, meta["id"], files[fmt])
