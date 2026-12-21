"""Bounded downloads. Publish complete files via exclusive, same-volume links."""
import hashlib
import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
from zipfile import ZipFile

import requests

DEFAULT = Path(__file__).resolve().parents[1] / "data/datasets.json"
CATEGORIES = {"boundaries", "rainfall", "dem", "rivers", "flood_events"}


def manifest(path: Path = DEFAULT) -> dict:
    """Reject duplicate keys, unsafe paths, embedded credentials and unbounded jobs."""
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate manifest key")
        return result

    jobs = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique)
    seen = set()
    if not isinstance(jobs, dict) or not jobs:
        raise ValueError("empty or invalid manifest")
    for name, job in jobs.items():
        if not isinstance(job, dict) or not {"version", "url", "path", "limit", "mode"} <= job.keys():
            raise ValueError(f"{name}: incomplete manifest")
        url = urlsplit(job["url"])
        parts = job["path"].split("/")
        if (not job["version"].strip() or url.scheme != "https" or not url.hostname
                or url.username is not None or re.search("token|password|signature|api.?key", url.query, re.I)
                or len(parts) < 2 or parts[0] not in CATEGORIES
                or any(not re.fullmatch(r"[\w-][\w.-]*", p) or p.endswith(".") for p in parts)
                or job["path"].lower() in seen or type(job["limit"]) is not int
                or not 0 < job["limit"] <= 120_000_000
                or job["mode"] not in {"manual", "existing", "terms", "fetch", "metadata"}
                or (job["mode"] == "metadata" and (job["limit"] > 1_000_000 or parts[-1][-5:] != ".json"))
                or ("sha256" in job and not re.fullmatch("[a-f0-9]{64}", job["sha256"]))):
            raise ValueError(f"{name}: unsafe or invalid manifest")
        seen.add(job["path"].lower())
    return jobs


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(262144), b""):
            h.update(block)
    return h.hexdigest()


def register_tile(root: Path, retrieved: str, source: str, checksum: str) -> Path:
    """Attach an exclusive receipt to a manually acquired NASA granule."""
    from .registry import register

    return register("srtm", root / manifest()["srtm"]["path"], root,
                    source=source, retrieved=retrieved, checksum=checksum)


def verify(path: Path, job: dict, expected: str | None = None) -> str:
    if not 0 < path.stat().st_size <= job["limit"]:
        raise ValueError("empty or oversized file")
    actual = digest(path)
    for checksum in (expected, job.get("sha256")):
        if checksum and actual != checksum:
            raise ValueError(f"SHA-256 mismatch for {job['path']}")
    suffix = Path(job["path"]).suffix.lower()
    if suffix == ".zip":
        with ZipFile(path) as archive:
            if (not archive.namelist() or sum(i.file_size for i in archive.infolist()) > 1_500_000_000
                    or archive.testzip() is not None):
                raise ValueError("bad or oversized archive")
    elif suffix in {".json", ".geojson"}:
        obj = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(obj, dict) or "error" in obj or "errors" in obj:
            raise ValueError("invalid JSON or API error")
        if job["mode"] == "metadata" and job["path"].endswith("/catalog.json"):
            if not obj.get("feed", {}).get("entry"):
                raise ValueError("no matching granules in catalog response")
        if job["mode"] == "metadata" and job["path"].endswith("/layer.json"):
            fields = {field.get("name") for field in obj.get("fields", [])}
            if obj.get("geometryType") != "esriGeometryPolygon" or not {"ADM2_EN", "ADM2_PCODE"} <= fields:
                raise ValueError("unexpected service layer")
    elif suffix in {".tif", ".tiff"}:
        with path.open("rb") as f:
            if f.read(4) not in (b"II*\0", b"MM\0*", b"II+\0", b"MM\0+"):
                raise ValueError("expected TIFF, check for login or error page")
    return actual


class TransferError(requests.ConnectionError):
    """Safe transport context without request headers, URLs or remote text."""


def transport_error(stage, exc):
    code = re.search(r"\b(WinError|Errno)\s+(\d{1,6})\b", str(exc), re.I)
    detail = f" [{code[1]} {code[2]}]" if code else ""
    if re.fullmatch(r"(?:HEAD|transient status) [1-5][0-9]{2}",str(exc)):
        detail = " HTTP "+str(exc)[-3:]
    return TransferError(f"{stage} failed: {type(exc).__name__}{detail}")


def _retryable(exc):
    # Requests wraps the OS error in urllib3 exceptions. Never log the raw exception.
    return not (isinstance(exc, requests.exceptions.SSLError) or
                re.search(r"10013|permission denied|operation not permitted|access is denied",
                          str(exc), re.I))


