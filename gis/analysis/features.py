"""AOI-month support. No pixel joins, event labels or risk scores."""
import json

import numpy as np
import pandas as pd

SCHEMA = {
    "feature_id":"AOI key and month", "aoi":"configuration key", "month":"YYYY-MM",
    "rain_mm":"mean of native CHIRPS centres", "annual_mm":"complete year or null",
    "maximum_month_mm":"maximum observed monthly mean in year",
    "seasonal_mm":"complete seasonal totals by season or null",
    "anomaly_mm":"same calendar month comparison or null",
    "elevation_m":"projected mean", "slope_deg":"projected mean",
    "aspect_deg":"circular mean when defined", "elevation_class":"modal category",
    "distance_m":"mean distance among cells within cutoff", "distance_coverage_pct":"within cutoff",
    "zone":"modal observed distance band", "density":"km per square km",
    "historical_mentions":"district mentions across citation inventory, no temporal join",
    "confidence_counts":"source confidence among district mentions",
    "coordinate_count":"district mentions with coordinates",
    "missing":"unavailable attributes", "sources":"input identifiers", "job":"provenance key"
}


def validate(frame):
    if frame.empty or set(frame) != set(SCHEMA) or frame.feature_id.duplicated().any():
        raise ValueError("empty, duplicate or inconsistent feature schema")
    for field, low, high in (("rain_mm",0,10000),("elevation_m",-500,9000),("slope_deg",0,90),
                             ("distance_m",0,np.inf),("density",0,np.inf),("distance_coverage_pct",0,100),
                             ("maximum_month_mm",0,10000),("elevation_class",1,np.inf),("zone",1,np.inf)):
        if not (np.isfinite(frame[field]) & frame[field].between(low,high)).all():
            raise ValueError(f"invalid or missing {field}")
    for field,lo,hi in (("aspect_deg",0,360),("annual_mm",0,120000),("anomaly_mm",-10000,10000)):
        if not frame[field].dropna().between(lo,hi).all():
            raise ValueError(f"invalid {field}")
    if frame[["sources","job","feature_id","aoi","month"]].isna().any().any():
        raise ValueError("missing identity or provenance")
    if not frame.sources.str.len().gt(0).all() or not frame.job.str.len().gt(0).all():
        raise ValueError("missing feature provenance")


def combine(ctx, results, out):
    rain, dem, river = (results[k] for k in ("rainfall","terrain","rivers"))
    history = results.get("historical",{})
    if dem["crs"] != river["crs"] or dem["crs"] != ctx["target_crs"]:
        raise ValueError("metric CRS mismatch")
    if dem["elevation_m"]["missing"] or not dem["slope_deg"]["valid"]:
        raise ValueError("terrain coverage incomplete")
    dist = river["distance_m"]
    annual = {str(r["year"]):r for r in rain["annual"]}
    anomaly = {r["month"]:r["anomaly_mm"] for r in rain["anomalies"]}
    key = ctx["aoi"]["key"]
    rows = []
    for r in rain["monthly"]:
        if r["missing"]:
            raise ValueError("partial rainfall mask cannot support combined features")
        date = r["month"]
        year = annual[date[:4]]
        season = {s["season"]:s["total_mm"] for s in rain["seasonal"] if date in s["months"].split()}
        record = dict(feature_id=key+"/"+date,aoi=key,month=date,rain_mm=r["mean"],
                      annual_mm=year["total_mm"],maximum_month_mm=year["max_mm"],
                      seasonal_mm=json.dumps(season,sort_keys=True) if season else None,
                      anomaly_mm=anomaly[date], elevation_m=dem["elevation_m"]["mean"],
                      slope_deg=dem["slope_deg"]["mean"],aspect_deg=dem["aspect_deg"]["circular_mean"],
                      elevation_class=int(np.argmax(dem["classes"]["elevation"]))+1,
                      distance_m=dist["mean"],distance_coverage_pct=100-dist["nodata_percent"],
                      zone=int(np.argmax(dist["zone_counts"]))+1,density=river["density_km_per_km2"],
                      historical_mentions=history.get("district_mentions"),
                      confidence_counts=json.dumps(history["district_confidence"],sort_keys=True)
                      if history.get("district_mentions") is not None else None,
                      coordinate_count=history.get("district_coordinate_count"),
                      sources="|".join(ctx["eligible_ids"]),job=ctx["job"])
        record["missing"] = "|".join(k for k,v in record.items() if v is None)
        rows.append(record)
    frame = pd.DataFrame(rows)
    validate(frame)
    if set(frame.month) != set(ctx["months"]):
        raise ValueError("incomplete temporal support")
    frame.to_csv(out/"aoi-month.csv",index=False)
    return dict(rows=len(frame), support="AOI-month",schema=SCHEMA,
                with_missing_optional=int(frame.missing.ne("").sum()))
