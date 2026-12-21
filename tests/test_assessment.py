"""Synthetic arrays and private fixture rasters only. No provider registration."""
import json
import shutil

import numpy as np
import pytest
from pyproj import CRS
from shapely import box

from gis.alignment import AOI, geographic_area_km2
from gis.analysis import jobs
from gis.analysis.spatial import Grid, ND, gdal, project
from gis.assessment import cli, model, spatial


@pytest.mark.parametrize("bad",[{},{"rain_mm":-1},{"slope_deg":0},{"bad":1},{"density":True},
                                {"density":float("nan")},{"daily_equivalent":1,"rain_mm":1}])
def test_bad_weights(bad):
    with pytest.raises(ValueError):
        model.configure({"weights":bad})


@pytest.mark.parametrize("bad",[{"thresholds":[.7,.3]},{"minimum_coverage":0},{"perturbation":1},
                                 {"thresholds":[0]},{"anchors":{"density":[1,1]}},{"x":1}])
def test_config_bounds(bad):
    with pytest.raises(ValueError):
        model.configure(bad)


def test_weight_normalization_and_sensitivity():
    cfg = model.configure(dict(weights=dict(rain_mm=2,distance_m=2,density=0),
                               thresholds=[.5],perturbation=.25))
    assert cfg["normalized"]=={"rain_mm":.5,"distance_m":.5}
    s = model.summary(dict(rain_mm=400,distance_m=5000),cfg)
    assert s["index"]==.5 and s["ordinal"]==2 and s["class_changes"]==2
    assert len(s["scenarios"])==4 and s["max_absolute_shift"]>0
    assert all(sum(w.values())==pytest.approx(1) for _,w in model.scenarios(cfg))


def test_indicators():
    cfg = model.configure()
    assert model.normalize("slope_deg",0,cfg)==1
    assert model.normalize("elevation_m",3000,cfg)==0
    assert model.normalize("rain_mm",1000,cfg)==1
    assert model.normalize("anomaly_mm",0,cfg)==pytest.approx(1/3)
    assert model.values_for(dict(month="2020-02",rain_mm=29))["daily_equivalent"]==1
    with pytest.raises(ValueError):
        model.normalize("slope_deg",91,cfg)


def test_missing_and_nodata():
    cfg = model.configure(dict(weights=dict(density=1,distance_m=1)))
    assert model.summary(dict(density=1),cfg)["index"] is None
    index,classes,_ = model.score(dict(density=1,distance_m=np.array([0,np.nan,5000])),cfg)
    assert np.isnan(index[1]) and np.isnan(classes[1])
    assert index[0]==.75 and index[2]==.25


def test_no_loss_inference():
    e = model.readiness(dict(observations=8,coordinates=0))
    assert e["exposure"]=="EXPOSURE_DATA_UNAVAILABLE"
    assert e["vulnerability"]=="VULNERABILITY_DATA_UNAVAILABLE"
    assert e["validation"]=="INDEPENDENT_LABELS_REQUIRED"
    assert e["risk"]=="RISK_ASSESSMENT_BLOCKED"
    e = model.readiness({},[{"kind":"population"},{"kind":"fragility"}])
    assert "REVIEW_REQUIRED" in e["exposure"] and "REVIEW_REQUIRED" in e["vulnerability"]
    assert e["risk"]=="RISK_ASSESSMENT_BLOCKED"


@pytest.mark.parametrize("key,value",[("size",[5,4]),("geoTransform",[1,1,0,4,0,-1]),
                                       ("coordinateSystem",{"wkt":"EPSG:4326"})])
def test_alignment_rejection(key,value):
    crs = CRS(32642)
    grid = Grid(0,4,1,4,4,crs)
    info = dict(driverShortName="GTiff",size=[4,4],geoTransform=[0,1,0,4,0,-1],
                bands=[{"noDataValue":ND}],coordinateSystem={"wkt":crs.to_wkt()})
    spatial.check_grid(info,grid)
    info[key] = value
    with pytest.raises(ValueError):
        spatial.check_grid(info,grid)