def _transfer(client, job: dict, tmp: Path) -> tuple[int, str | None]:
    # Resume only within this call, with byte ranges bound to a strong validator.
    url = urlsplit(job["url"])
    if (url.scheme != "https" or not url.hostname or url.username is not None or url.fragment
            or re.search("token|password|signature|api.?key|credential", url.query, re.I)):
        raise ValueError("expected credential-free HTTPS endpoint")
    if type(job["limit"]) is not int or not 0 < job["limit"] <= 120_000_000:
        raise ValueError("invalid transfer size limit")
    timeout = (float(os.getenv("FLOOD_CONNECT_TIMEOUT", "8")),
               float(os.getenv("FLOOD_READ_TIMEOUT", "45")))
    attempts = int(os.getenv("FLOOD_ATTEMPTS", "3"))
    if not 1 <= attempts <= 5 or not all(0 < t <= 300 for t in timeout):
        raise ValueError("use 1-5 attempts and timeouts above zero up to 300 seconds")
    headers = {"Accept-Encoding": "identity"}
    metadata = job["mode"] == "metadata"
    size, tag = job["limit"], None
    if not metadata:
        for attempt in range(attempts):
            try:
                with client.head(job["url"], timeout=timeout, headers=headers, allow_redirects=False) as head:
                    if head.status_code in (408, 429, 500, 502, 503, 504):
                        raise requests.ConnectionError(f"HEAD {head.status_code}")
                    if head.status_code != 200:
                        raise ValueError(f"HEAD {head.status_code}, require a direct file URL")
                    size = int(head.headers.get("Content-Length", "0"))
                    tag = head.headers.get("ETag")
                break
            except requests.RequestException as exc:
                if not _retryable(exc) or attempt+1 == attempts:
                    raise transport_error("HEAD", exc) from None
                time.sleep(2 ** attempt)
    if not 0 < size <= job["limit"]:
        raise ValueError(f"missing or excessive advertised size: {size}")
    logging.info("Transfer ceiling %s bytes for %s", size, job["path"])
    for attempt in range(attempts):
        offset = tmp.stat().st_size if tmp.exists() and tag and tag.startswith('"') else 0
        request = headers.copy()
        if offset:
            request.update({"Range": f"bytes={offset}-", "If-Range": tag})
        try:
            with client.get(job["url"], headers=request, stream=True, timeout=timeout,
                            allow_redirects=False) as response:
                status = response.status_code
                if status in (408, 429, 500, 502, 503, 504):
                    raise requests.ConnectionError(f"transient status {status}")
                if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                    raise ValueError("unexpected HTTP content encoding")
                if status == 200:
                    offset = 0
                elif (status != 206 or not offset or response.headers.get("ETag") != tag
                      or response.headers.get("Content-Range") != f"bytes {offset}-{size-1}/{size}"):
                    raise ValueError(f"unexpected HTTP response {status} or range")
                if tag and response.headers.get("ETag", tag) != tag:
                    raise ValueError("source changed after preflight")
                length = response.headers.get("Content-Length")
                if length is not None and not metadata and int(length) != size-offset:
                    raise ValueError("response length disagrees with preflight")
                with tmp.open("ab" if offset else "wb") as out:
                    threshold = offset + 4 * 1024**2
                    for block in response.iter_content(262144):
                        if out.tell() + len(block) > size:
                            raise ValueError("download exceeded advertised size")
                        out.write(block)
                        if out.tell() >= threshold or out.tell() == size:
                            logging.info("Transferred %d / %d bytes", out.tell(), size)
                            threshold = out.tell() + 4 * 1024**2
                    if out.tell() == size or metadata:
                        return out.tell(), tag
                raise requests.ConnectionError("short download")
        except requests.RequestException as exc:
            if not _retryable(exc) or attempt+1 == attempts:
                raise transport_error("GET", exc) from None
            logging.warning("Retrying %s", job["path"])
            time.sleep(2 ** attempt)
    raise RuntimeError("transfer exhausted")


def acquire(job: dict, root: Path, *, terms: bool = False, client=requests) -> Path:
    """Keep each download and its verification receipt next to one another."""
    path = root / job["path"]
    if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
        raise ValueError("destination escapes raw root")
    receipt = path.with_name(path.name + ".download.json")
    if receipt.is_symlink():
        raise ValueError("unsafe receipt link")
    if path.exists():
        expected = job.get("sha256")
        if receipt.exists():
            info = json.loads(receipt.read_text(encoding="utf8"))
            if info["url"] != job["url"] or info["version"] != job["version"]:
                raise ValueError("source changed, use a new release path")
            expected = info["sha256"]
            if not isinstance(expected, str) or not re.fullmatch("[a-f0-9]{64}", expected):
                raise ValueError("invalid receipt checksum")
        if not expected:
            raise FileExistsError("unregistered raw file, inspect and pin its hash first")
        verify(path, job, expected)
        return path
    if job["path"].startswith(("rainfall/chirps/", "rivers/hydrorivers/", "dem/srtm/")) and job["mode"] != "metadata":
        if job["mode"] == "terms" and not terms:
            raise PermissionError("review source terms before using --accept-terms")
        raise ValueError("use gis.inventory register or fetch for environmental originals")
    if receipt.exists() or job["mode"] in {"manual", "existing"}:
        raise ValueError("manual intake or missing original, see register")
    if job["mode"] == "terms" and not terms:
        raise PermissionError("review source terms before using --accept-terms")
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, suffix=".part", delete=False) as f:
        tmp = Path(f.name)
    try:
        size, tag = _transfer(client, job, tmp)
        sha = verify(tmp, job)
        os.link(tmp, path)
        record = dict(job, sha256=sha, bytes=size, etag=tag,
                      retrieved=datetime.now(timezone.utc).isoformat())
        with receipt.open("x", encoding="utf8") as out:
            json.dump(record, out, indent=2)
        logging.info("Verified %s SHA-256 %s", path, sha)
        return path
    finally:
        tmp.unlink(missing_ok=True)
