"""Strong checks for original files, followed by the existing exclusive registry."""
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import requests

from .acquire import DEFAULT, TransferError, _transfer, digest
from .alignment import AOI, _unique
from .environment import raster_metadata, river_metadata
from .registry import CREDITS, _inspect, _product, register


def months(start: str, end: str) -> list[str]:
    """Inclusive calendar range, limited to the CHIRPS era."""
    for date in (start, end):
        if (not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", date)
                or not "1981-01" <= date <= datetime.now(timezone.utc).strftime("%Y-%m")):
            raise ValueError("expected YYYY-MM within CHIRPS era")
    if start > end:
        raise ValueError("reversed month range")
    return [f"{year}-{month:02}" for year in range(int(start[:4]), int(end[:4])+1)
            for month in range(1, 13) if start <= f"{year}-{month:02}" <= end]


def rainfall_name(month: str) -> str:
    return "chirps-v3.0." + month.replace("-", ".") + ".tif"


def timestamp(value: str, job: dict) -> datetime:
    if not isinstance(value, str) or "T" not in value:
        raise ValueError("missing acquisition timestamp")
    when = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if when.tzinfo is None or when > datetime.now(timezone.utc):
        raise ValueError("invalid acquisition timestamp")
    if (job["version"].startswith("3.0 monthly ")
            and when.astimezone(timezone.utc).strftime("%Y-%m") < job["version"][-7:]):
        raise ValueError("acquisition predates rainfall month")
    return when


def inspect_original(kind: str, file: Path, job: dict, checksum: str | None,
                     aoi: AOI, output: Path | None = None) -> tuple[str, dict]:
    if (file.is_symlink() or not file.is_file()
            or not 0 < file.stat().st_size <= job["limit"]):
        raise ValueError("missing, linked, empty or oversized original")
    sha = _inspect(file, kind, job, checksum)
    if kind == "rivers":
        metadata = river_metadata(file, aoi, output)
    else:
        metadata = raster_metadata(kind, file, aoi)
    return sha, metadata


def intake(kind: str, file: Path, root: Path, aoi: AOI, *, source: str,
           retrieved: str, checksum: str | None = None, terms: bool = False,
           automated: bool = False, synthetic: bool = False) -> Path:
    logging.info("%s DISCOVERED", kind)
    job = _product(kind, file.name, source)
    if not file.exists():
        raise FileNotFoundError("NOT_AVAILABLE: original file missing")
    timestamp(retrieved, job)
    if kind == "rivers" and not terms:
        raise PermissionError("review HydroSHEDS terms first")
    logging.info("%s ACQUIRED -> VALIDATING", kind)
    sha, spatial = inspect_original(kind, file, job, checksum.lower() if checksum else None, aoi)
    logging.info("%s VALID", kind)
    # An exact replay of full intake is a read-only success. A different pin,
    # timestamp, method or classification must never replace earlier evidence.
    root = root.resolve()
    dest = root/job["path"]
    existing = dest.with_name(dest.name+".download.json")
    if os.path.lexists(existing):
        if (dest.resolve()!=dest.absolute() or not dest.is_file()
                or existing.is_symlink() or not existing.is_file()
                or existing.stat().st_size>65536):
            raise FileExistsError("unsafe or orphaned registration receipt")
        record = json.loads(existing.read_bytes(),object_pairs_hook=_unique)
        check_receipt(kind,dest,record)
        expected = dict(sha256=sha,expected_sha256=checksum.lower() if checksum else None,
                        classification="SYNTHETIC" if synthetic else "PROVIDER_DECLARED",
                        method="https" if automated else "manual",source_url=source,
                        retrieved=timestamp(retrieved,job).isoformat(),state="REGISTERED",
                        validation="VALID",crs=spatial["crs"],bounds=spatial["bounds"])
        if any(record.get(k)!=v for k,v in expected.items()) or digest(dest)!=sha:
            raise FileExistsError("conflicting registration or original; preserve and inspect existing files")
        logging.info("%s REGISTERED (verified existing receipt)",kind)
        return existing
    receipt = register(kind, file, root, source=source, retrieved=retrieved, checksum=checksum,
                       terms=terms, inspected_sha256=sha, spatial=spatial, synthetic=synthetic,
                       method="https" if automated else "manual")
    logging.info("%s REGISTERED", kind)
    return receipt


