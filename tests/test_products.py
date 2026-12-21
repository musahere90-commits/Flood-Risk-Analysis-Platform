"""Temporary synthetic product fixtures, never registered provider observations."""
from types import SimpleNamespace
import json
import pytest
from shapely import box

from gis.api import products as P
from gis.analysis import jobs
from gis.api.schemas import Problem
from gis.acquire import digest


def test_response_limit():
    with pytest.raises(Problem,match="PRODUCT_TOO_LARGE"):
        P.bounded({"data":"a"*P.LIMIT})


@pytest.mark.parametrize("stage,layers",[
    ("rainfall",["rainfall.2022-08"]),
    ("terrain",["elevation","slope","aspect"]),
    ("rivers",["rivers","proximity"]),
])
def test_registered_swat_products(stage,layers,tmp_path,monkeypatch):
    """Read only real inputs; isolate every publication from the project."""
    from argparse import Namespace
    from gis.analysis import pipeline
    args = Namespace(action=stage,aoi="swat",settings=None,start="2022-08",end="2022-08")
    ctx,aoi,eligible,blocks = pipeline.inspect(args,pipeline.parameters(args),"provider-check")
    if blocks[stage]:
        pytest.skip("registered Swat "+stage+" required: "+"; ".join(blocks[stage]))
    original = jobs.paths
    monkeypatch.setattr(jobs,"paths",lambda root,name:original(tmp_path,name))
    doc = pipeline.run_job(ctx,stage,aoi,eligible,blocks)
    assert doc["status"]=="COMPLETE"
    for layer in layers:
        route = "products/provider-check."+layer
        meta = P.catalog(None,route+"/metadata")
        assert meta["validation"]=="VERIFIED" and meta["aoi"]["sha256"]==aoi.sha256
        assert meta["inputs"] and all(v["sha256"] for v in meta["inputs"])
        assert P.catalog(None,route+"/verify")["sha256"]==meta["sha256"]
        view = P.catalog(None,route+"/preview")["preview"]
        if stage=="rainfall":
            assert len(view["cells"])==meta["coverage"]["valid"]
            from gis.api import exports
            from hashlib import sha256
            session = SimpleNamespace(snapshots={})
            m = exports.create(session,b'{"type":"rainfall"}')
            path = "exports/"+m["id"]
            result = exports.read(session,path)["document"]["rows"][0]
            assert result["valid"]==len(view["cells"])
            assert result["mean_mm"]==pytest.approx(doc["stages"]["rainfall"]["statistics"]["monthly"][0]["mean"])
            for fmt, digest_value in m["digests"].items():
                assert sha256(exports.read(session,path+"/"+fmt)[2]).hexdigest()==digest_value
        elif layer=="rivers":
            assert len(view["coordinates"])==meta["coverage"]["shown"]
        else:
            assert list(view["bounds"])==list(aoi.bounds)
            assert any(v is not None for row in view["values"] for v in row)
    pipeline.recheck(ctx)


def test_reject_missing_inputs():
    for layer in P.LAYERS:
        with pytest.raises(ValueError):
            P.dependencies(dict(inputs=[],eligible_ids=[]),layer,None)


def test_reject_unacknowledged_terms():
    item = dict(dataset_id="test",kind="rivers",classification="PROVIDER_DECLARED",
                registration="REGISTERED",validation="VALID",retrieved="synthetic",
                version="test",source_url="https://example.invalid/",license="test",
                terms_acknowledged=False)
    with pytest.raises(ValueError,match="unverified"):
        P.dependencies(dict(inputs=[item],eligible_ids=["test"]),"rivers",None)


@pytest.mark.parametrize("status",["BLOCKED","DATA_UNAVAILABLE","PARTIALLY_COMPLETE","FAILED"])
def test_incomplete_artifact_not_listed(status):
    d = dict(context=dict(aoi={"key":"swat"},classification="PROVIDER INPUTS AND DOCUMENTED CITATIONS ONLY"),
             status=status,stages={"terrain":{"status":status}},artifacts={"terrain/slope.tif":"synthetic"})
    assert list(P.candidates(d))==[]


def test_monthly_cell_integrity(tmp_path):
    path = tmp_path/"synthetic.json"
    aoi = SimpleNamespace(geometry=box(0,0,2,2))
    stats = dict(monthly=[dict(month="2022-08",valid=1,mean=12)])
    for cell in ([.025,.025,-9999],[.023,.025,12],[.025,.025,11],[2.025,.025,12]):
        path.write_text(json.dumps(dict(month="2022-08",crs="EPSG:4326",units="mm/month",
                                        nodata=-9999,step=.05,cells=[cell])))
        with pytest.raises(ValueError):
            P.rain_view(path,aoi,"2022-08",stats)


def test_output_checksum_before_decode(tmp_path,monkeypatch):
    monkeypatch.setattr(P.service.inventory,"ROOT",tmp_path)
    monkeypatch.setattr(P,"dependencies",lambda *args:[])
    path = tmp_path/"data/processed/analysis/synthetic/terrain/slope.tif"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"isolated synthetic")
    doc = dict(context=dict(job="synthetic",software={"test":1},aoi={"sha256":"test"}),
               stages=dict(terrain=dict(statistics={})),artifacts={"terrain/slope.tif":digest(path)})
    path.write_bytes(b"changed")
    with pytest.raises(ValueError,match="integrity"):
        P.materialize(doc,"slope","terrain/slope.tif",None,SimpleNamespace(sha256="test"))


def test_interrupted_publication_has_no_commit_marker(tmp_path, monkeypatch):
    folder = tmp_path/"isolated"
    folder.mkdir()
    monkeypatch.setattr(jobs,"render",lambda doc:"synthetic")
    link = jobs.os.link
    def interrupt(src,dest):
        if dest.name=="checksums.sha256":
            raise OSError("synthetic interruption")
        link(src,dest)
    monkeypatch.setattr(jobs.os,"link",interrupt)
    with pytest.raises(OSError):
        jobs.publish(tmp_path,{"context":{"job":"synthetic"}},folder)
    assert not (jobs.paths(tmp_path,"synthetic")[1]/"checksums.sha256").exists()
    with pytest.raises(ValueError):
        jobs.verify(tmp_path,"synthetic")
