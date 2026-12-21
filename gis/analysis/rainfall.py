"""Native-grid rainfall and explicitly qualified AOI calendar summaries."""
import json
from tempfile import TemporaryDirectory
from pathlib import Path

import numpy as np
import pandas as pd

from ..environment import rainfall_samples
from ..intake import months
from .spatial import Samples


def period(values, expected):
    usable = [values[d] for d in expected if d in values]
    missing = [d for d in expected if d not in values]
    return dict(status="COMPLETE" if not missing else "PARTIAL" if usable else "INELIGIBLE",
                missing=" ".join(missing), missing_count=len(missing),
                completeness_percent=100*len(usable)/len(expected),
                total_mm=sum(usable) if not missing else None,
                partial_mm=sum(usable) if usable and missing else None,
                mean_mm=float(np.mean(usable)) if usable else None,
                min_mm=min(usable,default=None), max_mm=max(usable,default=None),
                stddev_mm=float(np.std(usable)) if usable else None)


def calendar(rows, params):
    dates = months(params["start"],params["end"])
    values = {r["month"]:r["mean"] for r in rows if r["missing"] == 0}
    if len({r["month"] for r in rows}) != len(rows):
        raise ValueError("duplicate monthly observation")
    annual, seasonal, anomalies = [], [], []
    years = sorted({int(d[:4]) for d in dates})
    for year in years:
        annual.append(dict(year=year, **period(values,[f"{year}-{m:02}" for m in range(1,13)])))
    for name, season in params["seasons"].items():
        for year in range(years[0]-1,years[-1]+1):
            expected = [f"{year+int(m<season[0])}-{m:02}" for m in season]
            if set(expected).intersection(dates):
                seasonal.append(dict(season=name,start_year=year,months=" ".join(expected),
                                     **period(values,expected)))
    baseline = months(*params["baseline"]) if params["baseline"] else []
    for date in dates:
        required = [d for d in baseline if d[5:] == date[5:]]
        obs = [values[d] for d in required if d in values]
        valid = len(obs) == len(required) and len(obs) >= params["minimum_years"]
        ref = float(np.mean(obs)) if valid else None
        diff = values[date]-ref if valid and date in values else None
        anomalies.append(dict(month=date, baseline_n=len(obs), expected_n=len(required),
                              baseline_mean_mm=ref, anomaly_mm=diff,
                              anomaly_percent=100*diff/ref if diff is not None and ref else None,
                              status="AVAILABLE" if diff is not None else "UNAVAILABLE"))
    return annual, seasonal, anomalies


def analyze(aoi, files, params, out):
    rows = []
    for date, path, nd in sorted(files):
        with TemporaryDirectory() as tmp:
            sample = Samples(Path(tmp)/"values")
            def add(values):
                if (values < 0).any() or (values > 10000).any():
                    raise ValueError("invalid precipitation in AOI")
                sample.add(values)
            cells = []
            count = rainfall_samples(path,aoi,nd,add,cells=cells)
            if count["total"] is None:
                raise ImportError("GDAL gdal_translate or Rasterio required")
            rows.append(dict(month=date,**sample.summary(count["total"]),
                             pixel_value_sum_mm=sample.sum))
            # Store native centres only. Missing cells remain transparent.
            with (out/f"{date}.json").open("x",encoding="utf8") as dst:
                json.dump(dict(month=date,cells=cells,crs="EPSG:4326",step=.05,
                               nodata=nd,units="mm/month"),dst,allow_nan=False)
    annual, seasonal, anomalies = calendar(rows,params)
    for name, group in (("monthly",rows),("annual",annual),("seasonal",seasonal),("anomalies",anomalies)):
        if group:
            pd.DataFrame(group).to_csv(out/(name+".csv"),index=False)
    return dict(monthly=rows,annual=annual,seasonal=seasonal,anomalies=anomalies,
                support="Unweighted native 0.05 degree AOI cell centres, mm. Pixel sum is not volume.",
                complete_months=sum(r["missing"]==0 for r in rows))
