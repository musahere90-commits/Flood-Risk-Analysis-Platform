# Data sources and provenance

The table records the Phase 2.12 research environment. A clone includes selected derived reports, statistics and screenshots. Original downloads, private notes and full processing outputs stay local. Dataset Center checks the inputs available on the current machine.

| Source | Local evidence | Attribution and intake |
|---|---|---|
| [CHIRPS v3](https://www.chc.ucsb.edu/data/chirps3) | August 2022 GeoTIFF registered and validated | UCSB Climate Hazards Center, DOI 10.15780/G2JQ0P. Receipt records CC BY 4.0 conditions. [Original](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/chirps-v3.0.2022.08.tif) |
| [SRTMGL1 v003](https://search.earthdata.nasa.gov/search?q=SRTMGL1.003) | N34E072 and N35E072 missing | NASA JPL / LP DAAC. Use authorized Earthdata access and retain both HGT ZIPs. |
| [HydroRIVERS v1](https://www.hydrosheds.org/products/hydrorivers) | Asia shapefile archive missing | Review and accept applicable HydroSHEDS terms personally before intake. |
| [geoBoundaries](https://www.geoboundaries.org/) | Provisional 2019 Pakistan ADM2, Swat feature 23200576B1823729187559 | geoBoundaries / Wikipedia; the catalog marks the boundary public domain. The linked [underlying map by Rarelibra](https://commons.wikimedia.org/wiki/File:Districts_and_tehsils_of_Pakistan.png) is dedicated to the public domain. Retain lineage. |
| KP PDMA and NDMA citations | Eight local observations with potential publication overlap | Review each publication and its geographic precision in Historical Evidence. |

## Rainfall attribution and scope

UCSB Climate Hazards Center, [CHIRPS v3](https://doi.org/10.15780/G2JQ0P), August 2022 monthly global GeoTIFF, retrieved 2026-12-19. See the [provider terms](https://www.chc.ucsb.edu/data/chirps3) and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

FloodScope selected 193 valid native 0.05-degree cell centres inside the provisional 2019 Swat boundary. Their unweighted mean was 180.83 mm. The maps render the selected cells, and the charts summarize their distribution. The [August 2022 rainfall report](../reports/analysis/swat-rain-202208-p210/report.md) records the inputs and calculations. Retain the source credit, license link and description of changes with any shared extracts. This attribution applies to the rainfall data only.

Only August 2022 rainfall was processed. The two genuine SRTM tiles (N34E072 and N35E072), HydroRIVERS Asia and independently validated local flood labels remain unavailable. This historical, descriptive analysis supports no operational forecast, official government warning or operational alert.

## Reproduce the rainfall checks

Retain the original byte stream, source URL, actual retrieval timestamp with timezone and provider notices. Follow the [intake guide](phase-2-9.md) for the exact registration commands and [boundary investigation](phase-1-authoritative-boundary-source-investigation.md) for geographic context. Do not rename tiles, synthesize receipts or store access tokens in metadata.

~~~powershell
python -m gis data status
python -m gis data chirps --start 2022-08 --end 2022-08
python -m gis data verify-checksums
python -m gis analysis verify --job swat-rain-202208-p210
~~~

The last command requires the existing local job. Global checksum verification also reports missing terrain and river sources. On a different workstation with validated inputs, use a fresh rainfall job ID as described in [Phase 2.9](phase-2-9.md). The earlier acquisition report predates successful CHIRPS registration.

- Registered original SHA-256 — 77339dd0f65c186483650c1b2c9bc9db68f94a4d37d34e94dbcb3d810fd7b259
- Rainfall cells SHA-256 — 1dcc38727343d9559d5143d17dc09ad46afbadb3fd3482550512891ac345227f
- Boundary SHA-256 — fb910d85daf6eef60cc67fb32a1a568174067dcf6cc5654629c8a06b7328bbb0

The CHIRPS receipt uses the downloaded file's final-write time as the retrieval estimate. The checksum matches the supplied pin. It is not an independent provider signature. The TIFF uses an observed −9999 fill value without an explicit NoData tag. The reader excludes that fill and checks the remaining range.

See the [source register](data-source-register.md) and [storage policy](../data/README.md).

## Add a source

Follow [manual acquisition](manual-data-acquisition.md) and check `python -m gis intake --help`. Supply the actual unsigned provider URL and original retrieval time with offset. Use chirps for monthly GeoTIFFs, srtm separately for N34E072 and N35E072 original ZIPs and rivers for the Asia ZIP. Only supply --accept-terms after personal review and acceptance. Never commit raw files. For August after validation, use a unique job name.

~~~powershell
$job = 'rain-' + [guid]::NewGuid().ToString('N')
python -m gis analysis rainfall --aoi swat --start 2022-08 --end 2022-08 --job $job
python -m gis analysis verify --job $job
~~~

Historical onboarding requires reviewed factual notes. Preserve record_id, source, source_url, published, event_date, district, location, flood_type, description, longitude, latitude, affected, confidence and limitations. Leave unknown fields empty. Review provenance, overlap and rights before preparing a new version of the local data/interim/kp-citations-v2.csv and adjacent JSON with sha256, retrieved, version and method. Preserve earlier versions separately. Validate via the historical analysis stage before using any locations.

For a new AOI follow the [schema](areas-of-interest.md). Pin the data source, verify geometry, CRS and overlap, and add selection tests. Processing jobs currently restrict submissions to Swat. Do not silently expand API support by changing a name.

## Rechecking the August result

Compare the original TIFF digest against the local receipt and [job record](../reports/analysis/swat-rain-202208-p210/report.json). Verify the [manifest](../reports/analysis/swat-rain-202208-p210/checksums.sha256) against the report files as raw bytes. For an independent numerical check, intersect native pixel centres with the provisional Swat polygon and average valid August depths without area weighting. Keep the original grid resolution. A digest match alone cannot validate the spatial method.
