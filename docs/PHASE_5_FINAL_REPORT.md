# PHASE 5 FINAL REPORT

## Executive summary — PARTIALLY COMPLETE

The local research workflow works for provisional Swat. A manual check, dashboard inspection and five verified report exports succeeded. The three open flags concern missing files. They say nothing about current flood conditions.

| Capability | Status | Evidence |
|---|---|---|
| Local command center, registered monthly rainfall and decision notes | COMPLETE | Verified via Tornado and WebView2 |
| Historical inventory and map | COMPLETE | Eight citations across five districts in five publications, verified August grid |
| Reviewed feed intake, monitoring and threshold framework | PARTIALLY COMPLETE | Offline contract and software tests. No live station feed or field-tested threshold set |
| Research assistant | PARTIALLY COMPLETE | Local topic retrieval with citations and one-topic context. No general reasoning model |
| Scheduling and notifications | PARTIALLY COMPLETE | Queue submission and dashboard inbox tested. No sustained scheduled trial or external delivery |
| Validated forecasting, hydrological monitoring and quantitative risk | BLOCKED | No checked live inputs, approved forecast model, gauge records or exposure and vulnerability evidence |

## Integration and operation

The [architecture and API reference](PHASE_5_ARCHITECTURE.md) covers setup and HTTP methods. The service reuses inventory, registration, spatial sampling, product verification, historical intelligence, ML registry, bounded job execution, session exports and the existing map. No parallel application or new dependency was introduced.

GET under /api/v1/monitor supports overview, observations, providers, rainfall, hydrology, forecasts, forecasts/{id}, impact, insights, alerts, jobs, notifications and checks. POST supports check, jobs/{id}/cancel, alerts/{id}/acknowledge, alerts/{id}/resolve, assistant and a gated forecast request. Existing /api/v1/jobs/{id} tracks work. Reports Center and /api/v1/exports support monitoring, hydrology, forecast, alert_history and geographic.

[Provider access](DATA_PROVIDER_INTEGRATION.md) uses existing CHIRPS, SRTMGL1 and HydroRIVERS definitions. An optional fixed HTTPS probe checks CHIRPS connectivity only. [Offline intake](ENVIRONMENTAL_MONITORING.md) requires independent operator review, a pinned JSON digest, boundary identity, timestamp and unit checks. Source assertions in that file still require independent verification. No external service was contacted for this run.

[Scheduling](MONITORING_SCHEDULER.md), network probes and [notifications](NOTIFICATION_ARCHITECTURE.md) default off. One monitoring job can be pending. The local state file uses bounded atomic replacement and SHA-256. The existing loopback, request ID, JSON, size and request rate controls apply. Keep one writer and trusted local storage. Authentication for public deployment, remote delivery retries, email and webhooks are outside this implementation.

## Verification with genuine evidence

