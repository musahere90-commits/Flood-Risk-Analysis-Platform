# Environmental data inventory

<!-- flood-risk/data-inventory/v1 -->

AOI **Swat** · swat · provisional True · reference year 2019 · bounds [72.11026181662959, 34.53656638802846, 72.82688134959466, 35.85031503291248].

Coordinates are WGS84 longitude and latitude in degrees. Bounds run west, south, east, north.

Requested CHIRPS months from 2022-08 through 2022-08.

## Product availability

- [geoBoundaries PAK ADM2](https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/PAK/ADM2/geoBoundaries-PAK-ADM2.geojson) - PAK-ADM2-23200576 - William & Mary geoLab - Public Domain per catalog, review underlying source
  - boundaries/geoBoundaries-PAK-ADM2.geojson - 1083242 bytes - EPSG:4326 - VALID - PINNED_MANIFEST
  - SHA-256 `fb910d85daf6eef60cc67fb32a1a568174067dcf6cc5654629c8a06b7328bbb0` - WARNING - provisional local reference only. Acquisition time unknown.
  - Existing pinned source. No download receipt.
- [CHIRPS v3 monthly](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/chirps-v3.0.2022.08.tif) · 3.0 monthly · UCSB Climate Hazards Center · CC BY 4.0 conditions · **UNVERIFIED**
- [NASA SRTMGL1](https://search.earthdata.nasa.gov/search?q=SRTMGL1.003) · SRTMGL1.003 · NASA JPL / LP DAAC · One arc-second elevation distribution policy; review granule notices · **UNVERIFIED**
- [HydroRIVERS Asia](https://data.hydrosheds.org/file/HydroRIVERS/HydroRIVERS_v10_as_shp.zip) · HydroRIVERS 1.0 Asia · HydroSHEDS / WWF · HydroSHEDS core license; no standalone redistribution · **UNVERIFIED**

Links identify manifest references. Only an individual receipt establishes a recorded acquisition.

Missing or invalid months · 2022-08

Missing or invalid tiles · N34E072, N35E072

Configured nominal SRTM coverage **COMPLETE**. Decoded raster extent **UNVERIFIED**.

## Local evidence

Paths are relative to the raw root. Missing rows show expected destinations. VALID requires a matching receipt and product checks. Local hashes alone cannot authenticate a publisher.

Rainfall scope - single-month demonstration.

Duplicate months - none

Valid elevation posts - **UNVERIFIED** (no complete sample count).

Transfers require direct HTTPS access. See the download manifest for prior failures.
A complete requested interval does not establish full historical coverage.
NASA downloads require authorized access. HydroRIVERS requires terms review.
Provider declarations and local digests do not independently authenticate origin.

| Original | File | Receipt | Validation | Registration | Classification |
|---|---|---|---|---|---|
| chirps-v3.0.2022.08.tif | No | No | NOT_AVAILABLE | NOT_REGISTERED | ABSENT |
| N34E072.SRTMGL1.hgt.zip | No | No | NOT_AVAILABLE | NOT_REGISTERED | ABSENT |
| N35E072.SRTMGL1.hgt.zip | No | No | NOT_AVAILABLE | NOT_REGISTERED | ABSENT |
| HydroRIVERS_v10_as_shp.zip | No | No | NOT_AVAILABLE | NOT_REGISTERED | ABSENT |

### CHIRPS v3 monthly · raster · NOT_AVAILABLE

- Path `rainfall/chirps/v3/chirps-v3.0.2022.08.tif` · NOT_REGISTERED · required True
- CHC CHIRPS v3, doi:10.15780/G2JQ0P · [terms](https://www.chc.ucsb.edu/data/chirps3)
- Quality NOT_ASSESSED / NOT_AVAILABLE / ready False / requirements NOT_AVAILABLE, single month demonstration

### NASA SRTMGL1 · raster · NOT_AVAILABLE

- Path `dem/srtm/003/N34E072.SRTMGL1.hgt.zip` · NOT_REGISTERED · required True
- NASA JPL (2013), doi:10.5067/MEaSUREs/SRTM/SRTMGL1.003 · [terms](https://lpdaac.usgs.gov/documents/13/SRTM_Quick_Guide.pdf)
- Quality NOT_ASSESSED / NOT_AVAILABLE / ready False / requirements NOT_AVAILABLE

### NASA SRTMGL1 · raster · NOT_AVAILABLE

- Path `dem/srtm/003/N35E072.SRTMGL1.hgt.zip` · NOT_REGISTERED · required True
- NASA JPL (2013), doi:10.5067/MEaSUREs/SRTM/SRTMGL1.003 · [terms](https://lpdaac.usgs.gov/documents/13/SRTM_Quick_Guide.pdf)
- Quality NOT_ASSESSED / NOT_AVAILABLE / ready False / requirements NOT_AVAILABLE

### HydroRIVERS Asia · vector · NOT_AVAILABLE

- Path `rivers/hydrorivers/v1/HydroRIVERS_v10_as_shp.zip` · NOT_REGISTERED · required True
- HydroSHEDS Exhibit B and Lehner & Grill (2013) · [terms](https://data.hydrosheds.org/file/technical-documentation/HydroSHEDS_TechDoc_v1_4.pdf)
- Quality NOT_ASSESSED / NOT_AVAILABLE / ready False / requirements NOT_AVAILABLE, LICENSE_REVIEW_REQUIRED

See [acquisition and regeneration instructions](phase-2-3.md).
