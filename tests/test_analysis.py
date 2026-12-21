"""Synthetic analysis fixtures in temporary storage. Production originals are read only."""
import argparse
import json
import shutil
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely import LineString, Polygon, box

from gis.alignment import AOI, geographic_area_km2, resolve_aoi
from gis.acquire import digest
from gis.analysis import pipeline as P, rainfall, terrain, vectors, jobs, features
from gis.analysis.spatial import Grid, Samples, gdal, project
from gis.pipeline import NOTES


def fixture(shape):
    return AOI("synthetic","Synthetic",shape,4326,"EPSG:4326",geographic_area_km2(shape,4326))


@pytest.fixture
def aoi():
    return fixture(box(71.119,34.119,71.131,34.131))


def params(**extra):
    return {**P.DEFAULTS,"start":"2022-08","end":"2022-09",**extra}


def test_synthetic_full_engine(tmp_path,aoi):
    if not all(shutil.which(t) for t in ("gdal_create","gdalinfo","gdalwarp","gdal_translate","gdalbuildvrt")):
        pytest.skip("GDAL CLI required for synthetic integration")
    src = tmp_path/"synthetic"
    src.mkdir()
    tif = src/"synthetic.tif"
    gdal("gdal_create","-of","GTiff","-outsize",7200,2400,"-a_srs","EPSG:4326",
         "-a_ullr",-180,60,180,-60,"-a_nodata",-9999,"-burn",12,"-ot","Float32",
         "-co","COMPRESS=DEFLATE",tif)
    hgt = src/"N34E071.SRTMGL1.hgt.zip"
    with ZipFile(hgt,"w",ZIP_DEFLATED) as z:
        with z.open("N34E071.hgt","w") as stream:
            row = np.arange(3601,dtype=">i2").tobytes()
            for _ in range(3601):
                stream.write(row)
    shp = src/"HydroRIVERS_v10_as.shp"
    gpd.GeoDataFrame({k:[1] for k in ("HYRIV_ID","NEXT_DOWN","LENGTH_KM","UPLAND_SKM","ORD_STRA")},
        geometry=[LineString([(71.11,34.11),(71.14,34.14)])],crs=4326).to_file(shp,index=False)
    archive = src/"synthetic.zip"
    with ZipFile(archive,"w") as z:
        for p in src.glob(shp.stem+".*"):
            z.write(p,"synthetic/"+p.name)
    notes = src/"synthetic.csv"
    pd.DataFrame([dict(record_id="synthetic-test",source="Synthetic",source_url="https://example.org/test",
        district="Swat",event_date="2022-08-01",published="2022-08-02",location="",
        longitude="",latitude="",affected="",confidence="low",description="Synthetic fixture",
        limitations="Synthetic",flood_type="Synthetic")]).to_csv(notes,index=False)
    notes.with_suffix(".json").write_text(json.dumps(dict(sha256=digest(notes),version="synthetic",
                                                           retrieved="2023-01-01T00:00:00Z")))
    ctx = dict(job="synthetic",classification="SYNTHETIC TEST ONLY",aoi=dict(key=aoi.key,name=aoi.name,
               year=None,provisional=False),eligible_ids=["synthetic"],months=["2022-08","2022-09"],
               target_crs="EPSG:32642",parameters=params(),started=jobs.now(),source_crs="EPSG:4326",
               inputs=[],outputs="synthetic")
    handlers = dict(rainfall=lambda out,_: rainfall.analyze(aoi,[(m,tif,-9999) for m in ctx["months"]],params(),out),
        terrain=lambda out,_: terrain.analyze(aoi,[hgt],params(),out),
        rivers=lambda out,_: vectors.rivers(aoi,archive,params(),out),
        historical=lambda out,_: vectors.historical(aoi,notes,out),
        features=lambda out,stats: features.combine(ctx,stats,out))
    staging = tmp_path/"synthetic-stage"
    staging.mkdir()
    report = P.execute(ctx,"run",{k:[] for k in P.STAGES},handlers,staging)
    assert report["status"]=="COMPLETE", {k:v["errors"] for k,v in report["stages"].items()}
    stats = {k:v["statistics"] for k,v in report["stages"].items()}
    assert stats["rainfall"]["monthly"][0]["mean"]==12
    assert 0 < stats["terrain"]["slope_deg"]["mean"] < 5
    assert stats["terrain"]["aspect_deg"]["valid"] > 0
    assert 1 < stats["rivers"]["total_km"] < 2
    assert stats["rivers"]["distance_m"]["minimum"] >= 0
    assert stats["features"]["rows"]==2
    # Verify the isolated preview codecs without making a provider registration.
    from gis.api import products
    meta,view = products.rain_view(staging/"rainfall/2022-08.json",aoi,"2022-08",stats["rainfall"])
    assert meta["resolution_degrees"]==.05 and view["cells"][0][-1]==12
    for layer,path in (("elevation","terrain/elevation.tif"),("slope","terrain/slope.tif"),
                       ("aspect","terrain/aspect.tif"),("proximity","rivers/distance.tif")):
        meta,view = products.raster_view(staging/path,aoi,layer,stats[path.split("/")[0]])
        assert meta["nodata"]==-9999 and view["maximum"]>=view["minimum"]
    meta,view = products.vector_view(staging/"rivers/reaches.gpkg",aoi,"rivers",stats["rivers"])
    assert view["coordinates"] and meta["coverage"]["shown"]==1
    assert not list(products.candidates(report))
    jobs.publish(tmp_path,report,staging)
    assert jobs.verify(tmp_path,"synthetic")["status"]=="COMPLETE"
    with pytest.raises(FileExistsError):
        jobs.publish(tmp_path,report,staging)
    table = tmp_path/"data/processed/analysis/synthetic/features/aoi-month.csv"
    table.write_text("synthetic damage")
    with pytest.raises(ValueError):
        jobs.verify(tmp_path,"synthetic")


