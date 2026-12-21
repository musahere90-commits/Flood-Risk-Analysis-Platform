"""Isolated offline handoffs, transfer mocks and optional real-source intake."""
from pathlib import Path
from unittest.mock import MagicMock
from zipfile import ZipFile, ZIP_DEFLATED
import os

import pytest
import requests
from shapely import box

from gis import data, workflow
from gis.acquire import _transfer, digest, manifest
from gis.alignment import AOI, geographic_area_km2, resolve_aoi
from gis.analysis import jobs, pipeline
from gis.environment import elevation_posts
from gis.inventory import build, inspect_entry
from gis.intake import intake
from gis.quality import rain_series, verified


def test_redacted_policy_denial(tmp_path):
    client = MagicMock()
    client.head.side_effect = requests.ConnectionError("[WinError 10013] synthetic-private")
    with pytest.raises(requests.ConnectionError,match="WinError 10013") as caught:
        _transfer(client,manifest()["chirps"],tmp_path/"scratch")
    assert "private" not in str(caught.value)
    assert client.head.call_count==1 and not client.get.called


def test_conflicting_sizes(tmp_path):
    client = MagicMock()
    for method,size in [(client.head,10),(client.get,11)]:
        response = method.return_value.__enter__.return_value
        response.status_code = 200
        response.headers = {"Content-Length":str(size)}
    with pytest.raises(ValueError,match="length"):
        _transfer(client,manifest()["chirps"],tmp_path/"scratch")
    assert not list(tmp_path.iterdir())


def test_resume_only_missing(monkeypatch,tmp_path):
    rows = [dict(month="2022-01",valid=True),
            dict(month="2022-02",valid=False,validation="NOT_AVAILABLE",receipt=None)]
    monkeypatch.setattr(data,"build",lambda *a,**kw:{"rainfall":{"entries":rows}})
    download = MagicMock()
    monkeypatch.setattr(data,"download",download)
    args = workflow.Namespace(action="chirps",root=tmp_path,boundary_root=None,start="2022-01",
                              end="2022-02",accept_terms=False)
    data.fetch(args)
    assert download.call_count==1 and download.call_args.args[1].endswith("2022.02.tif")
    rows[1]["receipt"]="orphan"
    with pytest.raises(ValueError):
        data.fetch(args)


def test_separate_temporal_spatial(tmp_path):
    d = build(tmp_path,"2022-08","2022-09","swat")
    for i,r in enumerate(d["files"][:2]):
        # Synthetic policy inputs only. Never persisted as provider metadata.
        r.update(file_exists=True,receipt_exists=True,validation="VALID",registration="REGISTERED",
                 sha256="a"*64,classification="PROVIDER_DECLARED",
                 spatial={"aoi_samples":dict(total=4,nodata=i)})
    result = rain_series(d)
    assert result["completeness_percent"]==100
    assert result["minimum_observed_spatial_percent"]==75
    assert not result["complete_interval"] and result["spatially_complete"]==1
    assert result["entries"][1]["aoi_valid_cells"]==3


def test_edge_evidence(tmp_path):
    shape = box(72.4999,34.9999,72.5001,35.0001)
    aoi = AOI("synthetic","Synthetic",shape,4326,"EPSG:4326",geographic_area_km2(shape,4326))
    tiles = {"N34E072","N35E072"}
    counts = {}
    for name in tiles:
        archive = tmp_path/(name+".SRTMGL1.hgt.zip")
        with ZipFile(archive,"w",ZIP_DEFLATED) as z:
            z.writestr(name+".hgt",bytes(3601**2*2))
        counts[name]={}
        elevation_posts(archive,aoi,tiles,counts[name])
    assert counts["N34E072"]["shared_posts_excluded"]==1
    assert counts["N35E072"]["valid"]==1
    assert sum(x["total"] for x in counts.values())==1


