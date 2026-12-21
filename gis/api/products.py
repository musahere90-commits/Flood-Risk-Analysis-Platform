"""Read-only spatial catalog. Only immutable, committed job artifacts can be viewed."""
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pyogrio
import shapely

from . import service
from .schemas import Problem, identifier
from ..acquire import digest
from ..intake import check_receipt
from ..alignment import _unique
from ..analysis import jobs, pipeline
from ..analysis.spatial import Grid, ND, gdal, project
from ..assessment.spatial import check_grid

# layer -> stage, exact artifact, units, registration dependency
LAYERS = {
    "rainfall": ("rainfall", None, "mm/month", "chirps"),
    "elevation": ("terrain","terrain/elevation.tif","m","srtm"),
    "slope": ("terrain","terrain/slope.tif","degrees","srtm"),
    "aspect": ("terrain","terrain/aspect.tif","degrees clockwise from north","srtm"),
    "rivers": ("rivers","rivers/reaches.gpkg","clipped reaches","rivers"),
    "proximity": ("rivers","rivers/distance.tif","m","rivers"),
    "historical": ("historical","historical/documented.gpkg","documented points","citations"),
    "susceptibility": ("susceptibility","index.tif","uncalibrated index (0–1)","features"),
}
LIMIT = 1_000_000
MAX_PRODUCTS = 600


def bounded(value):
    if len(json.dumps(value,allow_nan=False).encode()) > LIMIT:
        raise Problem(413,"PRODUCT_TOO_LARGE")
    return value


def candidates(doc):
    """Never interpret a client or report string as a relative filename."""
    ctx = doc["context"]
    if ctx["aoi"]["key"]!="swat" or doc["status"] in ("FAILED","INVALID","BLOCKED"):
        return
    for layer,(stage,filename,_,_) in LAYERS.items():
        info = doc["stages"].get(stage,{})
        if layer=="susceptibility":
            if (doc["status"]!="SCREENED" or info.get("status")!="SCREENED"
                    or "source_job" not in ctx):
                continue
        elif (info.get("status")!="COMPLETE" or
              ctx["classification"]!="PROVIDER INPUTS AND DOCUMENTED CITATIONS ONLY"):
            continue
        if filename:
            if filename in doc["artifacts"]:
                yield layer,filename,None
        else:
            for date in ctx["months"]:
                if re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])",date):
                    rel = f"rainfall/{date}.json"
                    if rel in doc["artifacts"]:
                        yield layer,rel,date


def dependencies(ctx, layer, month):
    kind = LAYERS[layer][3]
    selected = []
    for r in ctx["inputs"]:
        if r["dataset_id"] not in ctx["eligible_ids"]:
            continue
        if r["dataset_id"]=="kp-citations-v2" and kind=="citations":
            if r["classification"]!="CITATION_NOTES":
                raise ValueError("invalid evidence")
        elif r.get("kind") in ("srtm","chirps","rivers") and kind in ("features",r["kind"]):
            if month and kind=="chirps" and r["temporal_coverage"]!=month:
                continue
            if (r["classification"]!="PROVIDER_DECLARED" or r["registration"]!="REGISTERED"
                    or r["validation"]!="VALID" or not r["retrieved"] or not r["version"]
                    or not r["source_url"].startswith("https://") or not r["license"]
                    or (r["kind"]=="rivers" and not r["terms_acknowledged"])
                    or (kind=="features" and not r["ready"])):
                raise ValueError("unverified source")
            raw = service.inventory.ROOT/"data/raw"
            path = raw/r["path"]
            receipt = Path(str(path)+".download.json")
            if (not path.resolve().is_relative_to(raw.resolve()) or path.resolve()!=path.absolute()
                    or receipt.is_symlink() or receipt.stat().st_size>65536):
                raise ValueError("unsafe receipt")
            record = json.loads(receipt.read_bytes(),object_pairs_hook=_unique)
            job = check_receipt(r["kind"],path,record)
            if (job["path"]!=r["path"] or record["state"]!="REGISTERED" or
                    any(r[k]!=record[k] for k in ("classification","validation","dataset_id",
                        "source_url","version","retrieved","sha256","license","original_filename"))):
                raise ValueError("registration changed")
        else:
            continue
        if not all(re.fullmatch("[0-9a-f]{64}",r[k]) for k in ("sha256","receipt_sha256")):
            raise ValueError("missing source digest")
        selected.append(r)
    if not selected:
        raise ValueError("no verified dependencies")
    if kind in ("srtm","features") and {r["original_filename"] for r in selected if r["kind"]=="srtm"} != {
            "N34E072.SRTMGL1.hgt.zip","N35E072.SRTMGL1.hgt.zip"}:
        raise ValueError("missing Swat tiles")
    if kind=="features":
        if ({r["temporal_coverage"] for r in selected if r["kind"]=="chirps"}!=set(ctx["months"])
                or not any(r["kind"]=="rivers" for r in selected)):
            raise ValueError("missing assessment inputs")
    return selected


