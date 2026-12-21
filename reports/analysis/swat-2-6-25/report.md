# Analysis swat-2-6-25

**DATA_UNAVAILABLE** | EXPLORATORY SUSCEPTIBILITY / PROVISIONAL UNCALIBRATED

Swat (swat) | reference 2019 | provisional True
Source CRS urn:ogc:def:crs:OGC:1.3:CRS84 | local metric CRS EPSG:32643

Started 2026-12-18T21:32:43.138711+00:00 | finished 2026-12-18T21:32:43.318156+00:00

## Processing stages

| Stage | Status | Detail |
|---|---|---|
| evidence | RISK_ASSESSMENT_BLOCKED | See statistics below |
| susceptibility | DATA_UNAVAILABLE | rainfall/chirps/v3/chirps-v3.0.2022.08.tif NOT_AVAILABLE, single month demonstration; dem/srtm/003/N34E072.SRTMGL1.hgt.zip NOT_AVAILABLE; dem/srtm/003/N35E072.SRTMGL1.hgt.zip NOT_AVAILABLE; rivers/hydrorivers/v1/HydroRIVERS_v10_as_shp.zip NOT_AVAILABLE, LICENSE_REVIEW_REQUIRED; input readiness gate failed: chirps/chirps-v3.0.2022.08.tif, srtm/N34E072.SRTMGL1.hgt.zip, srtm/N35E072.SRTMGL1.hgt.zip, rivers/HydroRIVERS_v10_as_shp.zip, alignment; A complete Phase 2.4 feature job is required; Unavailable indicator distance_m; Unavailable indicator elevation_m; Unavailable indicator rain_mm; Unavailable indicator slope_deg |

## Susceptibility evidence

Phase 2.4 job swat-2-6-24 / assessment month 2022-08
Source report SHA-256 3f1b7f7a563113e9d86fb0873e93cc87f3dd60d3106486d270c82812071d86ee
Index and ordinal classes are provisional screening outputs only.

### Output digests

No susceptibility rasters were published.

## Inputs

- chirps/chirps-v3.0.2022.08.tif / rainfall/chirps/v3/chirps-v3.0.2022.08.tif / NOT_AVAILABLE / no digest
- srtm/N34E072.SRTMGL1.hgt.zip / dem/srtm/003/N34E072.SRTMGL1.hgt.zip / NOT_AVAILABLE / no digest
- srtm/N35E072.SRTMGL1.hgt.zip / dem/srtm/003/N35E072.SRTMGL1.hgt.zip / NOT_AVAILABLE / no digest
- rivers/HydroRIVERS_v10_as_shp.zip / rivers/hydrorivers/v1/HydroRIVERS_v10_as_shp.zip / NOT_AVAILABLE / no digest
- geo2019 / boundaries/geoBoundaries-PAK-ADM2.geojson / READY_FOR_ANALYSIS / fb910d85daf6eef60cc67fb32a1a568174067dcf6cc5654629c8a06b7328bbb0
- kp-citations-v2 / data/interim/kp-citations-v2.csv / CHECKSUM_MATCHED / f18ee7d43ddec92ddbe0f5b16b6f66df39681923cfb68f278aa53f4b7d402173

## Evidence

~~~json
{
  "citation_observations": 8,
  "documented_coordinates": 0,
  "exposure": "EXPOSURE_DATA_UNAVAILABLE",
  "future_sources": {
    "exposure": [
      "population",
      "buildings",
      "roads",
      "bridges",
      "critical_facilities",
      "healthcare"
    ],
    "vulnerability": [
      "infrastructure_condition",
      "fragility",
      "social_vulnerability"
    ]
  },
  "hazard": "HAZARD_DATA_UNAVAILABLE",
  "overlap_review": [
    "ndma-3.1.3.5",
    "pdma-7416-swat"
  ],
  "requirements": [
    "Independent dated inundation footprints and non-flood reference samples",
    "Review positional accuracy, event independence and spatial/temporal holdouts",
    "Hazard frequency and intensity, aligned asset inventories and vulnerability functions"
  ],
  "risk": "RISK_ASSESSMENT_BLOCKED",
  "validation": "INDEPENDENT_LABELS_REQUIRED",
  "vulnerability": "VULNERABILITY_DATA_UNAVAILABLE"
}
~~~

## Susceptibility