@pytest.mark.skipif(not shutil.which("gdal_translate"),reason="GDAL CLI required")
def test_synthetic_rasters_and_coverage(tmp_path):
    shape = box(71.119,34.119,71.131,34.131)
    aoi = AOI("synthetic","Synthetic",shape,4326,"EPSG:4326",geographic_area_km2(shape,4326))
    polygon,crs = project(aoi)
    root = tmp_path/"synthetic"
    out = tmp_path/"synthetic-scores"
    out.mkdir()
    for key,step,value in [("elevation_m",50,300),("distance_m",100,5000)]:
        dest = root/spatial.RASTERS[key][0]
        dest.parent.mkdir(parents=True)
        grid = Grid.around(polygon,crs,step)
        raw = tmp_path/(key+".bin")
        with grid.array(raw) as cells:
            cells[:]=value
            if key=="distance_m":
                cells[grid.height//2,grid.width//2]=ND
        grid.export(raw,dest)
    params = dict(terrain_m=50,river_m=100)
    config = dict(weights=dict(elevation_m=1,distance_m=1),minimum_coverage=1)
    s = spatial.screen(root,params,aoi,{},model.configure(config),out)
    assert s["status"]=="INSUFFICIENT_COVERAGE" and not list(out.iterdir())
    config["minimum_coverage"]=.7
    s = spatial.screen(root,params,aoi,{},model.configure(config),out)
    assert s["status"]=="SCREENED" and s["resolution_m"]==100
    assert s["valid_cells"]==s["class_counts"][1] and s["missing_cells"]>=1
    info = json.loads(gdal("gdalinfo","-json","-mm",out/"index.tif"))
    assert info["bands"][0]["computedMin"]==info["bands"][0]["computedMax"]==.5
    assert info["bands"][0]["noDataValue"]==ND


def test_configuration_cli(tmp_path,capsys):
    cfg = tmp_path/"synthetic.json"
    cfg.write_text('{"weights":{"density":2}}')
    assert cli.main(["validate","--config",str(cfg)])==0
    assert json.loads(capsys.readouterr().out)["normalized"]=={"density":1}
    cfg.write_text('{"weights":{}}')
    assert cli.main(["validate","--config",str(cfg)])==2


def test_offline_reports(tmp_path,monkeypatch,capsys):
    monkeypatch.setattr(cli,"ROOT",tmp_path)
    monkeypatch.setattr(cli.pipeline,"recheck",lambda ctx:None)
    src = tmp_path/"reports/analysis/swat-2-4"
    src.mkdir(parents=True)
    (src/"report.json").write_text("synthetic fixture")
    def inspect(args,cfg,job):
        context = dict(job=job,source_job="swat-2-4",source_report_sha256=cli.digest(src/"report.json"),
                       classification="SYNTHETIC TEST ONLY",started=jobs.now(),inputs=[],
            aoi=dict(name="Synthetic",key="synthetic",year=None,provisional=False),
            source_crs="EPSG:4326",target_crs="EPSG:32642",outputs="synthetic",
            parameters=dict(month="2022-08",mcda=cfg))
        return context,None,None,{},["missing fixture"],model.readiness({})
    monkeypatch.setattr(cli,"inspect",inspect)
    real_verify = jobs.verify
    monkeypatch.setattr(jobs,"verify",lambda root,job: {} if job=="swat-2-4" else real_verify(root,job))
    assert cli.main(["readiness"])==1
    for name in ("first","second"):
        assert cli.main(["run","--job",name])==1
        assert cli.main(["run","--job",name])==2
    assert jobs.normalized(real_verify(tmp_path,"first"))==jobs.normalized(real_verify(tmp_path,"second"))
    folder,reports = jobs.paths(tmp_path,"first")
    assert not list(folder.iterdir())
    assert cli.main(["verify","--job","first"])==0
    (reports/"report.json").write_text("synthetic corruption")
    assert cli.main(["verify","--job","first"])==2
