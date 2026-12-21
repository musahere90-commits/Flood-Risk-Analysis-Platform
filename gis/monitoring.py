"""Local research evidence rules. No network, clock or filesystem side effects."""
import math
import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256

UNITS = {"rain_day":"mm/day","level":"m","discharge":"m³/s","inundation":"km²",
         "vegetation":"NDVI","land_cover":"fraction","soil_moisture":"fraction",
         "watershed":"km²","settlements":"count","population":"people","roads":"km",
         "facilities":"count","agriculture":"km²"}
PREDICTABLE = {"rain_day","level","discharge","inundation"}
DEFAULTS = dict(interval_minutes=0,probe=False,notifications=False,rules=[])
CODE = r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}"


def stamp(value):
    t=datetime.fromisoformat(value.replace("Z","+00:00"))
    if t.utcoffset() is None:
        raise ValueError("timezone required")
    return t.astimezone(timezone.utc)


def code(value):
    if not isinstance(value,str) or not re.fullmatch(CODE,value):
        raise ValueError("expected safe reference")
    return value


def number(v):
    if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e12:
        raise ValueError("invalid measurement")
    return v


def config(raw):
    if not isinstance(raw,dict) or raw.keys()-DEFAULTS.keys():
        raise ValueError("settings")
    cfg={**DEFAULTS,**raw}
    delay=cfg["interval_minutes"]
    if type(delay)!=int or (delay!=0 and not 15<=delay<=10080):
        raise ValueError("schedule")
    if any(type(cfg[k])!=bool for k in ("probe","notifications")):
        raise ValueError("switch")
    if not isinstance(cfg["rules"],list) or len(cfg["rules"])>20:
        raise ValueError("rules")
    seen=set()
    for r in cfg["rules"]:
        if (set(r)!={"variable","sensor","threshold","basis","forecast","hours","severity"}
                or r["variable"] not in PREDICTABLE or type(r["forecast"])!=bool
                or type(r["hours"])!=int or not 1<=r["hours"]<=168
                or r["severity"] not in ("REVIEW","ATTENTION")):
            raise ValueError("rule")
        code(r["basis"])
        number(r["threshold"])
        key=(r["variable"],code(r["sensor"]),r["forecast"])
        if key in seen:
            raise ValueError("duplicate rule")
        seen.add(key)
    return cfg


