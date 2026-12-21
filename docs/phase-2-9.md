# Phase 2.9 · Verified environmental products

FloodScope uses the Phase 2.3 inventory, Phase 2.4 analytical stages, Phase 2.5 screening and Phase 2.6 checksum-linked jobs. Tornado exposes a read-only view of eligible Swat products. Existing reports remain unchanged. For the new product metadata and rainfall cell files, use fresh jobs after intake.

## Recorded state

The local demonstration period is August 2022. A single bounded provider request returned **DOWNLOAD_FAILED (HEAD failed: ConnectionError [WinError 10013]), check access or use manual intake**. No additional attempts were made. Earthdata authentication was unavailable and HydroRIVERS acceptance was not supplied.

All four originals and their receipts were absent. Valid months were 0 of 1. Actual valid elevation coverage, rainfall spatial coverage and river counts are unknown. No environmental outputs or susceptibility map were generated. The provisional 2019 Swat polygon and reviewed historical citation records remain available. None of the eight citations has verified coordinates. The five existing job reports are separate from the spatial product catalog.

Pinned geoBoundaries GeoJSON SHA-256

~~~text
fb910d85daf6eef60cc67fb32a1a568174067dcf6cc5654629c8a06b7328bbb0
~~~

## Start the local application

Use the existing GIS environment with Tornado, GDAL command-line utilities, Pyogrio, GeoPandas, Shapely, PyProj and NumPy.

~~~powershell
# Run from the repository root (.) with your GIS Python environment active.
python -m gis.api.app --host 127.0.0.1 --port 8000
~~~

