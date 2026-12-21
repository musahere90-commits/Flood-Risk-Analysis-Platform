# SUSCEPTIBILITY MAPPING

Only a reviewed active holdout model can produce a research map. Rechecking requires identical dataset and model digests, current labels, unchanged predictors, compatible native support and complete coverage. The system refuses incomplete predictor rows and missing rainfall centres. It re-evaluates the same study grid, including fitting locations. In-sample cells cannot substantiate accuracy. Temporal forecasting and deployment to a new district require a separate transfer design.

Inference processes at most 128 rows per batch. The output contains a unitless Float32 score raster and a Float32 ordinal class raster in EPSG:4326 at 0.05 degrees. Cells outside the native centre mask use -9999. GDAL verifies size, CRS, transform and NoData. SHA-256 covers each TIFF. A north-up SVG grid in ML Research uses the same cells. The grid represents geographic support, not a metric basemap.

Class 1 lies below the first cut. Values at each cut enter the next class, up to class 5. The independent review must supply four increasing cuts inside (0,1) and evidence for their interpretation. There are no default flood-risk thresholds. Both classes and scores are exploratory. The API withholds map access when approval is withdrawn. No genuine map was generated.
