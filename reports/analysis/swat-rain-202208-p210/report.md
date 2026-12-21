# Analysis swat-rain-202208-p210

**COMPLETE** | PROVIDER INPUTS AND DOCUMENTED CITATIONS ONLY

Swat (swat) | reference 2019 | provisional True
Source CRS urn:ogc:def:crs:OGC:1.3:CRS84 | local metric CRS EPSG:32643

Started 2026-12-19T11:36:03.063756+00:00 | finished 2026-12-19T11:36:07.228995+00:00

## Processing stages

| Stage | Status | Detail |
|---|---|---|
| rainfall | COMPLETE | incomplete periods excluded from complete totals; no qualified anomaly baseline or observation |

## Inputs

- chirps/chirps-v3.0.2022.08.tif / rainfall/chirps/v3/chirps-v3.0.2022.08.tif / REGISTERED / 77339dd0f65c186483650c1b2c9bc9db68f94a4d37d34e94dbcb3d810fd7b259
- srtm/N34E072.SRTMGL1.hgt.zip / dem/srtm/003/N34E072.SRTMGL1.hgt.zip / NOT_AVAILABLE / no digest
- srtm/N35E072.SRTMGL1.hgt.zip / dem/srtm/003/N35E072.SRTMGL1.hgt.zip / NOT_AVAILABLE / no digest
- rivers/HydroRIVERS_v10_as_shp.zip / rivers/hydrorivers/v1/HydroRIVERS_v10_as_shp.zip / NOT_AVAILABLE / no digest
- geo2019 / boundaries/geoBoundaries-PAK-ADM2.geojson / READY_FOR_ANALYSIS / fb910d85daf6eef60cc67fb32a1a568174067dcf6cc5654629c8a06b7328bbb0
- kp-citations-v2 / data/interim/kp-citations-v2.csv / CHECKSUM_MATCHED / f18ee7d43ddec92ddbe0f5b16b6f66df39681923cfb68f278aa53f4b7d402173

## Rainfall

~~~json
{
  "annual": [
    {
      "completeness_percent": 8.333333333333334,
      "max_mm": 180.83084444431444,
      "mean_mm": 180.83084444431444,
      "min_mm": 180.83084444431444,
      "missing": "2022-01 2022-02 2022-03 2022-04 2022-05 2022-06 2022-07 2022-09 2022-10 2022-11 2022-12",
      "missing_count": 11,
      "partial_mm": 180.83084444431444,
      "status": "PARTIAL",
      "stddev_mm": 0.0,
      "total_mm": null,
      "year": 2022
    }
  ],
  "anomalies": [
    {
      "anomaly_mm": null,
      "anomaly_percent": null,
      "baseline_mean_mm": null,
      "baseline_n": 0,
      "expected_n": 0,
      "month": "2022-08",
      "status": "UNAVAILABLE"
    }
  ],
  "complete_months": 1,
  "monthly": [
    {
      "maximum": 303.6737365722656,
      "mean": 180.83084444431444,
      "median": 165.2991180419922,
      "minimum": 63.05012893676758,
      "missing": 0,
      "month": "2022-08",
      "nodata_percent": 0.0,
      "pixel_value_sum_mm": 34900.352977752686,
      "stddev": 65.96313451544066,
      "valid": 193
    }
  ],
  "seasonal": [
    {
      "completeness_percent": 25.0,
      "max_mm": 180.83084444431444,
      "mean_mm": 180.83084444431444,
      "min_mm": 180.83084444431444,
      "missing": "2022-06 2022-07 2022-09",
      "missing_count": 3,
      "months": "2022-06 2022-07 2022-08 2022-09",
      "partial_mm": 180.83084444431444,
      "season": "Jun-Sep",
      "start_year": 2022,
      "status": "PARTIAL",
      "stddev_mm": 0.0,
      "total_mm": null
    }
  ],
  "support": "Unweighted native 0.05 degree AOI cell centres, mm. Pixel sum is not volume."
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
  "rainfall_gaps": []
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

Private output root data/processed/analysis/swat-rain-202208-p210. File hashes are recorded in report.json.

No inference of flood probability, damage or event independence.
Unavailable measurements have no computed statistics.
Reference boundaries and dated evidence may represent different periods.
