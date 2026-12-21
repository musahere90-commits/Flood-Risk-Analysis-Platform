# Environmental data command center

This personal portfolio uses the provisional 2019 Swat polygon. The inventory covers one demonstration month by default. The [readiness report](data-readiness-report.md) lists remaining input requirements. No command here starts modelling or uses PostgreSQL.

## First run on Windows

Use the existing GIS-enabled Python environment described in [Phase 2.3](phase-2-3.md). Check that the command prompt is in the project before running the commands below.

~~~powershell
# Run from the repository root (.) with your GIS Python environment active.
python -m gis data --help
python -m gis data status
python -m gis data missing
python -m gis data report
Get-Content -Encoding UTF8 docs/data-readiness-report.md
~~~

## Architecture

~~~mermaid
flowchart TD
    CLI[gis data] --> Intake[Provider transfer or manual intake]
    Intake --> QA[Archive and geospatial validation]
    QA -->|valid| Raw[Private originals and receipts]
    QA -->|failure| Hold[Stop and preserve evidence]
    Raw --> Inventory[Offline inventory and receipt verification]
    Boundary[Pinned Swat AOI] --> Inventory
    CLI --> Inventory
    Inventory --> Quality[Quality and time series]
    Quality --> Compatibility[Alignment and readiness]
    Compatibility --> Reports[JSON and Markdown]
~~~

The CLI in `gis/data.py` coordinates the existing [validation modules](geospatial-data-validation.md). The common records in `gis/quality.py` combine file identity, source evidence, observed spatial metadata, registration, quality checks and readiness. The boundary uses its existing manifest and SHA-256 pin as its registration record. It has no invented download receipt or retrieval date. Its scope is local provisional reference only.

## Acquire and register

Follow [manual acquisition](manual-data-acquisition.md) for exact raw destinations, full PowerShell prompts and in-place validation. Start with an original file in a private download folder. Keep ZIPs intact. For each original use its own unsigned link and actual download time. Never place test fixtures in raw storage. Use a separate private root for revisions.

