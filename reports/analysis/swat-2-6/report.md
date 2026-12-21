# Analysis swat-2-6

**INCOMPLETE** | Environmental workflow / offline evidence

Swat (swat) | reference 2019 | provisional True
Source CRS urn:ogc:def:crs:OGC:1.3:CRS84 | local metric CRS EPSG:32643

Started 2026-12-18T21:32:42.785166+00:00 | finished 2026-12-18T21:32:43.371204+00:00

## Processing stages

| Stage | Status | Detail |
|---|---|---|
| analysis | PARTIALLY_COMPLETE | See statistics below |
| assessment | DATA_UNAVAILABLE | rainfall/chirps/v3/chirps-v3.0.2022.08.tif NOT_AVAILABLE, single month demonstration; dem/srtm/003/N34E072.SRTMGL1.hgt.zip NOT_AVAILABLE; dem/srtm/003/N35E072.SRTMGL1.hgt.zip NOT_AVAILABLE; rivers/hydrorivers/v1/HydroRIVERS_v10_as_shp.zip NOT_AVAILABLE, LICENSE_REVIEW_REQUIRED; input readiness gate failed: chirps/chirps-v3.0.2022.08.tif, srtm/N34E072.SRTMGL1.hgt.zip, srtm/N35E072.SRTMGL1.hgt.zip, rivers/HydroRIVERS_v10_as_shp.zip, alignment; A complete Phase 2.4 feature job is required; Unavailable indicator distance_m; Unavailable indicator elevation_m; Unavailable indicator rain_mm; Unavailable indicator slope_deg |
| inventory | BLOCKED | See statistics below |

## Inputs

- chirps/chirps-v3.0.2022.08.tif / rainfall/chirps/v3/chirps-v3.0.2022.08.tif / NOT_AVAILABLE / no digest
- srtm/N34E072.SRTMGL1.hgt.zip / dem/srtm/003/N34E072.SRTMGL1.hgt.zip / NOT_AVAILABLE / no digest
- srtm/N35E072.SRTMGL1.hgt.zip / dem/srtm/003/N35E072.SRTMGL1.hgt.zip / NOT_AVAILABLE / no digest
- rivers/HydroRIVERS_v10_as_shp.zip / rivers/hydrorivers/v1/HydroRIVERS_v10_as_shp.zip / NOT_AVAILABLE / no digest
- geo2019 / boundaries/geoBoundaries-PAK-ADM2.geojson / READY_FOR_ANALYSIS / fb910d85daf6eef60cc67fb32a1a568174067dcf6cc5654629c8a06b7328bbb0
- kp-citations-v2 / data/interim/kp-citations-v2.csv / CHECKSUM_MATCHED / f18ee7d43ddec92ddbe0f5b16b6f66df39681923cfb68f278aa53f4b7d402173

## Analysis

~~~json
{
  "features": "BLOCKED",
  "historical": "COMPLETE",
  "rainfall": "DATA_UNAVAILABLE",
  "rivers": "DATA_UNAVAILABLE",
  "terrain": "DATA_UNAVAILABLE"
}
~~~

## Assessment

~~~json
{
  "evidence": {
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
  },
  "indicators": {
    "annual_mm": false,
    "anomaly_mm": false,
    "daily_equivalent": false,
    "density": false,
    "distance_m": false,
    "elevation_m": false,
    "rain_mm": false,
    "slope_deg": false
  }
}
~~~

## Inventory

