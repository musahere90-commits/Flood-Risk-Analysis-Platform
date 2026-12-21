"""HydroRIVERS geometric analysis and publication-level historical evidence."""
from pathlib import Path
from tempfile import TemporaryDirectory

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from pyproj import CRS

from ..environment import river_metadata
from ..pipeline import reviewed_notes
from .spatial import Grid, ND, Samples, project


def clipped(frame,aoi,crs):
    if frame.crs is None or frame.empty or frame.HYRIV_ID.duplicated().any():
        raise ValueError("missing CRS, empty or duplicate river input")
    if not frame.is_valid.all() or frame.geometry.is_empty.any():
        raise ValueError("invalid river geometry")
    local = frame.to_crs(aoi.crs)
    w,s,e,n = aoi.geometry.bounds
    local = local.cx[w:e,s:n].copy()
    local = local.loc[local.intersects(aoi.geometry)].copy()
    hits = len(local)
    local.geometry = local.intersection(aoi.geometry)
    local = local.explode(index_parts=False,ignore_index=True)
    if local.geom_type.eq("MultiLineString").any():
        local = local.explode(index_parts=False,ignore_index=True)
    local = local[local.geom_type.isin(["LineString","MultiLineString"]) & ~local.is_empty].copy()
    if local.empty or not local.is_valid.all():
        raise ValueError("no valid river length inside AOI")
    local = local.to_crs(crs)
    local["clip_km"] = local.length/1000
    if (local.clip_km<=0).any() or not np.isfinite(local.clip_km).all():
        raise ValueError("invalid projected length")
    return local,hits


def proximity(frame,polygon,grid,params,tmp,out):
    tree = shapely.STRtree(frame.geometry.to_numpy())
    samples = Samples(tmp/"distances")
    total = 0
    bins = np.zeros(len(params["distance_breaks"])+1,dtype=int)
    with grid.array(tmp/"distance.bin") as distance, grid.array(tmp/"zone.bin") as zones:
        for sl,mask,x,y in grid.stripes(polygon):
            i,j = np.nonzero(mask)
            total += len(i)
            distances = np.full(mask.shape,ND)
            labels = np.full(mask.shape,ND)
            for start in range(0,len(i),16384):
                r,c = i[start:start+16384],j[start:start+16384]
                ids,values = tree.query_nearest(shapely.points(x[c],y[r]),return_distance=True,
                                                all_matches=False,max_distance=params["max_distance_m"])
                keep = values <= params["max_distance_m"]
                ix = ids[0,keep]
                vals = values[keep]
                samples.add(vals)
                classes = 1+np.digitize(vals,params["distance_breaks"])
                bins += np.bincount(classes,minlength=len(bins)+1)[1:]
                distances[r[ix],c[ix]] = vals
                labels[r[ix],c[ix]] = classes
            distance[sl],zones[sl] = distances,labels
    stats = samples.summary(total)
    for name in ("zone","distance"):
        grid.export(tmp/(name+".bin"),out/(name+".tif"))
    return dict(**stats,zone_counts=bins.tolist(),resolution_m=grid.step,
                cutoff_m=params["max_distance_m"],support="AOI cell centres to clipped lines only")


def rivers(aoi, archive, params, out):
    polygon, crs = project(aoi)
    with TemporaryDirectory() as directory:
        tmp = Path(directory)
        original = tmp/"hits.gpkg"
        river_metadata(archive,aoi,original)
        frame,hits = clipped(gpd.read_file(original,engine="pyogrio"),aoi,crs)
        gpkg = out/"reaches.gpkg"
        frame.to_file(gpkg,driver="GPKG",engine="pyogrio",index=False)
        check = gpd.read_file(gpkg,engine="pyogrio")
        if len(check)!=len(frame) or not check.is_valid.all() or not check.crs.equals(crs):
            raise ValueError("river export failed validation")
        grid = Grid.around(polygon,crs,params["river_m"])
        distance = proximity(frame,polygon,grid,params,tmp,out)
    order = frame.groupby("ORD_STRA").agg(reaches=("HYRIV_ID","nunique"),length_km=("clip_km","sum"))
    order.to_csv(out/"orders.csv")
    length = frame.clip_km
    stats = dict(intersecting=hits, unique_linear_reaches=int(frame.HYRIV_ID.nunique()),
                 segments=len(frame), total_km=float(length.sum()), mean_km=float(length.mean()),
                 median_km=float(length.median()), min_km=float(length.min()), max_km=float(length.max()),
                 density_km_per_km2=float(length.sum()/aoi.area_km2))
    pd.DataFrame([stats]).to_csv(out/"lengths.csv",index=False)
    return dict(**stats,orders=order.reset_index().to_dict("records"),distance_m=distance,
                crs=crs.to_string())


