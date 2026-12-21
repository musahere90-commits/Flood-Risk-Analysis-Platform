# Phase 2.5 | Exploratory flood susceptibility

This is a portfolio screening exercise for the **provisional 2019 Swat boundary**. The [recorded assessment](../reports/analysis/swat-2-5/report.md) has no eligible environmental feature table. It contains no susceptibility map or score. Do not use it for warnings, design standards, investment decisions or emergency response.

## What can be assessed?

| Concept | Meaning and evidence requirement |
|---|---|
| Susceptibility | Relative physical tendency under a stated screening scenario. No occurrence rate or time prediction. |
| Hazard | Potential flood occurrence and intensity over a time horizon. Needs independently supported frequency and depth, extent or velocity scenarios. |
| Exposure | People, buildings, roads, bridges and facilities intersecting a hazard footprint. An absent inventory leaves exposure unknown. |
| Vulnerability | Conditional harm to exposed people or assets. Requires suitable fragility, infrastructure condition or social evidence. Missing evidence cannot imply resilience. |
| Risk | A specified consequence measure combining event frequencies, spatial exposure and conditional vulnerability with uncertainty. No such calculation is enabled. |

The evidence interface in `gis/assessment/model.py` lists future source categories. A candidate advances only to review. Before use, require provenance, units, time, geography, license, validation and alignment with a hazard scenario. Healthcare and critical facilities need explicit identity and deduplication rules. No population, asset count or vulnerability score is imputed.

## Run locally

Use the existing GIS environment with GDAL command line tools. The commands are offline. Use the [acquisition guide](manual-data-acquisition.md), then [Phase 2.4](phase-2-4.md) to generate a verified analysis job. The default source job is swat-2-4. It needs the private citation files and original boundary on this machine. On another checkout create a new analysis job first.

~~~powershell
# Run from the repository root (.) with your GIS Python environment active.
python -m gis assessment --help
python -m gis assessment validate
python -m gis assessment readiness --source-job swat-2-4
python -m gis assessment verify --job swat-2-5
~~~

For a new registered multi-month interval, replace the example source job and month with your actual Phase 2.4 run. Omit --month to use its final month. Every run needs an unused job ID. Omitting --job assigns one.

~~~powershell
$source = Read-Host 'Completed Phase 2.4 job ID'
$month = Read-Host 'Month in that job (YYYY-MM)'
python -m gis assessment readiness --source-job $source --month $month
python -m gis assessment sensitivity --source-job $source --month $month
$job = 'screen-' + [guid]::NewGuid().ToString('N')
python -m gis assessment run --source-job $source --month $month --job $job
python -m gis assessment verify --job $job
~~~

Exit 0 indicates successful inspection, eligibility, verification or screening as applicable. Exit 1 means missing data or withheld screening. Exit 2 means configuration, integrity or processing failure. A verified report may document unavailable data. Readiness checks prerequisites before raster processing. The map coverage gate is evaluated during run.

## Indicators and support

Only the checked Phase 2.4 AOI-month table and its associated terrain and river GeoTIFFs enter scoring. The command verifies the original job, checksums, current inventory, eligibility and feature provenance. A single demonstration month fails the combined gate. The selected month must belong to that job. Source IDs and digests are in the JSON context.

| Name | Unit and support | Interpretation for this pooling scenario | Default anchors |
|---|---|---|---|
| rain_mm | Monthly mm, CHIRPS 0.05 degree centre mean | Higher monthly accumulation increases the index | 0 to 400 |
| daily_equivalent | mm/day, same mean divided by calendar days | Higher daily equivalent increases the index. Storm intensity remains unavailable. | 0 to 14 |
| annual_mm | mm, complete calendar year of AOI means | Higher accumulation increases the index | 0 to 2500 |
| anomaly_mm | mm, same calendar month against a qualified Phase 2.4 baseline | Wetter anomalies increase the index | -100 to 200 |
| elevation_m | m, projected SRTM DEM | Lower elevation increases the index | 300 to 3000 |
| slope_deg | degrees, projected SRTM gradient | Gentler slopes increase the index | 0 to 30 |
| distance_m | m, projected distance to clipped HydroRIVERS lines | Shorter distances increase the index | 0 to 5000 |
| density | km/km?, clipped network length per district area | Greater density increases this scenario's index | 0 to 2 |