def feed(doc,boundary,now):
    """Validate an offline, operator-reviewed snapshot. Timestamps are canonical UTC."""
    if doc is None:
        return [],[]
    if (doc.get("schema")!="floodscope.monitor.v1" or doc.get("boundary")!=boundary
            or not boundary or doc.get("reviewed") is not True or doc.get("scope")!="swat"
            or doc.get("classification")!="PROVIDER_EVIDENCE"):
        raise ValueError("unverified feed")
    obs,forecasts=[],[]
    ids,keys,stations=set(),set(),{}
    for kind,rows in (("observations",obs),("forecasts",forecasts)):
        source=doc[kind]
        if not isinstance(source,list) or len(source)>250:
            raise ValueError("record limit")
        for raw in source:
            fields=("id","dataset","sensor","provider","reference","resolution","variable","license")
            r={k:code(raw[k]) for k in fields}
            var=r["variable"]
            v=number(raw["value"])
            if (r["id"] in ids or raw["units"]!=UNITS.get(var) or var not in UNITS
                    or raw["quality"]!="VERIFIED" or raw["crs"]!="EPSG:4326"
                    or not re.fullmatch("[a-f0-9]{64}",raw["sha256"])
                    or (var not in ("level","vegetation") and v<0)
                    or (UNITS[var]=="fraction" and v>1) or (var=="vegetation" and abs(v)>1)
                    or (UNITS[var] in ("people","count") and v!=int(v))):
                raise ValueError("invalid observation")
            ids.add(r["id"])
            acquired=stamp(raw["acquired"])
            at=stamp(raw["time"])
            if acquired>now:
                raise ValueError("future acquisition")
            r.update(value=v,units=UNITS[var],quality="VERIFIED",sha256=raw["sha256"],
                     time=at.isoformat(),acquired=acquired.isoformat(),crs="EPSG:4326",area="swat")
            sensor=(r["sensor"],var)
            if stations.setdefault(sensor,r["resolution"])!=r["resolution"]:
                raise ValueError("resolution changed")
            key=(kind,sensor,at)
            if rows is obs:
                if at>acquired:
                    raise ValueError("observation timing")
                r["mode"]="REVIEWED_SNAPSHOT"
            else:
                init,issued,expires=[stamp(raw[k]) for k in ("initialized","issued","expires")]
                horizon=number(raw["horizon_hours"])
                inputs=raw["inputs"]
                if (var not in PREDICTABLE or raw["validated"] is not True or not init<=issued<=acquired
                        or not issued<at<=expires or not 0<horizon<=720
                        or at-init!=timedelta(hours=horizon) or expires-at>timedelta(hours=24)
                        or not isinstance(inputs,list) or not 1<=len(inputs)<=32
                        or len(set(inputs))!=len(inputs) or not set(inputs)<={o["id"] for o in obs
                            if stamp(o["time"])<=init and stamp(o["acquired"])<=issued}):
                    raise ValueError("forecast support")
                r.update({k:code(raw[k]) for k in ("model","version","validation","uncertainty")})
                key+=(r["model"],r["version"],issued)
                r.update(initialized=init.isoformat(),issued=issued.isoformat(),expires=expires.isoformat(),
                         inputs=inputs,horizon_hours=horizon,mode="EXTERNAL_FORECAST",
                         status="EXPIRED" if now>=expires else "PAST_VALID_TIME" if now>=at else "CURRENT_ISSUE")
            if key in keys:
                raise ValueError("duplicate observation")
            keys.add(key)
            rows.append(r)
    return obs,forecasts


def series(rows):
    groups=defaultdict(list)
    for r in rows:
        groups[(r["sensor"],r["variable"])].append(r)
    result=[]
    for (station,var),items in sorted(groups.items()):
        items.sort(key=lambda i:i["time"])
        first,last=items[0],items[-1]
        out=dict(sensor=station,variable=var,units=last["units"],count=len(items),
                 latest=last["time"],first=first["time"],latest_value=last["value"],
                 minimum=min(i["value"] for i in items),maximum=max(i["value"] for i in items),
                 change=last["value"]-first["value"] if len(items)>1 else None,
                 sources=[i["id"] for i in items])
        if var=="rain_day":
            days=[stamp(i["time"]).date() for i in items]
            if len(set(days))!=len(days):
                raise ValueError("duplicate day")
            out["missing_days"]=(days[-1]-days[0]).days+1-len(days)
            out["accumulation_mm"]=None if out["missing_days"] else sum(i["value"] for i in items)
        result.append(out)
    return result