def test_project_mask(aoi):
    polygon,crs = project(aoi)
    assert crs.to_epsg()==32642 and project(resolve_aoi("swat"))[1].to_epsg()==32643
    grid = Grid.around(polygon,crs,100)
    mask = np.vstack([m for _,m,_,_ in grid.stripes(polygon)])
    assert mask.any() and not mask.all()
    with pytest.raises(ValueError):
        Grid.around(polygon,crs,0)


def test_wrong_crs_and_geometry(aoi):
    from dataclasses import replace
    with pytest.raises(ValueError):
        project(replace(aoi,crs=3857))
    with pytest.raises(ValueError):
        project(replace(aoi,geometry=Polygon([(0,0),(1,1),(1,0),(0,1)])))
    with pytest.raises(ValueError):
        project(fixture(box(71,34,73,35)))


def test_samples(tmp_path):
    sample = Samples(tmp_path/"synthetic")
    sample.add(np.array([2.,4.]))
    sample.add(np.array([6.,8.]))
    stats = sample.summary(5)
    assert stats["median"] == stats["mean"] == 5 and stats["nodata_percent"]==20
    assert stats["stddev"]==pytest.approx(np.sqrt(5))
    with pytest.raises(ValueError):
        sample.add(np.array([np.nan]))


def test_calendar_and_cross_year():
    data = [dict(month=f"2022-{i:02}",mean=i,missing=0) for i in range(1,13)]
    settings = params(start="2022-01",end="2023-02",seasons={"winter":[12,1,2]})
    annual,seasonal,anomaly = rainfall.calendar(data,settings)
    assert annual[0]["total_mm"]==78 and annual[0]["mean_mm"]==6.5
    assert annual[1]["status"]=="INELIGIBLE"
    assert seasonal[-1]["partial_mm"]==12 and seasonal[-1]["total_mm"] is None
    assert all(r["anomaly_mm"] is None for r in anomaly)
    data[1]["missing"]=1
    annual,_,_=rainfall.calendar(data,settings)
    assert annual[0]["missing"]=="2022-02" and annual[0]["total_mm"] is None
    with pytest.raises(ValueError):
        rainfall.calendar(data+data,settings)


