"""Conservative cell-centre aggregation of Phase 2.4 continuous metric rasters."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from pyproj import CRS

from ..analysis.spatial import Grid, ND, gdal, project
from .model import classify, normalize, score

RASTERS = {"elevation_m":("terrain/elevation.tif","terrain_m"),
           "slope_deg":("terrain/slope.tif","terrain_m"),
           "distance_m":("rivers/distance.tif","river_m")}


def check_grid(info,grid):
    transform = [grid.left,grid.step,0,grid.top,0,-grid.step]
    if (info["driverShortName"]!="GTiff" or len(info["bands"])!=1
            or info["bands"][0].get("noDataValue")!=ND
            or info["size"]!=[grid.width,grid.height]
            or not grid.crs.equals(CRS(info["coordinateSystem"]["wkt"]))
            or not np.allclose(info["geoTransform"],transform,atol=1e-6,rtol=0)):
        raise ValueError("incompatible raster CRS, NoData, dimensions or grid transform")


def align(path,source,target,polygon,key,cfg,tmp):
    if source.crs!=target.crs or target.step<source.step:
        raise ValueError("cannot upsample or mix projected CRSs")
    check_grid(json.loads(gdal("gdalinfo","-json",path)),source)
    raw = tmp/(key+".bil")
    gdal("gdal_translate","-q","-of","EHdr","-ot","Float32",path,raw)
    shape = target.height,target.width
    total = np.zeros(shape,dtype=float)
    count = np.zeros(shape,dtype=np.int32)
    invalid = np.zeros(shape,dtype=bool)
    with source.array(raw,"r") as src:
        for sl,mask,x,y in source.stripes(polygon):
            i,j = np.nonzero(mask)
            cells = (np.floor((target.top-y[i])/target.step).astype(int),
                     np.floor((x[j]-target.left)/target.step).astype(int))
            values = src[sl][i,j].astype(float)
            bad = (values==ND) | ~np.isfinite(values)
            normalize(key,values[~bad],cfg)
            np.logical_or.at(invalid,cells,bad)
            np.add.at(count,cells,1)
            np.add.at(total,cells,values)
    return np.divide(total,count,out=np.full(shape,np.nan),where=(count>0)&~invalid)


def screen(folder,params,aoi,values,cfg,out):
    polygon,crs = project(aoi)
    active = sorted(set(cfg["normalized"]) & RASTERS.keys())
    if not active:
        return dict(status="BLOCKED",reason="no spatial criteria selected")
    resolution = max(params[RASTERS[k][1]] for k in active)
    grid = Grid.around(polygon,crs,resolution)
    if grid.height*grid.width>2_000_000:
        raise ValueError("screening grid too large, use coarser analysis products")
    meta = dict(crs=crs.to_string(),resolution_m=resolution,bounds=grid.bounds,
                size=[grid.width,grid.height],nodata=ND,
                alignment="AOI centre means, reject groups with any invalid contributor",
                spatial_indicators=active,context_only=sorted(set(cfg["normalized"])-set(active)))
    area = valid = changed = 0
    largest = 0.
    hist = np.zeros(len(cfg["thresholds"])+1,dtype=int)
    counts = {k:0 for k in active}
    with TemporaryDirectory() as scratch:
        tmp = Path(scratch)
        arrays = {}
        for key in active:
            rel,param = RASTERS[key]
            source = Grid.around(polygon,crs,params[param])
            arrays[key] = align(folder/rel,source,grid,polygon,key,cfg,tmp)
        names = ("index","ordinal","weight_shift")
        with grid.array(tmp/"index.bin") as indices, grid.array(tmp/"ordinal.bin") as classes, \
                grid.array(tmp/"weight_shift.bin") as shifts:
            for sl,mask,_,_ in grid.stripes(polygon):
                area += int(mask.sum())
                block = dict(values)
                for key,array in arrays.items():
                    block[key] = array[sl]
                    counts[key] += int((mask & np.isfinite(array[sl])).sum())
                idx,ordinal,variants = score(block,cfg)
                use = mask & np.isfinite(idx)
                delta = np.zeros(mask.shape)
                unstable = np.zeros(mask.shape,dtype=bool)
                for v in variants.values():
                    delta = np.maximum(delta,np.abs(v-idx))
                    unstable |= classify(v,cfg)!=ordinal
                valid += int(use.sum())
                changed += int((unstable & use).sum())
                if use.any():
                    largest = max(largest,float(delta[use].max()))
                    hist += np.bincount(ordinal[use].astype(int),minlength=len(hist)+1)[1:]
                for dest,src in zip((indices,classes,shifts),(idx,ordinal,delta)):
                    dest[sl] = np.where(use,src,ND)
        meta.update(aoi_cells=area,valid_cells=valid,indicator_valid_cells=counts,
                    coverage=valid/area if area else None,missing_cells=area-valid)
        if not valid or valid/area < cfg["minimum_coverage"]:
            return dict(**meta,status="INSUFFICIENT_COVERAGE")
        for name in names:
            grid.export(tmp/(name+".bin"),out/(name+".tif"))
    return dict(**meta,status="SCREENED",class_counts=hist.tolist(),
                any_class_change_cells=changed,max_weight_shift=largest)