~~~json
{
  "aoi": null,
  "definitions": {
    "annual_mm": {
      "anchors": [
        0,
        2500
      ],
      "definition": "Complete calendar accumulation",
      "direction": "higher",
      "limits": [
        0,
        120000
      ],
      "source": "chirps",
      "support": "AOI mean of native 0.05 degree centres",
      "unit": "mm/year"
    },
    "anomaly_mm": {
      "anchors": [
        -100,
        200
      ],
      "definition": "Departure from qualified calendar baseline",
      "direction": "higher",
      "limits": [
        -10000,
        10000
      ],
      "source": "chirps",
      "support": "AOI mean of native 0.05 degree centres",
      "unit": "mm"
    },
    "daily_equivalent": {
      "anchors": [
        0,
        14
      ],
      "definition": "Monthly depth divided by calendar days",
      "direction": "higher",
      "limits": [
        0,
        360
      ],
      "source": "chirps",
      "support": "AOI mean of native 0.05 degree centres",
      "unit": "mm/day"
    },
    "density": {
      "anchors": [
        0,
        2
      ],
      "definition": "Clipped river length per AOI area",
      "direction": "higher",
      "limits": [
        0,
        null
      ],
      "source": "rivers",
      "support": "AOI-wide vector summary",
      "unit": "km/km2"
    },
    "distance_m": {
      "anchors": [
        0,
        5000
      ],
      "definition": "Proximity to clipped reaches",
      "direction": "lower",
      "limits": [
        0,
        null
      ],
      "source": "rivers",
      "support": "projected distance grid",
      "unit": "m"
    },
    "elevation_m": {
      "anchors": [
        300,
        3000
      ],
      "definition": "Lower terrain as a pooling proxy",
      "direction": "lower",
      "limits": [
        -500,
        9000
      ],
      "source": "srtm",
      "support": "projected DEM",
      "unit": "m"
    },
    "rain_mm": {
      "anchors": [
        0,
        400
      ],
      "definition": "Monthly accumulation",
      "direction": "higher",
      "limits": [
        0,
        10000
      ],
      "source": "chirps",
      "support": "AOI mean of native 0.05 degree centres",
      "unit": "mm/month"
    },
    "slope_deg": {
      "anchors": [
        0,
        30
      ],
      "definition": "Gentler slope as a pooling proxy",
      "direction": "lower",
      "limits": [
        0,
        90
      ],
      "source": "srtm",
      "support": "projected DEM gradient",
      "unit": "degrees"
    }
  },
  "indicator_available": {
    "annual_mm": false,
    "anomaly_mm": false,
    "daily_equivalent": false,
    "density": false,
    "distance_m": false,
    "elevation_m": false,
    "rain_mm": false,
    "slope_deg": false
  },
  "intensity": "UNAVAILABLE: monthly depth cannot resolve storm intensity",
  "sensitivity": "NOT_ASSESSED",
  "spatial": null,
  "values": {
    "annual_mm": null,
    "anomaly_mm": null,
    "daily_equivalent": null,
    "density": null,
    "distance_m": null,
    "elevation_m": null,
    "rain_mm": null,
    "slope_deg": null
  }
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
  "feature_distance_pct": null,
  "footprint": {
    "area_km2": null,
    "missing_km2": null,
    "missing_percent": null,
    "percent": null,
    "status": "UNVERIFIED"
  },
  "minimum_required_fraction": 0.8,
  "nominal": "COMPLETE",
  "rainfall_gaps": [
    "2022-08"
  ],
  "requested_month": "2022-08",
  "temporal_support": [
    "2022-08"
  ]
}
~~~

## Parameters and evidence

~~~json
{
  "analysis": {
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
  },
  "mcda": {
    "anchors": {
      "annual_mm": [
        0,
        2500
      ],
      "anomaly_mm": [
        -100,
        200
      ],
      "daily_equivalent": [
        0,
        14
      ],
      "density": [
        0,
        2
      ],
      "distance_m": [
        0,
        5000
      ],
      "elevation_m": [
        300,
        3000
      ],
      "rain_mm": [
        0,
        400
      ],
      "slope_deg": [
        0,
        30
      ]
    },
    "calibration": "PROVISIONAL_UNCALIBRATED",
    "method": "Clipped linear weighted sum",
    "minimum_coverage": 0.8,
    "missing_policy": "All positive-weight inputs required at every scored location",
    "normalized": {
      "distance_m": 0.25,
      "elevation_m": 0.25,
      "rain_mm": 0.25,
      "slope_deg": 0.25
    },
    "perturbation": 0.2,
    "thresholds": [
      0.33,
      0.67
    ],
    "weights": {
      "distance_m": 1,
      "elevation_m": 1,
      "rain_mm": 1,
      "slope_deg": 1
    }
  },
  "month": "2022-08"
}
~~~

Private output root data/processed/analysis/swat-2-6-25. File hashes are recorded in report.json.

Uncalibrated physical screening only. The index is neither a probability nor an expected loss.
Monthly rainfall does not resolve storm intensity. AOI rainfall and network density are spatial constants.
Weight perturbations describe sensitivity only. Source errors and model uncertainty remain unquantified.
Provisional boundary, static terrain and river data, and possible network edge effects.
Citation observations are not independent validation labels. No accuracy claim.
