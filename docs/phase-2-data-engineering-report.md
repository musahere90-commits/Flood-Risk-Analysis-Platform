# Phase 2 engineering report and runbook

**2026-12-18 · Implementation available for review. External validation remains open.** The goal is a repeatable path from source evidence to historical observations and geospatial indicators. No forecasts, spatial flood labels, training dataset or model were produced. The [source register](data-source-register.md) contains endpoints, evidence, licensing and individual decisions.

## Phase 2.1 integration review

**2026-12-18 · Partial acceptance.** Two local input paths reached validated, database-ready batches. No production raster, terrain derivative, real river intersection or database write succeeded. The Phase 2 baseline below is retained for comparison. Follow this section for current database restrictions.

### Evidence and outputs

- Eight observations from five [official publications](data-source-register.md#phase-21-citation-inventory) across Swat (4), Malakand, Mansehra, Buner and Lower Chitral passed CSV, district, URL, chronology and duplicate QA. The local input `data/interim/kp-citations-v2.csv` has SHA-256 `f18ee7d43ddec92ddbe0f5b16b6f66df39681923cfb68f278aa53f4b7d402173`. Its JSON sidecar records the assembly time and checksum. Eight coordinate pairs and affected counts and two issue dates remain absent. The same-day district check flags PDMA 7416 and NDMA §3.1.3.5 as potentially overlapping. Preserve them as source observations. Do not count eight events or assume distinct storms on different days.
- The existing file retained SHA-256 `fb910d85daf6eef60cc67fb32a1a568174067dcf6cc5654629c8a06b7328bbb0`. All 126 national features passed the earlier structural checks again. In-memory single polygons were wrapped as multipolygons for the target schema. No reprojection, repair or reassignment occurred. The intake timestamp is the local check time, not the unknown original download date.
- Final local reports are `data/processed/kp-final-21/integration.json` and `data/processed/geo-final-21/integration.json`. Earlier trial folders kp-inventory-21 and adm2-21 remain local. The chirps-21 failure report records the exception category. Reports contain a digest of pipeline and database Python sources rather than claiming uncommitted code corresponds to a particular Git revision.
- HTTPS to data.chc.ucsb.edu, cmr.earthdata.nasa.gov, data.hydrosheds.org, pypi.org and download.osgeo.org failed with WinError 10013 on port 443. These were socket denials before any HTTP response. No conclusion about object availability, server credentials or license can be drawn from that error. No raw bytes, dates or hashes exist for the three requested downloads. Product references, license limits and URLs are in the [register](data-source-register.md).

### Run the integrated path

Install the dependencies and use a new run name each time. The first two commands need the private files. To prepare another inventory, use the CSV columns below plus confidence (high, moderate or low) and limitations. Place a companion JSON file with the same stem beside it containing version, sha256 of the CSV and retrieved (actual ISO timestamp with UTC offset). Supply the CSV via --notes. The digest describes the local inventory, not the underlying reports.

```text
python -m gis.pipeline events --run inventory-check
python -m gis.pipeline geo2019 --run national-check
python -m gis.pipeline chirps --run august-2022
python -m gis fetch srtm-catalog
```

CHIRPS expects the v3 August 2022 global monthly GeoTIFF, 7200 × 2400 at 0.05°. The 71.1–71.9°E, 34.1–34.9°N window uses native cells and centers. August totals in mm are expected from product documentation. Inspect file_unit, nodata, missing count and source metadata before using results. A missing file unit is not independent confirmation. The mean is a cell summary, not a district total.

For SRTM, verify the [Earthdata product](https://doi.org/10.5067/MEaSUREs/SRTM/SRTMGL1.003), CMR link, acquisition date and any publisher checksum. Obtain the authorized N34E071.SRTMGL1.hgt.zip manually in data/raw/dem/srtm/003. Set the following PowerShell variables to the actual UTC retrieval time, original unsigned LP DAAC granule URL and lowercase archive SHA-256. Never pass tokens or signed links.

```powershell
python -m gis register-tile --retrieved $retrieved --source $granuleUrl --sha256 $sha256
python -m gis.pipeline srtm --run elevation-check
```

Registration checks the archive, digest and member size and creates a receipt exclusively. The raster path reads the HGT inside the ZIP. Expect 3601 × 3601 signed 16-bit samples, one arc-second WGS84 spacing, EGM96 heights and -32768 nodata. The database stores tile footprint metadata. The report holds window statistics only. These expectations still need a genuine granule test.

After local license acceptance, use `python -m gis.pipeline rivers --accept-terms --run swat-rivers`. This checks the Asia layer, then selects full reaches by intersection with shapeID 23200576B1823729187559 (Swat) after envelope filtering. The single polygon is a development example, not a KP mask. No standalone extract is written. Keep any database copy private under HydroSHEDS conditions.

### Dedicated PostgreSQL 18 and PostGIS

Windows service postgresql-x64-18 reported PostgreSQL 18.6. pg_isready accepted TCP at 127.0.0.1:5432. A no-prompt psql attempt targeting flood_risk_db returned `fe_sendauth: no password supplied`. Existence of the database is unknown. No project credentials were configured. No matching PostGIS control files or DLLs were found in the installation. Stack Builder exists. Administrator elevation is unavailable here. No installer, service restart, database creation or DDL was performed.

1. On an administrator-approved host, use [official Windows instructions](https://postgis.net/documentation/getting_started/install_windows/) and Stack Builder → Spatial Extensions for the installed PostgreSQL 18 x64 instance. Choose a current stable build explicitly labeled for PG18, e.g. a compatible [PostGIS 3.6 release](https://postgis.net/2025/09/PostGIS-3.6.0/). Do not create an unrelated sample database.
2. Configure PGHOST, PGPORT, PGUSER and protected authentication through the environment. Confirm database ownership and availability with the administrator. Only if absent, run `createdb --maintenance-db=postgres flood_risk_db` with an authorized role. Stop on an unexpected existing database. Never reset it.
3. Set DATABASE_URL through the environment for the dedicated target, e.g. the password-free form `postgresql+psycopg://127.0.0.1:5432/flood_risk_db` with authorized libpq environment settings. A privileged administrator can enable the extension separately before the migration role runs --initialize. For an empty project database, one authorized role with both privileges may instead run the combined command below once.

```text
python -m backend.app.database --enable-postgis --initialize
python -m backend.app.database
python -m pytest -q -rs tests/test_integration.py
python -m gis.pipeline events --run inventory-load --database
```

The guard checks current_database() before extension or schema changes. Reflection requires eight named tables, five geometry types at SRID 4326 and five valid GiST indexes beginning with geom. Append --database to any validated pipeline command only when local storage rights permit. The loader writes sources, versions, processing runs and destination rows in one transaction. A transaction advisory lock serializes imports. Identical input, operation, parameters and code digest reuse a successful run after a row-count check. For new revisions, query one selected run per input version to avoid double counting. A local report failure after commit cannot undo a committed database transaction.

### Phase 2.1 test record

Python 3.10.21 and pytest 8.4.2 used the same local package paths as Phase 2. The final run collected 37 tests, **31 passed, 6 skipped, 0 failed**. Node tests **2 passed, 0 failed**. Python compileall passed.

| Group | Passed | Skipped | Scope |
|---|---:|---:|---|
| Acquisition | 13 | 0 | Manifest, local integrity and mocked HTTP |
| GIS and QA | 9 | 1 | Synthetic fixtures and GDAL passed. Rasterio unavailable. |
| Database definitions | 2 | 0 | Static schema and connection URL |
| Pipeline | 5 | 0 | Guards, intersection, checksum and isolated SQLite transaction replay and rollback with PostgreSQL checks mocked |
| Real files | 2 | 3 | Inventory and ADM2 passed. CHIRPS, SRTM, HydroRIVERS absent. |
| Live PostGIS | 0 | 2 | Read-only reflection and optional rollback test unavailable |

For the real river test set FLOOD_RIVER_TERMS=accepted only after reading the terms. The optional write test needs the local inventory, DATABASE_URL and FLOOD_TEST_WRITE=rollback. It rolls back inserted rows but PostgreSQL sequences can advance. No live tests passed in this environment. No PBS submission, model development or publication took place.

## What ran (Phase 2 baseline)

- The local 1,083,242-byte Pakistan ADM2 GeoJSON matched [its baseline](../data/checksums.sha256). The read-only audit counted 125 polygons and one multipolygon with 126 distinct shapeIDs. No null, empty, invalid, duplicate normalized shapes or out-of-range envelopes were flagged. Shared edges passed the coverage check. CRS84 is read as EPSG:4326 with longitude first. The 2019 layer supplies no province column. Neither shared edges nor names prove complete KP coverage.
- Two private, manually written citation notes are in `data/interim/swat-source-notes-2026-12-18.csv`. Input SHA-256 on this machine is `1174b2e09523f8eb328e0d5b9734f6ed3be9b2f7d74d9c920fb8e8611d2bb2a2`. [PDMA 7312](https://rms.pdma.gov.pk/ViewDSR.aspx?DSRID=7312) reports a Swat river incident on 2025-06-27. [NDMA §3.1.3.5](https://www.ndma.gov.pk/public/storage/ia-books/December2025/3tIBh1a2z8Ohx2RVy8w2.pdf#page=18) reports a flash flood on 2025-08-15. The two rows passed format, range, roster and duplicate checks. Both coordinate pairs and affected counts remain missing. One publication date and one subdistrict location are missing. No names of individuals were retained. These are report references, not an exhaustive disaster inventory. Redistribution review remains open.
- A synthetic monthly CSV run preserved January zero and reported March as missing. A GDAL test wrote and inspected a temporary GeoTIFF. Synthetic river lines passed a GeoPackage round trip without clipping. These checks establish software behavior only.
- Direct requests for CHIRPS, HydroRIVERS, NASA Earthdata/CMR, WFP service metadata and PDMA failed under Windows socket policy (10013). Web pages and indexed documents were available separately. No third-party binaries were downloaded. WFP provider, valid dates, codes, rights, coverage and geometry are undecided. No auth tokens were used. No PBS request was submitted.
- Local PostgreSQL 18 service was running. No project DATABASE_URL was set and the expected PostGIS control file was absent. No connection, schema creation or inserts were attempted. No existing database was modified.

## Reproduce from the repository root

Install using the [README](../README.md). Run names must be new. Omit `--run` for stdout only. Reports record input path, digest, UTC time and arguments. Local QA output is excluded from Git. The original boundary and private notes are optional local inputs.

```text
python -m gis --help
python -m gis rain-series data/sample/synthetic-monthly-mm.csv --frequency MS --run demo
python -m gis fetch geo2019
python -m gis vector data/raw/boundaries/geoBoundaries-PAK-ADM2.geojson --key shapeID --run boundary-check
python -m gis events data/interim/swat-source-notes-2026-12-18.csv --run report-check
```

The CSV schema for independent manual review is

```csv
record_id,source,source_url,published,event_date,district,location,flood_type,description,longitude,latitude,affected
```

Use one source-specific key per incident account, include a section or page, and retain versions. Use ISO days or an event year alone. Leave unavailable fields empty. Use decimal WGS84 coordinates only if supplied. Use whole people for affected counts. Review strips surrounding whitespace, retains source spelling, records date precision and flags unfamiliar districts against the Phase 1 reference. It does not collapse different sources into one event. QA failures return status 2 for the event and vector audits. Only rows from a passing event run are written to reviewed.csv. Review semantics, revisions and reporting coverage separately before interpreting counts. No imputation or district assignment occurs.

### Acquisition

```text
python -m gis fetch wfp
python -m gis fetch srtm-catalog
python -m gis fetch chirps
```

Use [datasets.json](../data/datasets.json) or supply `--manifest PATH --root PATH` to fetch. Set FLOOD_RAW for the default local destination and FLOOD_LOG for the log level. The environment example is a reference, not an automatically loaded secrets file. Configure a distinct version, path, exact HTTPS endpoint and conservative byte ceiling per asset. Never store signed links. A configured SHA-256 is checked before publication. Existing originals without a known hash or receipt are held. For a manually obtained file, verify provider evidence first, then pin its digest in a private manifest. Preserve its original name and record source, retrieval and licensing separately.

Large file jobs require a successful HEAD with size, use 8 s connect and 45 s read timeouts and retry transient errors up to three total attempts per stage. Metadata jobs allow small streamed JSON responses without HEAD (1 MB maximum). Redirects are refused. Inspect changed endpoints before updating the manifest. Strong ETags permit in-process range resumption. Otherwise a retry starts over. Partial files are never used as originals. Finalization requires local hard-link support. If receipt creation fails, verify the orphan file manually. Receipts are local download manifests, not publisher signatures.

The WFP job requests schema only. Inspect [ArcGIS query parameters](https://developers.arcgis.com/documentation/portal-and-data-services/data-services/feature-services/query-features/) after rights review. First request parent labels and codes without geometry, check pagination and effective dates, then reconcile ADM2 names and PCODE values. Retain all unmatched rows. No service query may establish the census edition by count alone.

### Raster and river runs after authorized intake

```text
python -m gis raster data/raw/rainfall/chirps/v3/chirps-v3.0.2022.08.tif --product chirps --unit mm --bounds 71.1 34.1 71.9 34.9 --run rain-window
python -m gis raster data/interim/N34E071.hgt --product srtm --unit m --bounds 71.1 34.1 71.9 34.9 --run terrain-window
```

These are arbitrary WGS84 development windows in west, south, east, north order. They make no district coverage claim. For SRTM, review the CMR entries, obtain only the matching tile through the official login flow if needed, preserve the archive, and place a separately extracted HGT with its standard tile name in interim. No credential handling is built into the downloader. The manifest's SRTM manual entry points to search until a granule is confirmed.

Rasterio checks single-band north-up WGS84 grids, declared units where present, expected spacing, nodata, scale, offset, bounds and value range. Whole cells touching the requested extent are read with outward rounding. A window can contain at most 16 million cells. Mean is an unweighted valid-cell statistic. Terrain uses finite differences with WGS84 geodesic metre spacing per row and one-sided edges. Aspect is downslope clockwise from north. Octant counts begin at north. Flats and undefined slopes have no aspect. Examine seams, voids and edge effects before reuse. No reprojection or boundary clip was performed. Envelope tests densify transformed bounds with PyProj using XY order. They cannot detect internal holes.

For rainfall time series supply dates and mm in the sample format for one consistent footprint and variant. Use D for daily and MS for month-start totals. Daily aggregation counts days at or above an illustrative 50 mm threshold and computes monthly maximum daily depth. Missing days invalidate that month's indicators. Never combine calendar totals with overlapping daily rows. No forecasts, normals or anomaly calculations are inferred from a sample.

Only after reviewing and accepting the HydroSHEDS terms and size locally, run

```text
python -m gis fetch rivers --accept-terms
python -m gis rivers data/raw/rivers/hydrorivers/v1/HydroRIVERS_v10_as_shp.zip --bounds 71 34 72 35 --export reaches.gpkg --run river-window
```

The optional local export retains entire intersecting reaches. Inspect the archive layer and keep companion files. The full Asia layer is loaded for diagnostics and may require substantially more memory than its compressed size. The vector checks use normalized shapes for duplicate detection without rewriting input geometries. No corrections or silent repairs are made. Document any future correction with source ID, reason and before/after hashes.

## Database setup

A database administrator should provision an empty dedicated database and enable PostGIS there with `CREATE EXTENSION IF NOT EXISTS postgis;`. Use a separate migration role with permission to create the project schema. Use a restricted role for ordinary queries. Keep authentication in a secret manager or PostgreSQL password file. Use verified TLS for remote connections. Set DATABASE_URL in the invoking process to a SQLAlchemy URL of the form `postgresql+psycopg://HOST/DATABASE`. Never paste credentials in issue reports.

```text
python -m backend.app.database --initialize
python -m backend.app.database
```

The first command runs [001_initial.sql](../backend/app/database/001_initial.sql) once inside a transaction, then checks GeoAlchemy2 reflection. An existing flood schema causes failure. Never drop it to retry. The second command checks extension access and reflects tables without initializing. No default connection or automatic import exists.

Data sources own hashed dataset versions. Processing runs reference one input version and record code revision, parameters, state and QA. Administrative areas, flood reports, rainfall cells, elevation tile footprints and river reaches each reference a run. Geometry uses SRID 4326 and GiST indexes. Preserve source CRS and document transformations before loading. Events can retain year-only dates, no district link and no coordinates. Multi-input lineage, controlled imports and operational permissions still need live integration testing.

## Test evidence and remaining work

- Local Windows execution used Python 3.10.21, GeoPandas 1.1.4, Shapely 2.1.2, PyProj 3.7.1, Pyogrio 0.11.1, NumPy 2.2.6, Pandas 2.3.3 and Requests 2.34.2. PyPI was blocked. The runner appended the installed Anaconda site-packages directory for pytest 8.4.2 and SQLAlchemy 2.0.43, disabling plugin autoload. No shared environment was modified. This was not a clean installation test.
- pytest -q -rs via pytest.main ran **24 passed, 1 skipped**. Rasterio was absent. Tests covered HTTP mocks, integrity, schema contracts, SQLAlchemy URL parsing, GDAL metadata, transformations, event and rainfall QA, terrain and vector export. The tests did not execute GeoAlchemy2 reflection or SQL on a server. Node 24.16.0 ran `node --test tests/setup.test.cjs` with **2 passed, 0 failed**. Python compileall, local documentation links and download manifest key checks passed.
- Next verify a clean install, Rasterio and PostGIS on a configured host. Repeat small licensed intakes, cross-check hashes, inspect actual data and confirm coverage. Keep river and census joins provisional until supported by dated evidence. Establish reporting denominators before any frequency analysis. No Phase 3 work has begun.
