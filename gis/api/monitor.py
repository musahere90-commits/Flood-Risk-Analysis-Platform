"""Bounded research snapshots, manual checks and opt-in schedule integration."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import logging
import os
import re
from tempfile import NamedTemporaryFile
from threading import RLock
from uuid import uuid4

import requests

from . import analytics, products
from .schemas import Problem
from .. import monitoring as rules
from ..alignment import _unique
from ..acquire import manifest
from ml.registry import Registry, checked, encode, reviewed

LOG=logging.getLogger("gis.monitor")
LOCK=RLock()
REPORTS=("monitoring","hydrology","forecast","alert_history","geographic")
VIEWS=("overview","observations","providers","rainfall","hydrology","forecasts","impact","insights")
JOB=r"check-[0-9a-f]{32}"


def clock():
    return datetime.now(timezone.utc)


def settings():
    return rules.config(json.loads(os.getenv("FLOOD_MONITOR_CONFIG","{}"),object_pairs_hook=_unique))


def probe(enabled):
    """Only the reviewed public CHIRPS monthly directory. Never forward credentials."""
    if not enabled:
        return dict(status="DISABLED")
    url="https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/"
    try:
        with requests.Session() as client:
            client.trust_env=False
            with client.head(url,allow_redirects=False,timeout=(4,8)) as response:
                status=response.status_code
                return dict(status="REACHABLE" if status==200 else "RATE_LIMITED" if status==429
                            else "UNVERIFIED",http=status,checked=clock().isoformat())
    except requests.RequestException:
        return dict(status="CONNECTION_FAILED",checked=clock().isoformat())


def latest(root):
    folder=checked(root,root/"data/raw/rainfall/chirps/v3")
    periods=[]
    if folder.exists():
        for i,path in enumerate(folder.iterdir()):
            if i>=248:
                raise Problem(413,"INVENTORY_TOO_LARGE")
            match=re.fullmatch(r"chirps-v3\.0\.(\d{4})\.(0[1-9]|1[0-2])\.tif",path.name)
            if match:
                periods.append("-".join(match.groups()))
    return sorted(periods)


def ledger(root,change=None):
    """Single process. Atomic, bounded state with conflict checks and immutable source IDs."""
    with LOCK:
        path=checked(root,root/"data/processed/monitor/state.json")
        state=dict(alerts=[],notifications=[],forecasts=[],checks=[])
        if path.exists():
            if path.stat().st_size>2_000_000:
                raise Problem(413,"MONITOR_LIMIT")
            doc=json.loads(path.read_bytes(),object_pairs_hook=_unique)
            state=doc["state"]
            if sha256(encode(state)).hexdigest()!=doc["sha256"]:
                raise Problem(409,"MONITOR_INTEGRITY")
        rules.update(state,None,None,clock())
        if change:
            change(state)
            payload=encode(dict(state=state,sha256=sha256(encode(state)).hexdigest()))
            if len(payload)>2_000_000:
                raise Problem(413,"MONITOR_LIMIT")
            path.parent.mkdir(parents=True,exist_ok=True)
            with NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
                tmp.write(payload)
                tmp.flush()
                os.fsync(tmp.fileno())
            try:
                os.replace(tmp.name,path)
            finally:
                if os.path.exists(tmp.name):
                    os.unlink(tmp.name)
        return state


def snapshot(manager,query):
    root=manager.root
    now=clock()
    periods=latest(root)
    dates=query or ({"start":periods[-1]} if periods else {})
    base=analytics.dispatch("summary",dates)
    state=ledger(root)
    catalog=products.catalog(manager,"products")
    sources=manifest()
    cfg=settings()
    feed=reviewed(root,"monitor-feed","FLOOD_MONITOR_FEED_SHA256")
    if feed and re.search("synthetic|fixture",json.dumps(feed),re.I):
        raise ValueError("test feed")
    obs,forecasts=rules.feed(feed,base["comparisons"]["areas"][0]["sha256"],now)
    for row in forecasts:
        prior=next((f for f in state["forecasts"] if f["id"]==row["id"]),None)
        if prior and prior!={k:v for k,v in row.items() if k!="status"}:
            raise ValueError("forecast revision must have new ID")
    monthly=[]
    for month in base["rainfall"]["monthly"]:
        source=month["source"]
        ident=source["dataset_id"]
        matches=[p["id"] for p in catalog["products"] if p["layer"]=="rainfall" and p["month"]==month["month"]]
        monthly.append(dict(id="chirps-"+month["month"],dataset=ident,provider=source["provider"],
            reference=ident,variable="rainfall",units="mm/month",time=month["month"],area="swat",
            acquired=source["retrieved"],sha256=source["sha256"],crs=source["crs"],
            resolution=source["resolution"],quality=month["status"],coverage=month["spatial_percent"],
            value=month["mean"],mode="HISTORICAL",artifacts=matches))
    providers=[]
    for key,mode in (("chirps","HISTORICAL"),("srtm","STATIC"),("rivers","STATIC")):
        records=[r for r in base["quality"]["inputs"] if r["kind"]==key]
        verified=[r for r in records if r["validation"]=="VALID" and r["file_exists"]]
        providers.append(dict(id=key,mode=mode,reference=sources[key]["url"].split("?")[0],
            version=sources[key]["version"],verified=len(verified),required=len(records),
            access=sources[key]["mode"],last_acquired=max((r["retrieved"] for r in verified if r.get("retrieved")),default=None),
            connectivity=state["checks"][-1]["provider"] if key=="chirps" and state["checks"] else {"status":"NOT_CHECKED"}))
    layers=catalog["products"]
    hydro=[r for r in obs if r["variable"] in ("discharge","level","watershed")]
    archived=[dict(f,status="ARCHIVED") for f in state["forecasts"] if f["id"] not in {x["id"] for x in forecasts}]
    exposures=[r for r in obs if r["variable"] in ("population","settlements","roads","facilities","agriculture")]
    ml=Registry(root)
    active=ml.active()
    areas=base["comparisons"]["areas"]
    impact=dict(area=areas[0],products=layers,comparison=base["comparisons"],exposure_context=exposures,
                vulnerability="UNAVAILABLE",hazard="UNVERIFIED",risk="RISK_ASSESSMENT_BLOCKED",
                active_model=active,susceptibility=[r["id"] for r in layers if r["layer"]=="susceptibility"],
                historical=base["history"]["districts"],limitations="No validated impact intersection or forecast skill.")
    records=monthly+obs
    if len({r["id"] for r in records+forecasts})!=len(records)+len(forecasts):
        raise ValueError("duplicate identity")
    result=dict(as_of=now.isoformat(),mode="OFFLINE_RESEARCH",live=False,providers=providers,discovered=periods,
        observations=records,interval=base["interval"],rainfall=base["rainfall"],quality=base["quality"],
        history=base["history"],series=rules.series(obs),hydrology=dict(live=False,observations=hydro,
        products=[r for r in layers if r["layer"] in ("rivers","proximity","slope","elevation","aspect")]),
        forecasts=forecasts,archive=archived,forecast_generation="BLOCKED_NO_VALIDATED_FORECAST_MODEL",
        impact=impact,insights=rules.findings(base),settings=cfg,**{k:state[k] for k in ("alerts","notifications","checks")})
    for r in records+forecasts:
        r["freshness"]="HISTORICAL" if r["mode"]=="HISTORICAL" else (
            r["status"] if "status" in r else "OLDER_THAN_24H" if (now-rules.stamp(r["time"])).total_seconds()>86400 else "RECENT_SNAPSHOT")
    return products.bounded(result)


def check(manager,req):
    data=snapshot(manager,{})
    cfg=data["settings"]
    last=data["checks"][-1] if data["checks"] else None
    test=cfg["probe"] and (not last or not last["provider"].get("checked") or (clock()-rules.stamp(last["provider"]["checked"])).total_seconds()>=900)
    result=probe(test) if test or not cfg["probe"] else last["provider"]
    def apply(state):
        now=clock()
        rules.update(state,data,cfg,now)
        existing={f["id"] for f in state["forecasts"]}
        for row in data["forecasts"]:
            if row["id"] not in existing:
                state["forecasts"].append({k:v for k,v in row.items() if k!="status"})
        if len(state["forecasts"])>300:
            raise Problem(413,"MONITOR_LIMIT")
        state["checks"].append(dict(id=req["job"],time=now.isoformat(),trigger=req["trigger"],
            provider=result,interval=data["interval"],missing=data["quality"]["missing"],
            discovered=data["discovered"],observations=len(data["observations"])))
        state["checks"]=state["checks"][-40:]
    ledger(manager.root,apply)
    return "PROVIDER_UNVERIFIED" if result["status"] not in ("DISABLED","REACHABLE") else "CHECKED"


def submit(manager,trigger):
    return manager.submit(dict(job="check-"+uuid4().hex,kind="monitor",aoi="swat",trigger=trigger))


def scheduled(manager):
    try:
        submit(manager,"schedule")
    except Exception as exc:
        LOG.warning(json.dumps(dict(operation="monitor",error=getattr(exc,"code","SCHEDULE_FAILED"))))


def respond(data,question,context):
    if not isinstance(question,str) or not 1<=len(question.strip())<=300:
        raise Problem(422,"INVALID_QUESTION")
    text=question.casefold()
    topics={"forecast":r"forecast|predict|tomorrow|probability","alerts":r"alerts?|warnings?",
            "model":r"accuracy|model|susceptib|\bauc\b|\btrain(?:ing|ed)?\b","rain":r"\brain|chirps|precipitation",
            "hydrology":r"river|gauge|discharge|water.level","history":r"histor|citations?|events?|districts?",
            "coverage":r"coverage|cells|area","quality":r"quality|dataset|missing|terrain|elevation",
            "reports":r"report|export|pdf","risk":r"risk|exposure|vulnerab"}
    if not isinstance(context,str) or context not in ("",*topics):
        raise Problem(422,"INVALID_CONTEXT")
    topic=next((k for k,v in topics.items() if re.search(v,text)),None)
    if re.search(r"\b(now|today|live|currently|current|tonight|real[ -]?time)\b",text):
        return dict(topic=topic or context,text="No live conditions are verified. Check the observation dates.",
                    sources=["monitor/overview"],limitations="Offline research only.")
    if topic is None and re.search(r"\b(it|that|those|more|source|them)\b",text):
        topic=context
    finding=next((f for f in data["insights"] if f["id"]==topic),None)
    if finding:
        result=dict(finding,topic=topic)
        if topic=="history":
            result["text"]+=" Districts: "+", ".join(data["history"]["districts"])+"."
        if topic=="quality":
            result["text"]+=" Missing: "+", ".join(data["quality"]["missing"])
        return result
    alerts=[a for a in data["alerts"] if a["status"] in ("ACTIVE","ACKNOWLEDGED")]
    current=[f for f in data["forecasts"] if f["status"]=="CURRENT_ISSUE"]
    replies={
        "alerts":(f"{len(alerts)} open research flags in the local ledger.",[a["id"] for a in alerts] or ["monitor/alerts"]),
        "forecast":(f"{len(current)} reviewed external forecasts within their issue window. Local generation blocked.",["monitor/forecasts"]),
        "model":("Active research model: "+(data["impact"]["active_model"] or "none")+". No forecast accuracy established.",["ml/health"]),
        "hydrology":(f'{len(data["hydrology"]["observations"])} reviewed hydrological records. Live gauges unavailable.',["monitor/hydrology"]),
        "reports":("Use Reports Center to generate a monitoring or alert history export and verify the digest.",["exports"])}
    message,refs=replies.get(topic,("No supported answer. Ask about rainfall, gauges, models, alerts, history or reports.",["monitor/overview"]))
    return dict(topic=topic or "",text=message,sources=refs,limitations="Local research inventory only. No official warnings.")


def route(manager,method,path,query,body):
    try:
        if method=="POST":
            params=json.loads(body,object_pairs_hook=_unique)
            if query or not isinstance(params,dict):
                raise Problem(422,"INVALID_REQUEST")
            if path=="assistant" and set(params)<={"question","context"}:
                return respond(snapshot(manager,{}),params.get("question"),params.get("context",""))
            if params:
                raise Problem(422,"INVALID_REQUEST")
            if path=="check":
                return submit(manager,"manual")
            if path=="forecast":
                raise Problem(409,"FORECAST_MODEL_UNAVAILABLE")
            if re.fullmatch("jobs/"+JOB+"/cancel",path):
                return manager.cancel_queued(path.split("/")[1],"monitor")
            match=re.fullmatch(r"alerts/([a-f0-9]{24})/(acknowledge|resolve)",path)
            if match:
                def apply(state):
                    row=next((a for a in state["alerts"] if a["id"]==match[1]),None)
                    if not row:
                        raise Problem(404,"UNKNOWN_ALERT")
                    try:
                        rules.transition(row,match[2],clock())
                        for note in state["notifications"]:
                            if note["id"]==row["id"]:
                                note["status"]="READ"
                    except ValueError:
                        raise Problem(409,"INVALID_TRANSITION")
                state=ledger(manager.root,apply)
                LOG.info(json.dumps(dict(alert=match[1],action=match[2])))
                return next(a for a in state["alerts"] if a["id"]==match[1])
            raise Problem(404,"UNKNOWN_ENDPOINT")
        if query and path not in ("overview","rainfall","observations","impact","insights"):
            raise Problem(422,"INVALID_QUERY")
        if path in ("alerts","notifications","checks"):
            return dict(records=ledger(manager.root)[path])
        if path=="jobs":
            return dict(records=[manager.status(j) for j in manager.names() if re.fullmatch(JOB,j)][-50:])
        if path in VIEWS or path.startswith("forecasts/"):
            data=snapshot(manager,query)
            if path=="overview":
                return data
            if path.startswith("forecasts/"):
                for item in data["forecasts"]+data["archive"]:
                    if item["id"]==path[10:]:
                        return item
                raise Problem(404,"UNKNOWN_FORECAST")
            return dict(records=data[path]) if isinstance(data[path],list) else data[path]
        raise Problem(404,"UNKNOWN_ENDPOINT")
    except (KeyError,ValueError,TypeError,OSError,AttributeError,OverflowError,RecursionError) as exc:
        raise Problem(409,"MONITOR_EVIDENCE_INVALID") from exc


def report(manager,kind,query):
    data=snapshot(manager,query)
    rows={"monitoring":data["observations"],"hydrology":data["hydrology"]["observations"],
          "forecast":data["forecasts"],"alert_history":data["alerts"],"geographic":data["insights"]}[kind]
    return rows,dict(status="RESEARCH_SNAPSHOT" if rows else "DATA_UNAVAILABLE",
                     inputs=[dict(dataset_id=r["dataset_id"],sha256=r["sha256"]) for r in data["quality"]["inputs"]],
                     interval=data["interval"],impact=data["impact"],providers=data["providers"],
                     forecast_generation=data["forecast_generation"],live=False,as_of=data["as_of"])
