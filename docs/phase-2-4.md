# Phase 2.4 | Geospatial flood analysis engine

This portfolio project measures geographic conditions and summarizes published flood observations. It does not assign flood risk, estimate losses, make forecasts or train a model. The initial Swat boundary is a **provisional 2019** geoBoundaries district. It is unsuitable for assuming current administrative geography.

## What ran locally

The [Swat job](../reports/analysis/swat-2-4/report.md) processed the available private citation inventory. Eight observations cite five publications. Four mention Swat. Two Swat accounts on 15 August 2025 may overlap. None of the eight has documented coordinates or a population figure. The job produced no environmental statistics, environmental rasters, river layer or combined feature rows. Its [JSON record](../reports/analysis/swat-2-4/report.json) includes the feature schema and the exact missing inputs.

## Workflow

~~~mermaid
flowchart TD
    A[Configured AOI and pinned reference] --> B[Phase 2.3.5 inventory and quality]
    B --> C[Registered monthly rasters]
    B --> D[Registered elevation tiles]
    B --> E[Licensed registered river archive]
    F[Checked citation inventory] --> G[Historical evidence]
    C --> H[Native cell statistics]
    D --> I[Local terrain grid]
    E --> J[Clipped reaches and distance grid]
    H --> K[AOI and month summaries]
    I --> K
    J --> K
    G --> K
    K --> L[Named job and checksum reports]
    B -->|missing requirements| M[Block dependent outputs]
    M --> L
~~~

The CLI delegates to `gis/analysis/pipeline.py`. It uses the configured AOI, existing inventory, registration checks and compatibility policy. The processing context records input paths relative to raw storage, hashes, receipt evidence, AOI identity, source and target CRS, parameters, software versions and UTC timestamps. The job record contains stage outcomes, elapsed seconds, statistics, coverage, warnings, errors and output hashes. Processing time excludes initial inventory and publication.

## PowerShell quick start

Use an existing Python 3.10 GIS environment with the project packages and GDAL command line tools. Confirm that Python and GDAL refer to that environment. The engine works without Rasterio or osgeo Python bindings.

~~~powershell
# Run from the repository root (.) with your GIS Python environment active.
python --version
gdalinfo --version
Get-Command gdal_translate,gdalbuildvrt,gdalwarp
python -m gis analysis --help
python -m gis analysis status
python -m gis analysis validate
python -m gis analysis verify --job swat-2-4
~~~

The reference job is locally verifiable only where private inputs and outputs are present. A fresh clone does not include those files. Use the [acquisition guide](manual-data-acquisition.md) and [management CLI](data-management.md) to register originals before attempting genuine analysis.

| Required input | Evidence |
|---|---|
| geoBoundaries PAK ADM2 | Pinned original in data/raw/boundaries, Swat feature selected by ID |
| CHIRPS v3 global monthly | One validated original TIFF and adjacent receipt for each requested month |
| NASA SRTMGL1.003 | N34E072 and N35E072 original HGT ZIPs for Swat with receipts |
| HydroRIVERS Asia v1 | Original Shapefile ZIP, license acknowledgement and full registration |
| Historical evidence | Local data/interim/kp-citations-v2.csv and matching JSON sidecar |

Use the provider links, attribution and restrictions in the [source register](data-source-register.md). Keep original files, extracted reaches and derived local products private. Preserve genuine retrieval times and URLs. Checksums detect change relative to supplied evidence but cannot prove that a provider published a particular file.

## Run a stage or the full workflow

~~~powershell
python -m gis analysis rainfall --start 2022-01 --end 2022-12
python -m gis analysis terrain --aoi swat
python -m gis analysis rivers --aoi swat
python -m gis analysis historical
python -m gis analysis features --start 2020-01 --end 2022-12
python -m gis analysis report --aoi swat
$job = 'swat-' + [guid]::NewGuid().ToString('N')
python -m gis analysis run --job $job --aoi swat --start 2022-08 --end 2022-08
python -m gis analysis verify --job $job
Get-Content -Raw -Encoding UTF8 "reports/analysis/$job/report.md"
~~~

Use `status` to inspect without writing. `validate` also returns a nonzero exit when prerequisites fail. Individual processors inspect the common inventory but require only their relevant inputs. `features` runs dependencies first. Both `report` and `run` execute eligible stages and publish a fresh report. Missing dependencies never trigger automatic downloads. The default interval is August 2022 only. It can demonstrate monthly processing and cannot establish historical coverage.

