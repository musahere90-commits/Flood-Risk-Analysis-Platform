# Swat district and the nominal SRTM grid

Phase 2.2 · Generated 2026-12-18 UTC · SRTMGL1.003

**The 2019 Swat boundary is provisional. Its area does not establish Census 2023 geography. Nominal grid coverage gives no evidence of elevation availability or valid pixels.**

Coordinates use longitude first, then latitude, in degrees. Bounds follow west, south, east, north.

## Swat

**COMPLETE nominal coverage** · Positive-area intersections: N34E072, N35E072. Uncovered area: 0.000000 km². Uncovered geometry empty: True.

Source: geoBoundaries gbOpen Pakistan ADM2 (PAK-ADM2-23200576), feature `23200576B1823729187559`, provisional 2019.

- Geometry: Polygon, Valid Geometry. Components: 1. Interior rings: 0. Coordinate positions: 215.
- Declared CRS: `urn:ogc:def:crs:OGC:1.3:CRS84`. Resolved as `OGC:CRS84`.
- Bounds: `72.11026181662959, 34.53656638802846, 72.82688134959466, 35.85031503291248`.
- WGS84 ellipsoidal area: **5,023.359604 km²**.

| Nominal footprint | Bounds (°) | Intersection (km²) | AOI covered (%) | Class |
|---|---|---:|---:|---|
| N34E071 | 71, 34, 72, 35 | 0.000000 | 0.000000 | NO_OVERLAP |
| N34E072 | 72, 34, 73, 35 | 1,544.157019 | 30.739528 | PARTIAL |
| N35E072 | 72, 35, 73, 36 | 3,479.202593 | 69.260472 | PARTIAL |
| Combined union | — | 5,023.359604 | 100.000000 | COMPLETE |

## Original development window

**COMPLETE nominal coverage** · Positive-area intersections: N34E071. Uncovered area: 0.000000 km². Uncovered geometry empty: True.

- Geometry: Polygon, Valid Geometry. Components: 1. Interior rings: 0. Coordinate positions: 5.
- Declared CRS: `EPSG:4326`. Resolved as `EPSG:4326`.
- Bounds: `71.1, 34.1, 71.9, 34.9`.
- WGS84 ellipsoidal area: **6,520.233978 km²**.

| Nominal footprint | Bounds (°) | Intersection (km²) | AOI covered (%) | Class |
|---|---|---:|---:|---|
| N34E071 | 71, 34, 72, 35 | 6,520.233978 | 100.000000 | COMPLETE |
| N34E072 | 72, 34, 73, 35 | 0.000000 | 0.000000 | NO_OVERLAP |
| N35E072 | 72, 35, 73, 36 | 0.000000 | 0.000000 | NO_OVERLAP |
| Combined union | — | 6,520.233978 | 100.000000 | COMPLETE |

## What remains unverified

No raster or registration receipt is inspected by this command. Unknown coverage is not zero coverage.

| Property | Evidence |
|---|---|
| Downloaded files | UNVERIFIED |
| Registered files | UNVERIFIED |
| Actual raster coverage | UNVERIFIED |
| Valid elevation pixel coverage | UNVERIFIED |

## Calculation method

1. Match the configured feature ID uniquely and check the source name, CRS, validity and SHA-256. Preserve every source coordinate.
2. Construct one-degree cells from their southwest corners. Intersect each with the actual AOI, including holes, then union the intersections to avoid double counting.
3. Use Shapely for topology in longitude and latitude. Measure geodesic edges on the WGS84 ellipsoid with PyProj, subtract holes and sum polygon components. Divide covered area by AOI area and multiply by 100.
4. Require the footprint union to cover the AOI and both geometric differences to be empty for COMPLETE. Use the original area in that case. Added edge vertices can slightly change geodesic measurements, so individual percentages may differ from the combined result by rounding or segmentation.

## Provenance and reproduction

- [AOI configuration](../data/areas-of-interest.json) version 1, default `swat`. SHA-256 `841ba7bf453cc55b1d2d7bba766a18ea2cd90996ff2cc55ec7c25d2c939f321b`.
- [Dataset manifest](../data/datasets.json) SHA-256 `793d1811249c4c07839c95006e89bd1063297a0b8b1b67f6ae59b38786c2cc23`.
- [Boundary source reference](https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/PAK/ADM2/geoBoundaries-PAK-ADM2.geojson). Original retrieval date unknown.
- Local GeoJSON SHA-256 `fb910d85daf6eef60cc67fb32a1a568174067dcf6cc5654629c8a06b7328bbb0` matches the manifest.
- Python 3.10.21 · NumPy 2.2.6 · Shapely 2.1.2 · GEOS 3.14.0 · PyProj 3.7.1 · PROJ 9.6.2

From the repository root, use an environment with the [project dependencies](../requirements.txt). Keep the unchanged file at `data/raw/boundaries/geoBoundaries-PAK-ADM2.geojson` or set `FLOOD_RAW` to the corresponding local raw root. Run offline with

```text
python -m gis.reporting
```

This regenerates this document and the [full-precision JSON](../reports/geographic-validation/coverage.json). The generation date and software versions reflect the current run.