def download(kind: str, url: str, root: Path, aoi: AOI, *, terms=False,
             checksum=None) -> Path:
    """Direct official URLs only. Preserve downloads in a private inbox on QA failure."""
    name = url.rsplit("/", 1)[-1]
    job = _product(kind, name, url)
    if kind == "chirps" and job["mode"] != "fetch":
        raise PermissionError("UNVERIFIED monthly endpoint, confirm the source and use manual intake")
    root = root.resolve()
    if root.is_relative_to(DEFAULT.parents[1]) and not root.is_relative_to(DEFAULT.parent/"raw"):
        raise ValueError("keep downloads under data/raw or outside project")
    inbox = root/"inbox"
    dest = root/job["path"]
    file = inbox/name
    stamp = inbox/(name+".acquired.json")
    if (not inbox.resolve().is_relative_to(root)
            or any(os.path.lexists(p) for p in (file, stamp, dest, Path(str(dest)+".download.json")))):
        raise FileExistsError("unsafe or existing destination, inspect prior intake")
    if kind == "rivers" and not terms:
        raise PermissionError("review HydroSHEDS terms before download")
    with requests.Session() as client:
        client.trust_env = False
        if kind == "srtm":
            token = os.getenv("EARTHDATA_TOKEN")
            if not token:
                raise PermissionError("set EARTHDATA_TOKEN privately or use manual download")
            if not token.isascii() or not token.isprintable() or " " in token:
                raise PermissionError("invalid Earthdata credential format")
            client.headers["Authorization"] = "Bearer " + token
        inbox.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=inbox) as temp:
            staged = Path(temp)/name
            logging.info("%s DISCOVERED -> DOWNLOADING", kind)
            try:
                _transfer(client, dict(job, url=url), staged)
            except (requests.RequestException, OSError, ValueError) as exc:
                reason = str(exc) if isinstance(exc, TransferError) else type(exc).__name__
                if isinstance(exc, ValueError) and re.match(r"^(HEAD|unexpected HTTP response) [0-9]{3}",str(exc)):
                    reason = "HTTP " + re.search(r"[0-9]{3}",str(exc))[0]
                raise ConnectionError(f"DOWNLOAD_FAILED ({reason}), check access or use manual intake") from None
            when = datetime.now(timezone.utc).isoformat()
            os.link(staged, file)
            with stamp.open("x", encoding="utf8") as stream:
                json.dump(dict(source_url=url, retrieved=when, sha256=digest(file)), stream)
    return intake(kind, file, root, aoi, source=url, retrieved=when, terms=terms,
                  checksum=checksum, automated=True)


def check_receipt(kind: str, file: Path, record: dict) -> dict:
    """Bind a receipt to its exact manifest job before trusting any metadata."""
    if not isinstance(record, dict):
        raise ValueError("invalid receipt")
    job = _product(kind, file.name, record.get("source_url"))
    if any(record.get(key) != value for key, value in job.items() if key not in {"limit", "mode"}):
        raise ValueError("receipt disagrees with manifest")
    when = timestamp(record.get("retrieved"), job)
    provider, credit, license_name, terms = CREDITS[kind]
    required = dict(dataset_id=f"{kind}/{file.name}",
                    temporal_coverage=job["version"][-7:] if kind == "chirps" else None,
                    product=kind, original_filename=file.name, provider=provider,
                    attribution=credit, license=license_name, terms_url=terms)
    if (any(record.get(k) != v for k, v in required.items())
            or record.get("classification") not in ("SYNTHETIC", "PROVIDER_DECLARED")
            or record.get("method") not in ("manual", "https")
            or timestamp(record.get("registered_at"), job) < when
            or (kind == "rivers" and record.get("terms_acknowledged") is not True)):
        raise ValueError("missing or inconsistent receipt provenance")
    sha = record.get("sha256")
    if (not isinstance(sha, str) or not re.fullmatch("[a-f0-9]{64}", sha)
            or record.get("expected_sha256") not in (None, sha)
            or record.get("bytes") != file.stat().st_size):
        raise ValueError("invalid receipt size or SHA-256")
    return job
