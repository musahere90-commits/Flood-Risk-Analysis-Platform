"""Descriptive, read-only research views. No inferred events or risk labels."""
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Callable, TypedDict

import numpy as np
from pyproj import CRS

from ..acquire import digest
from ..alignment import AOI
from ..environment import extent_coverage, rainfall_samples
from ..intake import months
from ..quality import verified
from .rainfall import calendar
from .spatial import Samples

# Half-open descriptive bins in mm/month. Never use them as hazard thresholds.
BREAKS = (50, 100, 150, 200, 250, 300)


class Evidence(TypedDict):
    records: list[dict]
    sha256: str | None


class Insight(TypedDict):
    text: str
    target: str
    sources: list[str]


def groups(records: list[dict], key: Callable[[dict], str | None]) -> dict[str, list[str]]:
    index = defaultdict(list)
    for record in records:
        index[key(record) or "Unknown"].append(record["record_id"])
    return dict(sorted(index.items()))


def historical(evidence: Evidence) -> dict:
    """Keep every observation and return stable links into the citation inventory."""
    rows = evidence["records"]
    ids = [r["record_id"] for r in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("ambiguous citation identifiers")
    publications = groups(rows, lambda r: r.get("reference"))
    districts = groups(rows, lambda r: r.get("district"))
    same_day, fingerprints = defaultdict(list), defaultdict(list)
    missing = dict(coordinates=[], affected=[], event_date=[], published=[], location=[])
    for r in rows:
        key = r["record_id"]
        for field in ("affected", "event_date", "published", "location"):
            if r.get(field) in (None, ""):
                missing[field].append(key)
        if any(r.get(k) is None for k in ("latitude", "longitude")):
            missing["coordinates"].append(key)
        if r.get("possible_overlap", True) and r.get("district") and r.get("event_date"):
            same_day[r["district"], r["event_date"]].append(key)
        fields = ("reference", "district", "event_date", "location", "description")
        if all(r.get(k) for k in fields):
            fingerprint = tuple(" ".join(r[k].casefold().split()) for k in fields)
            fingerprints[fingerprint].append(key)
    return dict(
        observations=len(rows), publications=sum(k != "Unknown" for k in publications),
        sha256=evidence["sha256"], districts=districts,
        by_publication=[dict(reference=k, record_ids=v) for k, v in publications.items()],
        by_month=groups(rows, lambda r: (r.get("event_date") or "")[:7]),
        by_agency=groups(rows, lambda r: r.get("source")),
        confidence=groups(rows, lambda r: r.get("confidence")),
        precision=groups(rows, lambda r: r.get("location_quality")),
        missing=missing, completeness_pct={
            k: 100*(len(rows)-len(v))/len(rows) if rows else None for k, v in missing.items()},
        potential_duplicates=[v for v in fingerprints.values() if len(v)>1],
        overlaps=[dict(district=k[0], date=k[1], record_ids=v)
                  for k, v in sorted(same_day.items()) if len(v)>1],
        conflicts=[r["record_id"] for r in rows if r.get("source_conflict")],
        scope="Citation observations may overlap. Independence is unverified.")


def distribution(values: np.ndarray) -> np.ndarray:
    if not np.isfinite(values).all() or np.any((values < 0) | (values > 10000)):
        raise ValueError("invalid rainfall sample")
    return np.bincount(np.searchsorted(BREAKS, values, side="right"), minlength=len(BREAKS)+1)


def sample(path: Path, aoi: AOI, spatial: dict) -> dict:
    footprint = extent_coverage(aoi, [spatial["bounds"]])
    bins = np.zeros(len(BREAKS)+1, dtype=np.int64)
    with TemporaryDirectory() as tmp:
        samples = Samples(Path(tmp)/"cells")

        def accept(values):
            bins[:] += distribution(values)
            samples.add(values)

        counts = rainfall_samples(path, aoi, spatial["nodata"], accept)
        total = counts["total"]
        if not total or not samples.count:
            return dict(status="DATA_UNAVAILABLE", footprint=footprint, total=total,
                        valid=0 if total else None, missing=counts.get("nodata"),
                        spatial_percent=0 if total else None)
        if samples.count + counts["nodata"] != total or bins.sum() != samples.count:
            raise ValueError("inconsistent sample counts")
        return dict(status="COMPLETE" if total == samples.count else "PARTIAL",
                    footprint=footprint, total=total, spatial_percent=100*samples.count/total,
                    counts=bins.tolist(), **samples.summary(total))


def rainfall(rows: list[dict], start: str, end: str, settings: dict) -> dict:
    """Use only fully sampled months for totals, including a whole year or season."""
    complete = [r for r in rows if r["status"] == "COMPLETE"]
    params = dict(settings, start=start, end=end, baseline=None)
    if len({r["month"] for r in rows}) != len(rows):
        raise ValueError("ambiguous monthly grid")
    annual, seasonal, _ = calendar(complete, params)
    requested = months(start, end)
    present = {r["month"] for r in complete}
    if not present.issubset(requested):
        raise ValueError("observation outside interval")
    for entry in annual + seasonal:
        entry.pop("partial_mm")
    return dict(method="Native cell centres, unweighted cell statistics",
                status="COMPLETE" if len(present)==len(requested) else
                "PARTIAL" if rows else "DATA_UNAVAILABLE",
                units="mm/month", breaks_mm=BREAKS, monthly=rows, expected=len(requested),
                fully_sampled=len(present), completeness_pct=100*len(present)/len(requested),
                missing_or_partial=[m for m in requested if m not in present],
                annual=annual, seasonal=seasonal, anomaly="NO_CONFIGURED_BASELINE")


def spatial(data: dict, root: Path, areas: list[AOI], settings: dict) -> dict:
    swat, window = areas
    if not swat.sha256 or data["aoi"]["sha256"] != swat.sha256:
        raise ValueError("boundary changed")
    rows, comparisons = [], []
    for r in data["files"]:
        if r["kind"] != "chirps" or not r["required"] or not verified(r):
            continue
        date = r["temporal_coverage"]
        if date in data["duplicate_months"]:
            continue
        path = root/r["path"]
        receipt = path.with_name(path.name+".download.json")
        if any(f.resolve()!=f.absolute() or not f.is_relative_to(root) for f in (path,receipt)):
            raise ValueError("unsafe source")
        meta = r["spatial"]
        if not all(CRS(meta["crs"]).equals(a.crs, ignore_axis_order=True) for a in areas):
            raise ValueError("incompatible geographic support")
        first, second = [sample(path, a, meta) for a in areas]
        prior = meta.get("aoi_samples") or {}
        if first["total"] != prior.get("total") or first["missing"] != prior.get("nodata"):
            raise ValueError("sample counts disagree with inventory")
        if digest(path)!=r["sha256"] or digest(receipt)!=r["receipt_sha256"]:
            raise ValueError("source changed during sampling")
        provenance = {k:r[k] for k in ("dataset_id","provider","version","sha256","receipt_sha256",
                                         "retrieved","crs","bounds","resolution","nodata")}
        rows.append(dict(month=date, source=provenance, **first))
        comparable = first["status"] == second["status"] == "COMPLETE"
        comparisons.append(dict(crs_compatible=True, month=date, dataset_id=r["dataset_id"], swat=first,
                                development_window=second, difference_mm=(
                                    first["mean"]-second["mean"] if comparable else None)))
    rows.sort(key=lambda r:r["month"])
    return dict(rainfall=rainfall(rows,*data["range"],settings),
                comparisons=dict(areas=[dict(key=a.key,name=a.name,area_km2=a.area_km2,
                    crs=a.crs.to_string(),bounds=a.bounds,provisional=a.provisional,
                    year=a.reference_year,sha256=a.sha256) for a in areas],
                    monthly=sorted(comparisons,key=lambda r:r["month"]),
                    method="Swat minus development window. Different spatial supports, not a time trend."))


def quality(data: dict) -> dict:
    fields = ("dataset_id","kind","version","provider","sha256","retrieved","state","file_exists","registration",
              "validation","quality","checks","blockers","crs","resolution","ready")
    inputs = [{k:r.get(k) for k in fields} for r in data["files"] if r["required"]]
    return dict(inputs=inputs, missing=[r["dataset_id"] for r in inputs if not r["file_exists"]],
                readiness=data["readiness"], compatibility=data["compatibility"],
                valid_elevation_pct=data["elevation_posts"]["percent"],
                risk="RISK_ASSESSMENT_BLOCKED")


def insights(rain: dict, history: dict, checks: dict) -> list[Insight]:
    items: list[Insight] = []
    if rain["monthly"]:
        r = rain["monthly"][-1]
        if r.get("mean") is not None:
            items.append(dict(text=f'{r["month"]} Swat mean {r["mean"]:.2f} mm across {r["valid"]} valid centres.',
                              target="datasets", sources=[r["source"]["dataset_id"]]))
    else:
        items.append(dict(text="No eligible rainfall samples in this interval.",
                          target="datasets", sources=["rainfall"]))
    if rain["fully_sampled"] == 1:
        items.append(dict(text="One fully sampled month cannot establish a rainfall trend.",
                          target="datasets", sources=["rainfall"]))
    if history.get("observations"):
        items.append(dict(text=f'{history["observations"]} observations across {history["publications"]} publications. '
                          f'{len(history["missing"]["coordinates"])} lack coordinates.',
                          target="evidence", sources=[history["sha256"]]))
        districts = [name for name in history["districts"] if name != "Unknown"]
        if districts:
            items.append(dict(text="Districts cited: " + ", ".join(districts) + ".",
                              target="evidence", sources=[history["sha256"]]))
        overlap_count = len(history["overlaps"])
        if overlap_count:
            items.append(dict(text=f"Same-day district groups to review: {overlap_count}. All records retained.",
                              target="evidence", sources=[k for g in history["overlaps"] for k in g["record_ids"]]))
    missing = checks["missing"]
    if missing:
        items.append(dict(text=f"{len(missing)} required originals missing for this interval.",
                          target="datasets", sources=missing))
    tiles = [key for key in missing if key.startswith("srtm/")]
    if tiles:
        items.append(dict(text="Terrain unavailable. Required NASA elevation tiles are missing.",
                          target="datasets", sources=tiles))
    items.append(dict(text="Full risk remains blocked pending hazard, exposure, vulnerability and validation evidence.",
                      target="assessment", sources=["readiness"]))
    return items
