"""Metric operations, bounded disk-backed grids and checked GDAL exports."""
import json
import math
import os
import subprocess
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from pyproj import CRS, Transformer
from shapely.ops import transform

from ..alignment import validate_geometry

ND = -9999.0


def project(aoi):
    validate_geometry(aoi.geometry, aoi.crs)
    west, south, east, north = aoi.geometry.bounds
    zone = min(60, math.floor(((west+east)/2+180)/6)+1)
    if not (-80 <= south < north <= 84 and east-west <= 6 and not south < 0 < north):
        raise ValueError("AOI needs a reviewed local projection")
    crs = CRS.from_epsg((32600 if south >= 0 else 32700)+zone)
    bounds = crs.area_of_use.bounds
    if west < bounds[0] or east > bounds[2]:
        raise ValueError("AOI spans UTM zones")
    geom = transform(Transformer.from_crs(aoi.crs, crs, always_xy=True).transform, aoi.geometry)
    if not geom.is_valid or geom.is_empty or not np.isfinite(geom.bounds).all():
        raise ValueError("invalid projected AOI")
    shapely.prepare(geom)
    return geom, crs


def gdal(tool, *args):
    try:
        result = subprocess.run([tool, *map(str, args)], capture_output=True, timeout=600,
                                env=dict(os.environ, GDAL_PAM_ENABLED="NO", GDAL_CACHEMAX="64",
                                         PROJ_NETWORK="OFF", GDAL_NUM_THREADS="1"))
    except subprocess.TimeoutExpired:
        raise TimeoutError(f"{tool} exceeded 600 seconds") from None
    if result.returncode or b"ERROR " in result.stderr:
        raise ValueError(f"{tool} failed, check raster format, projection and disk space")
    return result.stdout


@dataclass(frozen=True)
class Grid:
    left: float
    top: float
    step: float
    height: int
    width: int
    crs: CRS

    @classmethod
    def around(cls, polygon, crs, step):
        x, y, right, top = polygon.bounds
        if not math.isfinite(step) or step <= 0 or not crs.is_projected or crs.axis_info[0].unit_name != "metre":
            raise ValueError("positive metric resolution and metre CRS required")
        left, top = math.floor(x/step)*step, math.ceil(top/step)*step
        h, w = math.ceil((top-y)/step), math.ceil((right-left)/step)
        if h*w > 50000000 or max(h,w) > 25000 or min(h,w) < 1:
            raise ValueError("grid exceeds local processing limits, choose coarser spacing")
        return cls(left,top,step,h,w,crs)

    @property
    def bounds(self):
        return (self.left,self.top-self.height*self.step,self.left+self.width*self.step,self.top)

    def stripes(self, polygon):
        x = self.left+(np.arange(self.width)+.5)*self.step
        for i in range(0,self.height,64):
            stop = min(i+64,self.height)
            y = self.top-(np.arange(i,stop)+.5)*self.step
            mask = shapely.intersects_xy(polygon,x[None,:],y[:,None])
            yield slice(i,stop), mask, x, y

    @contextmanager
    def array(self, path, mode="w+"):
        a = np.memmap(path, dtype="<f4", mode=mode, shape=(self.height,self.width))
        try:
            yield a
        finally:
            a.flush()
            a._mmap.close()

    def export(self, raw, dest):
        """Publish in the private stage directory only after the raw buffer is closed."""
        vrt = raw.with_suffix(".vrt")
        vrt.write_text(f'<VRTDataset rasterXSize="{self.width}" rasterYSize="{self.height}">'
            f'<SRS>{self.crs.to_string()}</SRS><GeoTransform>{self.left},{self.step},0,{self.top},0,{-self.step}</GeoTransform>'
            f'<VRTRasterBand dataType="Float32" band="1" subClass="VRTRawRasterBand"><NoDataValue>{ND}</NoDataValue>'
            f'<SourceFilename relativeToVRT="1">{raw.name}</SourceFilename><PixelOffset>4</PixelOffset>'
            f'<LineOffset>{4*self.width}</LineOffset><ByteOrder>LSB</ByteOrder></VRTRasterBand></VRTDataset>')
        if os.path.lexists(dest):
            raise FileExistsError("existing output")
        gdal("gdal_translate","-q","-of","GTiff","-co","COMPRESS=DEFLATE","-co","TILED=YES",vrt,dest)
        info = json.loads(gdal("gdalinfo","-json","-checksum",dest))
        if (info["size"] != [self.width,self.height] or info["bands"][0]["noDataValue"] != ND
                or not self.crs.equals(CRS(info["coordinateSystem"]["wkt"]))
                or not np.allclose(info["geoTransform"],[self.left,self.step,0,self.top,0,-self.step],
                                   rtol=0,atol=1e-6)):
            raise ValueError("output raster alignment failed")


class Samples:
    """Exact median using an in-place selection on a private disk buffer."""
    def __init__(self, path):
        self.path = Path(path)
        self.count = 0
        self.sum = self.squares = 0.
        self.low, self.high = math.inf, -math.inf

    def add(self, values):
        v = np.asarray(values, dtype="<f8").ravel()
        if not v.size:
            return
        if not np.isfinite(v).all():
            raise ValueError("nonfinite valid samples")
        with self.path.open("ab") as stream:
            v.tofile(stream)
        self.count += len(v)
        self.sum += float(v.sum())
        self.squares += float((v*v).sum())
        self.low = min(self.low,float(v.min()))
        self.high = max(self.high,float(v.max()))

    def summary(self, total):
        n = self.count
        if not 0 < n <= total:
            raise ValueError("no usable samples in AOI or inconsistent mask")
        v = np.memmap(self.path, dtype="<f8", mode="r+")
        try:
            median = float(np.median(v, overwrite_input=True))
        finally:
            v._mmap.close()
        mean = self.sum/n
        return dict(valid=n, missing=total-n, nodata_percent=100*(total-n)/total,
                    minimum=self.low, maximum=self.high, mean=mean, median=median,
                    stddev=math.sqrt(max(0,self.squares/n-mean**2)))
