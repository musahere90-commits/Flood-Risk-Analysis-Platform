"""Monthly predictor matrix at verified CHIRPS centres. No implicit negative labels."""
import json
import re
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from pyproj import CRS, Transformer

from gis.acquire import digest
from gis.analysis.spatial import Grid, ND, gdal, project
from gis.assessment.spatial import check_grid
from .learning import MAX_ROWS

FEATURES = {
    "rainfall": ("mm/month", "CHIRPS v3", "native monthly accumulation"),
    "elevation": ("m", "SRTMGL1 v003", "mean elevation"),
    "slope": ("degrees", "SRTMGL1 v003", "mean slope"),
    "northness": ("unitless","SRTMGL1 v003","mean cosine of valid aspect"),
    "eastness": ("unitless","SRTMGL1 v003","mean sine of valid aspect"),
    "proximity": ("m", "HydroRIVERS v1 Asia", "mean mapped reach distance"),
    "rivers": ("km/km²", "HydroRIVERS v1 Asia", "clipped river length per clipped area"),
}
EXTRA = {"ruggedness":"m","relative_elevation":"m","wetness":"index",
         "flow_accumulation":"km²","land_cover":"fraction","imperviousness":"fraction",
         "vegetation":"NDVI","anomaly":"mm","seasonal":"mm","long_term":"mm/month"}
FUTURE = {"relative_elevation":"no verified relative elevation","ruggedness":"no verified neighbourhood product",
          "wetness":"no conditioned DEM","flow_accumulation":"no routing grid",
          "land_cover":"no registered classification","imperviousness":"no registered fraction",
          "vegetation":"no registered vegetation grid","anomaly":"no qualified baseline",
          "seasonal":"requires complete native-cell seasons","long_term":"insufficient history"}
TARGET = "Independently surveyed inundation in the following calendar month"
STEP = .05


def grid_id(x,y):
    ix,iy = round((x+180)/STEP-.5),round((60-y)/STEP-.5)
    if (not 0<=ix<7200 or not 0<=iy<2400 or abs(x+180-(ix+.5)*STEP)>1e-7
            or abs(60-y-(iy+.5)*STEP)>1e-7):
        raise ValueError("off-grid centre")
    return ix,iy


def label_index(doc, month, boundary, sample_ids):
    """Only externally reviewed, explicitly observed cells on this exact support."""
    year,m = map(int,month.split("-"))
    following = f"{year+(m==12):04d}-{m%12+1:02d}"
    if (doc.get("schema")!="floodscope.labels.v1" or doc.get("period")!=following
            or doc.get("boundary")!=boundary or doc.get("crs")!="EPSG:4326"
            or doc.get("resolution")!=STEP or doc.get("target")!=TARGET
            or doc.get("independent") is not True or doc.get("reviewed") is not True
            or doc.get("classification")!="OBSERVED" or not doc.get("reviewer")
            or not re.fullmatch("[0-9a-f]{64}",doc.get("source_sha256",""))
            or not doc.get("source") or not doc.get("protocol") or not doc.get("uncertainty")
            or type(doc["accuracy_m"]) not in (int,float) or not 0<=doc["accuracy_m"]<=1000 or not isinstance(doc["observations"],list)
            or len(doc["observations"])>MAX_ROWS):
        raise ValueError("label review or support")
    result, records = {},set()
    for obs in doc["observations"]:
        key = obs["cell"]
        if (key not in sample_ids or key in result or obs["id"] in records
                or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",obs["id"])
                or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}",obs["group"])
                or obs["observed"] is not True or type(obs["target"]) is not int
                or obs["target"] not in (0,1)):
            raise ValueError("duplicate, uncertain or mismatched label")
        result[key] = obs
        records.add(obs["id"])
    return result


def aggregate(path, layer, meta, aoi, centres):
    """Use original verified processed artifacts, never their downsampled previews."""
    polygon, crs = project(aoi)
    if CRS(meta["crs"])!=crs or digest(path)!=meta["sha256"]:
        raise ValueError("source mismatch")
    if layer=="rivers":
        import pyogrio
        from shapely import box
        from shapely.ops import transform
        frame=pyogrio.read_dataframe(path,columns=[],max_features=20001)
        if len(frame)>20000 or not frame.crs.equals(crs) or not frame.is_valid.all():
            raise ValueError("network support")
        project_cell=Transformer.from_crs(4326,crs,always_xy=True).transform
        result=[]
        for x,y,_ in centres:
            cell=transform(project_cell,box(x-.025,y-.025,x+.025,y+.025)).intersection(polygon)
            matches=frame.sindex.query(cell,predicate="intersects")
            length=frame.iloc[matches].intersection(cell).length.sum()
            result.append(float(1000*length/cell.area) if cell.area and length>0 else None)
        return result
    grid=Grid.around(polygon,crs,meta["resolution_m"])
    check_grid(json.loads(gdal("gdalinfo","-json",path)),grid)
    inverse=Transformer.from_crs(crs,4326,always_xy=True)
    keys=[iy*7200+ix for ix,iy in (grid_id(x,y) for x,y,_ in centres)]
    order=np.argsort(keys)
    sorted_keys=np.array(keys)[order]
    sums=np.zeros(len(keys))
    count=np.zeros(len(keys),dtype=int)
    bad=np.zeros(len(keys),dtype=bool)
    with TemporaryDirectory() as td:
        raw=Path(td)/"samples.bil"
        gdal("gdal_translate","-q","-of","EHdr","-ot","Float32",path,raw)
        with grid.array(raw,"r") as src:
            for sl,mask,x,y in grid.stripes(polygon):
                i,j=np.nonzero(mask)
                lon,lat=inverse.transform(x[j],y[i])
                key=np.floor((60-lat)/STEP).astype(int)*7200+np.floor((lon+180)/STEP).astype(int)
                idx=np.searchsorted(sorted_keys,key).clip(max=len(keys)-1)
                use=sorted_keys[idx]==key
                bins=order[idx[use]]
                vals=src[sl][i,j][use]
                np.logical_or.at(bad,bins,~np.isfinite(vals)|(vals==ND))
                if layer in ("northness","eastness"):
                    vals=(np.cos if layer=="northness" else np.sin)(np.deg2rad(vals))
                np.add.at(sums,bins,vals)
                np.add.at(count,bins,1)
    return [float(s/n) if n and not invalid else None for s,n,invalid in zip(sums,count,bad)]


