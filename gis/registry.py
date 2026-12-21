"""Offline intake of CHIRPS v3 monthly, SRTMGL1.003 and HydroRIVERS Asia v1."""
import json
import os
import re
import shutil
import stat
import struct
import zlib
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from .acquire import DEFAULT, digest, manifest, verify


# Product declarations from docs/data-source-register.md, not file-derived licenses.
CREDITS = {
    "chirps": ("UCSB Climate Hazards Center", "CHC CHIRPS v3, doi:10.15780/G2JQ0P",
               "CC BY 4.0 conditions", "https://www.chc.ucsb.edu/data/chirps3"),
    "srtm": ("NASA JPL / LP DAAC", "NASA JPL (2013), doi:10.5067/MEaSUREs/SRTM/SRTMGL1.003",
             "One arc-second elevation distribution policy; review granule notices",
             "https://lpdaac.usgs.gov/documents/13/SRTM_Quick_Guide.pdf"),
    "rivers": ("HydroSHEDS / WWF", "HydroSHEDS Exhibit B and Lehner & Grill (2013)",
               "HydroSHEDS core license; no standalone redistribution",
               "https://data.hydrosheds.org/file/technical-documentation/HydroSHEDS_TechDoc_v1_4.pdf"),
}


def _product(kind: str, name: str, source: str) -> dict:
    """Bind source and destination to a known product, never to a user-supplied path."""
    if kind not in CREDITS:
        raise ValueError("unsupported product")
    job = manifest()[kind]
    if kind == "chirps":
        match = re.fullmatch(r"chirps-v3\.0\.([0-9]{4})\.(0[1-9]|1[0-2])\.tif", name)
        if (not match or int(match[1]) < 1981
                or f"{match[1]}-{match[2]}" > datetime.now(timezone.utc).strftime("%Y-%m")):
            raise ValueError("expected original CHIRPS v3 monthly TIFF name")
        job["version"] = f"3.0 monthly {match[1]}-{match[2]}"
        job["url"] = job["url"].rsplit("/", 1)[0] + "/" + name
    elif kind == "srtm":
        match = re.fullmatch(r"([NS])(\d{2})([EW])(\d{3})\.SRTMGL1\.hgt\.zip", name)
        if (not match or int(match[2]) > (59 if match[1] == "N" else 56)
                or int(match[4]) > (179 if match[3] == "E" else 180)
                or name.startswith("S00") or name[3:7] == "W000"):
            raise ValueError("expected an SRTMGL1.003 tile name within mission coverage")
        job["granule_url"] = ("https://data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/"
                              f"SRTMGL1.003/{name[:-4]}/{name}")
    elif name != Path(job["path"]).name:
        raise ValueError("expected HydroRIVERS v1 Asia shapefile archive")
    if kind == "chirps" and (not job["url"].startswith("https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/")
                             or any(c in job["url"] for c in "?#")):
        raise ValueError("expected unsigned CHC monthly URL")
    if kind == "rivers" and job["url"] != "https://data.hydrosheds.org/file/HydroRIVERS/" + name:
        raise ValueError("expected unsigned HydroSHEDS archive URL")
    if source != job.get("granule_url", job["url"]):
        raise ValueError("provide the exact unsigned official file URL matching this product")
    job["path"] = str(PurePosixPath(job["path"]).with_name(name))
    return job


