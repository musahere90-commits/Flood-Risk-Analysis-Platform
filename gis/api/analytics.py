"""Read-only analytics routes. One inventory snapshot per analytical request."""
from . import service, products
from .schemas import Problem, interval
from ..analysis import intelligence as research
from ..intake import months

VIEWS = {"summary", "rainfall", "quality", "spatial", "comparisons", "insights",
         "history", "districts"}


def evidence() -> dict:
    notes = service.pipeline.NOTES
    for file in (notes, notes.with_suffix(".json")):
        if file.resolve()!=file.absolute():
            raise Problem(409, "ANALYTICS_UNVERIFIED")
        if file.exists() and file.stat().st_size > products.LIMIT:
            raise Problem(413, "PRODUCT_TOO_LARGE")
    try:
        citations = service.citations()
    except FileNotFoundError:
        return dict(records=[], sha256=None, status="DATA_UNAVAILABLE")
    if len(citations["records"]) > 1000:
        raise Problem(413, "TOO_MANY_OBSERVATIONS")
    return dict(citations, status="AVAILABLE" if citations["records"] else "DATA_UNAVAILABLE")


def analyze(view: str, query: dict) -> dict:
    if view not in VIEWS:
        raise Problem(404, "UNKNOWN_ENDPOINT")
    if view in {"history", "districts"}:
        if query:
            raise Problem(422, "INVALID_QUERY")
        records = evidence()
        history = research.historical(records)
        if view == "districts":
            return dict(sha256=records["sha256"], status=records["status"],
                        districts=history["districts"])
        return dict(records, summary=history)
    if query.keys()-{"start","end"} or ("end" in query and "start" not in query):
        raise Problem(422, "INVALID_QUERY")
    start, end = interval(query)
    if len(months(start, end)) > 24:
        raise Problem(422, "INVALID_INTERVAL")
    root = service.inventory.ROOT/"data/raw"
    if root.resolve()!=root.absolute():
        raise Problem(409, "INTEGRITY_FAILURE")
    # The shared inventory scans sibling files for duplicates, including outside
    # the interval. Bound that work before invoking expensive provider decoders.
    from ..acquire import manifest
    jobs = manifest()
    for kind, limit in (("chirps", 120), ("srtm", 12), ("rivers", 4)):
        folder = (root/jobs[kind]["path"]).parent
        if folder.resolve()!=folder.absolute():
            raise Problem(409, "INTEGRITY_FAILURE")
        if folder.exists():
            for i, _ in enumerate(folder.iterdir()):
                if i >= limit*2+8:
                    raise Problem(413, "INVENTORY_TOO_LARGE")
    data = service.inventory_view("inventory", start, end)
    quality = research.quality(data)
    if view == "quality":
        return quality
    areas = [service.pipeline.resolve_aoi(key, raw_root=root)
             for key in ("swat", "development-window")]
    result = research.spatial(data, root, areas, service.pipeline.DEFAULTS)
    comparisons = result["comparisons"]
    if view in result:
        return result[view]
    if view == "spatial":
        return dict(aoi=comparisons["areas"][0], monthly=[
            dict(month=r["month"],dataset_id=r["dataset_id"],**r["swat"])
            for r in comparisons["monthly"]])
    history = research.historical(evidence())
    findings = research.insights(result["rainfall"], history, quality)
    if view == "insights":
        return dict(insights=findings)
    return dict(result, quality=quality, history=history, insights=findings,
                interval=[start, end], boundary=data.get("boundary"))


def dispatch(view: str, query: dict) -> dict:
    try:
        return products.bounded(analyze(view, query))
    except (ValueError, KeyError, OSError) as exc:
        raise Problem(409, "ANALYTICS_UNVERIFIED") from exc
