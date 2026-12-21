"""Only synthetic binary fixtures inside pytest temporary directories. No observations."""
import json
import socket
import struct
import sys
import zlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from gis.__main__ import main
from gis.acquire import acquire, digest, manifest, register_tile
from gis.registry import register

WHEN = "2024-01-01T00:00:00Z"  # Fixture clock only.
NASA = "https://data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/SRTMGL1.003/"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("registration attempted network I/O")
    monkeypatch.setattr(socket, "getaddrinfo", deny)
    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr("requests.sessions.Session.request", deny)


def tiff(path):
    """A single deflated strip of zeros with classic TIFF tags for parser tests."""
    pixels = zlib.compress(bytes(7200 * 2400))
    tags = [(256, 4, [7200]), (257, 4, [2400]), (258, 3, [8]), (259, 3, [8]),
            (262, 3, [1]), (273, 4, [0]), (277, 3, [1]), (278, 4, [2400]),
            (279, 4, [len(pixels)]), (33550, 12, [.05, .05, 0]),
            (33922, 12, [0, 0, 0, -180, 60, 0]), (34735, 3, [1, 1, 0, 1, 2048, 0, 1, 4326])]
    directory = bytearray(b"II*\0" + struct.pack("<IH", 8, len(tags)))
    extra = bytearray()
    base = 14 + 12 * len(tags)
    for key, code, values in tags:
        raw = struct.pack("<" + {3: "H", 4: "I", 12: "d"}[code] * len(values), *values)
        directory.extend(struct.pack("<HHI", key, code, len(values)))
        if len(raw) > 4:
            directory.extend(struct.pack("<I", base + len(extra)))
            extra.extend(raw)
        else:
            directory.extend(raw.ljust(4, b"\0"))
    struct.pack_into("<I", directory, 10 + 5 * 12 + 8, base + len(extra))
    path.write_bytes(directory + bytes(4) + extra + pixels)