- Exit 0 means the requested operation completed. Verification checks recorded hashes and report consistency. A verified partial job remains partial.
- Exit 1 indicates unavailable inputs, blocked dependencies or a partially complete job.
- Exit 2 indicates invalid settings, unavailable processing tools, failed processing or an output conflict.
- Historical observations may be available even when the environmental data are absent. The engine retains successful independent stages. A failed stage produces an error instead of a valid analytical output.

## Configure calculations

Copy the following example into a new local settings file outside the repository, such as `$HOME\swat-analysis.json`. These are illustrative descriptive bins, without calibration to floods.

~~~json
{
  "terrain_m": 30,
  "river_m": 250,
  "max_distance_m": 10000,
  "elevation_breaks": [500, 1500, 3000],
  "slope_breaks": [5, 15, 30],
  "distance_breaks": [250, 500, 1000, 2500],
  "seasons": {"Jun-Sep": [6, 7, 8, 9], "Dec-Feb": [12, 1, 2]},
  "baseline": ["2000-01", "2019-12"],
  "minimum_years": 10
}
~~~

~~~powershell
python -m gis analysis rainfall --settings "$HOME\swat-analysis.json" --start 2000-01 --end 2022-12
~~~

The default baseline is absent and the default minimum is three same-month observations. The example above requires ten. The baseline must lie inside the requested interval. The default season is June through September. A cross-year season is assigned to its start year. Use distinct calendar months ordered from the starting month. Class breaks are ascending. Class 1 falls below the first break, and values equal to a break enter the higher class.

## Methods and spatial support

### Reference geometry

`data/areas-of-interest.json` supplies the geometry selection. The existing alignment checks require valid WGS84 geometry and verify district source bytes. `--aoi development-window` uses a separate bbox and its own tile N34E071. Its outputs do not qualify for the Swat combined readiness gate. A local UTM zone is selected from the AOI extent and checked against its area of use. Swat resolves to EPSG:32643. Cross-zone, polar and equator-spanning areas require a reviewed projection and are rejected by this implementation. AOI transformations use PyProj with longitude first. Polygon holes and exterior boundaries participate in native cell-centre masks.

### Rainfall

Only verified original CHIRPS files are eligible. Native 0.05-degree cell centres intersecting the AOI are sampled without resampling. The mean is an unweighted cell mean, not a geodesic area-weighted mean. Monthly output includes valid and missing counts, missing percentage, extrema, mean, median, population standard deviation and the sum of pixel depths. The pixel sum has no basin-volume interpretation.

Annual and seasonal statistics use monthly AOI means with complete native masks. Partial pixel coverage is reported in monthly statistics and excluded from complete period totals. The full calendar year or named season supplies the denominator even when the requested interval covers only part. COMPLETE produces total_mm, PARTIAL produces partial_mm and a missing-month list, and INELIGIBLE produces no accumulation. All period variability uses population standard deviation. No interpolation is performed.

Anomaly in mm equals the observed mean minus the matching calendar month's baseline mean. Every expected matching month must qualify and the configured minimum must be met. Percentage anomaly divides by a nonzero baseline mean and multiplies by 100. An observation inside the baseline contributes to that reference. Unavailable anomalies stay empty. This is not a climate trend analysis.

### Elevation and derivatives

The inventory validates ZIP CRC, one signed big-endian 3601 by 3601 HGT member, tile identity, height values, nodata and georeferencing. Nominal coverage, decoded footprint and native valid posts are separate evidence. A GDAL virtual mosaic aligns coincident posts once. Inputs use sorted filenames and later valid source pixels take precedence at overlaps. Missing elevation is carried through the mosaic. A single nearest-neighbour warp places observed heights on a local projected grid with a default step of 30 metres. The derived grid is different from the original one arc-second grid.

Elevation summary values describe the masked projected cells. Slope uses central differences in metres and arctangent of gradient magnitude, expressed in degrees. Aspect is the downslope azimuth clockwise from projected grid north. Require all nine cells in the surrounding 3 by 3 support. Outer edges, voids and exterior cells do not contribute slopes across gaps. Flat aspect is undefined. Circular means use sine and cosine sums and remain absent for indeterminate directions. The resultant length describes directional concentration. Derived GeoTIFFs use -9999 outside support. Elevation and slope categories are computed directly from continuous outputs. No categorical interpolation occurs.

### HydroRIVERS

The existing archive validator checks sidecars, geometry, CRS, numeric attributes and duplicate reach IDs and geometries in batches. Duplicates fail validation instead of being silently discarded. The engine filters candidates by bounds, intersects them with the exact AOI in the source CRS, retains positive-length line pieces and projects them for measurement. A point-only contact counts as an intersection but contributes no length. Original attributes remain alongside clip_km. Split reaches can create multiple segments with one source ID. Order summaries count distinct IDs and sum clipped lengths. Density is kilometres of clipped network divided by geodesic AOI area in square kilometres.