def _check_tiff(path: Path) -> None:
    """Inspect the classic TIFF first directory and storage ranges, without decoding pixels."""
    size = path.stat().st_size
    with path.open("rb") as f:
        def read(offset, length):
            if offset < 0 or offset + length > size:
                raise ValueError("truncated TIFF directory or payload")
            f.seek(offset)
            return f.read(length)

        order = {b"II": "<", b"MM": ">"}.get(read(0, 2))
        if not order:
            raise ValueError("bad TIFF byte order")
        magic, pos = struct.unpack(order + "HI", read(2, 6))
        if magic != 42 or pos < 8:
            raise ValueError("expected classic TIFF")
        count, = struct.unpack(order + "H", read(pos, 2))
        if not 0 < count <= 1024:
            raise ValueError("invalid TIFF directory")
        directory = read(pos + 2, count * 12 + 4)
        tags = {}
        for i in range(count):
            entry = directory[i*12:i*12+12]
            tag, code, n = struct.unpack(order + "HHI", entry[:8])
            if tag not in {256, 257, 258, 273, 277, 279, 324, 325, 33550, 33922, 34264, 34735}:
                continue
            if tag in tags or code not in (3, 4, 12) or not 1 <= n <= 100000:
                raise ValueError("invalid TIFF tag")
            fmt = order + str(n) + {3: "H", 4: "I", 12: "d"}[code]
            length = struct.calcsize(fmt)
            offset, = struct.unpack(order + "I", entry[8:])
            payload = entry[8:8+length] if length <= 4 else read(offset, length)
            tags[tag] = struct.unpack(fmt, payload)
        if (tags.get(256) != (7200,) or tags.get(257) != (2400,)
                or tags.get(277, (1,)) != (1,) or 258 not in tags
                or len(tags.get(34735, ())) < 4
                or not ({33550, 33922} <= tags.keys() or 34264 in tags)):
            raise ValueError("expected single-band CHIRPS global GeoTIFF grid")
        offsets, lengths = (324, 325) if 324 in tags else (273, 279)
        if offsets not in tags or len(tags[offsets]) != len(tags.get(lengths, ())):
            raise ValueError("missing TIFF strip or tile index")
        if any(start < 8 or length <= 0 or start + length > size
               for start, length in zip(tags[offsets], tags[lengths])):
            raise ValueError("invalid TIFF data range")


def _rivers(archive: ZipFile) -> None:
    """Verify the co-located Shapefile components and core HydroRIVERS schema."""
    files = {n.lower(): n for n in archive.namelist()}
    stems = [n[:-4] for n in files if PurePosixPath(n).name == "hydrorivers_v10_as.shp"]
    if len(stems) != 1:
        raise ValueError("expected one HydroRIVERS_v10_as shapefile")
    names = {ext: files.get(stems[0] + "." + ext) for ext in ("shp", "shx", "dbf", "prj")}
    if not all(names.values()):
        raise ValueError("missing HydroRIVERS sidecar")

    def header(ext, length):
        with archive.open(names[ext]) as stream:
            return stream.read(length)

    for ext in ("shp", "shx"):
        data = header(ext, 100)
        size = archive.getinfo(names[ext]).file_size
        if (len(data) != 100 or size <= 100 or struct.unpack_from(">I", data)[0] != 9994
                or struct.unpack_from(">I", data, 24)[0] * 2 != size
                or struct.unpack_from("<II", data, 28) != (1000, 3)):
            raise ValueError("invalid polyline shapefile or index")
    dbf = header("dbf", 65535)
    if len(dbf) < 33:
        raise ValueError("truncated DBF")
    rows, start, width = struct.unpack_from("<IHH", dbf, 4)
    if (not rows or not width or start < 33 or start > len(dbf) or dbf[start-1] != 13
            or start + rows * width > archive.getinfo(names["dbf"]).file_size
            or 100 + 8 * rows != archive.getinfo(names["shx"]).file_size):
        raise ValueError("inconsistent DBF or SHX records")
    fields = {dbf[i:i+11].split(b"\0")[0].upper() for i in range(32, start-1, 32)}
    if not {b"HYRIV_ID", b"NEXT_DOWN", b"LENGTH_KM", b"UPLAND_SKM", b"ORD_STRA"} <= fields:
        raise ValueError("missing HydroRIVERS fields")
    if not header("prj", 4096).strip():
        raise ValueError("empty projection sidecar")


def _inspect(path: Path, kind: str, job: dict, expected: str | None) -> str:
    if kind == "chirps":
        sha = verify(path, job, expected)
        _check_tiff(path)
        return sha
    try:
        with ZipFile(path) as archive:
            seen = set()
            for item in archive.infolist():
                key = item.filename.casefold()
                if (key in seen or key.startswith("/") or "\\" in key or ":" in key
                        or ".." in PurePosixPath(key).parts or item.flag_bits & 1
                        or stat.S_ISLNK(item.external_attr >> 16)):
                    raise ValueError("unsafe, encrypted or duplicate ZIP member")
                seen.add(key)
            if kind == "srtm":
                name = path.name[:7] + ".hgt"
                members = [m.filename for m in archive.infolist() if not m.is_dir()]
                if members != [name] or archive.getinfo(name).file_size != 3601**2 * 2:
                    raise ValueError("incorrect SRTM tile identity or byte length")
            else:
                _rivers(archive)
        return verify(path, job, expected)  # Includes expanded size ceiling and CRC.
    except (BadZipFile, NotImplementedError, EOFError, zlib.error) as exc:
        raise ValueError("corrupt or unsupported ZIP archive") from exc


