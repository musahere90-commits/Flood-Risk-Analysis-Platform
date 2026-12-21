# Acquire and inventory environmental data

This independent portfolio project uses the provisional 2019 geoBoundaries Swat polygon. The [nominal coverage report](geographic-validation-report.md) identifies the tiles to seek. The [local inventory](data-inventory-report.md) records what can actually be opened. No government affiliation or database is required.

## Current scope

The [inventory](data-inventory-report.md) requests one demonstration month, two Swat tiles and the Asia archive. All four originals and their receipts were absent at finalization. No historical series, elevation coverage or river intersections have been established. See [validation and lifecycle](geospatial-data-validation.md) for the evidence required to change that assessment.

## Before downloading

Use Python 3.10+ with the GIS and Requests packages in [requirements.txt](../requirements.txt). Raster checks prefer Rasterio. Without it, a GDAL installation with `gdalinfo` supporting JSON, -if, -mm, GTiff and SRTMHGT can perform the scan. The fallback was tested with GDAL 3.11.4. Pyogrio reads the Shapefile and writes optional GeoPackages. Keep enough temporary disk for expanded sidecars and a separate raw copy. Use storage that supports hard links.

Run from the repository root. Use a private download folder outside Git. Keep provider names, record the actual download completion timestamp including timezone, save the direct unsigned HTTPS link and retain any publisher digest separately. Never put login tokens, cookies, signed query parameters or private paths in public files. Check notices on the actual release. The [source register](data-source-register.md) and [structural registration guide](manual-data-acquisition.md) describe earlier checks.

### CHIRPS v3

