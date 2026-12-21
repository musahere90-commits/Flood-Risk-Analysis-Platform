# ML DATASET CONSTRUCTION

## Support and provenance

Choose one verified Swat rainfall product first, then at most one of each additional variable. Each build is a single predictor month. GET /ml/datasets/{id} exposes row IDs, geographic centres, ordered vectors, target, group, provider metadata, acquisition timestamps, input hashes, source jobs and processing parameters. Calendar time and geographic coordinates are provenance and grouping fields. They do not enter the fitted vector.

| Variable | Source and support | Units and treatment |
|---|---|---|
| rainfall | UCSB CHIRPS v3, EPSG:4326, 0.05° | mm/month at native centres. Exclude source NoData |
| elevation | NASA SRTMGL1 v003 through verified metric DEM | mean metres |
| slope | DEM derivative on the job grid | mean degrees |
| northness and eastness | verified aspect raster | mean cosine and sine. Undefined aspects propagate |
| proximity | HydroRIVERS distance raster | mean metres within observed cutoff |
| rivers | verified clipped HydroRIVERS reaches | km/km² on AOI-clipped support. No reach evidence remains unknown |

Projected sources must pass the job CRS, extent, transform, single band and NoData checks. GDAL disk buffers are sampled in 64-row stripes. Assign fine cell centres to native geographic cells and withhold groups with any invalid contributor. No upsampling rainfall. Use the verified GeoPackage itself for clipped lengths. AOI edge clipping and network omissions can bias distances and densities.

The current August source receipt estimates retrieval from final-write metadata (2026-12-19T10:22:06.784765+00:00). Preserve that qualification. Unavailable products have no assumed retrieval time or resolution. Cell ID is zero-based column-row from the global upper left (-180,60). NoData stays null. A missing label is never a dry cell.

## Additional reviewed layers

Optional fixed files data/interim/ml-KEY.json require an operator-set FLOOD_ML_KEY_SHA256 using the uppercase variable name. These are offline review interfaces, with no uploads. They require verified external derivation. No such derivatives ship here. Supply variable, units, provider, source_id, source_sha256, retrieved with UTC offset, method, native_resolution, limitations, reviewer, classification OBSERVED_DERIVATIVE, target_independent, reviewed, native_support_at_least_as_fine and complete_interval all true, interval of two YYYY-MM strings ending by predictor month, month, boundary digest, crs EPSG:4326, resolution 0.05 and values keyed by every current native cell ID. Missing values are null. Select extra-KEY after rainfall. Pins attest local review. The server cannot verify the original external derivation from a hash alone.

Supported keys are ruggedness and relative_elevation in m, wetness in index units, flow_accumulation in km², land_cover as a documented class fraction, imperviousness as fraction, vegetation as NDVI, anomaly and seasonal in mm and long_term in mm/month. Anomaly and long_term require baseline_protocol and baseline_reviewed true. Reviewers must document and verify baseline adequacy and period completeness before pinning. Coarse-resolution inputs and target-derived variables are disallowed.