@pytest.mark.parametrize("base,expected",[(0,None),(5,100)])
def test_anomaly(base,expected):
    rows = [dict(month=f"{y}-01",mean=base if y<2023 else 10,missing=0) for y in range(2020,2024)]
    settings = params(start="2020-01",end="2023-01",baseline=["2020-01","2022-12"])
    result = rainfall.calendar(rows,settings)[2][-1]
    assert result["anomaly_mm"]==10-base and result["anomaly_percent"]==expected
    assert rainfall.calendar(rows[1:],settings)[2][-1]["status"]=="UNAVAILABLE"


def test_terrain_angles_and_voids():
    z = np.tile(np.arange(7,dtype=float),(7,1))
    slopes,aspects = terrain.derivatives(z,1)
    assert slopes[3,3]==45 and aspects[3,3]==270 and np.isnan(slopes[0]).all()
    z[3,3]=np.nan
    assert np.isnan(terrain.derivatives(z,1)[0][2:5,2:5]).all()
    assert np.isnan(terrain.derivatives(np.ones((4,4)),1)[1]).all()


def test_empty_river_and_crs(aoi):
    frame = gpd.GeoDataFrame({"HYRIV_ID":[1]},geometry=[LineString([(0,0),(1,1)])])
    crs = project(aoi)[1]
    with pytest.raises(ValueError,match="CRS"):
        vectors.clipped(frame,aoi,crs)
    with pytest.raises(ValueError,match="no valid"):
        vectors.clipped(frame.set_crs(4326),aoi,crs)


def test_evidence_accuracy(aoi):
    frame = pd.DataFrame(dict(longitude=[71.125,72,None],latitude=[34.125,34,None],
                              location=["","",""],district=["","","Swat"],event_date=["","",""]))
    result,points = vectors.locate(frame,aoi,"EPSG:4326")
    assert len(points)==2
    assert result.aoi_relation.tolist()==["INSIDE","OUTSIDE","UNKNOWN"]
    assert result.location_quality.iloc[-1]=="DISTRICT_ONLY"
    assert set(result.date_quality)=={"DATE_UNKNOWN"}
    with pytest.raises(ValueError):
        vectors.locate(frame,aoi,None)
    frame.loc[0,"longitude"]=190
    with pytest.raises(ValueError):
        vectors.locate(frame,aoi,4326)


def test_feature_schema_and_provenance():
    row = {k:1 for k in features.SCHEMA}
    row.update(job="synthetic",sources="synthetic",feature_id="synthetic")
    features.validate(pd.DataFrame([row]))
    for broken in (dict(slope_deg=99),dict(elevation_m=np.nan),dict(sources=""),dict(distance_m=-1)):
        with pytest.raises(ValueError):
            features.validate(pd.DataFrame([{**row,**broken}]))
    with pytest.raises(ValueError):
        features.validate(pd.DataFrame([row,row]))
    with pytest.raises(ValueError,match="CRS"):
        features.combine({"target_crs":"EPSG:32642"},
                         {"rainfall":{},"terrain":{"crs":"EPSG:4326"},"rivers":{"crs":"EPSG:32642"}},None)


@pytest.mark.parametrize("name",["../escape","x/y","NUL","CON","x:secret",".",""])
def test_paths(tmp_path,name):
    with pytest.raises(ValueError):
        jobs.paths(tmp_path,name)


def test_failure_and_absence(tmp_path):
    def bad(folder,_):
        (folder/"bad.txt").write_text("synthetic failure")
        raise ValueError("failed test")
    stage = tmp_path/"synthetic"
    stage.mkdir()
    report = P.execute({"months":[]},"terrain",{"terrain":[]},{"terrain":bad},stage)
    assert report["status"]=="FAILED" and not list(stage.iterdir())
    report = P.execute({"months":[]},"terrain",{"terrain":["NOT_AVAILABLE"]},{},stage)
    assert report["status"]=="DATA_UNAVAILABLE"


