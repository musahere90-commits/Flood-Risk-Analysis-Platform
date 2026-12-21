# Phase 2.9 genuine-data verification

**IMPLEMENTATION COMPLETE — GENUINE DATA VERIFICATION PENDING**

This describes the local working tree based on 9c334f4c13181153c107ca2fb5796301a2f57b40. The application runs. The environmental analysis is blocked.

## Acquisition and registration

A recursive search of the project and the user's Downloads found none of the four originals or other CHIRPS v3 monthly TIFFs. Each row is NOT_AVAILABLE, unregistered, quality NOT_ASSESSED and ineligible. Each original's size, digest, retrieval time and measured coverage are unknown. No new receipt was written.

| Original relative to data/raw | Provider and retrieval state |
|---|---|
| rainfall/chirps/v3/chirps-v3.0.2022.08.tif | [CHC CHIRPS v3](https://www.chc.ucsb.edu/data/chirps3) · [August original](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/chirps-v3.0.2022.08.tif) · transfer failed |
| dem/srtm/003/N34E072.SRTMGL1.hgt.zip | [NASA SRTMGL1.003](https://search.earthdata.nasa.gov/search?q=SRTMGL1.003) · authenticated retrieval pending |
| dem/srtm/003/N35E072.SRTMGL1.hgt.zip | [NASA SRTMGL1.003](https://search.earthdata.nasa.gov/search?q=SRTMGL1.003) · authenticated retrieval pending |
| rivers/hydrorivers/v1/HydroRIVERS_v10_as_shp.zip | [HydroRIVERS Asia](https://www.hydrosheds.org/products/hydrorivers) · LICENSE_REVIEW_REQUIRED |

One HTTPS attempt with FLOOD_ATTEMPTS=1 and python -m gis data chirps --fetch --start 2022-08 --end 2022-08 exited 1. The client reported DOWNLOAD_FAILED (HEAD failed: ConnectionError [WinError 10013]). No retry or bulk request followed. No Earthdata token was configured for the acquisition path. No NASA or HydroRIVERS transfer was attempted. No terms were accepted.

## Validation and spatial evidence

- PASS for the local checksum of data/raw/boundaries/geoBoundaries-PAK-ADM2.geojson, 1,083,242 bytes, SHA-256 fb910d85daf6eef60cc67fb32a1a568174067dcf6cc5654629c8a06b7328bbb0. Quality WARNING applies to the provisional 2019 Swat polygon, feature 23200576B1823729187559. Bounds in geographic degrees are approximately 72.11026, 34.53657, 72.82688, 35.85032. Area is approximately 5,023.36 km².
- Overall verify-checksums exited 1 for missing originals. No environmental digest comparison was possible. The failed transfer supplies no evidence of file corruption.
- CHIRPS has 0 of 1 requested months (0% temporal completeness). Spatial coverage, native grid, units, valid cells and NoData are UNVERIFIED. No monthly raster, summary, season, annual total or anomaly was produced. Monthly accumulation cannot resolve storm intensity.
- The two configured SRTM tiles have COMPLETE nominal coverage. Actual footprint, shared posts, valid elevation coverage and NoData percentages remain unknown. No mosaic, slope, aspect or terrain categories were produced.
- River geometry, attributes, unique reaches, clipping, lengths, density, proximity and network completeness remain UNVERIFIED. Clipping would exclude reaches outside Swat and truncate crossings.
- Cross-source compatibility is UNVERIFIED. Analysis validation returned BLOCKED. Confirm CRS, intersection, alignment, resolution, dates, masks and actual support before combining valid rainfall with co-projected terrain and river distances. No AOI-month features were created.

## Jobs, product integrity and scientific eligibility

The existing report directories under reports/analysis are swat-2-4, swat-2-5, swat-2-6, swat-2-6-24 and swat-2-6-25. Each job uses report.json, report.md and checksums.sha256. The [workflow report](../reports/analysis/swat-2-6/report.json) is 18,343 bytes, SHA-256 15f3530e8138859f565b7662b6b5b02349e0e97749bbe48912d0485ff5ceafdc. Its integrity verified, analysis was PARTIALLY_COMPLETE and workflow result was INCOMPLETE. No new production job or environmental product qualified.

The provisional MCDA assigns 0.25 each to rainfall, elevation, slope and river distance. All four are unavailable. Minimum coverage 0.8 cannot be checked. Scoring and sensitivity (perturbation 0.2) were withheld. Susceptibility does not estimate flood probability. Hazard, exposure and vulnerability remain unavailable. Risk assessment is blocked. The eight citations in data/interim/kp-citations-v2.csv (2,090 bytes, SHA-256 f18ee7d43ddec92ddbe0f5b16b6f66df39681923cfb68f278aa53f4b7d402173) have zero verified coordinates and may overlap. Independent geolocated labels are needed for accuracy evaluation.

## Live checks

Under http://127.0.0.1:8000/api/v1 the products list was empty (200). Environment layers and readiness returned 200 with eight DATA_UNAVAILABLE layers, operational infrastructure and blocked analysis and assessment. The swat-2-6-24.elevation detail, metadata, verify and preview routes returned 404 UNKNOWN_PRODUCT. Invalid identifiers and encoded traversal returned 404, an unsupported preview query returned 422 INVALID_QUERY and tiles returned 404 TILES_UNSUPPORTED. Oversize and integrity failure paths were exercised in isolation. Genuine metadata, output checksums and previews still need verification.

WebView2 at widths 1280, 820 and 390 rendered eight disabled environmental controls and no selectable products. Dataset, analysis and assessment pages showed “No verified spatial products”. No horizontal document overflow was measured. Genuine layer selection, opacity, units, legend, clipping, pixel values, transparent NoData and feature positions still need comparison with source products.

## Reproduce and unblock

1. Save the untouched August TIFF from the link above in Downloads. Record its actual retrieval time with timezone. For a calendar-year 2022 descriptive total use [monthly originals](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/) for 2022-01 through 2022-12 inclusive. Register each separately. Require all twelve months and configure a separate justified historical baseline before anomalies.
2. Sign into Earthdata Search personally, select SRTMGL1 version 003, filter granules by N34E072 and N35E072 and save the original HGT ZIPs. Review the HydroRIVERS product terms and [technical documentation](https://data.hydrosheds.org/file/technical-documentation/HydroSHEDS_TechDoc_v1_4.pdf). Only after personal acceptance download the Asia shapefile ZIP. Keep archives intact.
3. Use the [PowerShell registration helper and provider URLs](phase-2-9.md#acquire-and-register-provider-originals) for the ZIPs. Keep credentials and signed links out of receipts. Exact validated intake replays reuse the existing receipt. Conflicting provenance or bytes must be investigated. Never overwrite an original to resolve a conflict.

~~~powershell
# Run from the repository root (.) with your GIS Python environment active.
$name = 'chirps-v3.0.2022.08.tif'
$when = Read-Host 'Actual retrieval timestamp in ISO 8601 with timezone'
python -m gis data register chirps --file "$HOME\Downloads\$name" --source "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/$name" --retrieved $when
if ($LASTEXITCODE -ne 0) { throw 'Inspect intake failure' }
python -m gis data chirps --start 2022-08 --end 2022-08
python -m gis data verify-checksums
python -m gis data quality
python -m gis data compatibility
python -m gis data srtm
python -m gis data rivers
~~~

After August passes its own checks, use a fresh job. Other missing sources will continue to block combined readiness.

~~~powershell
$id = 'rain-' + [guid]::NewGuid().ToString('N')
python -m gis analysis rainfall --job $id --start 2022-08 --end 2022-08
if ($LASTEXITCODE -ne 0) { throw 'Check rainfall stage' }
python -m gis analysis verify --job $id
if ($LASTEXITCODE -ne 0) { throw 'Check job integrity' }
$api = 'http://127.0.0.1:8000/api/v1'
Invoke-RestMethod "$api/products/$id.rainfall.2022-08/verify"
Invoke-RestMethod "$api/products/$id.rainfall.2022-08/preview"
~~~

Run the [combined workflow](phase-2-9.md) with a new job after all registrations pass. Verify every product and compare FloodScope with the native cells, raster bounds, masks and clipped river geometry. Check source-job integrity and assessment readiness before screening.

## Regression evidence

The historical run used Python 3.10.21 with GDAL 3.11.4 command-line tools and existing base test packages via a process-only PYTHONPATH. Python Rasterio and osgeo were unavailable. Node was 24.16.0.

~~~powershell
python -m pytest -q -rs
node --test tests/setup.test.cjs tests/frontend.test.mjs
~~~

Python passed 312, failed 0 and skipped 18 (15 genuine-data prerequisites, one Rasterio and two database checks). Node passed 26, failed 0 and skipped 0. The three new genuine stage tests publish only to temporary directories and skipped here. Synthetic tests provide software evidence only.