A spatial index queries exact Euclidean distances from projected grid centres to the clipped network. The default 250 m spacing is sampling support. It does not describe source positional accuracy. Cells outside the AOI or beyond the configured cutoff are NoData. Reported means use cells inside the cutoff. Excluding reaches outside the AOI can increase edge distances. Proximity bands are descriptive only.

### Historical evidence

The shared citation review checks the CSV digest, HTTPS references, district names, dates, duplicate identifiers, chronology and numeric ranges. Analysis retains unknown dates or districts with explicit missing evidence. Existing ingestion remains strict. Location categories separate documented coordinates, named localities, district-only reports and unknown locations. Coordinates require a declared WGS84 CRS in the sidecar. Reported points outside the area stay outside. Locations are never geocoded or replaced with centroids.

The processor flags inconsistent publication metadata and same-district same-date overlap candidates. It preserves original source references, limitations and confidence. Observation counts describe citations across KP. A district mention alone does not establish a point inside the provisional polygon. Unknown affected population remains missing. The source inventory does not contain independently verified storm identifiers.

### Feature table

The analytical unit is one configured AOI and calendar month. Native rainfall means, eligible annual and seasonal totals, maximum observed monthly rainfall and qualified anomalies join terrain and river summaries through the same AOI identity. The static summaries are repeated as contextual attributes. The table carries circular aspect, modal terrain and proximity classes, coverage, density, provenance IDs and optional missing indicators. Ties select the lowest numeric class. District citation counts and confidence are inventory-wide context, never monthly flood labels.

Combined output requires existing readiness checks, a multi-month gap-free interval, valid masks, consistent metric CRS, valid statistics, unique keys and complete environmental inputs. Unsupported optional attributes remain null. An unavailable combined operation returns its schema in the job report. No fake table is written. Temporal adequacy for future scientific analysis requires a separate review.

## Files, safety and testing

Each new job reserves its own directory. Existing names are refused. The JSON report includes all stage statistics and the SHA-256 of every published analytical artifact.

~~~text
data/processed/analysis/<job>/
  rainfall/    monthly.csv, annual.csv, seasonal.csv when applicable, anomalies.csv
  terrain/     elevation.tif, slope.tif, aspect.tif, elevation_class.tif, slope_class.tif, elevation.csv, slope.csv
  rivers/      reaches.gpkg, lengths.csv, orders.csv, distance.tif, zone.tif
  historical/  observations.csv, documented.gpkg only for supported coordinates
  features/    aoi-month.csv
reports/analysis/<job>/
  report.json, report.md, checksums.sha256
~~~

Original bytes are checked again before publication. Private per-stage scratch folders and exclusive hard links protect existing products. Both output trees must support hard links on the same volume. Publication is atomic per file. A crash can leave an incomplete reserved job without a complete checksum marker. Preserve it and run a new ID. Verification detects changed published files or participating inputs against the job record. It does not authenticate a publisher or certify the results as forecasts.

Raster work uses bounded stripes, 64 MB GDAL cache settings and disk-backed grids and median selection. A grid above 50 million cells or 25,000 cells per side is rejected. GDAL subprocesses have timeouts. Large runs require adequate local scratch space. Vector validation batches the Asia layer but retains ID and geometry hashes plus selected local reaches. Inventory validation, later extraction and final checksums can read sources multiple times. No production-scale performance measurements have been established.

~~~powershell
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:FLOOD_TEST_WRITE -ErrorAction SilentlyContinue
python -m pytest -q -rs tests/test_analysis.py
python -m pytest -q -rs
node --test tests/setup.test.cjs
~~~

These environment commands affect only the current PowerShell process. Tests use temporary synthetic fixtures, including the GDAL path. Optional genuine tests use registered August and September 2022 rainfall, the configured Swat tiles, licensed rivers and private citations. Adjust the analysis interval for actual research. Compare runs via `gis.analysis.jobs.normalized` for analytical content. Timestamps, job IDs, durations, per-run output paths and binary file hashes are excluded from that comparison. Verify each job separately for byte integrity.

Remaining work includes obtaining and registering genuine provider inputs, checking real-world NoData and intersections, confirming the chosen rainfall history and verifying the complete workflow on those originals. Risk classes, forecasting, machine learning, APIs and dashboards are outside this phase.
