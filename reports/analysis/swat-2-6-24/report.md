# Analysis swat-2-6-24

**PARTIALLY_COMPLETE** | PROVIDER INPUTS AND DOCUMENTED CITATIONS ONLY

Swat (swat) | reference 2019 | provisional True
Source CRS urn:ogc:def:crs:OGC:1.3:CRS84 | local metric CRS EPSG:32643

Started 2026-12-18T21:32:42.785166+00:00 | finished 2026-12-18T21:32:43.074807+00:00

## Processing stages

| Stage | Status | Detail |
|---|---|---|
| features | BLOCKED | input readiness gate failed: chirps/chirps-v3.0.2022.08.tif, srtm/N34E072.SRTMGL1.hgt.zip, srtm/N35E072.SRTMGL1.hgt.zip, rivers/HydroRIVERS_v10_as_shp.zip, alignment; combined environmental evidence unavailable |
| historical | COMPLETE | possible overlapping accounts, no independent event count |
| rainfall | DATA_UNAVAILABLE | rainfall/chirps/v3/chirps-v3.0.2022.08.tif NOT_AVAILABLE, single month demonstration |
| rivers | DATA_UNAVAILABLE | rivers/hydrorivers/v1/HydroRIVERS_v10_as_shp.zip NOT_AVAILABLE, LICENSE_REVIEW_REQUIRED |
| terrain | DATA_UNAVAILABLE | dem/srtm/003/N34E072.SRTMGL1.hgt.zip NOT_AVAILABLE; dem/srtm/003/N35E072.SRTMGL1.hgt.zip NOT_AVAILABLE |

## Inputs

- chirps/chirps-v3.0.2022.08.tif / rainfall/chirps/v3/chirps-v3.0.2022.08.tif / NOT_AVAILABLE / no digest
- srtm/N34E072.SRTMGL1.hgt.zip / dem/srtm/003/N34E072.SRTMGL1.hgt.zip / NOT_AVAILABLE / no digest
- srtm/N35E072.SRTMGL1.hgt.zip / dem/srtm/003/N35E072.SRTMGL1.hgt.zip / NOT_AVAILABLE / no digest
- rivers/HydroRIVERS_v10_as_shp.zip / rivers/hydrorivers/v1/HydroRIVERS_v10_as_shp.zip / NOT_AVAILABLE / no digest
- geo2019 / boundaries/geoBoundaries-PAK-ADM2.geojson / READY_FOR_ANALYSIS / fb910d85daf6eef60cc67fb32a1a568174067dcf6cc5654629c8a06b7328bbb0
- kp-citations-v2 / data/interim/kp-citations-v2.csv / CHECKSUM_MATCHED / f18ee7d43ddec92ddbe0f5b16b6f66df39681923cfb68f278aa53f4b7d402173

## Features

~~~json
{
  "schema_only": {
    "annual_mm": "complete year or null",
    "anomaly_mm": "same calendar month comparison or null",
    "aoi": "configuration key",
    "aspect_deg": "circular mean when defined",
    "confidence_counts": "source confidence among district mentions",
    "coordinate_count": "district mentions with coordinates",
    "density": "km per square km",
    "distance_coverage_pct": "within cutoff",
    "distance_m": "mean distance among cells within cutoff",
    "elevation_class": "modal category",
    "elevation_m": "projected mean",
    "feature_id": "AOI key and month",
    "historical_mentions": "district mentions across citation inventory, no temporal join",
    "job": "provenance key",
    "maximum_month_mm": "maximum observed monthly mean in year",
    "missing": "unavailable attributes",
    "month": "YYYY-MM",
    "rain_mm": "mean of native CHIRPS centres",
    "seasonal_mm": "complete seasonal totals by season or null",
    "slope_deg": "projected mean",
    "sources": "input identifiers",
    "zone": "modal observed distance band"
  }
}
~~~

## Historical

~~~json
{
  "affected_values": 0,
  "by_aoi_relation": {
    "UNKNOWN": 8
  },
  "by_district": {
    "Buner": 1,
    "Lower Chitral": 1,
    "Malakand": 1,
    "Mansehra": 1,
    "Swat": 4
  },
  "by_precision": {
    "APPROXIMATE_LOCATION": 6,
    "DISTRICT_ONLY": 2
  },
  "by_source": {
    "KP PDMA": 6,
    "NDMA Pakistan": 2
  },
  "by_year": {
    "2025": 7,
    "2026": 1
  },
  "confidence": {
    "high": 6,
    "moderate": 2
  },
  "coordinate_completeness_pct": 0.0,
  "coordinates": 0,
  "date_completeness_pct": 100.0,
  "district_confidence": {
    "high": 2,
    "moderate": 2
  },
  "district_coordinate_count": 0,
  "district_mentions": 4,
  "documented_dates": 8,
  "observations": 8,
  "overlap_review": [
    "ndma-3.1.3.5",
    "pdma-7416-swat"
  ],
  "publications": 5,
  "published_dates": 6,
  "scope": "Citation observations across KP. Independence and exact footprints unverified.",
  "source_conflicts": []
}
~~~

## Coverage and missing data

~~~json
{
  "elevation_posts": {
    "by_tile": {},
    "nodata": null,
    "nodata_percent": null,
    "percent": null,
    "shared_posts_excluded": null,
    "total": 0,
    "valid": 0
  },
  "footprint": {
    "area_km2": null,
    "missing_km2": null,
    "missing_percent": null,
    "percent": null,
    "status": "UNVERIFIED"
  },
  "nominal": "COMPLETE",
  "rainfall_gaps": [
    "2022-08"
  ]
}
~~~

## Parameters and evidence

~~~json
{
  "baseline": null,
  "distance_breaks": [
    250,
    500,
    1000,
    2500
  ],
  "elevation_breaks": [
    500,
    1500,
    3000
  ],
  "end": "2022-08",
  "max_distance_m": 10000,
  "minimum_years": 3,
  "river_m": 250,
  "seasons": {
    "Jun-Sep": [
      6,
      7,
      8,
      9
    ]
  },
  "slope_breaks": [
    5,
    15,
    30
  ],
  "start": "2022-08",
  "terrain_m": 30
}
~~~

Private output root data/processed/analysis/swat-2-6-24. File hashes are recorded in report.json.

No inference of flood probability, damage or event independence.
Unavailable measurements have no computed statistics.
Reference boundaries and dated evidence may represent different periods.