def supplemental(doc,meta,cells):
    """Offline reviewed native-cell adapter. Never read a path from metadata."""
    key=doc["variable"]
    if (key not in EXTRA or doc["units"]!=EXTRA[key] or doc["crs"]!=meta["crs"]
            or doc["resolution"]!=STEP or doc["boundary"]!=meta["aoi"]["sha256"]
            or doc["month"]!=meta["month"] or doc["classification"]!="OBSERVED_DERIVATIVE"
            or doc["reviewed"] is not True or doc["target_independent"] is not True
            or not all(isinstance(doc[k],str) and doc[k].strip() for k in
                       ("provider","method","source_id","native_resolution","limitations","reviewer"))
            or not re.fullmatch("[a-f0-9]{64}",doc["source_sha256"])
            or not datetime.fromisoformat(doc["retrieved"]).tzinfo
            or doc["native_support_at_least_as_fine"] is not True
            or re.search("synthetic|fixture",json.dumps(doc),re.I)):
        raise ValueError("unverified supplemental predictor")
    start,end=doc["interval"]
    for m in (start,end):
        if datetime.strptime(m,"%Y-%m").strftime("%Y-%m")!=m:
            raise ValueError("invalid interval")
    if not start<=end<=meta["month"] or doc["complete_interval"] is not True:
        raise ValueError("incomplete or future coverage")
    if key in ("anomaly","long_term") and (not doc["baseline_protocol"] or doc["baseline_reviewed"] is not True):
        raise ValueError("missing baseline")
    ids=["%s-%s"%grid_id(x,y) for x,y,_ in cells]
    if set(doc["values"])!=set(ids):
        raise ValueError("misaligned cells")
    values=[doc["values"][i] for i in ids]
    for value in values:
        if value is None:
            continue
        if (type(value) not in (int,float) or not np.isfinite(value) or value==ND
                or (doc["units"]=="fraction" and not 0<=value<=1)
                or (key=="vegetation" and not -1<=value<=1)
                or (key in ("ruggedness","flow_accumulation","seasonal","long_term") and value<0)):
            raise ValueError("invalid supplemental range")
    return values


def matrix(meta, cells, columns, sources, labels=None):
    if (meta["validation"]!="VERIFIED" or meta["crs"]!="EPSG:4326"
            or meta["resolution_degrees"]!=STEP or meta["units"]!="mm/month"
            or meta["aoi"]["key"]!="swat" or not 0<len(cells)<=MAX_ROWS
            or meta["coverage"]["valid"]!=len(cells)
            or set(columns)-FEATURES.keys()-EXTRA.keys() or "rainfall" not in columns
            or any(len(v)!=len(cells) for v in columns.values())):
        raise ValueError("unsupported support")
    datetime.strptime(meta["month"],"%Y-%m")
    rows=[]
    names=list(columns)
    bounds=meta["bounds"]
    for i,(x,y,rain) in enumerate(cells):
        gx,gy=grid_id(x,y)
        if not (bounds[0]<=x<=bounds[2] and bounds[1]<=y<=bounds[3] and
                rain==columns["rainfall"][i] and 0<=rain<=10000):
            raise ValueError("grid bounds or rainfall")
        values=[columns[k][i] for k in names]
        for k,v in zip(names,values):
            if v is not None and (not np.isfinite(v) or v==ND or
                (k=="slope" and not 0<=v<=90) or (k in ("proximity","rivers") and v<0)):
                raise ValueError("invalid feature")
        rows.append(dict(id=f"{gx}-{gy}",lon=x,lat=y,grid=[gx,gy],x=values,target=None,group=None))
    ids={r["id"] for r in rows}
    if len(ids)!=len(rows):
        raise ValueError("duplicate spatial samples")
    if labels is not None:
        index=label_index(labels,meta["month"],meta["aoi"]["sha256"],ids)
        if labels["source_sha256"] in {i["sha256"] for s in sources for i in [s,*s["inputs"]]}:
            raise ValueError("source leakage")
        for r in rows:
            if r["id"] in index:
                item=index[r["id"]]
                r.update(target=item["target"],group=item["group"],reference=item["id"])
    usable=[r for r in rows if None not in r["x"] and r["target"] is not None]
    return dict(features=names,definitions={k:FEATURES[k] if k in FEATURES else (EXTRA[k],"reviewed derivative","see source manifest") for k in names},rows=rows,samples=len(rows),
                missing={k:columns[k].count(None) for k in names},usable=len(usable),
                positives=sum(r["target"] for r in usable),unlabelled=sum(r["target"] is None for r in rows),
                target=TARGET,labels={k:v for k,v in labels.items() if k!="observations"} if labels else None,
                aoi=meta["aoi"],bounds=bounds,crs=meta["crs"],resolution=STEP,period=meta["month"],
                coverage=meta["coverage"],sources=sources,method="Native Swat centres. Exclude incomplete rows.")