def findings(data):
    rain=data["rainfall"]
    latest=next((r for r in reversed(rain["monthly"]) if r["status"]=="COMPLETE"),None)
    history=data["history"]
    messages=[]
    def add(key,category,text,refs,period,quality,limit,area="swat"):
        messages.append(dict(id=key,category=category,text=text,sources=refs,time=period,
                             quality=quality,limitations=limit,area=area))
    if latest:
        add("rain","OBSERVATION",f'{latest["month"]} Swat mean {latest["mean"]:.2f} mm/month across {latest["valid"]} valid native centres.',
            [latest["source"]["dataset_id"]],latest["month"],"VERIFIED_SAMPLE",
            "Historical monthly accumulation cannot establish current conditions or storm intensity.")
    else:
        add("rain","GAP","No fully sampled monthly rainfall in the selected interval.",
            ["analytics/rainfall"],None,"INCOMPLETE","No interpolation.")
    add("history","CITATIONS",f'{history["observations"]} citations across {len(history["districts"])} districts and {history["publications"]} publications.',
        [history.get("sha256") or "analytics/history"],None,"DOCUMENTARY","Reports may overlap. No cell-level validation.","KP inventory")
    add("coverage","SUPPORT",f'{rain["fully_sampled"]} of {rain["expected"]} selected months fully sampled.',
        ["analytics/comparisons"],data["interval"],rain["status"],"Provisional 2019 Swat. No inference beyond the interval.")
    missing=data["quality"]["missing"]
    add("quality","INVENTORY",f'{len(missing)} required inputs absent in this selection.',
        missing or ["analytics/quality"],data["interval"],"INCOMPLETE" if missing else "CHECK_READINESS",
        "Presence alone does not establish scientific suitability.")
    add("risk","SUGGESTION","Review independent inundation, surveyed dry areas, hazard, exposure and vulnerability evidence.",
        ["readiness","ml/health"],None,"RESEARCH_ONLY","Complete risk assessment is blocked.")
    return messages


def candidates(snapshot,cfg,now):
    """Do not issue operational alerts from historical grids or reports."""
    for gap in snapshot["quality"]["inputs"]:
        if not gap["file_exists"] or gap["validation"]!="VALID":
            yield dict(category="DATA_QUALITY",source=gap["dataset_id"],evidence=gap["state"] if "state" in gap else gap["validation"],
                       rule="Required input missing or invalid",expires=None,severity="REVIEW",model=None)
    for rule in cfg["rules"]:
        fc=rule["forecast"]
        rows=snapshot["forecasts"] if fc else snapshot["observations"]
        items=[r for r in rows if r["variable"]==rule["variable"] and r["sensor"]==rule["sensor"]
               and (not fc or r["status"]=="CURRENT_ISSUE")]
        if not items:
            continue
        latest=max(items,key=lambda r:r.get("issued",r["time"]))
        expiry=stamp(latest.get("issued",latest["time"]))+timedelta(hours=rule["hours"])
        if fc:
            expiry=min(expiry,stamp(latest["expires"]),stamp(latest["time"]))
        if latest["value"]>=rule["threshold"] and now<expiry:
            yield dict(category="FORECAST" if fc else "OBSERVATION",source=latest["dataset"],
                       evidence=latest["id"],rule=rule,expires=expiry.isoformat(),severity=rule["severity"],
                       model=latest.get("model"),units=latest["units"],value=latest["value"],
                       time=latest["time"],sha256=latest["sha256"])


def transition(alert,action,now):
    if action=="acknowledge" and alert["status"]=="ACTIVE":
        alert.update(status="ACKNOWLEDGED",acknowledged=now.isoformat())
    elif action=="resolve" and alert["status"] in ("ACTIVE","ACKNOWLEDGED"):
        alert.update(status="RESOLVED",resolved=now.isoformat())
    else:
        raise ValueError("invalid transition")


def update(state,snapshot,cfg,now):
    import json
    alerts=state["alerts"]
    for item in alerts:
        if item["expires"] and stamp(item["expires"])<=now and item["status"] in ("ACTIVE","ACKNOWLEDGED"):
            item["status"]="EXPIRED"
    if snapshot is None:
        return
    seen={r["id"] for r in alerts}
    for candidate in candidates(snapshot,cfg,now):
        key=sha256(json.dumps(candidate,sort_keys=True).encode()).hexdigest()[:24]
        if key in seen:
            continue
        if len(alerts)>=300:
            raise ValueError("archive alert history")
        alerts.append(dict(candidate,id=key,status="ACTIVE",area="swat",triggered=now.isoformat(),
                           acknowledged=None,resolved=None,scope="RESEARCH ONLY"))
        seen.add(key)
        if cfg["notifications"]:
            state["notifications"].append(dict(id=key,channel="DASHBOARD",status="INBOX",created=now.isoformat()))