def rain_view(path,aoi,month,stats):
    if path.stat().st_size>LIMIT:
        raise Problem(413,"PRODUCT_TOO_LARGE")
    d = json.loads(path.read_bytes())
    cells = np.asarray(d["cells"],dtype=float)
    row = next(r for r in stats["monthly"] if r["month"]==month)
    if (d["month"]!=month or d["step"]!=.05 or d["crs"]!="EPSG:4326" or d["units"]!="mm/month"
            or cells.shape!=(row["valid"],3) or not len(cells) or not np.isfinite(cells).all()):
        raise ValueError("invalid monthly product")
    x,y,v = cells.T
    centres = (cells[:,:2]-.025)/.05
    if (not np.allclose(centres,np.round(centres),rtol=0,atol=1e-6)
            or not shapely.intersects_xy(aoi.geometry,x,y).all()
            or len(np.unique(centres,axis=0))!=len(v) or np.any((v<0)|(v>10000)|(v==d["nodata"]))
            or not np.isclose(v.mean(),row["mean"])):
        raise ValueError("invalid rainfall cells")
    bounds = [x.min()-.025,y.min()-.025,x.max()+.025,y.max()+.025]
    return (dict(crs=d["crs"],bounds=bounds,resolution_degrees=.05,nodata=d["nodata"],coverage=row),
            dict(type="cells",step=.05,cells=d["cells"],minimum=v.min(),maximum=v.max()))


def raster_view(path,aoi,layer,stats):
    spatial = stats["spatial"] if layer=="susceptibility" else stats["distance_m"] if layer=="proximity" else stats
    if layer=="susceptibility" and spatial["status"]!="SCREENED":
        raise ValueError("screening withheld")
    polygon,crs = project(aoi)
    grid = Grid.around(polygon,crs,spatial["resolution_m"])
    info = json.loads(gdal("gdalinfo","-if","GTiff","-json",path))
    check_grid(info,grid)
    if info["bands"][0]["type"]!="Float32":
        raise ValueError("unexpected band type")
    width,height = min(144,grid.width),min(208,grid.height)
    with TemporaryDirectory() as tmp:
        out = Path(tmp)/"preview.bil"
        gdal("gdalwarp","-q","-if","GTiff","-of","EHdr","-wm",32,"-ot","Float32",
             "-t_srs","EPSG:4326","-te",*aoi.bounds,"-ts",width,height,
             "-r","near","-srcnodata",ND,"-dstnodata",ND,path,out)
        if out.stat().st_size!=4*width*height:
            raise ValueError("invalid preview length")
        a = np.fromfile(out,dtype="<f4").reshape(height,width)
    w,s,e,n = aoi.bounds
    x = w+(np.arange(width)+.5)*(e-w)/width
    y = n-(np.arange(height)+.5)*(n-s)/height
    mask = (a!=ND)&shapely.intersects_xy(aoi.geometry,x[None,:],y[:,None])
    if not mask.any():
        raise Problem(422,"EMPTY_PREVIEW")
    values = a[mask]
    low,high = float(values.min()),float(values.max())
    lo,hi = {"aspect":(0,360),"slope":(0,90),"elevation":(-500,9000),
             "susceptibility":(0,1),"proximity":(0,spatial.get("cutoff_m",0))}[layer]
    if not lo<=low<=high<=hi:
        raise ValueError("invalid raster values")
    coverage = stats.get({"aspect":"aspect_deg","slope":"slope_deg","elevation":"elevation_m"}.get(layer),spatial)
    meta = dict(crs=crs.to_string(),bounds=grid.bounds,transform=info["geoTransform"],
                resolution_m=grid.step,nodata=ND,coverage=coverage)
    return meta,dict(type="grid",width=width,height=height,bounds=aoi.bounds,
                     values=np.where(mask,a.astype(object),None).tolist(),minimum=low,maximum=high,
                     method="Nearest sample for display. Null is transparent.")


