# Phase 2.6 | Genuine environmental intake and verification

The existing [data command center](data-management.md) now links a checked Swat inventory, [analysis](phase-2-4.md) and [susceptibility screening](phase-2-5.md) in one offline workflow. It uses the provisional **2019** boundary. The [recorded run](../reports/analysis/swat-2-6/report.md) requested August 2022 as a demonstration. None of the four originals was available. Only the citation analysis completed. No raster, feature table or susceptibility score was inferred.

## Get the originals

Use a private download folder. Retain the original filename, direct unsigned HTTPS provider URL and actual download completion timestamp with timezone for every file. Save trusted SHA-256 values separately if supplied. Avoid signed links, session parameters and credentials. Keep archives intact.

| Original destination under data/raw | How to obtain it |
|---|---|
| rainfall/chirps/v3/chirps-v3.0.2022.08.tif | [CHC v3 monthly TIFF index](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/). The [August file](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/chirps-v3.0.2022.08.tif) is listed at 22.5 MiB. Credit [CHC](https://www.chc.ucsb.edu/data/chirps3) under CC BY 4.0. |
| dem/srtm/003/N34E072.SRTMGL1.hgt.zip | Select the [NASA elevation product](https://data.nasa.gov/dataset/nasa-shuttle-radar-topography-mission-global-1-arc-second-v003-e47e1) in [Earthdata Search](https://search.earthdata.nasa.gov/search?q=SRTMGL1.003). Choose original HGT ZIP, not NUM or NetCDF. Cite NASA JPL and review granule notices. |
| dem/srtm/003/N35E072.SRTMGL1.hgt.zip | Repeat for the northern tile. Retain each actual granule link. N34E071 covers the separate development window. |
| rivers/hydrorivers/v1/HydroRIVERS_v10_as_shp.zip | Review the [HydroSHEDS agreement and Exhibit B](https://data.hydrosheds.org/file/technical-documentation/HydroSHEDS_TechDoc_v1_4.pdf) **before downloading**. If you agree, choose Asia Shapefile at [HydroRIVERS](https://www.hydrosheds.org/products/hydrorivers). Credit HydroSHEDS and Lehner & Grill. Keep originals and local subsets private. |

The single local CHC attempt stopped at HEAD with ConnectionError [WinError 10013]. Use an authorized connection and manual download when a network policy blocks HTTP. The automatic path requires direct HTTPS HEAD and GET, bounded byte counts and a non-redirecting endpoint. NASA requires authorized access. Prefer interactive Earthdata Login. The existing alternative accepts EARTHDATA_TOKEN only from the private process environment for the protected host. Do not paste secrets into command arguments or share them. See [authentication and registration details](manual-data-acquisition.md).

## Register one file at a time

Use a PowerShell session with the existing GIS Python environment and GDAL tools. Use the repository defaults throughout this workflow. Repeat this block separately for each original, including each additional month. It invokes the existing full intake path.

~~~powershell
# Run from the repository root (.) with your GIS Python environment active.
$kind = Read-Host 'chirps, srtm or rivers'
$file = Read-Host 'Original local path without surrounding quotes'
$url = Read-Host 'Permanent unsigned HTTPS original URL'
$when = Read-Host 'Actual retrieval timestamp with UTC offset or Z'
$pin = Read-Host 'Optional trusted SHA-256 or leave blank'
$extra = @()
if ($pin) { $extra += @('--sha256',$pin) }
if ($kind -eq 'rivers') {
    if ((Read-Host 'Type ACCEPT only if you reviewed and accept HydroSHEDS terms') -ne 'ACCEPT') {
        throw 'HydroSHEDS terms not accepted'
    }
    $extra += '--accept-terms'
}
Get-FileHash -Algorithm SHA256 -LiteralPath $file
python -m gis data register $kind --file $file --source $url --retrieved $when @extra
if ($LASTEXITCODE -ne 0) { throw 'Registration failed. Keep the original and check its provenance.' }
~~~

When automatic access is available, the following command requests only unverified missing months. It skips eligible originals and refuses unresolved conflicts. The month range is inclusive.

~~~powershell
python -m gis data chirps --start 2022-08 --end 2022-08 --fetch
~~~

A completed inbox transfer is not a registration. Never edit a receipt or overwrite an original. The inventory distinguishes discovery, present bytes, registration, successful revalidation and readiness. Structural-only legacy receipts do not qualify. A local digest provides a change baseline and cannot independently authenticate a provider.

## Inspect and reproduce

~~~powershell
python -m gis data status
python -m gis data missing
python -m gis data validate
python -m gis data verify-checksums
python -m gis data chirps --start 2022-08 --end 2022-08
python -m gis data srtm
python -m gis data rivers
python -m gis data quality
python -m gis data compatibility
python -m gis data readiness
python -m gis data verify-workflow --job swat-2-6
~~~

Run a fresh job after registration. Choose the required final monthly range for the actual research question. August alone cannot enable the combined analysis. Selecting a second month satisfies the minimum count gate only. It does not justify an interval scientifically.

~~~powershell
$start = Read-Host 'First required month YYYY-MM'
$end = Read-Host 'Last required month YYYY-MM'
$job = 'swat-' + [guid]::NewGuid().ToString('N')
python -m gis data workflow --job $job --start $start --end $end
$runCode = $LASTEXITCODE
if ($runCode -in 0,1) {
    python -m gis data verify-workflow --job $job
    Get-Content -Encoding UTF8 "reports/analysis/$job/report.md"
}
~~~

Optional flags are --settings for Phase 2.4 parameters, --assessment-config for provisional MCDA parameters and --month for the screening month (default last). No anomaly is available without an explicit eligible same-calendar-month baseline. Monthly depth does not measure storm intensity.

## Reading evidence

- CHIRPS temporal completeness counts verified files divided by requested months. Native cell centres give separate AOI valid and missing counts. Unknown spatial coverage stays null. A complete interval requires full measured spatial evidence in every month.
- SRTM uses actual decoded footprint and unique elevation posts. Per-tile counts exclude shared edges assigned to the northern or eastern neighbor. Partial tile counts cannot establish full AOI valid coverage. Nominal tile selection is a planning check only.
- HydroRIVERS checks the archive, required fields, WGS84 geometry, IDs and duplicate features. It reports AOI hits, terminal or unlinked downstream values and self-links. These diagnostics cannot certify network completeness or local drainage representation. No silent geometry repairs are performed.
- Compatibility records version, provenance, overlap, NoData and readiness per input. Phase 2.4 runs eligible stages independently. Missing environmental inputs block combined features and spatial screening. A susceptibility index is uncalibrated and is never flood probability or expected loss.

Each workflow reserves three new jobs. Under reports/analysis, the parent job and its -24 and -25 children each contain report.json, report.md and checksums.sha256. Under data/processed/analysis, the parent holds five private JSON/Markdown inventory pairs, the analysis child holds eligible products and the screening child holds maps only when supported. The repository-wide inventory is not overwritten. Use the separate data report command to refresh those shared reports deliberately.

Workflow exit codes are 0 screened, 1 incomplete, 2 invalid settings or data, 3 processing failure and 4 integrity failure. The verification command uses 0 for intact recorded evidence, even for an incomplete run, and 4 for failed verification. It checks report and artifact hashes, recorded eligible inputs and the job links. It does not reclassify a past missing input when new data arrive. Use a new job after changes. Keep all private artifacts to verify the complete chain. Preserve partial jobs after failures and choose a fresh ID.

Run `python -m pytest -q -rs tests/test_workflow.py` in the existing test environment. The optional genuine test uses August through September 2022 as a fixture interval unless FLOOD_TEST_START and FLOOD_TEST_END specify another range. The HydroRIVERS re-registration test additionally requires explicit user acknowledgement via FLOOD_RIVER_TERMS=accepted. No test should be used to grant acceptance for a download.
