# Phase 2.13 · Research analytics

Use the current Tornado process. Restart an older process after any active jobs finish so it can serve the new module and routes. The local verification instance used port 8013.

~~~powershell
# Run from the repository root (.) with your GIS Python environment active.
python -m gis.api.app --host 127.0.0.1 --port 8013
~~~

Open [Analysis Center](http://127.0.0.1:8013/#analysis) and select August 2022. Inspecting a period reads verified inputs without submitting a job. Use the separate processing form only to publish a new job. From [Historical Evidence](http://127.0.0.1:8013/#evidence), open a review-queue identifier or expand the publication index. Source links lead to the original citation. Inventory summaries cover all dates. The filters below the index adjust the observation table and district/year charts.

![Analysis Center](screenshots/research-analysis-1440x900.png)

## Rainfall and spatial support

The API checks original bytes and receipt identity through the existing inventory. It uses native-cell windows for the configured Swat polygon and development rectangle. It rechecks digests after sampling, checks the Swat count against the inventory and compares both geographic CRSs while allowing axis-order conventions. The provisional Swat polygon is from 2019. The other area is a configured test window, not another administrative district.

Every valid centre has equal weight. The footprint percentage is area overlap with the raster envelope. Sample coverage is the proportion of included centres with valid values. These quantities measure different things. The API only subtracts means for two complete samples from the same month. Missing support suppresses the comparison.

| August 2022 | Valid / total | Mean in mm | Minimum | Maximum | Median |
|---|---:|---:|---:|---:|---:|
| Swat | 193 / 193 | 180.83 | 63.05 | 303.67 | 165.30 |
| Development window | 256 / 256 | 121.75 | 23.56 | 316.41 | 97.00 |

Both AOIs had full raster footprint overlap and no missing sampled values. Swat minus window was +59.08 mm. This describes two different areas for one month. No causal interpretation or time trend follows.

Class lower bounds in mm/month are 0, 50, 100, 150, 200, 250 and 300. Each bin excludes the next lower bound. The last includes all valid values at or above 300. Swat counts were 0, 23, 54, 42, 37, 32 and 5. Window counts were 56, 74, 37, 39, 28, 19 and 3. The map uses its existing relative palette. The fixed bins are descriptive and have no calibrated hazard meaning.

Select January through December 2022 to see 8.33% completeness. Only August qualifies. The annual and June–September totals are null. Select September alone to see DATA_UNAVAILABLE. Missing values are never filled. A complete annual total requires all twelve months and the configured season needs every member month. The interactive view has no configured anomaly baseline. Monthly rainfall cannot establish storm intensity.

[Mobile coverage comparison](screenshots/research-comparison-mobile.png) · [Source digests and intake](DATA_SOURCES.md) · [All eight routes and request limits](API.md#phase-213-read-only-analytics)

## Evidence review

![Evidence review](screenshots/research-evidence-1280x800.png)

The reviewed CSV has eight observations and five distinct publication URLs. Four observations mention Swat. Buner, Lower Chitral, Malakand and Mansehra have one each. All eight have observation dates, six have publication dates and six have named locations. No verified coordinates or affected population counts are present. Zero recorded population and an absent value remain distinct.

The existing same-district and same-date rule flags ndma-3.1.3.5 and pdma-7416-swat for 15 August 2025. A stricter possible-duplicate test requires matching known publication URL, district, date, location and description after case and whitespace normalization. It found no matching set. Neither rule establishes event identity. Records are retained with their original IDs and confidence labels. Publication identity uses the stored URL, so alternate links can count separately.

The cited observations date from 2025 and 2026. They cannot ground-truth the August 2022 grid. Full risk remains blocked pending hazard, exposure, vulnerability and independent validation evidence. Terrain and river products are unavailable.

## Verification

~~~powershell
python -m pytest -q -rs
node --test tests/setup.test.cjs tests/frontend.test.mjs
~~~

The local run passed 344 Python tests with 15 skips and 39 Node tests with no skips. Independent GDAL window reads and polygon masks reproduced both native counts, means and all fixed bins. Tests compared the Swat results with the integrity-verified swat-rain-202208-p210 report. The API derives research results from originals even if a published job is absent. Reports are linked separately when available.

The service reuses bounded read execution. Selected intervals are limited to 24 months. The existing inventory still inspects sibling files to check for conflicts, so elapsed time can increase with collection size. No persistent analytics cache is used.