@pytest.mark.parametrize("setting",[{"terrain_m":1},{"minimum_years":1},{"seasons":{"rain":[1,1]}},
                                     {"slope_breaks":[1,0]},{"baseline":["1901-01","1901-02"]}])
def test_bad_configuration(setting,tmp_path):
    settings = tmp_path/"synthetic.json"
    settings.write_text(json.dumps(setting))
    with pytest.raises(ValueError):
        P.parameters(argparse.Namespace(start="2022-08",end="2022-09",settings=settings))


def test_genuine_historical(tmp_path):
    if not NOTES.is_file() or not NOTES.with_suffix(".json").is_file():
        pytest.skip("private citation inventory unavailable")
    before = digest(NOTES)
    stats = vectors.historical(resolve_aoi("swat"),NOTES,tmp_path)
    assert stats["observations"] >= stats["publications"] > 0
    assert digest(NOTES)==before
    if not stats["coordinates"]:
        assert not (tmp_path/"documented.gpkg").exists()


@pytest.fixture(scope="module")
def genuine():
    args = argparse.Namespace(aoi="swat",settings=None,start="2022-08",end="2022-09")
    return P.inspect(args,P.parameters(args),"real-local-test")


@pytest.mark.parametrize("stage",["rainfall","terrain","rivers","features"])
def test_genuine_environment(genuine,stage,tmp_path):
    ctx,aoi,eligible,blocked = genuine
    if stage=="rainfall" and not any(r["kind"]=="chirps" for r in eligible):
        pytest.skip("no registered CHIRPS month for August-September 2022")
    if stage!="rainfall" and blocked[stage]:
        pytest.skip(stage+": "+blocked[stage][0])
    if stage=="features" and blocked["historical"]:
        pytest.skip("citation inventory unavailable for combined test")
    stage_dir = tmp_path/"outputs"
    stage_dir.mkdir()
    report = P.execute(ctx,stage,blocked,P.processors(ctx,aoi,eligible),stage_dir)
    assert report["status"] in ("COMPLETE","PARTIALLY_COMPLETE")
    assert report["stages"][stage]["outputs"]
    P.recheck(ctx)


def test_cli_offline_job(tmp_path,monkeypatch,capsys):
    # Use the real citation inventory read-only. Redirect all publishing to a temporary tree.
    if not NOTES.exists():
        pytest.skip("private notes absent")
    original = jobs.paths
    monkeypatch.setattr(jobs,"paths",lambda project,job: original(tmp_path,job))
    for name in ("first","second"):
        assert P.main(["historical","--job",name])==0
        assert P.main(["verify","--job",name])==0
        assert P.main(["historical","--job",name])==2
    assert jobs.normalized(jobs.verify(tmp_path,"first"))==jobs.normalized(jobs.verify(tmp_path,"second"))
    assert P.main(["status"])==0
    assert P.main(["verify","--job","../bad"])==2
    assert "VERIFIED" in capsys.readouterr().out


def test_unknown_historical_date(tmp_path,aoi):
    path = tmp_path/"synthetic.csv"
    pd.DataFrame([dict(record_id="synthetic-test",source="Synthetic",source_url="https://example.org/test",
        district="",event_date="",published="",location="",longitude="",latitude="",affected="",
        confidence="low",description="Synthetic fixture",limitations="Synthetic",flood_type="Synthetic")]).to_csv(path,index=False)
    path.with_suffix(".json").write_text(json.dumps(dict(sha256=digest(path),version="synthetic",
                                                        retrieved="2023-01-01T00:00:00Z")))
    result = vectors.historical(aoi,path,tmp_path)
    assert result["date_completeness_pct"]==0 and result["by_precision"]=={"LOCATION_UNKNOWN":1}
    assert result["by_year"]=={"UNKNOWN":1}
    assert not (tmp_path/"documented.gpkg").exists()
