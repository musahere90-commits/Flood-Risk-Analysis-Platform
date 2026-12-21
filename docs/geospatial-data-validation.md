# Geospatial validation and evidence

This portfolio project uses the provisional 2019 geoBoundaries Swat polygon. See [manual acquisition](manual-data-acquisition.md) and the [current inventory](data-inventory-report.md).

## Responsibilities

1. `gis.alignment` checks the pinned boundary and resolves the AOI. `gis.coverage` and `gis.reporting` calculate and report nominal coverage from candidate tiles.
2. `gis.acquire` reads byte ceilings from `data/datasets.json`, hashes originals and handles bounded transfers. The direct path uses HTTPS, 8-second connect and 45-second read timeouts, up to three attempts and no redirects. Ranges require an unchanged strong ETag. Keep credentials out of URLs, Git and command arguments.
3. `gis.intake` handles discovery, provenance and validation. Transfers follow DISCOVERED -> DOWNLOADING -> ACQUIRED -> VALIDATING -> VALID -> REGISTERED. Manual intake starts with an acquired original. Progress is logged. DOWNLOAD_FAILED ends a failed transfer. A completed inbox copy and acquisition stamp may survive a later validation failure.
4. `gis.registry` verifies structure and CRC, enforces file identity and original-byte limits and publishes by exclusive hard link. The full receipt records source, timestamp with offset, dataset ID, product, version, filename, size, SHA-256, CRS, bounds, applicable month, attribution, license, validation and registration time. The structural-only legacy path produces ACQUIRED and UNVERIFIED evidence. Use full intake for processing.
5. `gis.environment` decodes rasters and checks vectors. `gis.inventory` rechecks the receipt against local bytes and decoded metadata. A missing original is NOT_AVAILABLE. An unregistered file is INCOMPLETE. Bad checksums, conflicting spatial metadata or corrupt files are INVALID. Missing decoder support leaves evidence UNVERIFIED. A receipt alone never qualifies. Inspect individual rows even if a command succeeds.

## Validation policy

- CHIRPS uses original final monthly global v3 TIFF names from January 1981 through the current calendar month. Publication must be confirmed separately. Expect one Float32 WGS84 band, 7200 by 2400 at 0.05 degrees, longitude -180 to 180 and latitude -60 to 60, with negative nodata. Reject empty grids, negative precipitation and monthly values above 10,000 mm. This is a conservative project review threshold, not a provider specification. Investigate flagged extremes without altering observations. Missing months include invalid and duplicate inputs. A complete interval establishes only the requested months.
- SRTMGL1.003 requires a single matching HGT member with 3601 squared big-endian signed 16-bit posts. Accept -500 to 9000 metres excluding -32768 voids. Rasterio or GDAL verifies the one arc-second WGS84 grid against the filename. HGT location is inferred from naming. Once all required tiles validate and nominal coverage is complete, stream 128 rows at a time. Count post centres intersecting the AOI including its boundary. Assign shared posts to the northernmost tile and then the easternmost tile. The percentage is valid posts divided by sampled posts, not geodesic area. Missing inputs leave it unknown. A valid archive may still have voids inside Swat.
- HydroRIVERS Asia requires SHP, SHX, DBF and PRJ sidecars, consistent lengths, numeric HYRIV_ID, NEXT_DOWN, LENGTH_KM, UPLAND_SKM and ORD_STRA, unique positive reach IDs, valid WGS84 lines and finite bounds. Reject duplicate normalized geometry even across batches. The 50,000-record batches retain ID and geometry hashes across the scan. Count whole reaches touching or crossing Swat. Zero hits can be valid. Extraction requires Pyogrio, an unused GeoPackage path and an accepted license.
- PROVIDER_DECLARED identifies the supplied origin. It does not prove authenticity. Compare publisher digests when available. `data/checksums.sha256` pins the existing boundary. Environmental digests live beside private originals. Isolate all test inputs in temporary roots. Explicit SYNTHETIC receipts are excluded from product availability and real coverage. Files cannot reliably be authenticated from pixel values or a filename alone.

## Reproduction

Run from the project root with the existing GIS environment. Leave database variables unset. The report command replaces only recognized generated JSON and Markdown files, including when changing the requested interval.

~~~powershell
python -m gis.inventory --root data/raw --boundary-root data/raw report --start 2022-08 --end 2022-08
python -m pytest -q -rs
node --test tests/setup.test.cjs
Get-FileHash -Algorithm SHA256 data/raw/boundaries/geoBoundaries-PAK-ADM2.geojson
~~~

For a historical audit replace the start with 1981-01 and select the last independently confirmed final month. Restore the demonstration report with the command above. Do not hand-edit generated reports. Compare local status with [the published inventory JSON](../reports/data-inventory/inventory.json).