def vector_view(path,aoi,layer,stats):
    historical = layer=="historical"
    info = pyogrio.read_info(path)
    if info["driver"]!="GPKG" or not 0<info["features"]<=20000:
        raise Problem(422,"UNSUPPORTED_VECTOR")
    frame = pyogrio.read_dataframe(path,columns=[],max_features=20000)
    expected = aoi.crs if historical else project(aoi)[1]
    if (not frame.crs.equals(expected,ignore_axis_order=True) or frame.empty or not frame.is_valid.all()
            or frame.is_empty.any() or not frame.geom_type.isin(["Point"] if historical else ["LineString","MultiLineString"]).all()):
        raise ValueError("invalid geometries")
    bounds = frame.total_bounds.tolist()
    local = frame.to_crs(4326)
    if historical:
        local = local[local.intersects(aoi.geometry)]
    else:
        local = local.explode(index_parts=False,ignore_index=True)
        local.geometry = local.geometry.simplify(.0005)
    if local.empty:
        raise Problem(422,"EMPTY_PREVIEW")
    if shapely.get_num_coordinates(local.geometry.array).sum()>32000:
        raise Problem(413,"PRODUCT_TOO_LARGE")
    coords = [np.asarray(g.coords)[:,:2].round(6).tolist() for g in local.geometry]
    return (dict(crs=frame.crs.to_string(),bounds=bounds,nodata="No features outside observed geometry",
                 coverage=dict(shown=len(local),source_features=len(frame),total_km=stats.get("total_km"),
                               density_km_per_km2=stats.get("density_km_per_km2"))),
            dict(type="points" if historical else "lines",coordinates=coords))


def materialize(doc,layer,rel,month,aoi):
    ctx = doc["context"]
    job = ctx["job"]
    if not aoi.sha256 or ctx["aoi"]["sha256"]!=aoi.sha256 or not ctx["software"]:
        raise ValueError("boundary or software provenance missing")
    sources = dependencies(ctx,layer,month)
    stage,_,unit,_ = LAYERS[layer]
    stats = doc["stages"][stage]["statistics"]
    root = jobs.paths(service.inventory.ROOT,job)[0]
    path = root/rel
    sha = doc["artifacts"][rel]
    if (path.resolve()!=path.absolute() or not path.resolve().is_relative_to(root.resolve())
            or path.is_symlink() or digest(path)!=sha):
        raise ValueError("artifact integrity")
    if layer=="rainfall":
        meta,view = rain_view(path,aoi,month,stats)
    elif layer in ("historical","rivers"):
        meta,view = vector_view(path,aoi,layer,stats)
    else:
        meta,view = raster_view(path,aoi,layer,stats)
    if layer=="susceptibility":
        month = ctx["parameters"]["month"]
        if (stats["spatial"]["coverage"]<ctx["parameters"]["mcda"]["minimum_coverage"]
                or not all(stats["indicator_available"][k] for k in ctx["parameters"]["mcda"]["normalized"])):
            raise ValueError("ineligible assessment")
    if digest(path)!=sha:
        raise ValueError("artifact changed")
    code = job+"."+layer+("."+month if layer=="rainfall" else "")
    meta.update(id=code,job=job,layer=layer,units=unit,month=month,generated=doc["ended"],
                temporal_support=month or ("dated observations" if layer=="historical" else "static product"),
                format=path.suffix[1:].upper(),analysis_interval=ctx["months"],
                sha256=sha,validation="VERIFIED",aoi=ctx["aoi"],inputs=sources,
                software=ctx["software"],parameters=ctx["parameters"],limitations=doc["limitations"],
                display_crs="EPSG:4326",stage_status=doc["stages"][stage]["status"])
    bounded(dict(metadata=meta,preview=view))
    return meta,view