| Product | Selection and source | Access |
|---|---|---|
| CHIRPS | [CHC v3](https://www.chc.ucsb.edu/data/chirps3), [global monthly TIFFs](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/) | Credit CHC under CC BY 4.0. Confirm final publication separately. |
| SRTM | [NASA SRTMGL1.003 elevation](https://data.nasa.gov/dataset/nasa-shuttle-radar-topography-mission-global-1-arc-second-v003-e47e1) | Choose N34E072 and N35E072 HGT ZIPs. Use Earthdata Login when needed. Cite NASA JPL and check release notices. |
| HydroRIVERS | [Asia v1 Shapefile](https://www.hydrosheds.org/products/hydrorivers) | Review [HydroSHEDS terms](https://data.hydrosheds.org/file/technical-documentation/HydroSHEDS_TechDoc_v1_4.pdf) and Exhibit B. Credit HydroSHEDS and Lehner & Grill. Keep originals and extracts private. |

Product commands inspect local storage by default. Only add `--fetch` when authorized. CHIRPS stops at a conflict or failure. Use the missing-month list to select the next contiguous interval. For Earthdata, configure EARTHDATA_TOKEN privately in the process environment or use the manual workflow. Never paste a credential into the URL. The direct downloader declines redirects. Use the browser for interactive login.

~~~powershell
python -m gis data chirps --start 2022-08 --end 2022-08 --fetch
$south = Read-Host 'Unsigned Earthdata N34E072 original link'
$north = Read-Host 'Unsigned Earthdata N35E072 original link'
python -m gis data srtm --fetch --source $south --source $north
# Only after accepting the HydroSHEDS license
python -m gis data rivers --fetch --accept-terms
~~~

The development tile N34E071 remains accessible through `python -m gis.inventory --aoi development-window register srtm` with the manual file, source and timestamp arguments. It does not fill a Swat gap.

## CLI reference

Prefix each action with `python -m gis data`. Use `--root` for private environmental originals and `--boundary-root` for the directory containing the pinned boundaries folder. Both default to data/raw unless FLOOD_RAW selects an environmental root.

| Action | Behavior |
|---|---|
| status | Product availability, boundary quality and input readiness |
| missing | Absent required paths |
| validate | Reopen files, validate receipts, hashes and spatial evidence |
| verify-checksums | Full verification including the boundary pin and environmental receipts |
| chirps --start 2000-01 --end 2022-12 | Inspect 276 requested months without downloading |
| srtm | Required tiles, duplicates, footprint gaps and post counts |
| rivers | Rights, archive and reach evidence |
| quality | Print dataset check results |
| readiness | Print the input decision and blockers |
| compatibility | Print spatial and temporal alignment evidence |
| inventory or report | Publish all five report pairs from one scan |

Exit 0 means the inspection or publication succeeded. Exit 1 indicates failed validation, an unavailable requested product or failed readiness gate. Exit 2 indicates a configuration, access or execution problem. A successful inventory can document missing inputs. Check the readiness result separately.

## Evidence and quality

DISCOVERED identifies a candidate. DOWNLOADING tracks a transfer. ACQUIRED indicates local bytes. VALIDATING checks the file. VALID requires successful product checks. REGISTERED requires the published receipt, rechecked during inventory. READY_FOR_ANALYSIS requires the applicable checks and no outstanding blockers. It describes input suitability for the request only.

NOT_AVAILABLE means no original. DOWNLOAD_FAILED ends an unsuccessful transfer. INCOMPLETE marks missing registration or partial availability. INVALID indicates incompatible or damaged evidence. UNVERIFIED indicates insufficient evidence or decoder support. LICENSE_REVIEW_REQUIRED blocks river acquisition until explicit acceptance.

PASS requires measured checks. WARNING indicates a qualification such as the provisional boundary or demonstration scope. FAIL flags invalid evidence or failed required checks. NOT_ASSESSED means critical evidence is unavailable. Missing measurements stay unknown. Provider declarations and local SHA-256 baselines cannot independently authenticate a publisher.

- Rainfall completeness is 100 times eligible months divided by expected calendar months. Acquired counts local originals other than known synthetic fixtures, including unverified files. Gaps include failed and missing months. No interpolation occurs. A single month always blocks historical readiness. A longer complete interval still requires scientific justification. Rainfall NoData uses native cell centres inside the AOI via Rasterio or bounded GDAL XYZ windows.
- Elevation footprint uses the geodesic area of the union clipped to Swat. The missing footprint is its complement. Post percentages use unique one arc-second sample centres. NoData is the complement of valid posts only when every required tile validates. A partial tile set cannot establish whole-AOI void rates.
- Rivers require valid lines, unique identifiers, accepted terms and at least one intersecting reach for local analysis. The vector evidence reports feature and unique-ID counts, including intersecting IDs. A zero intersection count from a valid file is distinct from absent data.
- Compatibility is UNVERIFIED for missing or unverified sources, INCOMPATIBLE for CRS, overlap or interval failures, COMPATIBLE_WITH_PREPROCESSING for differing grids or further processing needs, and COMPATIBLE when checks align. The 2000 mission epoch, provisional 2019 geometry and static network do not provide monthly historical observations. Preserve native 0.05-degree rainfall support. Summarize terrain and river features on justified analysis units without inventing fine rainfall detail.

## Outputs and recovery

Each pair uses `reports/data-<name>/<name>.json` and `docs/data-<name>-report.md`. See [inventory](data-inventory-report.md), [rainfall](data-rainfall-report.md), [quality](data-quality-report.md), [compatibility](data-compatibility-report.md) and [readiness](data-readiness-report.md). Publication checks existing generated pairs first and replaces each file atomically. The set is not a single filesystem transaction. Preserve conflicting edits and compare the pair before retrying. Use the same dates across commands.

~~~powershell
$env:FLOOD_CONNECT_TIMEOUT = '8'
$env:FLOOD_READ_TIMEOUT = '45'
$env:FLOOD_ATTEMPTS = '1'
python -m gis data report --start 2022-08 --end 2022-08
python -m gis data verify-checksums
python -m gis data readiness
~~~

Timeouts are in seconds up to 300. Attempts range from 1 to 5 per HTTP stage and default to 3. Byte ceilings live in data/datasets.json. Resume within a call requires a strong unchanged ETag and matching range. Recognized network policy denials stop immediately. On WinError 10013 use manual intake from an authorized connection. On a checksum conflict keep the original unchanged. On missing decoder support use the GIS environment with Rasterio or GDAL gdalinfo and gdal_translate. Pyogrio is required for river checks. Current local transfer evidence is recorded in [the download manifest](../data/download-manifest.json).
