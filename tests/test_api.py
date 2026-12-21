"""Loopback tests with isolated job output and empty environmental inputs."""
import json
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch

import pytest

pytest.importorskip("tornado", reason="optional local API")
from tornado.testing import AsyncHTTPTestCase

from gis.api import app, service
from gis.api.schemas import Problem, submission, public


class TestLocal(AsyncHTTPTestCase):
    def get_app(self):
        self.manager = service.Manager()
        self.manager.folder = self.tmp/"markers"
        self.manager.root = self.tmp
        return app.make_app(self.manager,origin="http://localhost:3000")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        original = service.jobs.paths
        build = service.inventory.build
        for mock in (patch.object(service.jobs,"paths",lambda root,name:original(self.tmp,name)),
                     patch.object(service.pipeline,"build",lambda root,*a,**kw:build(self.tmp/"empty",*a,**kw)),
                     patch.object(service.inventory,"build",lambda root,*a,**kw:build(self.tmp/"empty",*a,**kw))):
            mock.start()
            self.addCleanup(mock.stop)
        super().setUp()
        self.addCleanup(self.manager.pool.shutdown)
        self.addCleanup(self._app.settings["reader"].shutdown)

    def call(self,path,status=200,body=None,headers=None):
        headers = dict(headers or {})
        kwargs = {}
        if body is not None:
            headers.setdefault("Content-Type","application/json")
            kwargs.update(method="POST",body=json.dumps(body))
        response = self.fetch("/api/v1/"+path,headers=headers,request_timeout=20,**kwargs)
        assert response.code == status, response.body
        doc = json.loads(response.body)
        assert doc["request_id"] == response.headers["X-Request-ID"]
        return doc["error"]["code"] if status>=400 else doc["data"]

    def test_ml_routes(self):
        root="ml/"
        assert self.call(root+"health")["active"] is None
        assert self.call(root+"models")=={"records":[]}
        self.call(root+"models/%2e%2e",404)
        self.call(root+"overview?start=2022-08",422)
        self.call(root+"build",422,{"products":["../sample"]})
        self.call(root+"build",422,{"products":["a.rainfall.2022-08"],"path":"x"})
        with patch("gis.api.modelling.labels",return_value=None):
            self.call(root+"train",409,dict(dataset="ml-"+"1"*32,family="tree",parameters={}))
        self.call(root+"train",422,dict(dataset="ml-"+"1"*32,family="tree",parameters={"depth":900}))
        self.call(root+"activate",422,{"approved":True})
        self.call("exports",422,{"type":"ml_map","id":"../x"})

    def test_ml_queue(self):
        gate=threading.Event()
        with patch("gis.api.modelling.run",side_effect=lambda *_:gate.wait(5) and "INACTIVE"):
            first=self.call("ml/deactivate",202,{})
            second=self.call("ml/deactivate",202,{})
            self.call("ml/deactivate",429,{})
            self.call("ml/jobs/"+second["job"]+"/cancel",202,{})
            assert self.call("ml/jobs/"+second["job"])["status"]=="CANCELLED"
            gate.set()
            assert self.wait(first["job"])["status"]=="FINISHED"

    def test_ml_missing_product(self):
        job=self.call("ml/build",202,{"products":["absent.rainfall.2022-08"]})
        assert self.wait(job["job"])["status"]=="FAILED"
        assert self.call("ml/datasets")["records"]==[]

    def test_export_integrity(self):
        from hashlib import sha256
        m = self.call("exports",202,{"type":"history"})
        path = "exports/"+m["id"]
        assert self.call(path+"/verify")["integrity"]=="VERIFIED"
        for fmt, digest in m["digests"].items():
            response = self.fetch("/api/v1/"+path+"/"+fmt)
            assert sha256(response.body).hexdigest()==digest
            if fmt=="pdf":
                assert response.body.startswith(b"%PDF") and response.body.endswith(b"%%EOF\n")
                assert m["digests"]["json"].encode() in response.body
            assert "attachment" in response.headers["Content-Disposition"]
        self.manager.snapshots[m["id"]][1]["json"]=b"changed"
        assert self.call(path,409)=="INTEGRITY_FAILURE"

    def test_export_bounds(self):
        for params in [{"type":"other"},{"type":"workflow","job":"../"},{"type":"rainfall","start":"bad"}]:
            assert self.call("exports",422,params)=="INVALID_EXPORT"
        first = self.call("exports",202,{"type":"workflow"})
        for _ in range(12):
            self.call("exports",202,{"type":"workflow"})
        assert len(self.call("exports")["reports"])==12
        self.call("exports/"+first["id"],404)
        self.call("exports/invalid",404)

    def test_empty_export(self):
        from gis.api.exports import spreadsheet
        assert b"'=cmd" in spreadsheet([dict(text="=cmd")])
        m = self.call("exports",202,{"type":"workflow"})
        assert m["records"]==0 and "csv" not in m["digests"]

    def test_research_history(self):
        records = [{"record_id":"note","district":"Test","reference":"source","affected":None}]
        with patch.object(service,"citations",return_value=dict(records=records,sha256="fixture")):
            doc = self.call("analytics/history")
            assert doc["summary"]["missing"]["coordinates"]==["note"]
            assert self.call("analytics/districts")["districts"]=={"Test":["note"]}
            assert self.call("analytics/history?start=2022-08",422)=="INVALID_QUERY"

    def test_research_absent(self):
        with patch.object(service,"citations",side_effect=FileNotFoundError):
            summary = self.call("analytics/summary")
            assert summary["rainfall"]["status"]=="DATA_UNAVAILABLE"
            assert summary["comparisons"]["monthly"]==[]
            assert summary["history"]["observations"]==0
            assert not summary["quality"]["readiness"]["ready"]
            assert summary["quality"]["valid_elevation_pct"] is None
            assert "path" not in summary["boundary"]

    def test_research_validation(self):
        for query in ("start=bad","end=2022-08","start=2022-08&start=2022-09","url=x"):
            assert self.call("analytics/summary?"+query,422) in ("INVALID_INTERVAL","INVALID_QUERY")
        assert self.call("analytics/invalid",404)=="UNKNOWN_ENDPOINT"

    def test_health(self):
        assert self.call("health")=={"status":"OK"}
        assert self.call("info")["api"]=="v1"
        assert self.call("capabilities")["capacity"]==2

    def test_dashboard_assets(self):
        r = self.fetch("/")
        assert r.code==200 and b"/app.mjs" in r.body and b"__API_BASE__" not in r.body
        assert "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]
        for path in app.ASSETS:
            assert self.fetch("/"+path).code==200
        for path in ("/gis/api/app.py","/data/areas-of-interest.json","/%2e%2e/README.md"):
            assert self.fetch(path).code==404

    def test_dashboard_api_base(self):
        for base in ("/api/v1", "http://127.0.0.1:1/api/v1", "http://localhost:65535/api/v1"):
            with patch.dict("os.environ", FLOOD_API_BASE=base):
                response = self.fetch("/")
                assert response.code == 200 and base.encode() in response.body
        for base in ("http://localhost:0/api/v1", "http://127.0.0.1:65536/api/v1",
                     "https://example.org/api/v1", "/api/v1?token=invalid"):
            with patch.dict("os.environ", FLOOD_API_BASE=base):
                response = self.fetch("/")
                assert response.code == 500
                assert json.loads(response.body)["error"]["code"] == "INVALID_API_BASE"

    def test_dashboard_geography(self):
        from shapely.geometry import shape
        data = self.call("aois/swat/geometry")
        assert data["provisional"] and data["year"]==2019
        assert shape(data["geometry"]).is_valid and data["districts"]
        assert self.call("aois/development-window/geometry")["year"] is None
        assert self.call("aois/other/geometry",404)=="UNKNOWN_AOI"

    def supply_test_notes(self):
        """Exercise the full citation parser on clones without private local notes."""
        if service.pipeline.NOTES.is_file():
            return
        import pandas as pd
        tmp = tempfile.TemporaryDirectory(prefix="synthetic-test-",dir=service.pipeline.ROOT/"data/interim")
        self.addCleanup(tmp.cleanup)
        notes = Path(tmp.name)/"synthetic.csv"
        pd.DataFrame([dict(record_id="synthetic-test",source="Synthetic",
            source_url="https://www.ndma.gov.pk/synthetic-test-only",district="Swat",event_date="2022-08-01",
            published="",location="",longitude="",latitude="",affected="",confidence="low",
            description="Synthetic fixture",limitations="Synthetic",flood_type="Synthetic")
            ]).to_csv(notes,index=False)
        notes.with_suffix(".json").write_text(json.dumps(dict(sha256=service.pipeline.digest(notes),
            version="synthetic",retrieved="2023-01-01T00:00:00Z")))
        mock = patch.object(service.pipeline,"NOTES",notes)
        mock.start()
        self.addCleanup(mock.stop)

    def test_absent_evidence(self):
        with patch.object(service.pipeline,"NOTES",self.tmp.resolve()/"absent.csv"):
            assert self.call("evidence")["status"]=="DATA_UNAVAILABLE"

    def test_dashboard_evidence(self):
        self.supply_test_notes()
        data = self.call("evidence")
        assert len(data["sha256"])==64
        assert all(r["reference"].startswith("https://") and "location_quality" in r for r in data["records"])
        assert "rain_mm" in self.call("assessment/configuration")["indicators"]

    def test_empty_environment(self):
        assert not self.call("environment/readiness")["ready"]
        assert self.call("products")["products"]==[]
        assert all(l["status"]=="DATA_UNAVAILABLE" for l in self.call("environment/layers")["layers"])
        for path in ("missing.slope","missing.slope/preview","%2E%2E/secret",
                     "missing.unknown/verify","missing.slope/tiles/99/-1/0"):
            assert self.call("products/"+path,404)
        assert self.call("products?start=2022-08",422)=="INVALID_QUERY"

    def test_preview_contract(self):
        # Synthetic transport fixture only. There is no provider receipt or job.
        from gis.api import products
        item = ("slope","terrain/slope.tif",None)
        meta = dict(id="test.slope",layer="slope",sha256="a"*64,job="test",
                    generated="synthetic",month=None,units="degrees")
        with patch.object(service,"report",return_value={"context":{},"action":"run"}), \
                patch.object(products,"candidates",return_value=[item]), \
                patch.object(service.pipeline,"recheck"), \
                patch.object(products,"materialize",return_value=(meta,{"synthetic":True})) as render:
            assert self.call("products/test.slope/metadata")==meta
            assert self.call("products/test.slope/preview")["preview"]["synthetic"]
            assert self.call("products/test.slope/verify")["sha256"]==meta["sha256"]
            render.side_effect = ValueError("private details")
            assert self.call("products/test.slope",409)=="INTEGRITY_FAILURE"

    def test_catalog(self):
        assert self.call("aois")["swat"]["provisional"]
        assert self.call("aois/swat")["reference_year"]==2019
        assert self.call("aois/development-window/coverage")["aoi"]
        d = self.call("datasets")
        assert not d["readiness"]["ready"]
        row = self.call("datasets/"+d["files"][0]["dataset_id"])
        assert not row["file_exists"] and "path" not in row
        assert self.call("datasets/quality")["datasets"]
        assert self.call("datasets/compatibility")["status"]=="UNVERIFIED"
        assert self.call("datasets/rainfall/completeness?start=2022-07&end=2022-08")["expected"]==2
        assert self.call("datasets/elevation/coverage")["elevation_posts"]["percent"] is None
        assert not self.call("datasets/rivers/validation")["files"][0]["ready"]

    def test_blocked(self):
        assert self.call("readiness")["analysis"]=="BLOCKED"
        assert self.call("assessment/readiness")["environment"]=="DATA_UNAVAILABLE"
        assert self.call("assessment/configuration")["normalized"]
        assert len(self.call("datasets/missing")["missing"])==4

    def test_errors(self):
        for path in ("jobs/no","reports/no","aois/no","datasets/no","unknown"):
            assert self.call(path,404)
        assert self.call("reports/%2e%2e",422)=="INVALID_ID"
        assert self.call("jobs/analysis",422,{"job":"../x"})=="INVALID_ID"
        assert self.call("jobs/analysis",415,{},{"Content-Type":"text/plain"})=="JSON_REQUIRED"
        assert self.call("analysis/run",413,{"x":"a"*18000})=="BODY_TOO_LARGE"
        assert self.call("jobs/assessment",404,{"source_job":"missing"})=="REPORT_UNAVAILABLE"

    def test_reliability_limits(self):
        with patch.object(app,"MAX_JSON",20):
            self.call("health",413)
        self.call("health?start=2022-01",422)
        self.call("jobs/analysis",422,{"start":[]})
        for _ in range(29):
            self.call("exports",422,{})
        self.call("exports",429,{})
        assert self.call("health")["status"]=="OK"
        assert public({"api_key":"x","Authorization":"x","status":"OK"})=={"status":"OK"}

    def test_pool_shutdown(self):
        self.manager.pool.shutdown()
        self.call("jobs/analysis",503,{"job":"off"})
        assert self.call("jobs/off")["status"]=="FAILED"
        assert not self.manager.active

    def test_bad_marker(self):
        self.manager.folder.mkdir()
        for payload in [b"[]",b"broken",b" "*65537,b'{"job":"other"}']:
            (self.manager.folder/"bad.json").write_bytes(payload)
            self.call("jobs/bad",409)

    def test_monitor_routes(self):
        root="monitor/"
        assert self.call(root+"alerts")=={"records":[]}
        self.call(root+"providers?start=2022-08",422)
        self.call(root+"check",422,{"url":"https://invalid"})
        self.call(root+"forecast",409,{})
        self.call(root+"alerts/"+"a"*24+"/resolve",404,{})
        with patch("gis.api.monitor.snapshot",return_value=dict(insights=[])):
            self.call(root+"assistant",422,{"question":""})
            assert "No live" in self.call(root+"assistant",202,{"question":"rain today?"})["text"]
        with patch("gis.api.monitor.check",return_value="CHECKED"):
            job=self.call(root+"check",202,{})
            assert self.wait(job["job"])["outcome"]=="CHECKED"

    def test_browser(self):
        assert self.call("health",403,headers={"Origin":"https://external.example"})=="ORIGIN_DENIED"
        assert self.call("health",403,headers={"Host":"remote.example"})=="HOST_DENIED"
        response = self.fetch("/api/v1/health",headers={"Origin":"http://localhost:3000"})
        assert response.headers["Access-Control-Allow-Origin"]=="http://localhost:3000"
        with pytest.raises(ValueError):
            app.make_app(origin="*")

    def wait(self,name):
        for _ in range(400):
            record = self.call("jobs/"+name+"/status")
            if record["status"] not in ("QUEUED","RUNNING"):
                return record
            time.sleep(.05)
        self.fail("job timeout")

    def test_archived_report_without_products(self):
        # A source checkout preserves the report documents, not private products.
        self.call("jobs/workflow",202,{"job":"archive"})
        assert self.wait("archive")["outcome"]=="INCOMPLETE"
        assert "archive" in self.call("reports")["ids"]
        import shutil
        for name in ("archive","archive-24","archive-25"):
            shutil.rmtree(self.tmp/"data/processed/analysis"/name)
        # The actual local API markers still describe the run, but the archived
        # documents are not advertised as usable reports.
        assert self.call("reports")["ids"]==[]
        assert self.call("reports/archive",409)=="INTEGRITY_FAILURE"
        # A clean checkout will not have the local API markers either.
        for p in self.manager.folder.glob("*"):
            p.unlink()
        assert self.call("jobs")["ids"]==[]
        assert self.call("jobs/archive",404)=="UNKNOWN_JOB"

    def test_chain(self):
        assert self.call("jobs/workflow",202,{"job":"chain"})["status"]=="QUEUED"
        assert self.wait("chain")["outcome"]=="INCOMPLETE"
        assert self.call("jobs/chain")["report"]=="/api/v1/reports/chain"
        assert self.call("reports/chain/verify")["integrity"]=="VERIFIED"
        assert self.call("analysis/jobs/chain-24/results")["stages"]["terrain"]["status"]=="DATA_UNAVAILABLE"
        assert self.call("assessment/jobs/chain-25/report")["status"]=="DATA_UNAVAILABLE"
        assert "chain" in self.call("reports")["ids"]
        assert self.call("jobs/analysis",409,{"job":"chain-24"})=="DUPLICATE_JOB"
        (self.tmp/"reports/analysis/chain/report.md").write_text("test damage")
        assert self.call("reports/chain",409)=="INTEGRITY_FAILURE"

    def test_independent(self):
        self.supply_test_notes()
        self.call("analysis/run",202,{"job":"a"})
        assert self.wait("a")["outcome"]=="PARTIALLY_COMPLETE"
        self.call("assessment/run",202,{"job":"b","source_job":"a","configuration":{"minimum_coverage":.9}})
        assert self.wait("b")["outcome"]=="DATA_UNAVAILABLE"
        assert self.call("jobs/b/verify")["integrity"]=="VERIFIED"

    def test_capacity_failure_restart(self):
        gate = threading.Event()
        def broken(req):
            gate.wait(5)
            raise ValueError("sensitive detail")
        with patch.object(service,"execute",broken):
            self.call("jobs/workflow",202,{"job":"first"})
            self.call("analysis/run",409,{"job":"first-25"})
            self.call("analysis/run",202,{"job":"second"})
            assert self.call("analysis/run",429,{})=="JOB_CAPACITY"
            gate.set()
            assert self.wait("first")["error"]=="PROCESSING_FAILURE"
            self.wait("second")
        self.manager.save(dict(job="lost",status="RUNNING"),".json")
        assert self.call("jobs/lost")["status"]=="INTERRUPTED_OR_UNKNOWN"


@pytest.mark.parametrize("cfg",[{"weights":{"bad":1}},{"weights":{"rain_mm":0}},
                                {"minimum_coverage":0},{"thresholds":[.7,.2]},{"anchors":{}}])
def test_invalid_config(cfg):
    with pytest.raises(Problem,match="INVALID_CONFIGURATION"):
        submission("assessment",json.dumps(dict(source_job="a",configuration=cfg)).encode())


@pytest.mark.parametrize("body",[b'{"start":"2022-99"}',b'{"aoi":"other"}',b'{"file":"x"}',
                                 b'{"start":"1981-01","end":"2022-01"}',b'{"job":"a","job":"b"}'])
def test_contract(body):
    with pytest.raises(Problem):
        submission("analysis",body)


def test_redact():
    assert public({"path":"secret","x":"https://example.com/?token=123"})=={"x":"[redacted]"}
