# Scientific integrity audit

| Evidence | Interpretation and limits |
|---|---|
| geoBoundaries 2019 ADM2 | Provisional Swat district in geographic coordinates. Check [boundary investigation](phase-1-authoritative-boundary-source-investigation.md). Neither a catchment nor confirmed current administrative authority. |
| CHIRPS v3 August 2022 | Historical monthly mm, geographic WGS84, 0.05 degree grid. [Job record](../reports/analysis/swat-rain-202208-p210/report.md) reports 193 valid centres and 180.83 mm mean. Centre sampling excludes missing values. Do not interpret as a gauge, area-weighted total, time trend or current rainfall. |
| Historical evidence | Dated publication citations. District reports cannot assign independent cell-level positive or negative labels. |
| SRTM and HydroRIVERS | Two tiles and river archive absent. Local CRS, coverage, voids, resolution and derived terrain or drainage metrics cannot be certified. Check [quality](data-quality-report.md) before use. |
| Fixtures | Synthetic CSV and temporary test arrays verify code only. Never merge with observations. |

Review checksums and processing metadata in [product records](../reports/analysis/swat-rain-202208-p210/report.json). Missing values must remain unknown. Display previews do not increase native resolution.

The [ML assessment](PHASE_4_FINAL_REPORT.md) records no independently labelled Swat rows. Buffered spatial splits, estimator evaluation and versioned registry metadata support experiments. Require independent labels, split records, seeds, library versions, held-out metrics and external testing before claiming skill. No genuine predictive metric qualifies here.

The [monitor assessment](PHASE_5_FINAL_REPORT.md) identifies no verified live gauges or approved forecast model. No defensible horizon, calibrated uncertainty or hindcast skill exists. Check time is separate from observation time. Alert history is local research evidence only. Review of routes and tests cannot certify every rendered timestamp.

Susceptibility describes relative predisposition. Hazard requires event likelihood and intensity. Exposure describes assets or people present and vulnerability describes potential harm. Neither screening nor rainfall alone establishes complete flood risk.