Reported terrain and distance resolutions come from the source job (defaults 30 m and 250 m). Coverage and temporal completeness are eligibility checks, never susceptibility multipliers. Monthly precipitation cannot measure short-duration rainfall intensity. The pooling assumptions may miss steep catchment and flash-flood processes. Absolute elevation is a weak proxy for drainage-relative height. Network density may also reflect better drainage. Consider alternate hypotheses before interpretation.

## MCDA configuration

All defaults are **provisional and uncalibrated**. They are illustrative scenario choices. Save an optional local JSON file and supply `--config` to validate, readiness, sensitivity and run. A supplied weights object replaces the entire default selection. The other settings override their respective defaults.

~~~json
{
  "weights": {"rain_mm":1,"elevation_m":1,"slope_deg":1,"distance_m":1},
  "thresholds": [0.33,0.67],
  "minimum_coverage": 0.8,
  "perturbation": 0.2,
  "anchors": {"distance_m":[0,5000]}
}
~~~

~~~powershell
python -m gis assessment validate --config "$HOME\screen.json"
~~~

1. Reject unknown criteria, negative or nonfinite weights and a zero total. Divide each positive weight by their sum. Zero excludes a criterion explicitly. Avoid correlated rainfall variables. The daily equivalent and monthly depth cannot be selected together.
2. Check the physical limits in the indicator registry. For increasing criteria use clip((x - lower) / (upper - lower), 0, 1). For decreasing criteria subtract that value from one. Anchors are scenario saturation points. Missing active indicators propagate through the weighted sum without redistributing weights.
3. Compute the dimensionless weighted sum. Ordinal class 1 lies below the first cut. Equality enters the next class. Higher classes indicate greater relative susceptibility under these assumptions. No class or numerical index is a probability.
4. Vary each active weight by plus and minus the configured fraction separately, renormalizing the whole vector each time. The AOI report records scenario scores, class changes and largest absolute shift. Raster summaries count cells changing class in any variant. These diagnostics do not estimate statistical confidence, threshold uncertainty, source error or omitted processes.

## Spatial policy and files

The AOI index scores the selected row's summaries. It need not equal a mean of local indices because normalization clips extremes. Rainfall and network density are **AOI-wide constants**. They create no within-district detail. No map is produced for a selection containing only spatial constants.

Raster inputs must match the derived AOI grid's projected metre CRS, transform, size and NoData convention. The output uses the coarsest active grid spacing. Assign native in-polygon cell centres to target cells and average each continuous criterion before normalization. Reject target cells with absent contributors or any invalid in-polygon contributor. Outside centres stay NoData. No interpolation of classes occurs. Rebuild mismatched grids in Phase 2.4. A two-million-cell output cap bounds memory. A distance cutoff may exclude part of the AOI, and clipped rivers may bias edge distances.

The coverage fraction is eligible target centres divided by all target centres inside the AOI. The default minimum is 80%. The selected distance criterion must also meet the source coverage gate. When coverage fails, the report explains the gap and withholds maps. Successful spatial runs write index.tif, ordinal.tif and weight_shift.tif under `data/processed/analysis/<job>/` with NoData -9999. The sensitivity command produces the AOI perturbation report alone.

Named assessment jobs share the protected Phase 2.4 store. `reports/analysis/<job>/` contains report.json, report.md and checksums.sha256. The source job digest, output hashes, processing versions, inputs, parameters and eligibility evidence are recorded. Verification checks job and source evidence. It cannot certify scientific validity. For deterministic comparisons use the existing normalized job representation.

## Validation and remaining work

Eight citation observations across five publications have no verified coordinates. Possible duplicate accounts remain flagged. They cannot serve as independent pixel labels. No accuracy metrics are computed. Acquire independently dated inundation footprints with appropriate non-flood samples, positional and temporal uncertainty, spatial and event-level holdouts and reviewed mapping bias. Establish an independent calibration protocol before interpreting class boundaries. Hazard, exposure, vulnerability and risk remain separate future evidence requirements.

Run `python -m pytest -q tests/test_assessment.py` for isolated synthetic checks. Genuine screening, calibration and external validation remain pending.
