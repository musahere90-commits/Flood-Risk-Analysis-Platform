"""Synthetic command-center scenarios. No providers or genuine raw writes."""
import json

import pytest
import requests

from gis import data
from gis.acquire import digest, manifest
from gis.inventory import build
from gis.quality import assess, compatibility, verified


@pytest.fixture
def empty(tmp_path):
    return build(tmp_path/"synthetic", "2021-12", "2022-02", "swat")


def test_missing_series(empty):
    s = empty["rainfall"]
    assert (s["expected"], s["acquired"], s["valid"]) == (3,0,0)
    assert s["gaps"] == s["missing"] == ["2021-12","2022-01","2022-02"]
    assert s["completeness_percent"] == 0 and s["first_available"] is None
    assert empty["compatibility"]["status"] == "UNVERIFIED"
    assert not empty["readiness"]["ready"]
    assert empty["boundary"]["quality"] == "WARNING"
    assert all(r["quality"] == "NOT_ASSESSED" and not r["ready"] for r in empty["files"])
    assert "LICENSE_REVIEW_REQUIRED" in empty["files"][-1]["blockers"]


def test_duplicate_tile(tmp_path):
    tile = tmp_path/manifest()["srtm"]["path"]
    tile.parent.mkdir(parents=True)
    for suffix in ("", " (1)"):
        (tile.parent/f"N34E072.SRTMGL1.hgt{suffix}.zip").write_bytes(b"synthetic")
    report = build(tmp_path, "2022-08", "2022-08", "swat")
    assert report["duplicate_tiles"] == ["N34E072"]
    assert report["elevation_posts"]["nodata_percent"] is None
    assert report["actual_srtm_extent"]["missing_percent"] is None
    assert all(r["quality"] == "FAIL" for r in report["files"] if "N34E072" in r["path"])


def test_state_requires_real_evidence(empty):
    row = empty["files"][0]
    row.update(registration="REGISTERED", validation="VALID")
    assert not verified(row)
    row.update(classification="SYNTHETIC", file_exists=True, receipt_exists=True,
               spatial={"crs":"EPSG:4326"}, sha256="0"*64)
    assess(row, empty)
    assert not row["ready"] and row["state"] == "UNVERIFIED"


def test_alignment_scenarios(empty):
    # In-memory policy inputs only, never registered or published.
    empty["rainfall"]["gaps"] = []
    empty["elevation_posts"]["nodata_percent"] = 0
    empty["actual_srtm_extent"]["status"] = "COMPLETE"
    for r in empty["files"]:
        r.update(classification="PROVIDER_DECLARED", file_exists=True, receipt_exists=True,
                 validation="VALID", registration="REGISTERED", sha256="0"*64,
                 spatial=dict(crs="EPSG:4326", geometry_valid=True, intersecting_reaches=1,
                              resolution_degrees=[0.05,0.05], footprint=dict(status="COMPLETE"),
                              aoi_samples=dict(nodata_percent=0)))
        assess(r,empty)
        assert r["state"] == "READY_FOR_ANALYSIS" and r["quality"] == "PASS"
    assert compatibility(empty)["status"] == "COMPATIBLE"
    row = empty["files"][0]
    row["spatial"]["resolution_degrees"] = [.01,.01]
    assert compatibility(empty)["status"] == "COMPATIBLE_WITH_PREPROCESSING"
    row["spatial"]["crs"] = "EPSG:3857"
    assert compatibility(empty)["status"] == "INCOMPATIBLE"
    assess(row, empty)
    assert not row["ready"]
    row["spatial"]["crs"] = "EPSG:4326"
    empty["rainfall"]["gaps"] = ["2022-01"]
    assert compatibility(empty)["status"] == "INCOMPATIBLE"
    assess(row,empty)
    assert not row["ready"] and row["quality"] == "FAIL"


def test_repeat_publication(tmp_path, empty):
    data.generate(empty, tmp_path)
    before = {p:digest(p) for p in tmp_path.rglob("*") if p.is_file()}
    assert len(before) == 10
    data.generate(empty, tmp_path)
    assert all(digest(p)==sha for p,sha in before.items())
    for name, doc in data.documents(empty):
        md = tmp_path/f"docs/data-{name}-report.md"
        js = tmp_path/f"reports/data-{name}/{name}.json"
        assert data.render(json.loads(js.read_text())) == md.read_text(encoding="utf8")
    md.write_text("private")
    with pytest.raises(FileExistsError):
        data.generate(empty, tmp_path)
    assert md.read_text() == "private"


@pytest.mark.parametrize("action,code", [
    ("status",0),("missing",0),("readiness",1),("verify-checksums",1),
    ("chirps",1),("rivers",1),("srtm",1),("validate",1),("quality",0),("compatibility",0)])
def test_cli_offline(tmp_path, action, code, monkeypatch):
    monkeypatch.setattr(requests.Session,"request",lambda *a,**kw: pytest.fail("unexpected network"))
    root = tmp_path/"synthetic"
    assert data.main([action,"--root",str(root)]) == code
    assert not root.exists()


def test_cli_errors(tmp_path, capsys):
    assert data.main(["status","--boundary-root",str(tmp_path)]) == 2
    assert data.main(["chirps","--start","2023-13"]) == 2
    assert data.main(["rivers","--fetch","--root",str(tmp_path)]) == 2
    assert data.main(["srtm","--fetch","--source","https://invalid/?secret=hidden"]) == 2
    output = capsys.readouterr().out
    assert "LICENSE_REVIEW_REQUIRED" in output and "hidden" not in output