~~~json
{
  "compatibility": {
    "crs_match": null,
    "evidence": {
      "chirps/chirps-v3.0.2022.08.tif": {
        "nodata": "NOT_ASSESSED",
        "overlap": "NOT_ASSESSED",
        "provenance": "NOT_ASSESSED",
        "ready": false,
        "reasons": [
          "NOT_AVAILABLE",
          "single month demonstration"
        ],
        "source_nodata": null,
        "version": null
      },
      "rivers/HydroRIVERS_v10_as_shp.zip": {
        "nodata": null,
        "overlap": "NOT_ASSESSED",
        "provenance": "NOT_ASSESSED",
        "ready": false,
        "reasons": [
          "NOT_AVAILABLE",
          "LICENSE_REVIEW_REQUIRED"
        ],
        "source_nodata": null,
        "version": null
      },
      "srtm/N34E072.SRTMGL1.hgt.zip": {
        "nodata": "NOT_ASSESSED",
        "overlap": "NOT_ASSESSED",
        "provenance": "NOT_ASSESSED",
        "ready": false,
        "reasons": [
          "NOT_AVAILABLE"
        ],
        "source_nodata": null,
        "version": null
      },
      "srtm/N35E072.SRTMGL1.hgt.zip": {
        "nodata": "NOT_ASSESSED",
        "overlap": "NOT_ASSESSED",
        "provenance": "NOT_ASSESSED",
        "ready": false,
        "reasons": [
          "NOT_AVAILABLE"
        ],
        "source_nodata": null,
        "version": null
      }
    },
    "missing_or_unverified": [
      "chirps/chirps-v3.0.2022.08.tif",
      "srtm/N34E072.SRTMGL1.hgt.zip",
      "srtm/N35E072.SRTMGL1.hgt.zip",
      "rivers/HydroRIVERS_v10_as_shp.zip"
    ],
    "overlap": null,
    "rainfall_interval_complete": false,
    "resolution_degrees": {},
    "status": "UNVERIFIED",
    "strategy": "Aggregate at native rainfall support. Preserve fine terrain and river features separately.",
    "temporal_context": "Static elevation (2000 mission), river reference and provisional 2019 AOI. No contemporaneous river observations inferred."
  },
  "missing_tiles": [
    "N34E072",
    "N35E072"
  ],
  "rainfall": {
    "acquired": 0,
    "complete_interval": false,
    "completeness_percent": 0.0,
    "duplicates": [],
    "expected": 1,
    "first_available": null,
    "gaps": [
      "2022-08"
    ],
    "invalid": [],
    "last_available": null,
    "minimum_observed_spatial_percent": null,
    "missing": [
      "2022-08"
    ],
    "scope": "single-month demonstration",
    "spatially_assessed": 0,
    "spatially_complete": 0,
    "valid": 0
  },
  "readiness": {
    "blockers": {
      "alignment": [
        "UNVERIFIED"
      ],
      "chirps/chirps-v3.0.2022.08.tif": [
        "NOT_AVAILABLE",
        "single month demonstration"
      ],
      "rivers/HydroRIVERS_v10_as_shp.zip": [
        "NOT_AVAILABLE",
        "LICENSE_REVIEW_REQUIRED"
      ],
      "srtm/N34E072.SRTMGL1.hgt.zip": [
        "NOT_AVAILABLE"
      ],
      "srtm/N35E072.SRTMGL1.hgt.zip": [
        "NOT_AVAILABLE"
      ]
    },
    "ready": false,
    "scope": "Input readiness only. Select and justify a historical interval before modelling."
  },
  "required_tiles": [
    "N34E072",
    "N35E072"
  ],
  "river_spatial": null,
  "river_terms": null,
  "river_validation": "NOT_AVAILABLE"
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
  "assessment": {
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
  "child_sha256": {
    "swat-2-6-24": "3f1b7f7a563113e9d86fb0873e93cc87f3dd60d3106486d270c82812071d86ee",
    "swat-2-6-25": "ff44161189987c85ba72854a889e79e730bd50d662bd0da228542a0c0928104c"
  },
  "month": "2022-08"
}
~~~

Private output root data/processed/analysis/swat-2-6. File hashes are recorded in report.json.

Verification checks recorded evidence. It cannot establish scientific accuracy.
Screening is provisional. Hazard, exposure and vulnerability require separate evidence.