def locate(frame,aoi,declared):
    result = frame.copy()
    result["location_quality"] = np.select(
        [result.location.fillna("").str.strip().ne(""),result.district.fillna("").str.strip().ne("")],
        ["APPROXIMATE_LOCATION","DISTRICT_ONLY"], default="LOCATION_UNKNOWN")
    result["aoi_relation"] = "UNKNOWN"
    result["date_quality"] = np.where(result.event_date.fillna("").eq(""),"DATE_UNKNOWN","DOCUMENTED")
    coords = result.longitude.notna() & result.latitude.notna()
    if (result.longitude.notna() ^ result.latitude.notna()).any():
        raise ValueError("incomplete coordinate pair")
    points = None
    if coords.any():
        if not declared or not CRS(declared).equals(CRS(4326),ignore_axis_order=True):
            raise ValueError("coordinate evidence requires declared WGS84 longitude and latitude")
        part = result.loc[coords].copy()
        x,y = part.longitude.astype(float),part.latitude.astype(float)
        if not (x.between(-180,180) & y.between(-90,90)).all():
            raise ValueError("coordinates out of range")
        geom = gpd.points_from_xy(x,y,crs=declared)
        result.loc[coords,"location_quality"] = "DOCUMENTED_COORDINATES"
        result.loc[coords,"aoi_relation"] = np.where(geom.intersects(aoi.geometry),"INSIDE","OUTSIDE")
        points = gpd.GeoDataFrame(result.loc[coords].copy(),geometry=geom,crs=declared)
    return result,points


def citation_rows(aoi, path):
    frame,receipt,_ = reviewed_notes(path,allow_unknown=True)
    if frame.source_url.str.contains(r"(?i:credential|authorization|access_key|secret|api-key)=").any():
        raise ValueError("private citation URL rejected")
    notes,points = locate(frame,aoi,receipt.get("crs"))
    notes["possible_overlap"] = (notes.district.notna() & notes.event_date.notna()
                                 & notes.duplicated(["district","event_date"],keep=False))
    groups = notes.groupby("source_url",dropna=False)
    notes["source_conflict"] = (groups.source.transform("nunique").gt(1)
                                | groups.published.transform("nunique").gt(1))
    return notes,points


def historical(aoi, path, out):
    notes,points = citation_rows(aoi,path)
    notes.to_csv(out/"observations.csv",index=False)
    if points is not None:
        points.to_file(out/"documented.gpkg",driver="GPKG",engine="pyogrio",index=False)
    district = notes.loc[notes.district.str.casefold()==aoi.name.casefold()] if aoi.dataset else notes.iloc[:0]
    return dict(observations=len(notes),publications=int(notes.source_url.nunique()),
                by_district=notes.district.fillna("UNKNOWN").value_counts().to_dict(),
                source_conflicts=notes.loc[notes.source_conflict,"record_id"].tolist(),
                by_year=notes.event_date.str[:4].fillna("UNKNOWN").value_counts().to_dict(),
                by_source=notes.source.value_counts().to_dict(),
                by_precision=notes.location_quality.value_counts().to_dict(),
                by_aoi_relation=notes.aoi_relation.value_counts().to_dict(),
                confidence=notes.confidence.value_counts().to_dict(),
                date_completeness_pct=100*int(notes.event_date.count())/len(notes),
                coordinate_completeness_pct=100*int(notes.longitude.count())/len(notes),
                documented_dates=int(notes.event_date.count()),published_dates=int(notes.published.count()),
                affected_values=int(notes.affected.count()),coordinates=int(notes.longitude.count()),
                overlap_review=notes.loc[notes.possible_overlap,"record_id"].tolist(),
                district_mentions=len(district) if aoi.dataset else None,
                district_confidence=district.confidence.value_counts().to_dict(),
                district_coordinate_count=int(district.longitude.count()) if aoi.dataset else None,
                scope="Citation observations across KP. Independence and exact footprints unverified.")
