"""All generated examples are synthetic and private to pytest temporary directories."""
import json
from hashlib import sha256

import numpy as np
import pytest

from ml import samples, learning, mapping
from ml.registry import Registry, reviewed
from gis.api import modelling as api
from gis.api.schemas import Problem


@pytest.fixture
def fixture():
    rng=np.random.default_rng(42)
    rows=[]
    for i in range(120):
        x,y=(i%20)*3,(i//20)*3
        rows.append(dict(id=f"fixture-{i}",grid=[x,y],group=str(i//20),target=int(i%2),
                         x=[float(rng.uniform(0,15)+10*(i%2)),float(rng.uniform(0,5))],
                         lon=70.025+.05*x,lat=35.975-.05*y))
    return dict(rows=rows,features=["rainfall","slope"],sha256="fixture",crs="EPSG:4326",
                bounds=[70.,35.2,72.9,36.],resolution=.05,coverage={"missing":0},missing={})


@pytest.mark.parametrize("family",learning.FAMILIES)
def test_models(family,fixture):
    pytest.importorskip("sklearn")
    m=learning.fit(fixture,family,dict(trees=6,split="groups"))
    assert sum(map(sum,m["metrics"]["confusion"]))==120
    assert m["metrics"]["roc"] and m["metrics"]["precision_recall"]
    assert (m["metrics"]["brier"] is None)==(family=="svm")
    assert set(m["explanation"]["permutation"])==set(fixture["features"])
    assert (family=="logistic")==("local" in m["explanation"])
    state=json.loads(json.dumps(m["state"],allow_nan=False))
    assert len(learning.infer(state,np.array([[5.,2.]])))==1
    assert m["partition"]==learning.fit(fixture,family,dict(trees=6,split="groups"))["partition"]


def test_buffer_and_duplicates(fixture):
    pytest.importorskip("sklearn")
    rows=fixture["rows"]
    rows[1]["grid"]=[1,15]
    p=learning.parameters(dict(split="holdout",holdout="5"))
    a,b=next(learning.partitions(rows,p))
    assert 1 not in a and not set(a)&set(b)
    assert {rows[i]["group"] for i in b}=={"5"}
    for a,b in learning.partitions(rows,learning.parameters({})):
        assert all(max(abs(x-y) for x,y in zip(rows[i]["grid"],rows[j]["grid"]))>1 for i in a for j in b)
    rows[1]["grid"]=rows[0]["grid"]
    with pytest.raises(ValueError):
        list(learning.partitions(rows,p))


@pytest.mark.parametrize("config",[{"folds":1},{"depth":True},{"seed":-1},{"split":"random"},
                                   {"holdout":"bad"},{"C":float("nan")},{"method":"exec"}])
def test_invalid_config(config):
    with pytest.raises(ValueError):
        learning.parameters(config)


def test_leakage(fixture):
    pytest.importorskip("sklearn")
    for r in fixture["rows"]:
        r["x"][0]=r["target"]
    with pytest.raises(ValueError,match="target copy"):
        learning.fit(fixture,"tree",{})


def test_mapping(tmp_path,fixture):
    pytest.importorskip("sklearn")
    m=learning.fit(fixture,"logistic",{"split":"holdout","holdout":"5"})
    m.update(dataset_sha256="fixture",sha256="model")
    review=dict(model_sha256="model",thresholds=[.1,.3,.5,.8])
    with pytest.raises(ValueError):
        mapping.predict(fixture,m,None)
    result=mapping.predict(fixture,m,review)
    assert sum(result["counts"])==120
    fixture["rows"][0]["x"][0]=None
    with pytest.raises(ValueError):
        mapping.predict(fixture,m,review)
    import shutil
    if shutil.which("gdal_translate"):
        mapping.rasters(result,tmp_path)
        assert (tmp_path/"class.tif").stat().st_size>0


@pytest.fixture
def support():
    meta=dict(validation="VERIFIED",crs="EPSG:4326",resolution_degrees=.05,units="mm/month",
              aoi={"key":"swat","sha256":"fixture"},coverage={"valid":2},month="2022-08",
              bounds=[70.,35.,70.1,35.05])
    cells=[[70.025,35.025,3.],[70.075,35.025,4.]]
    return meta,cells,dict(rainfall=[3.,4.],slope=[None,10.]),[]


def test_nulls_and_labels(support):
    data=samples.matrix(*support)
    assert data["unlabelled"]==2 and data["missing"]["slope"]==1
    obs=dict(id="test",cell=data["rows"][1]["id"],group="test",target=0,observed=True)
    doc=dict(schema="floodscope.labels.v1",period="2022-09",boundary="fixture",crs="EPSG:4326",
             resolution=.05,target=samples.TARGET,independent=True,reviewed=True,reviewer="synthetic",
             classification="OBSERVED",source_sha256="1"*64,source="synthetic test only",
             protocol="synthetic",uncertainty="synthetic",accuracy_m=1,observations=[obs])
    assert samples.matrix(*support,doc)["usable"]==1
    for changes in (dict(period="2022-08"),dict(observations=[obs,obs]),dict(independent=False),
                    dict(observations=[dict(obs,observed=False)]),dict(accuracy_m=2000)):
        with pytest.raises(ValueError):
            samples.matrix(*support,dict(doc,**changes))


@pytest.mark.parametrize("key,val",[("crs","EPSG:3857"),("resolution_degrees",.01),
                                    ("validation","UNVERIFIED"),("bounds",[0,0,1,1])])
def test_support(support,key,val):
    support[0][key]=val
    with pytest.raises(ValueError):
        samples.matrix(*support)


def test_registry(tmp_path,monkeypatch):
    reg=Registry(tmp_path)
    key="ml-"+"1"*32
    reg.publish("models",key,dict(family="tree"))
    assert reg.get("models",key)["family"]=="tree"
    with pytest.raises(FileExistsError):
        reg.publish("models",key,{})
    with pytest.raises(ValueError):
        reg.get("models","../secret")
    (reg.folder("models",key)/"record.json").write_bytes(b"bad")
    with pytest.raises(ValueError):
        reg.get("models",key)
    labels=tmp_path/"data/interim/ml-labels.json"
    labels.parent.mkdir()
    labels.write_text("{}")
    monkeypatch.setenv(api.LABEL_PIN,"0"*64)
    with pytest.raises(ValueError):
        reviewed(tmp_path,"ml-labels",api.LABEL_PIN)


def test_comparable_only(tmp_path):
    reg=Registry(tmp_path)
    for i,partition in enumerate(["a","a","b"]):
        reg.publish("models","ml-"+str(i)*32,dict(family="test",metrics={},partition=partition,dataset_sha256="fixture"))
    assert len(api.compare(reg,"ml-"+"0"*32))==2


def test_genuine_rainfall_readonly(tmp_path):
    root=api.service.inventory.ROOT
    key="swat-rain-202208-p210"
    if not (root/"data/raw/rainfall/chirps/v3/chirps-v3.0.2022.08.tif").exists() or not (root/"reports/analysis"/key).exists():
        pytest.skip("requires local CHIRPS and the verified published native rainfall product")
    data=api.matrix(root,[key+".rainfall.2022-08"],None)
    assert data["samples"]==data["unlabelled"]==193 and data["usable"]==0
    assert np.mean([r["x"][0] for r in data["rows"]])==pytest.approx(180.83,abs=.01)
    assert data["sources"][0]["inputs"][0]["sha256"]=="77339dd0f65c186483650c1b2c9bc9db68f94a4d37d34e94dbcb3d810fd7b259"


def test_isolated_training_and_activation(tmp_path,fixture,monkeypatch):
    """Synthetic-only registry and review, no project job or public model."""
    from ml.worker import isolated_fit
    pytest.importorskip("sklearn")
    reg=Registry(tmp_path)
    model=isolated_fit(fixture,"logistic",dict(split="holdout",holdout="5"))
    key="ml-"+"a"*32
    model.update(dataset_sha256="fixture",dataset="ml-"+"b"*32)
    reg.publish("models",key,model)
    saved=reg.get("models",key)
    monkeypatch.delenv("FLOOD_ML_REVIEW_SHA256",raising=False)
    assert reg.approval(saved) is None
    note=dict(model=key,model_sha256=saved["sha256"],thresholds=[.1,.3,.6,.8],
        reviewer="synthetic",rationale="software test",independent_evidence="synthetic",
        decision="APPROVED",dataset_sha256="fixture",minimum_balanced_accuracy=.001,minimum_recall=.001)
    path=tmp_path/"data/interim/ml-review.json"
    path.parent.mkdir()
    raw=json.dumps(note).encode()
    path.write_bytes(raw)
    pin=sha256(raw).hexdigest()
    monkeypatch.setenv("FLOOD_ML_REVIEW_SHA256",pin)
    assert reg.approval(saved)["review_sha256"]==pin
    reg.publish("events","ml-"+"c"*32,dict(activate=True,model=key,review_sha256=pin))
    assert reg.active()==key
    path.write_bytes(b"{}")
    with pytest.raises(ValueError):
        reg.active()
    reg.publish("events","ml-"+"d"*32,dict(activate=False))
    assert reg.active() is None


def test_real_dataset_export(tmp_path,monkeypatch):
    from types import SimpleNamespace
    from gis.api import exports
    root=api.service.inventory.ROOT
    job="swat-rain-202208-p210"
    if not (root/"data/raw/rainfall/chirps/v3/chirps-v3.0.2022.08.tif").exists() or not (root/"reports/analysis"/job).exists():
        pytest.skip("verified CHIRPS job required")
    monkeypatch.delenv(api.LABEL_PIN,raising=False)
    data=api.matrix(root,[job+".rainfall.2022-08"],None)
    key="ml-"+"4"*32
    reg=Registry(tmp_path)
    reg.publish("datasets",key,dict(data,status="LABELS_REQUIRED"))
    manager=SimpleNamespace(root=tmp_path,snapshots={})
    m=exports.create(manager,json.dumps(dict(type="ml_dataset",id=key)).encode())
    for fmt,expected in m["digests"].items():
        assert sha256(exports.read(manager,"exports/"+m["id"]+"/"+fmt)[2]).hexdigest()==expected
    with pytest.raises(Problem,match="VERIFIED_LABELS_REQUIRED"):
        api.require_current(reg,reg.get("datasets",key))


def test_projected_raster_support(tmp_path):
    import shutil
    if not shutil.which("gdal_translate"):
        pytest.skip("GDAL raster translation required")
    from shapely.geometry import box
    from types import SimpleNamespace
    from pyproj import CRS
    from gis.analysis.spatial import project,Grid,ND
    from gis.acquire import digest
    aoi=SimpleNamespace(geometry=box(72,35,72.1,35.05),crs=CRS("EPSG:4326"))
    polygon,crs=project(aoi)
    grid=Grid.around(polygon,crs,250)
    raw=tmp_path/"synthetic.bin"
    target=tmp_path/"synthetic.tif"
    with grid.array(raw) as band:
        band[:]=14
        band[grid.height//2,grid.width//4]=ND
    grid.export(raw,target)
    meta=dict(sha256=digest(target),resolution_m=250,crs=crs.to_string())
    centres=[[72.025,35.025,2],[72.075,35.025,3]]
    assert samples.aggregate(target,"slope",meta,aoi,centres)==[None,14]
    with pytest.raises(ValueError):
        samples.aggregate(target,"slope",dict(meta,resolution_m=500),aoi,centres)


def test_derivative_contract(support):
    meta,cells,*_=support
    ids=["%s-%s"%samples.grid_id(x,y) for x,y,_ in cells]
    doc=dict(variable="vegetation",units="NDVI",crs=meta["crs"],resolution=.05,boundary="test",
             month=meta["month"],classification="OBSERVED_DERIVATIVE",reviewed=True,target_independent=True,
             provider="test",method="test",source_id="test",native_resolution="test",limitations="test",
             reviewer="test",source_sha256="2"*64,retrieved="2026-01-01T00:00:00+00:00",
             native_support_at_least_as_fine=True,interval=["2022-08","2022-08"],complete_interval=True,
             values=dict(zip(ids,[None,.1])))
    meta["aoi"]["sha256"]="test"
    assert samples.supplemental(doc,meta,cells)==[None,.1]
    for bad in ({"interval":["2022-08","2022-09"]},{"values":{}},{"target_independent":False},
                {"variable":"anomaly","units":"mm","baseline_protocol":""},{"reviewer":"synthetic"}):
        with pytest.raises(ValueError):
            samples.supplemental(dict(doc,**bad),meta,cells)


def test_no_synthetic_label_pin(tmp_path,monkeypatch):
    f=tmp_path/"data/interim/ml-labels.json"
    f.parent.mkdir(parents=True)
    f.write_bytes(b'{"classification":"OBSERVED","source":"synthetic test"}')
    monkeypatch.setenv(api.LABEL_PIN,sha256(f.read_bytes()).hexdigest())
    with pytest.raises(Problem,match="NON_OBSERVATIONAL_LABELS"):
        api.labels(tmp_path)


def test_abstain_on_unreviewed_map(tmp_path):
    reg=Registry(tmp_path)
    key="ml-"+"d"*32
    with pytest.raises(Problem,match="INDEPENDENT_REVIEW_REQUIRED"):
        reg.publish("models",key,dict(family="tree"))
        api.run(tmp_path,dict(operation="predict",model=key,job="ml-"+"e"*32))
    assert reg.records("maps")==[]


def test_network_density_support(tmp_path):
    """Test-only line in the western sample. No observed reach elsewhere."""
    from types import SimpleNamespace
    import geopandas as gp
    from shapely.geometry import box,LineString
    from pyproj import CRS
    from gis.analysis.spatial import project
    from gis.acquire import digest
    aoi=SimpleNamespace(geometry=box(72,35,72.1,35.05),crs=CRS("EPSG:4326"))
    _,crs=project(aoi)
    target=tmp_path/"synthetic.gpkg"
    frame=gp.GeoDataFrame({"fixture":["synthetic"]},geometry=[LineString([(72.01,35.01),(72.04,35.04)])],crs=4326).to_crs(crs)
    frame.to_file(target,driver="GPKG",index=False)
    meta=dict(sha256=digest(target),crs=crs.to_string())
    vals=samples.aggregate(target,"rivers",meta,aoi,[[72.025,35.025,1.],[72.075,35.025,1.]])
    assert vals[0]>0 and vals[1] is None


def test_no_execution_of_untrusted_states():
    with pytest.raises(ValueError):
        learning.infer({"family":"pickle"},np.array([[1.]]))
    cyclic=dict(family="tree",mean=[0],scale=[1],trees=[[[1,1],[1,1],[0,0],[0,0],[0,0]]])
    with pytest.raises(ValueError,match="cycle"):
        learning.infer(cyclic,np.array([[1.]]))