def river_zip(path, omit=None):
    """Small artificial polyline and DBF with the expected field names."""
    def shape(data):
        header = struct.pack(">7i", 9994, 0, 0, 0, 0, 0, 50 + len(data)//2)
        return header + struct.pack("<2i8d", 1000, 3, 0, 0, 1, 1, 0, 0, 0, 0) + data
    line = struct.pack("<i4d3i4d", 3, 0, 0, 1, 1, 1, 2, 0, 0, 0, 1, 1)
    fields = [b"HYRIV_ID", b"NEXT_DOWN", b"LENGTH_KM", b"UPLAND_SKM", b"ORD_STRA"]
    dbf = struct.pack("<B3xIHH20x", 3, 1, 33 + 32 * len(fields), 6)
    dbf += b"".join(struct.pack("<11sc4xB15x", f, b"N", 1) for f in fields)
    data = {"dbf": dbf + b"\r 10111\x1a", "prj": b'GEOGCS["Synthetic test only"]',
            "shp": shape(struct.pack(">ii", 1, len(line)//2) + line),
            "shx": shape(struct.pack(">ii", 50, len(line)//2))}
    with ZipFile(path, "w") as archive:
        for ext, content in data.items():
            if ext != omit:
                archive.writestr("fixture/HydroRIVERS_v10_as." + ext, content)


def fixture(tmp_path, kind):
    job = manifest()[kind]
    file = tmp_path / Path(job["path"]).name
    source = job["url"]
    if kind == "chirps":
        tiff(file)
    elif kind == "srtm":
        source = NASA + file.stem + "/" + file.name
        with ZipFile(file, "w", ZIP_DEFLATED) as archive:
            archive.writestr("N34E071.hgt", bytes(3601**2 * 2))
    else:
        river_zip(file)
    return file, dict(source=source, retrieved=WHEN, terms=kind == "rivers")


@pytest.mark.parametrize("kind", ["chirps", "srtm", "rivers"])
def test_offline_intake_and_cached_read(tmp_path, kind):
    file, options = fixture(tmp_path, kind)
    sha = digest(file)
    root = tmp_path / "raw"
    receipt = register(kind, file, root, checksum=sha.upper(), **options)
    record = json.loads(receipt.read_text())
    raw = acquire(manifest()[kind], root, terms=options["terms"])
    assert record["sha256"] == record["expected_sha256"] == sha == digest(raw) == digest(file)
    assert record["source_url"] == options["source"]
    assert record["bytes"] == file.stat().st_size
    for field in ("provider", "attribution", "license", "terms_url", "retrieved", "version"):
        assert record[field]
    assert not file.samefile(raw)
    before = receipt.read_bytes()
    with pytest.raises(FileExistsError):
        register(kind, file, root, **options)
    assert before == receipt.read_bytes() and digest(raw) == digest(file) == sha


def test_in_place_and_legacy_command(tmp_path):
    file, options = fixture(tmp_path, "srtm")
    path = tmp_path / manifest()["srtm"]["path"]
    path.parent.mkdir(parents=True)
    path.write_bytes(file.read_bytes())
    before = path.stat().st_mtime_ns
    receipt = register_tile(tmp_path, WHEN, options["source"], digest(file))
    assert json.loads(receipt.read_text())["granule_url"] == options["source"]
    assert path.stat().st_mtime_ns == before and digest(path) == digest(file)


def test_other_tile(tmp_path):
    file = tmp_path / "N35E072.SRTMGL1.hgt.zip"
    with ZipFile(file, "w", ZIP_DEFLATED) as archive:
        archive.writestr("N35E072.hgt", bytes(3601**2 * 2))
    receipt = register("srtm", file, tmp_path / "raw",
                       source=NASA + file.stem + "/" + file.name, retrieved=WHEN)
    assert json.loads(receipt.read_text())["original_filename"] == file.name


def test_checksum_and_unregistered_conflict(tmp_path):
    file, options = fixture(tmp_path, "chirps")
    root = tmp_path / "raw"
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        register("chirps", file, root, checksum="a"*64, **options)
    assert not root.exists()
    dest = root / manifest()["chirps"]["path"]
    dest.parent.mkdir(parents=True)
    dest.write_bytes(b"original")
    with pytest.raises(FileExistsError):
        register("chirps", file, root, **options)
    assert dest.read_bytes() == b"original"


def test_already_registered_bytes_with_other_name(tmp_path):
    file, options = fixture(tmp_path, "chirps")
    root = tmp_path / "raw"
    register("chirps", file, root, **options)
    copy = tmp_path / file.name.replace(".08.", ".09.")
    copy.write_bytes(file.read_bytes())
    with pytest.raises(FileExistsError, match="identical bytes"):
        register("chirps", copy, root, source=options["source"].replace(".08.", ".09."), retrieved=WHEN)


@pytest.mark.parametrize("when", ["", "2024-01-01", "not-a-date", "2999-01-01T00:00:00Z"])
def test_invalid_acquisition_time(tmp_path, when):
    file, options = fixture(tmp_path, "chirps")
    options["retrieved"] = when
    with pytest.raises(ValueError):
        register("chirps", file, tmp_path / "raw", **options)


@pytest.mark.parametrize("source", ["", "https://example.org/file", "https://host/?signature=test"])
def test_missing_or_untrusted_source(tmp_path, source):
    file, options = fixture(tmp_path, "chirps")
    options["source"] = source
    with pytest.raises(ValueError, match="unsigned"):
        register("chirps", file, tmp_path / "raw", **options)


def test_bad_tiff(tmp_path):
    file, options = fixture(tmp_path, "chirps")
    file.write_bytes(file.read_bytes()[:-9])
    with pytest.raises(ValueError, match="range"):
        register("chirps", file, tmp_path / "raw", **options)
    file.write_bytes(b"<html>login</html>")
    with pytest.raises(ValueError, match="TIFF"):
        register("chirps", file, tmp_path / "raw", **options)


@pytest.mark.parametrize("member", ["N34E071.hgt", "N35E072.hgt", "../N34E071.hgt"])
def test_bad_tile_member(tmp_path, member):
    file = tmp_path / "N34E071.SRTMGL1.hgt.zip"
    with ZipFile(file, "w") as archive:
        archive.writestr(member, b"bad")
    with pytest.raises(ValueError):
        register("srtm", file, tmp_path / "raw",
                 source=NASA + file.stem + "/" + file.name, retrieved=WHEN)


def test_river_terms_sidecar_and_corrupt_archive(tmp_path):
    file, options = fixture(tmp_path, "rivers")
    root = tmp_path / "raw"
    with pytest.raises(PermissionError):
        register("rivers", file, root, **dict(options, terms=False))
    river_zip(file, omit="shx")
    with pytest.raises(ValueError, match="sidecar"):
        register("rivers", file, root, **options)
    file.write_bytes(b"PK")
    with pytest.raises(ValueError, match="ZIP"):
        register("rivers", file, root, **options)
    assert not root.exists()


def test_cli_and_receipt_integrity(tmp_path, monkeypatch):
    file, options = fixture(tmp_path, "chirps")
    root = tmp_path / "raw"
    monkeypatch.setattr(sys, "argv", ["gis", "register", "chirps", "--file", str(file),
                                     "--root", str(root), "--retrieved", WHEN, "--source", options["source"]])
    main()
    receipt = next(root.rglob("*.download.json"))
    assert json.loads(receipt.read_text())["verification"] == "local baseline only"
    original = file.read_bytes()
    (root / manifest()["chirps"]["path"]).write_bytes(b"tampered")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        acquire(manifest()["chirps"], root)
    assert file.read_bytes() == original


def test_crc_failure(tmp_path):
    file, options = fixture(tmp_path, "rivers")
    file.write_bytes(file.read_bytes().replace(b"Synthetic test only", b"Synthetic test only".upper()))
    with pytest.raises(ValueError, match="ZIP"):
        register("rivers", file, tmp_path / "raw", **options)


def test_orphan_receipt_never_replaced(tmp_path):
    file, options = fixture(tmp_path, "chirps")
    root = tmp_path / "raw"
    raw = root / manifest()["chirps"]["path"]
    raw.parent.mkdir(parents=True)
    receipt = raw.with_name(raw.name + ".download.json")
    receipt.write_bytes(b"preserve")
    with pytest.raises(FileExistsError, match="receipt"):
        register("chirps", file, root, **options)
    assert not raw.exists() and receipt.read_bytes() == b"preserve"


def test_invalid_filename(tmp_path):
    file = tmp_path / "renamed.tif"
    file.write_bytes(b"unrecognized")
    with pytest.raises(ValueError, match="monthly TIFF name"):
        register("chirps", file, tmp_path / "raw",
                 source=manifest()["chirps"]["url"], retrieved=WHEN)