1. Check [CHC product information](https://www.chc.ucsb.edu/data/chirps3) and browse the [monthly global directory](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/). Select global monthly GeoTIFF, with original name `chirps-v3.0.YYYY.MM.tif`. Confirm the actual monthly link before fetching. The [official TIFF listing](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/) lists August 2022 at 22.5 MiB. The local transfer failed before acquisition.
2. Use one file per calendar month from 1981 through the latest published month. Start with August 2022. Product expectations are precipitation depth in mm per month, 0.05° WGS84, 60°S to 60°N. This profile expects single-band Float32, 7200 × 2400, negative nodata. Other encodings need review.
3. Follow the CHC page's [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution conditions. Credit Climate Hazards Center CHIRPS v3, [dataset DOI](https://doi.org/10.15780/G2JQ0P), dates and changes. Confirm release timing independently. The filename and URL identify the month, not the publication date or completeness of observations.

### NASA SRTMGL1 v003

1. Open the [NASA JPL product DOI](https://doi.org/10.5067/MEaSUREs/SRTM/SRTMGL1.003) or [Earthdata Search](https://search.earthdata.nasa.gov/search?q=SRTMGL1.003). Use your own Earthdata Login if prompted. Select version 003 HGT ZIP, avoiding NUM and NetCDF variants. Copy the actual unsigned granule URL from the provider.
2. Obtain `N34E072.SRTMGL1.hgt.zip` and `N35E072.SRTMGL1.hgt.zip` separately. Keep ZIP files intact. N34E071 remains available for the development window. The accepted protected URL pattern is in the [manual guide](manual-data-acquisition.md). Do not construct provenance from a guess.
3. Cite NASA JPL (2013), LP DAAC, product DOI and access date. The [LP DAAC guide](https://lpdaac.usgs.gov/documents/13/SRTM_Quick_Guide.pdf) describes unrestricted distribution for one arc-second elevation outside the US. Review individual granule and ancillary notices before sharing.

HGT is headerless. The decoder derives WGS84, one arc-second spacing, signed big-endian Int16, metres and -32768 nodata from the HGT convention and member name. The member must be 3601 × 3601 posts. Check post bounds against the expected tile. Pixel edges extend half a sample beyond those posts. Grid extent uses decoded outer edges, unioned before WGS84 area measurement. It cannot prove location independently of naming or verify EGM96 heights. Once all required tiles validate, the inventory separately counts valid posts inside the polygon. The February 2000 mission epoch is a product reference, not a verified observation time for each pixel.

### HydroRIVERS

1. Review the [HydroRIVERS product and Asia Shapefile download table](https://www.hydrosheds.org/products/hydrorivers) and the [HydroSHEDS license](https://data.hydrosheds.org/file/technical-documentation/HydroSHEDS_TechDoc_v1_4.pdf). Downloading signifies acceptance. Only proceed if you accept. Select Asia v1.0 Shapefile, approximately 91 MB, `HydroRIVERS_v10_as_shp.zip`.
2. Credit HydroSHEDS / WWF as specified in Exhibit B and cite Lehner & Grill (2013). Keep originals and local subsets private. Do not redistribute standalone data or upload extracts. The network derives from 15 arc-second grids and does not establish detailed local drain coverage.
3. Validation checks CRC, companion files, core fields, WGS84, line types, IDs, geometry validity and bounds across the layer. Whole reaches intersecting the actual AOI are selected, including boundary contacts. A valid archive may have zero hits.

## Manual workflow

Run the matching command once per original. Set the shell variables for **each file** using your own records. The prompts below collect real metadata. Append `--sha256 $expected` when you have a trusted 64-hex SHA-256. A local digest establishes a baseline only.

~~~powershell
$file = Read-Host 'Original file path'
$url = Read-Host 'Exact unsigned direct HTTPS file URL'
$when = Read-Host 'Actual acquisition time YYYY-MM-DDTHH:MM:SSZ or ISO time with offset'
Get-FileHash -Algorithm SHA256 -LiteralPath $file
~~~

~~~powershell
python -m gis.inventory register chirps --file $file --source $url --retrieved $when
python -m gis.inventory register srtm --file $file --source $url --retrieved $when
python -m gis.inventory register rivers --file $file --source $url --retrieved $when --accept-terms
~~~

These commands check geography before the existing exclusive registration step. The older `python -m gis register` records structural checks only and can occupy the receipt path. Use the full workflow above on a fresh root. The report rescans files even for existing registrations. Never register fixture files or renamed products.

~~~text
data/raw/
  boundaries/geoBoundaries-PAK-ADM2.geojson
  rainfall/chirps/v3/chirps-v3.0.YYYY.MM.tif
  dem/srtm/003/<tile>.SRTMGL1.hgt.zip
  rivers/hydrorivers/v1/HydroRIVERS_v10_as_shp.zip
  inbox/                      optional downloads and acquisition stamps
~~~

Each registered original has an adjacent `.download.json` receipt. Keep both out of Git. Use `--root` before the subcommand to choose a separate private raw directory, or set FLOOD_RAW. AOI resolution uses FLOOD_RAW or the repository raw directory unless `--boundary-root` is supplied. Use `--config` for a local [version 1 AOI configuration](areas-of-interest.md), including candidate tiles, and `--aoi` to select its key. The district profile requires the pinned original. A configured bbox can run without it.

## Optional direct transfers

Use only confirmed direct provider URLs, one product at a time. Verify size and availability before requesting multiple months. The inclusive range stops at the first error or conflict. Resume with the remaining dates. Automatic transfers require a successful HEAD with Content-Length followed by a direct GET. Redirects and login pages are rejected. No automated provider transfer succeeded in this environment.

~~~powershell
python -m gis.inventory fetch-months --start 2022-08 --end 2022-08
python -m gis.inventory fetch chirps --source $url
python -m gis.inventory fetch srtm --source $url
python -m gis.inventory fetch rivers --source $url --accept-terms
~~~

For NASA only, supply EARTHDATA_TOKEN via your private process environment if your account and the endpoint support direct Bearer access. No tokens are stored. Prefer Earthdata Search for interactive authentication. Public CHIRPS and HydroRIVERS URLs must match [datasets.json](../data/datasets.json). Developers maintaining a fork can update reviewed provider URLs there after verifying version, terms and format. NASA credentials are restricted to the registry's exact protected granule pattern. Keep previous releases and their manifests separate.

Transfers preserve a separate inbox copy and timestamp even if later checks fail. Inspect that copy and its `.acquired.json` before retrying manual intake. Never overwrite existing originals. Inspect orphan receipts, duplicate bytes or changed source metadata and isolate revisions under a new root.

## Validate and rebuild reports

~~~powershell
python -m gis.inventory report --start 2022-08 --end 2022-08
python -m gis.inventory --aoi development-window report --start 2022-01 --end 2022-12
python -m gis.inventory extract --output data/processed/swat-reaches.gpkg
~~~

The **first** command reproduces the supplied Swat inventory. The second is an alternative that regenerates the same paths for another AOI. Extraction requires a verified registered river archive and an unused local output. It never clips, simplifies or repairs features.

The report scans the three product directories, including files beyond the request. Only requested months and positive-area configured tiles are required. The inbox does not count. Check [JSON](../reports/data-inventory/inventory.json) and [Markdown](data-inventory-report.md) before sharing any local metadata. Product availability refers to requested file validation. Inspect intersections and valid-pixel limitations separately.

| File status | Meaning |
|---|---|
| VALID | Receipt, file integrity and applicable product and geographic checks passed |
| INVALID | Failed checks, including mismatched receipt, corrupt input or duplicate registered bytes |
| INCOMPLETE | Original present without registration |
| NOT_AVAILABLE | No local original at expected path |
| UNVERIFIED | Decoder missing or check could not finish |

An inventory can succeed with missing files. Invalid entries produce exit 1 after writing reports. Invocation or setup errors produce exit 2. Missing months and tiles include anything without a VALID registration. A product with only part of its required set is INCOMPLETE. Unknown coverage is never counted as zero. Review the individual issue field for details.

Local probes on 2026-12-18 failed before HTTP response with Windows socket error 10013 for the CHC TIFF, NASA CMR catalog and Asia archive. Use the manual workflow from an authorized connection. For 401/403 check provider login and terms. For 404 or rejected HEAD verify the current catalog link. For grid errors check release, filename, projection and decoder support. Never edit an original to pass. Legacy HydroRIVERS downloads without terms evidence require fresh registration from the preserved original into a separate root with actual provenance.

Run `python -m pytest -q -rs` with database variables unset and `node --test tests/setup.test.cjs`. The new checks use isolated, explicitly synthetic format fixtures. Successful fixture decoding does not verify provider files.