def catalog(manager,route):
    if "/tiles/" in route:
        raise Problem(404,"TILES_UNSUPPORTED")
    match = re.fullmatch(r"products/([A-Za-z0-9_-]{1,64})\.([a-z]+)(?:\.([0-9]{4}-[0-9]{2}))?(?:/(metadata|verify|preview))?",route)
    single = match is not None
    if single:
        job,layer,date,op = match.groups()
        identifier(job)
        if layer not in LAYERS:
            raise Problem(404,"UNKNOWN_PRODUCT")
        names = [job]
    elif route in ("products","environment/layers"):
        names = manager.names(True)
    else:
        raise Problem(404,"UNKNOWN_PRODUCT")
    products,issues = [],[]
    aoi = None
    for name in names:
        try:
            identifier(name)
            doc = service.report(name)
            items = list(candidates(doc))
            if single:
                items = [i for i in items if i[0]==layer and i[2]==date]
            if not items:
                continue
            if aoi is None:
                aoi = pipeline.resolve_aoi("swat",raw_root=service.inventory.ROOT/"data/raw")
            if service.kind_of(doc)=="assessment":
                service.cli.verify(name)
                src = service.report(doc["context"]["source_job"])
                if src["context"]["inputs"]!=doc["context"]["inputs"] or src["stages"]["features"]["status"]!="COMPLETE":
                    raise ValueError("inconsistent source analysis")
            else:
                pipeline.recheck(doc["context"])
            for item in items:
                try:
                    meta,preview = materialize(doc,*item,aoi)
                    if single:
                        if op=="verify":
                            return dict(id=meta["id"],integrity="VERIFIED",sha256=meta["sha256"])
                        if op=="preview":
                            return dict(metadata=meta,preview=preview)
                        return meta
                    products.append({k:meta[k] for k in ("id","job","layer","month","units","generated","sha256")})
                except Exception as exc:
                    if single:
                        raise
                    issues.append(dict(job=name,layer=item[0],code=getattr(exc,"code","INVALID_PRODUCT")))
        except Exception as exc:
            if single:
                if isinstance(exc,Problem) and exc.status!=404:
                    raise
                if isinstance(exc,Problem):
                    raise Problem(404,"UNKNOWN_PRODUCT")
                raise Problem(409,"INTEGRITY_FAILURE") from exc
            issues.append(dict(job=name,code="VERIFICATION_UNAVAILABLE"))
        if len(products)+len(issues)>MAX_PRODUCTS:
            raise Problem(413,"PRODUCT_TOO_LARGE")
    if single:
        raise Problem(404,"UNKNOWN_PRODUCT")
    products.sort(key=lambda p:p["generated"],reverse=True)
    layers = [dict(layer=k,units=v[2],requires=v[3],
                   status="AVAILABLE" if any(p["layer"]==k for p in products) else "DATA_UNAVAILABLE")
              for k,v in LAYERS.items()]
    return bounded(dict(aoi="swat",products=products,layers=layers,issues=issues))