def register(kind: str, file: Path, root: Path, *, source: str, retrieved: str,
             checksum: str | None = None, terms: bool = False,
             inspected_sha256: str | None = None, method: str = "manual",
             spatial: dict | None = None, synthetic: bool = False) -> Path:
    """Register in place or copy bytes into exclusive raw storage. Never fetch."""
    job = _product(kind, file.name, source)
    if kind == "rivers" and not terms:
        raise PermissionError("review HydroSHEDS terms before using --accept-terms")
    if not retrieved:
        raise ValueError("missing acquisition timestamp")
    when = datetime.fromisoformat(retrieved.replace("Z", "+00:00"))
    if when.tzinfo is None or when > datetime.now(timezone.utc):
        raise ValueError("provide the actual acquisition timestamp with UTC offset")
    if checksum is not None:
        if not re.fullmatch("[a-fA-F0-9]{64}", checksum):
            raise ValueError("expected 64 hex digits for SHA-256")
        checksum = checksum.lower()
    if file.is_symlink() or not file.is_file() or not 0 < file.stat().st_size <= job["limit"]:
        raise ValueError("expected a nonempty regular file within the product size limit")
    root = root.resolve()
    project = DEFAULT.parents[1]
    if root.is_relative_to(project) and not root.is_relative_to(project / "data/raw"):
        raise ValueError("in-project registrations must stay under data/raw")
    if synthetic and root.is_relative_to(project):
        raise ValueError("keep synthetic fixtures outside the project")
    dest = root / job["path"]
    receipt = dest.with_name(dest.name + ".download.json")
    if dest.is_symlink() or not dest.resolve().is_relative_to(root):
        raise ValueError("unsafe raw destination")
    if os.path.lexists(receipt):
        raise FileExistsError("existing receipt; keep it and inspect the prior registration")
    inplace = file.resolve() == dest.resolve()
    if not inplace and os.path.lexists(dest):
        raise FileExistsError("destination exists; verify that file and register it in place")
    sha = _inspect(file, kind, job, checksum)
    if method not in ("manual", "https") or (method == "https" and not inspected_sha256):
        raise ValueError("unsupported or unverified intake method")
    if inspected_sha256 is not None and inspected_sha256 != sha:
        raise ValueError("source changed after geographic checks")
    for previous in dest.parent.glob("*.download.json"):
        if previous.is_symlink():
            raise ValueError("unsafe receipt link")
        if json.loads(previous.read_text(encoding="utf8")).get("sha256") == sha:
            raise FileExistsError(f"identical bytes already registered: {previous.name}")
    provider, credit, license_name, terms_url = CREDITS[kind]
    info = dict(job, product=kind, method=method, original_filename=file.name,
                source_url=source, provider=provider, attribution=credit, license=license_name,
                terms_url=terms_url, terms_acknowledged=terms if kind == "rivers" else None,
                retrieved=when.isoformat(), registered_at=datetime.now(timezone.utc).isoformat(),
                sha256=sha, expected_sha256=checksum, bytes=file.stat().st_size,
                verification="matched supplied digest" if checksum else "local baseline only")
    info.update(dataset_id=f"{kind}/{file.name}", classification="SYNTHETIC" if synthetic else "PROVIDER_DECLARED",
                temporal_coverage=job["version"][-7:] if kind == "chirps" else None,
                validation="UNVERIFIED", state="ACQUIRED")
    if spatial is not None:
        if inspected_sha256 != sha or not spatial.get("crs") or len(spatial.get("bounds", [])) != 4:
            raise ValueError("missing verified spatial metadata")
        info.update(crs=spatial["crs"], bounds=spatial["bounds"], validation="VALID", state="REGISTERED")
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Stage on the destination volume. Hard links fail rather than replace a raced file.
    with TemporaryDirectory(dir=dest.parent, prefix=".intake-") as temp:
        staged = Path(temp) / "raw.part"
        if not inplace:
            with file.open("rb") as incoming, staged.open("wb") as out:
                shutil.copyfileobj(incoming, out)
            if digest(staged) != sha:
                raise ValueError("source changed during copy")
            os.link(staged, dest)
        if digest(dest) != sha:
            raise ValueError("raw bytes changed during registration")
        metadata = Path(temp) / "receipt.part"
        with metadata.open("x", encoding="utf8") as out:
            json.dump(info, out, indent=2, allow_nan=False)
        os.link(metadata, receipt)
        return receipt