- Local health returned OK on port 8050. ML health returned engine 1.7.2, no label pin and no active model. The existing research matrix does not establish forecast skill.
- Manual job `check-15ead77e66ff4fd783d47b9ed912de1d` finished with CHECKED. [Research flags](ALERT_ENGINE.md) recorded missing N34E072.SRTMGL1.hgt.zip, N35E072.SRTMGL1.hgt.zip and HydroRIVERS_v10_as_shp.zip. No environmental threshold was set or triggered.
- [Rainfall](RAINFALL_MONITORING.md) came from UCSB CHIRPS v3, chirps-v3.0.2022.08.tif, SHA-256 `77339dd0f65c186483650c1b2c9bc9db68f94a4d37d34e94dbcb3d810fd7b259`. Original receipt acquisition metadata refers to a file timestamp estimate. Product `swat-rain-202208-p210.rainfall.2022-08` has SHA-256 `1dcc38727343d9559d5143d17dc09ad46afbadb3fd3482550512891ac345227f`. The EPSG:4326 grid at approximately 0.05° supplied 193 valid native centres, 0 missing, mean 180.83 mm/month, range 63.05–303.67. A January–December 2022 API request returned PARTIAL with one fully sampled month and NO_CONFIGURED_BASELINE. No annual, seasonal, storm or trend inference follows.
- [Hydrology](HYDROLOGICAL_MONITORING.md) and [forecast](FLOOD_FORECASTING.md) inventories were empty. Forecast generation returned HTTP 409. The forecast interface checks reviewed external issues and retains history on successful checks. It cannot train or run a validated forecasting model. Sensor comparisons are descriptive. No operational anomalies, gridded exposure intersections, watershed maps or station locations were established.
- [Decision support](GEOGRAPHIC_DECISION_SUPPORT.md) returned five evidence notes. [Assistant](FLOODSCOPE_AI_ASSISTANT.md) cited the registered rainfall dataset and declined a request for today's rainfall. The supported scope is the local inventory. It does not resolve arbitrary places or dates.
- Monitoring, hydrology, forecast, alert history and geographic exports had 1, 0, 0, 3 and 5 rows respectively. All five verification responses were VERIFIED. Downloaded SHA-256 values matched the session manifest for JSON, PDF and CSV where rows existed. Reports are session snapshots, limited to 12. Download them for long-term retention.

## Tests

Python in the installed ml_env with the existing Anaconda pytest path, automatic plugin loading and database configuration disabled, ran the complete suite with -q -rs -p no:cacheprovider --tb=short. First run had one failure because the new lifecycle test assumed an order for two categories. Selecting by category preserved the expiration assertion. Full rerun **400 passed, 0 failed, 15 skipped**. Eleven skips require environmental or combined inputs, two require Rasterio and two require configured database tests. Fourteen threadpoolctl warnings reported concurrent Intel and LLVM OpenMP runtimes. Address runtime compatibility before sustained training.

Node --test --test-reporter=tap tests/setup.test.cjs tests/frontend.test.mjs returned **45 passed, 0 failed, 0 skipped**. Combined **445 passed, 0 failed, 15 skipped**. Synthetic fixtures tested feed validation, gaps, forecast timing, deduplication, transitions, notifications and provider failure isolation. No live provider connectivity or scientific forecast validation was performed.

WebView2 loaded Overview, Command Center, ML Research, Map, Dataset Center, Evidence, Analysis, Assessment, Workflow Monitor, Reports and About. Navigation and document-width checks passed at 1440×900, 1280×800, 820×1180 and 390×844. The rainfall overlay could be toggled off, and the assistant returned the historical mean. Alert mutations were tested with isolated state. [Command Center screenshot](screenshots/monitor.png).

## Files and preservation

- Added gis/monitoring.py, gis/api/monitor.py, frontend/src/monitor.mjs, tests/test_monitor.py and docs/screenshots/monitor.png. Added this report, the eleven linked technical guides and [scientific limits](PHASE_5_SCIENTIFIC_LIMITATIONS.md).
- Extended gis/analysis/intelligence.py, gis/api/{app,service,exports,paper}.py, frontend/src/{api,app,exports,jobs,ui}.mjs, frontend/src/style.css, tests/frontend.test.mjs, tests/test_api.py, README.md and docs/API.md.
- Generated data/processed/monitor/state.json and the job's .json and .done markers in data/processed/api-jobs. No original or verified analysis output was regenerated.
- Branch master, HEAD 9c334f4c13181153c107ca2fb5796301a2f57b40. Five tracked modifications before and after, 194 untracked paths initially and 212 including this report. No staged changes or deletions. File hash comparison across the original 255 non-cache files identified only the 15 intentional edits above. No commit or push.

## Remaining research work

Prioritize one independently reviewed gauge series with station datum, location, units, acquisition provenance and quality controls. Verify ingestion across missing intervals before configuring research thresholds. Obtain licensed terrain and river data, longer precipitation records, independent geolocated event labels, forecast hindcasts with held-out evaluation, and defensible exposure and vulnerability inventories. Keep official warning functions outside this local research service.
