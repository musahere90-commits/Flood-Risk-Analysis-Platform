"""Strict JSON contracts. Paths and acquisition options are never accepted."""
import json
import re
from uuid import uuid4

from ..alignment import _unique
from ..assessment import model
from ..intake import months


class Problem(Exception):
    def __init__(self, status, code):
        self.status, self.code = status, code
        super().__init__(code)


def identifier(value):
    if (not isinstance(value, str) or not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", value)
            or re.fullmatch("CON|AUX|PRN|NUL|COM[0-9]|LPT[0-9]", value, re.I)):
        raise Problem(422, "INVALID_ID")
    return value


def interval(data):
    start = data.get("start", "2022-08")
    end = data.get("end", start)
    if not isinstance(start,str) or not isinstance(end,str):
        raise Problem(422,'INVALID_INTERVAL')
    try:
        if len(months(start, end)) > 120:
            raise ValueError()
    except (TypeError, ValueError):
        raise Problem(422, "INVALID_INTERVAL")
    return start, end


def submission(kind, body):
    try:
        d = json.loads(body.decode(), object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        raise Problem(400, "INVALID_JSON")
    fields = {"analysis": {"start","end"}, "workflow": {"start","end","month"},
              "assessment": {"source_job","month","configuration"}}[kind]
    if not isinstance(d, dict) or d.keys() - fields - {"job","aoi"}:
        raise Problem(422, "INVALID_FIELDS")
    job = identifier(d.get("job", "api-"+uuid4().hex))
    if len(job) > 60:
        raise Problem(422, "INVALID_ID")
    if d.get("aoi", "swat") != "swat":
        raise Problem(422, "UNSUPPORTED_PROCESSING_AOI")
    if "month" in d:
        interval({"start": d["month"]})
    if kind == "assessment":
        identifier(d.get("source_job"))
        cfg = d.get("configuration", {})
        try:
            if not isinstance(cfg, dict) or cfg.keys()-{"weights","thresholds","minimum_coverage","perturbation"}:
                raise ValueError()
            model.configure(cfg)
        except (ValueError, TypeError, OverflowError, AttributeError):
            raise Problem(422, "INVALID_CONFIGURATION")
    else:
        d["start"], d["end"] = interval(d)
        if "month" in d and not d["start"] <= d["month"] <= d["end"]:
            raise Problem(422, "INVALID_MONTH")
    return dict(d, job=job, aoi="swat", kind=kind)


def public(value):
    """Filter internal paths and diagnostics, including those in older CLI records."""
    if isinstance(value, dict):
        return {k: public(v) for k,v in value.items()
                if not re.search(r"(?i)password|token|secret|authorization|api[_-]?key|credential", k)
                and k not in {"path","receipt","outputs","source_url","errors","issue","artifacts","source_artifacts"}}
    if isinstance(value, (list, tuple)):
        return [public(v) for v in value]
    if isinstance(value, str) and re.fullmatch(r"https://rms\.pdma\.gov\.pk/ViewDSR\.aspx\?DSRID=[0-9]+", value):
        return value
    if isinstance(value, str) and re.fullmatch(
            r"https://(?:www\.ndma\.gov\.pk|data\.chc\.ucsb\.edu|www\.chc\.ucsb\.edu|"
            r"www\.hydrosheds\.org|data\.hydrosheds\.org|data\.nasa\.gov|www\.geoboundaries\.org)"
            r"/[\w./-]*(?:#page=[0-9]+)?", value):
        return value
    if isinstance(value, str) and re.fullmatch(r"/api/v1/reports/[a-zA-Z0-9_-]{1,64}", value):
        return value
    if isinstance(value, str) and re.search(r"(?i)([a-z]:[\\/]|\\|(?:^|\s)/|https?://\S*[?@]|token=|password=)", value):
        return "[redacted]"
    return value
