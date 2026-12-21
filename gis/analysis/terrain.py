"""AOI-masked elevation and 3x3-supported gradients on a local metre grid."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from ..raster import terrain
from .spatial import Grid, ND, Samples, gdal, project


def derivatives(z, step):
    slope, aspect = terrain(z,step,step)
    support = np.zeros(z.shape,dtype=bool)
    support[1:-1,1:-1] = np.isfinite(np.lib.stride_tricks.sliding_window_view(z,(3,3))).all(axis=(2,3))
    slope[~support] = aspect[~support] = np.nan
    return slope, aspect


def analyze(aoi, archives, params, out):
    polygon, crs = project(aoi)
    grid = Grid.around(polygon,crs,params["terrain_m"])
    if min(grid.width,grid.height) < 3:
        raise ValueError("insufficient terrain cells")
    sources = [f"/vsizip/{p.resolve().as_posix()}/{p.name[:7]}.hgt" for p in sorted(archives)]
    with TemporaryDirectory() as directory:
        tmp = Path(directory)
        mosaic = tmp/"mosaic.vrt"
        gdal("gdalbuildvrt","-strict","-srcnodata",-32768,"-vrtnodata",-32768,mosaic,*sources)
        dem = tmp/"dem.bil"
        gdal("gdalwarp","-q","-wm",64,"-of","EHdr","-ot","Float32","-r","near",
             "-t_srs",crs.to_string(),"-te",*grid.bounds,"-ts",grid.width,grid.height,
             "-srcnodata",-32768,"-dstnodata",ND,mosaic,dem)
        if dem.stat().st_size != grid.width*grid.height*4:
            raise ValueError("invalid projected DEM size")
        stats = derive(grid,polygon,dem,params,tmp)
        for name in ("elevation","slope","aspect","elevation_class","slope_class"):
            grid.export(tmp/(name+".bin"),out/(name+".tif"))
    pd.DataFrame([stats["elevation_m"]]).to_csv(out/"elevation.csv",index=False)
    pd.DataFrame([stats["slope_deg"]]).to_csv(out/"slope.csv",index=False)
    return stats


def derive(grid,polygon,dem,params,tmp):
    samples = {k:Samples(tmp/(k+".values")) for k in ("elevation","slope")}
    bins = {k:np.zeros(len(params[k+"_breaks"])+1,dtype=int) for k in samples}
    count = directional = 0
    sine = cosine = 0.
    with ExitStack() as stack:
        raw = stack.enter_context(grid.array(dem,"r"))
        maps = {k:stack.enter_context(grid.array(tmp/(k+".bin")))
                for k in ("elevation","slope","aspect","elevation_class","slope_class")}
        for sl,mask,_,_ in grid.stripes(polygon):
            count += int(mask.sum())
            maps["elevation"][sl] = np.where(mask,raw[sl],ND)
        for sl,mask,_,_ in grid.stripes(polygon):
            lo, hi = max(0,sl.start-1), min(grid.height,sl.stop+1)
            z = maps["elevation"][lo:hi].astype(float)
            z[z==ND] = np.nan
            slopes, aspects = derivatives(z,grid.step)
            inner = slice(sl.start-lo,sl.stop-lo)
            for name, values in (("elevation",z[inner]),("slope",slopes[inner])):
                active = mask & np.isfinite(values)
                samples[name].add(values[active])
                labels = 1+np.digitize(values,params[name+"_breaks"])
                bins[name] += np.bincount(labels[active],minlength=len(bins[name])+1)[1:]
                maps[name+"_class"][sl] = np.where(active,labels,ND)
            maps["slope"][sl] = np.where(np.isfinite(slopes[inner]),slopes[inner],ND)
            a = aspects[inner]
            maps["aspect"][sl] = np.where(np.isfinite(a),a,ND)
            rad = np.radians(a[np.isfinite(a)])
            directional += len(rad)
            sine += float(np.sin(rad).sum())
            cosine += float(np.cos(rad).sum())
    strength = float(np.hypot(sine,cosine)/directional) if directional else 0.
    return dict(elevation_m=samples["elevation"].summary(count),slope_deg=samples["slope"].summary(count),
                aspect_deg=dict(valid=directional, undefined=count-directional,
                                circular_mean=float(np.degrees(np.arctan2(sine,cosine))%360)
                                if strength>1e-8 else None, resultant_length=strength),
                classes={k:v.tolist() for k,v in bins.items()}, resolution_m=grid.step,
                crs=grid.crs.to_string(), resampling="nearest, one projected grid, NoData -9999",
                bounds=grid.bounds)
