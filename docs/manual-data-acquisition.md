# Manual acquisition and full registration

Use the provider selection and license links in [Phase 2.3](phase-2-3.md). Download the original into a private folder outside Git. Keep ZIPs intact. Copy the permanent unsigned file link and note the completion time with offset. Never enter a signed link. These are the four Swat destinations relative to the repository.

| Product | Destination |
|---|---|
| CHIRPS | `data/raw/rainfall/chirps/v3/chirps-v3.0.2022.08.tif` |
| NASA | `data/raw/dem/srtm/003/N34E072.SRTMGL1.hgt.zip` |
| NASA | `data/raw/dem/srtm/003/N35E072.SRTMGL1.hgt.zip` |
| HydroRIVERS | `data/raw/rivers/hydrorivers/v1/HydroRIVERS_v10_as_shp.zip` |

Use the existing GIS Python environment. Repeat this block for each original. It creates the destination directories, validates and copies the original without replacing existing files. An original already at its exact destination is verified in place. Supply the provider digest only when available.

~~~powershell
# Run from the repository root (.) with your GIS Python environment active.
$kind = Read-Host 'Product (chirps, srtm or rivers)'
$file = Read-Host 'Full original file path without quotes'
$url = Read-Host 'Permanent unsigned HTTPS file URL'
$when = Read-Host 'Actual download time including offset (ISO 8601)'
$expected = Read-Host 'Trusted SHA-256 or leave blank'
$extra = @()
if ($expected) { $extra += @('--sha256', $expected) }
if ($kind -eq 'rivers') {
    if ((Read-Host 'After reviewing HydroSHEDS terms, type ACCEPT to continue') -ne 'ACCEPT') { throw 'Terms not accepted' }
    $extra += '--accept-terms'
}
Get-FileHash -LiteralPath $file -Algorithm SHA256
python -m gis.inventory --root data/raw --boundary-root data/raw register $kind --file $file --source-url $url --retrieved $when @extra
if ($LASTEXITCODE -ne 0) { throw 'Intake failed. Keep the original and review the error.' }
python -m gis.inventory --root data/raw --boundary-root data/raw report --start 2022-08 --end 2022-08
Get-Content -Raw docs/data-inventory-report.md -Encoding UTF8
~~~

The equivalent default-root shortcut is `python -m gis intake chirps --file $file --source-url $url --retrieved $when`. A report can succeed with missing files. Check the validation, classification and registration columns. For an unavailable decoder use the documented GDAL fallback or a GIS-enabled environment. For a checksum conflict preserve both versions separately. If a previous structural receipt exists, use a fresh private root for full registration. Never edit receipts.

## Legacy structural inspection only

The commands below are retained for earlier development work. They do not complete Phase 2.3 registration and should use separate storage.

Phase 2.2 Step 2 accepts local files only. No download, extraction, geographic alignment or database access occurs. Use the existing Python environment with Requests installed. No Rasterio, PostgreSQL or PostGIS is needed. See the [source register](data-source-register.md) before handling a provider's data.

Run from the repository root. Set `$file` to the path of an original download with its provider filename, `$url` to the exact unsigned file URL and `$when` to its actual acquisition time in ISO 8601 with a UTC offset or Z. Do not use a guessed date or a current timestamp to fill missing provenance. Hold files with missing required metadata until it can be confirmed.

```powershell
python -m gis register --help
python -m gis register chirps --file $file --source $url --retrieved $when
python -m gis register srtm --file $file --source $url --retrieved $when
python -m gis register rivers --file $file --source $url --retrieved $when --accept-terms
```

Choose one command per file. Supply `--sha256 $expected` to check a 64-character hexadecimal digest if available. The output gives the receipt path and SHA-256. Matching a digest from the same file cannot establish publisher authenticity. Without an expected digest the recorded hash is a local change-detection baseline.

## Accepted products

| Command | Original file and source | Intake checks |
|---|---|---|
| chirps | `chirps-v3.0.YYYY.MM.tif` from [CHC monthly global TIFFs](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/) | Monthly filename from 1981 through the current month, classic TIFF, one 7200 × 2400 band, georeferencing tags and bounded strip or tile references |
| srtm | `<tile>.SRTMGL1.hgt.zip` from the [NASA SRTMGL1.003 product](https://doi.org/10.5067/MEaSUREs/SRTM/SRTMGL1.003) | Tile name within mission latitude range, exact HGT member, expected length of 3601 × 3601 signed 16-bit samples |
| rivers | `HydroRIVERS_v10_as_shp.zip` from [HydroRIVERS](https://www.hydrosheds.org/products/hydrorivers) | Asia polyline SHP, matching SHX, DBF record count and core fields, nonempty PRJ. Review the [license](https://data.hydrosheds.org/file/technical-documentation/HydroSHEDS_TechDoc_v1_4.pdf#page=24) before acknowledging it. No standalone redistribution. |

Accepted URL patterns follow the project manifest for CHIRPS and HydroRIVERS. The NASA granule URL must follow `https://data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/SRTMGL1.003/<tile>.SRTMGL1.hgt/<tile>.SRTMGL1.hgt.zip`. Use the actual provider link without credentials, redirection parameters or signatures. Do not invent a matching link or rename an unrelated file. The previous register-tile command is retained for N34E071.

Both ZIP profiles reject unsafe, duplicate or encrypted members and check CRC and expanded size. Registration is structural. It cannot establish geographic accuracy, decode every TIFF pixel, prove that bytes originated with the stated provider or establish redistribution rights. Only these three profiles are accepted. Other months and tiles can be registered independently. Existing processing defaults remain unchanged.

## Safe storage and conflicts

- The default raw root is `data/raw`. To isolate a different release, use a new empty private root with `--root` or FLOOD_RAW. Inside the project keep it under data/raw. Outside the repository use private storage. New files require a filesystem with hard-link support for exclusive publication.
- External sources are copied byte-for-byte. A file already at its exact destination is read in place. Registration checks the digest again before publishing the adjacent `.download.json` receipt. The receipt contains provider, product version, attribution, license reference, actual source URL, timestamps, byte count and checksum evidence. The manifest lookup URL and NASA granule URL are retained separately.
- Existing destinations, receipts and matching checksums in the same product directory are protected. There is no force option. If already registered, compare the receipt with `Get-FileHash -Algorithm SHA256 -LiteralPath $file`. For a genuinely different revision use a separate root. Duplicate detection does not span independent roots.
- If receipt publication fails after a copy, the raw file may remain. Check its hash against the original and register that exact destination in place only if no receipt exists. Leave conflicting files intact for review.
- Keep originals and receipts out of Git. Test fixtures in `tests/test_registration.py` are temporary, synthetic containers and must never be treated as historical measurements.

## Phase 2.6 verification

Use [the linked workflow](phase-2-6.md) to register each original through `python -m gis data register`, run verified analysis and screening, and check the three linked job records. The documented August example is one month only.