@pytest.mark.parametrize("validation,match,analysis,expected",[
    ("VALID",True,"COMPLETE",0),("NOT_AVAILABLE",None,"PARTIALLY_COMPLETE",1),
    ("INVALID",None,"COMPLETE",2),("VALID",True,"FAILED",3),("INVALID",False,"FAILED",4)])
def test_codes(validation,match,analysis,expected):
    d = dict(files=[dict(required=True,validation=validation,checksum_match=match)],
             readiness=dict(ready=validation=="VALID"))
    assert workflow.result_code(d,dict(status=analysis),"SCREENED")==expected


def test_offline_chain(tmp_path,monkeypatch):
    # Force an empty environmental root, retain the existing read-only AOI reference.
    original_paths = jobs.paths
    monkeypatch.setattr(jobs,"paths",lambda root,job:original_paths(tmp_path,job))
    original_build = pipeline.build
    monkeypatch.setattr(pipeline,"build",lambda root,*a,**kw:original_build(tmp_path/"empty",*a,**kw))
    monkeypatch.setattr(requests.Session,"request",lambda *a,**kw:pytest.fail("unexpected network"))
    for name in ("offline1","offline2"):
        assert data.main(["workflow","--job",name])==1
        assert data.main(["verify-workflow","--job",name])==0
        assert data.main(["workflow","--job",name])==2
        assert jobs.verify(tmp_path,name+"-25")["artifacts"]=={}
    assert jobs.verify(tmp_path,"offline1")["artifacts"]==jobs.verify(tmp_path,"offline2")["artifacts"]
    reports = jobs.paths(tmp_path,"offline1-24")[1]
    (reports/"report.md").write_text("simulated report damage")
    assert data.main(["verify-workflow","--job","offline1"])==4


@pytest.mark.parametrize("filename",["chirps-v3.0.2022.08.tif","N34E072.SRTMGL1.hgt.zip",
                                    "N35E072.SRTMGL1.hgt.zip","HydroRIVERS_v10_as_shp.zip"])
def test_verified_original_reintake(filename,tmp_path):
    root = data.ROOT/"data/raw"
    row = next(r for r in build(root,"2022-08","2022-08","swat")["files"]
               if r["original_filename"]==filename)
    if not row["file_exists"] or not row["receipt_exists"]:
        pytest.skip("registered original unavailable: "+filename)
    assert verified(row),row["issue"]
    if row["kind"]=="rivers" and os.getenv("FLOOD_RIVER_TERMS")!="accepted":
        pytest.skip("separate explicit HydroSHEDS terms acknowledgement required")
    aoi = resolve_aoi("swat")
    private = tmp_path/"isolated"
    intake(row["kind"],root/row["path"],private,aoi,source=row["source_url"],
           retrieved=row["retrieved"],checksum=row["sha256"],terms=row["kind"]=="rivers")
    copy = inspect_entry(private,aoi,row["kind"],Path(row["path"]),True)
    assert verified(copy) and digest(root/row["path"])==copy["sha256"]==row["sha256"]


def test_genuine_chain_if_ready(tmp_path,monkeypatch):
    start,end = os.getenv("FLOOD_TEST_START","2022-08"),os.getenv("FLOOD_TEST_END","2022-09")
    d = build(data.ROOT/"data/raw",start,end,"swat")
    if not d["readiness"]["ready"] or not pipeline.NOTES.exists():
        pytest.skip("genuine combined inventory and citations required for end-to-end screening")
    original = jobs.paths
    monkeypatch.setattr(jobs,"paths",lambda root,job:original(tmp_path,job))
    code = data.main(["workflow","--job","genuine","--start",start,"--end",end])
    result = workflow.verify("genuine")
    assert result["analysis"]=="COMPLETE"
    if result["susceptibility"]=="SCREENED":
        assert code==0 and "index.tif" in jobs.verify(tmp_path,"genuine-25")["artifacts"]
    else:
        assert code==1 and not jobs.verify(tmp_path,"genuine-25")["artifacts"]
