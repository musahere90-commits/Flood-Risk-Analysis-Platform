"""Native-support susceptibility outputs for explicitly approved runs."""
import numpy as np
from pyproj import CRS
from gis.analysis.spatial import Grid, ND
from .learning import infer


def predict(data, model, review):
    if (not review or model["features"]!=data["features"] or data["crs"]!="EPSG:4326"
            or data["resolution"]!=.05 or data["coverage"]["missing"] or any(data["missing"].values())
            or model["dataset_sha256"]!=data["sha256"] or review["model_sha256"]!=model["sha256"]):
        raise ValueError("ineligible mapping")
    rows=data["rows"]
    if not rows or any(None in row["x"] for row in rows):
        raise ValueError("incomplete predictors")
    cells=[]
    for start in range(0,len(rows),128):
        block=rows[start:start+128]
        scores=infer(model["state"],np.asarray([row["x"] for row in block]))
        for row,value in zip(block,scores):
            score=float(np.float32(value))
            cells.append([row["lon"],row["lat"],score,int(np.searchsorted(review["thresholds"],score,side="right"))+1])
    return dict(cells=cells,thresholds=review["thresholds"],mean=float(np.mean([r[2] for r in cells])),
                minimum=min(r[2] for r in cells),maximum=max(r[2] for r in cells),
                counts=np.bincount([r[3] for r in cells],minlength=6)[1:].tolist(),
                crs=data["crs"],bounds=data["bounds"],resolution=data["resolution"],nodata=ND,
                interpretation="Retrospective susceptibility score only. Includes fitting locations.")


def rasters(product, stage):
    left,bottom,right,top=product["bounds"]
    step=product["resolution"]
    width,height=round((right-left)/step),round((top-bottom)/step)
    if not 0<width*height<=1000000:
        raise ValueError("raster bounds")
    grid=Grid(left,top,step,height,width,CRS(product["crs"]))
    for k,name in enumerate(("score","class"),2):
        raw=stage/(name+".bin")
        with grid.array(raw) as band:
            band[:]=ND
            for cell in product["cells"]:
                col,row=round((cell[0]-left)/step-.5),round((top-cell[1])/step-.5)
                if not (0<=row<height and 0<=col<width and band[row,col]==ND):
                    raise ValueError("invalid mapping index")
                band[row,col]=cell[k]
        grid.export(raw,stage/(name+".tif"))
        raw.unlink()
        raw.with_suffix(".vrt").unlink()
