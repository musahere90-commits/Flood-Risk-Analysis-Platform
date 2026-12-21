"""Explicit, uncalibrated susceptibility policy. No silent weight redistribution."""
from calendar import monthrange
import math

import numpy as np


def indicator(source, unit, definition, limits, anchors, direction, support):
    return dict(source=source, unit=unit, definition=definition, limits=limits,
                anchors=anchors, direction=direction, support=support)


RAIN = "AOI mean of native 0.05 degree centres"
INDICATORS = {
    "rain_mm": indicator("chirps","mm/month","Monthly accumulation", [0,10000],[0,400],"higher",RAIN),
    "daily_equivalent": indicator("chirps","mm/day","Monthly depth divided by calendar days",
                                  [0,360],[0,14],"higher",RAIN),
    "anomaly_mm": indicator("chirps","mm","Departure from qualified calendar baseline",
                            [-10000,10000],[-100,200],"higher",RAIN),
    "annual_mm": indicator("chirps","mm/year","Complete calendar accumulation",
                           [0,120000],[0,2500],"higher",RAIN),
    "elevation_m": indicator("srtm","m","Lower terrain as a pooling proxy",
                             [-500,9000],[300,3000],"lower","projected DEM"),
    "slope_deg": indicator("srtm","degrees","Gentler slope as a pooling proxy",
                           [0,90],[0,30],"lower","projected DEM gradient"),
    "distance_m": indicator("rivers","m","Proximity to clipped reaches",
                            [0,None],[0,5000],"lower","projected distance grid"),
    "density": indicator("rivers","km/km2","Clipped river length per AOI area",
                         [0,None],[0,2],"higher","AOI-wide vector summary")
}
DEFAULTS = dict(weights=dict(rain_mm=1,elevation_m=1,slope_deg=1,distance_m=1),
                thresholds=[0.33,0.67], minimum_coverage=0.8, perturbation=0.2, anchors={})


def number(v):
    return type(v) in (int,float) and math.isfinite(v)


def weights(raw):
    if (not isinstance(raw,dict) or not raw or raw.keys()-INDICATORS.keys()
            or any(not number(v) or v<0 for v in raw.values())):
        raise ValueError("expected known indicators with finite nonnegative weights")
    total = sum(raw.values())
    if not number(total) or total <= 0:
        raise ValueError("positive finite weight sum required")
    active = {k:raw[k]/total for k in sorted(raw) if raw[k]>0}
    if "daily_equivalent" in active and "rain_mm" in active:
        raise ValueError("daily equivalent duplicates monthly accumulation")
    return active


def configure(overrides=None):
    if overrides is None:
        overrides = {}
    if not isinstance(overrides,dict) or overrides.keys()-DEFAULTS.keys():
        raise ValueError("unknown assessment setting")
    cfg = {**DEFAULTS,**overrides}
    cfg["normalized"] = weights(cfg["weights"])
    for key in ("perturbation","minimum_coverage"):
        if not number(cfg[key]) or not 0 < cfg[key] <= 1:
            raise ValueError(f"{key} must be in (0,1]")
    if cfg["perturbation"]==1:
        raise ValueError("perturbation must be below one")
    cuts = cfg["thresholds"]
    if (not isinstance(cuts,list) or not 1<=len(cuts)<=20 or
            not all(number(x) and 0<x<1 for x in cuts) or sorted(set(cuts))!=cuts):
        raise ValueError("thresholds must be strictly increasing inside (0,1)")
    custom = cfg["anchors"]
    if not isinstance(custom,dict) or custom.keys()-INDICATORS.keys():
        raise ValueError("unknown normalization anchors")
    cfg["anchors"] = {k:custom.get(k,v["anchors"]) for k,v in INDICATORS.items()}
    for pair in cfg["anchors"].values():
        if not isinstance(pair,list) or len(pair)!=2 or not all(map(number,pair)) or pair[0]>=pair[1]:
            raise ValueError("each anchor pair needs finite increasing values")
    cfg.update(method="Clipped linear weighted sum", calibration="PROVISIONAL_UNCALIBRATED",
               missing_policy="All positive-weight inputs required at every scored location")
    return cfg


def normalize(name,value,cfg):
    spec = INDICATORS[name]
    x = np.asarray(value,dtype=float)
    lo,hi = spec["limits"]
    if np.any(np.isinf(x) | (x<lo)) or (hi is not None and np.any(x>hi)):
        raise ValueError(f"invalid physical range for {name}")
    a,b = cfg["anchors"][name]
    scaled = np.clip((x-a)/(b-a),0,1)
    return scaled if spec["direction"]=="higher" else 1-scaled


def scenarios(cfg):
    for key in cfg["normalized"]:
        for sign in (-1,1):
            changed = cfg["normalized"].copy()
            changed[key] *= 1+sign*cfg["perturbation"]
            yield key+("-" if sign<0 else "+"),weights(changed)


def score(values,cfg):
    active = cfg["normalized"]
    scaled = {k:normalize(k,values.get(k),cfg) for k in active}
    def combine(w):
        return sum(w[k]*scaled[k] for k in w)
    index = np.asarray(combine(active))
    classes = classify(index,cfg)
    changes = {key:combine(w) for key,w in scenarios(cfg)}
    return index,classes,changes


def classify(index,cfg):
    return np.where(np.isfinite(index),1+np.digitize(index,cfg["thresholds"]),np.nan)


def values_for(row):
    values = {k:row.get(k) for k in INDICATORS}
    if number(values["rain_mm"]):
        values["daily_equivalent"] = values["rain_mm"]/monthrange(*map(int,row["month"].split("-")))[1]
    return {k:v if number(v) else None for k,v in values.items()}


def summary(values,cfg):
    index,classes,changes = score(values,cfg)
    if not np.isfinite(index):
        return dict(status="DATA_UNAVAILABLE",index=None,scenarios=None)
    results = {key:dict(index=float(val),ordinal=int(classify(val,cfg))) for key,val in changes.items()}
    return dict(status="SCREENED",index=float(index),ordinal=int(classes),scenarios=results,
                max_absolute_shift=max(abs(float(index-val)) for val in changes.values()),
                class_changes=sum(v["ordinal"]!=int(classes) for v in results.values()))


EXPOSURE = ("population","buildings","roads","bridges","critical_facilities","healthcare")
VULNERABILITY = ("infrastructure_condition","fragility","social_vulnerability")


def readiness(history, evidence=()):
    """Future reviewed evidence may enter a separate alignment and suitability review."""
    def status(group, kinds):
        candidates = [item for item in evidence if item.get("kind") in kinds]
        if not candidates:
            return group+"_DATA_UNAVAILABLE"
        return group+"_REVIEW_REQUIRED"
    return dict(exposure=status("EXPOSURE",EXPOSURE),vulnerability=status("VULNERABILITY",VULNERABILITY),
                hazard="HAZARD_DATA_UNAVAILABLE",risk="RISK_ASSESSMENT_BLOCKED",
                future_sources=dict(exposure=EXPOSURE,vulnerability=VULNERABILITY),
                validation="INDEPENDENT_LABELS_REQUIRED",citation_observations=history.get("observations"),
                documented_coordinates=history.get("coordinates"),overlap_review=history.get("overlap_review"),
                requirements=["Independent dated inundation footprints and non-flood reference samples",
                              "Review positional accuracy, event independence and spatial/temporal holdouts",
                              "Hazard frequency and intensity, aligned asset inventories and vulnerability functions"])