Open [Geospatial Map](http://127.0.0.1:8000/#map) or [Dataset Center](http://127.0.0.1:8000/#datasets). No second frontend server is required. Keep API and data local. Avoid concurrent file changes during processing or verification. Stop the server with Ctrl+C before intake. See [local security and server configuration](phase-2-7.md).

## Acquire and register provider originals

Save untouched files under Downloads. Record each actual retrieval time in ISO 8601 with timezone and retain the permanent unsigned source URL. If the provider supplies a checksum, compare it and pass it through --sha256. Never paste passwords, tokens or signed links into registration commands.

| Product and credit | Expected destination under data/raw |
|---|---|
| [UCSB CHC CHIRPS v3](https://www.chc.ucsb.edu/data/chirps3), [August TIFF](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/chirps-v3.0.2022.08.tif), CC BY 4.0 attribution | rainfall/chirps/v3/chirps-v3.0.2022.08.tif |
| [NASA JPL SRTMGL1.003](https://data.nasa.gov/dataset/nasa-shuttle-radar-topography-mission-global-1-arc-second-v003-e47e1), [Earthdata Search](https://search.earthdata.nasa.gov/search?q=SRTMGL1.003), sign in and respect granule notices | dem/srtm/003/N34E072.SRTMGL1.hgt.zip and dem/srtm/003/N35E072.SRTMGL1.hgt.zip |
| [HydroRIVERS](https://www.hydrosheds.org/products/hydrorivers), Asia Shapefile, credit HydroSHEDS and Lehner & Grill | rivers/hydrorivers/v1/HydroRIVERS_v10_as_shp.zip |

Read the [HydroSHEDS agreement](https://data.hydrosheds.org/file/technical-documentation/HydroSHEDS_TechDoc_v1_4.pdf) before downloading. Only proceed with the river archive if you personally accept the applicable terms. Keep derivatives private unless separately authorized. N34E071 belongs to the development window.

Run the following from the project root in the activated environment. The commands assume the default Downloads folder. Use each actual matching provider URL. The registry rejects unrelated sources or renamed products.

~~~powershell
function Register-FloodOriginal($Kind, $Name, $Source) {
    $file = Join-Path "$HOME\Downloads" $Name
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing $Name" }
    Get-FileHash -LiteralPath $file -Algorithm SHA256
    $when = Read-Host "Actual retrieval timestamp with timezone for $Name"
    $pin = Read-Host 'Trusted provider SHA-256 if supplied, otherwise leave blank'
    $extra = @()
    if ($pin) { $extra += @('--sha256',$pin) }
    if ($Kind -eq 'rivers') {
        if ((Read-Host 'Type ACCEPT only if you reviewed and accepted HydroSHEDS terms') -cne 'ACCEPT') {
            throw 'Terms not accepted'
        }
        $extra += '--accept-terms'
    }
    python -m gis data register $Kind --file $file --source $Source --retrieved $when @extra
    if ($LASTEXITCODE -ne 0) { throw "Registration failed for $Name" }
}

$rain = 'chirps-v3.0.2022.08.tif'
Register-FloodOriginal chirps $rain "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/$rain"

foreach ($tile in 'N34E072','N35E072') {
    $granule = "$tile.SRTMGL1.hgt"
    $url = "https://data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/SRTMGL1.003/$granule/$granule.zip"
    Register-FloodOriginal srtm "$granule.zip" $url
}

# Only after personal acceptance and download
$river = 'HydroRIVERS_v10_as_shp.zip'
Register-FloodOriginal rivers $river "https://data.hydrosheds.org/file/HydroRIVERS/$river"
~~~

Repeat the rainfall block for each month of a justified study interval. For permitted automated acquisition after a network policy change, the existing command is

~~~powershell
$env:FLOOD_ATTEMPTS='1'
python -m gis data chirps --fetch --start 2022-08 --end 2022-08
~~~

Use manual intake after WinError 10013. Do not disable network protections. See [Phase 2.6](phase-2-6.md) for additional commands.

## Verification and generation

The existing inventory distinguishes discovery, acquisition, registration, validation and readiness. It checks the source file, metadata, timestamps, SHA-256, receipt, version, CRS, resolution, bounds, NoData and AOI overlap. Registration is an assertion of origin backed by local checks. A local digest alone cannot authenticate an external publisher.

~~~powershell
python -m gis data verify-checksums
python -m gis data validate
python -m gis data quality
python -m gis data compatibility
python -m gis data srtm
python -m gis data rivers
$start = Read-Host 'First justified month YYYY-MM'
$end = Read-Host 'Last justified month YYYY-MM'
python -m gis data chirps --start $start --end $end
python -m gis analysis validate --start $start --end $end
if ($LASTEXITCODE -eq 0) {
    $id = 'swat-' + [guid]::NewGuid().ToString('N')
    python -m gis analysis run --job $id --start $start --end $end
    if ($LASTEXITCODE -eq 0) {
        python -m gis analysis verify --job $id
        if ($LASTEXITCODE -ne 0) { throw 'Analysis verification failed' }
        python -m gis assessment readiness --source-job $id --month $end
        if ($LASTEXITCODE -eq 0) {
            python -m gis assessment run --source-job $id --job "$id-screen" --month $end
        }
    }
}
~~~

The above path requires combined eligibility. Individual stages remain available after their own sources are validated. For example, use the following after registering the August GeoTIFF for a demonstration.

~~~powershell
$id = 'rain-' + [guid]::NewGuid().ToString('N')
python -m gis analysis rainfall --job $id --start 2022-08 --end 2022-08
python -m gis analysis verify --job $id
~~~

A missing stage yields unavailable evidence. A full rainfall year needs all twelve spatially complete months. The stage keeps partial totals separately. Set an explicit baseline and minimum years per [analysis settings](phase-2-4.md) before computing anomalies. Monthly accumulation cannot resolve storm intensity. Static DEM and rivers have no implied rainfall acquisition date.

## Spatial product contract

The final checksum marker is installed by an exclusive hard link after staging, publishing and hashing. No new registry database is needed. The catalog derives job.layer identifiers (job.rainfall.YYYY-MM for monthly grids) from committed reports. The product check includes matching AOI, complete stage, successful original registration, current input and receipt digests, output checksums and preview validation. Screened indices additionally require verified analysis linkage, complete features, coverage and all active indicators. An incomplete overall job can expose a separately completed stage. A partial stage cannot qualify. Pre-2.9 reports may lack the richer provenance and should be regenerated under a new ID.

| Layer | Private artifact and interpretation |
|---|---|
| rainfall | rainfall/YYYY-MM.json, masked valid 0.05° cell centres and monthly depth in mm. Missing centres are omitted. |
| elevation, slope, aspect | terrain/elevation.tif, slope.tif and aspect.tif. Metric AOI grid from signed big-endian HGT. Metres, degrees and clockwise degrees respectively. Flat aspect and unsupported gradients are undefined. |
| rivers | rivers/reaches.gpkg, clipped segments simplified for display only. Network length and density use the original clipped projection. Clipping omits nearby outside reaches. |
| proximity | rivers/distance.tif, metres to clipped rivers within the configured cutoff. |
| historical | historical/documented.gpkg, only documented WGS84 points intersecting the selected district. District descriptions never create points. |
| susceptibility | index.tif, uncalibrated MCDA index. Inspect the report for sensitivity, required coverage and limitations. |

The display uses lon/lat SVG coordinates and an AOI clip. Raster previews sample at most 144 by 208 cells through GDAL nearest-neighbour reprojection. Preview ranges describe displayed samples. Inspect report statistics for full-grid measurements. Null pixels are transparent. NoData, values outside the proximity cutoff and missing geometries do not represent zero. Aspect uses a circular palette. Independently toggle products, choose a job or month and adjust opacity. The development window remains a geographic reference only.

Susceptibility describes physical conditions. Flood hazard needs evidence of frequency and intensity. Exposure requires assets or population. Vulnerability needs evidence of harm conditional on exposure. The project cannot establish complete risk or prediction accuracy from these layers. Overlapping district citations cannot validate pixel classifications.

## Read-only API

Under /api/v1, GET products and environment/layers expose verified candidates, individual layer status and withheld-product issues. GET environment/readiness accepts start and end. GET products/{id} and products/{id}/metadata return provenance, units, extent, generation time, parameters, support, coverage and checksum. Append /verify for integrity or /preview for bounded display geometry and metadata. Tile requests are unsupported and rejected. There is no raw-file path or URL parameter.

~~~powershell
$api = 'http://127.0.0.1:8000/api/v1'
$catalog = (Invoke-RestMethod "$api/environment/layers").data
$catalog.layers
$catalog.issues
foreach ($item in $catalog.products) {
    (Invoke-RestMethod "$api/products/$($item.id)/verify").data
    (Invoke-RestMethod "$api/products/$($item.id)/metadata").data
}
~~~

Limits include 600 catalog records, 20,000 source vector features, 32,000 displayed coordinates and a 1,000,000-byte serialized product data budget before the HTTP envelope. Missing, modified, unsupported or oversized products are withheld. Catalog verification rereads artifacts and may take time on large collections. This is a local preview service without a persistent tile cache. Do not use it as a public download service.

## Tests and remaining work

Run from the GIS environment with pytest available.

~~~powershell
python -m pytest -q -rs
node --test tests/setup.test.cjs tests/frontend.test.mjs
~~~

For a new checkout, use the [installation guide](INSTALLATION.md) to install pytest in the same environment as the GIS packages. Run the commands above from the repository root. The historical run below used a temporary import path override.

Recorded run: 311 Python passes, 15 skips and 26 Node passes with no failures. The local GIS interpreter required the already installed testing packages to be appended to its import path. The skipped tests require genuine sources, optional Rasterio or configured database access. Temporary synthetic fixtures exercised GDAL and vector preview handling. Browser verification confirmed unavailable states. Real provider-backed overlays, coverage, throughput and susceptibility remain unverified.
