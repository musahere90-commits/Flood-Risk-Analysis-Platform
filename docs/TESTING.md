# TESTING

From the root, use [installation](INSTALLATION.md) to prepare the interpreter. Run `python -m pytest -q -rs` and `node --test tests/setup.test.cjs tests/frontend.test.mjs`. Run `python tests/check_docs.py` separately. Leave database environment variables unset. Tests assume the pinned public boundary. Registration tests isolate temporary files. If missing, the private citation inventory is replaced only inside two tests by explicitly synthetic temporary notes. No provider receipt is created for them.

For a genuine integration check run `python -m pytest -q -rs tests/test_products.py tests/test_intelligence.py`. The rainfall case rechecks original registration, publishes under a temporary directory, verifies API metadata, preview counts and downloaded report bytes. Skips mean the relevant original or published job still needs onboarding.

## Clean release-candidate regression (2026-12-21)

Python 3.12.16, Node 24.24.0, Ubuntu-compatible Linux environment. The intended public source tree was tested with only the pinned public boundary supplied and no private notes, raw CHIRPS, SRTM, HydroRIVERS or database. **398 passed, 23 skipped, 36 warnings and no failures or errors**. The uploaded working tree with its local historical notes passed 400 Python tests (20 skips, 39 warnings). All 45 Node tests passed. Chromium 143 exercised each of the 11 pages on desktop and mobile: all 22 views completed, with correct active navigation, connected API, no horizontal document overflow, no console errors, failed requests or HTTP errors. Map zoom, reset and keyboard pan/reset worked on both viewport sizes; mobile drawer closed on selection. A live local Tornado process answered all 30 documented GET routes exercised; three deliberately invalid requests returned the expected 404/422 responses. Two research exports verified all five available output file digests (the empty historic dataset had no CSV) and readable PDF text. The [release verification](FLOWSCOPE_GITHUB_FINAL_REPORT.md) gives the complete scope.

Warnings: 34 Shapely transform deprecations, one third-party pytest plugin deprecation and one joblib physical-core detection warning. Skips are prerequisites, not silently passed tests. There were no genuine environmental originals or database credentials supplied, and private historical notes are excluded from the public source tree. Hosted CI is pending.

## Earlier frontend verification on 2026-12-21

The root document returned HTTP 200. A Node harness used the application hash router, a minimal simulated document and the running loopback API. It observed initial content markup for Overview, Command Center, Geospatial Map, Dataset Center, Historical Evidence, Analysis Center, Assessment Center, ML Research, Workflow Monitor, Reports Center and About Project. No internal hash link in those initial content strings pointed outside the navigation table. The harness checked markup before event binding. It did not exercise a browser layout engine or verify completed interactions.

All 45 Node setup and frontend tests passed. Source review found mobile drawer logic, reduced-motion styling and responsive rules down to 420px. The Chrome automation session expired before visual confirmation. Desktop and mobile layout, console errors, keyboard focus, map gestures and end-to-end button behavior remain unverified. Retain existing captures as historical examples.

## Full regression after assistant and configuration fixes

On 2026-12-21 commit aa5ea3e passed 402 Python tests in 88.94 seconds and 45 Node tests. No failures or errors occurred. The [final report](FLOODSCOPE_V1_FINAL_REPORT.md) lists all 15 skipped cases. Counts below come from the pytest JUnit output. Earlier targeted runs overlap these results.

| Module | Passed | Skipped |
|---|---:|---:|
| test_acquire | 16 | 0 |
| test_alignment | 34 | 0 |
| test_analysis | 28 | 3 |
| test_aoi_config | 28 | 0 |
| test_api | 39 | 0 |
| test_assessment | 23 | 0 |
| test_coverage | 38 | 0 |
| test_data | 16 | 0 |
| test_database | 2 | 0 |
| test_gis | 9 | 1 |
| test_integration | 2 | 5 |
| test_intelligence | 14 | 0 |
| test_inventory | 49 | 0 |
| test_ml | 33 | 0 |
| test_monitor | 13 | 0 |
| test_pipeline | 5 | 0 |
| test_products | 11 | 2 |
| test_registration | 23 | 0 |
| test_reporting | 7 | 0 |
| test_workflow | 12 | 4 |

The local checks compiled 71 Python files, imported the API, learning and monitoring modules, checked 11 JavaScript modules and parsed the workflow YAML. The pinned provisional boundary matched the CI digest. pip check passed for installed packages. It does not establish that all declared dependencies are installed. Hosted CI remains unverified.

Two warnings concerned GDAL resources. With the Conda environment activated, if the following directory contains header.dxf and tms_NZTM2000.json, set the variable in the current PowerShell session before running tests.

~~~powershell
$env:GDAL_DATA = Join-Path $env:CONDA_PREFIX 'Library/share/gdal'
~~~

A separate GeoPandas read with this directory and RuntimeWarning treated as an error loaded all 126 boundary features. The full suite ran before this setting was applied. The other 14 warnings concerned mixed Intel and LLVM OpenMP runtimes in ML tests. Investigate the environment before sustained training.

## Interpreting a failed run

If pytest stops during collection, report collection errors separately from test failures. Check the active interpreter and imports in [installation](INSTALLATION.md). A clean pip check alone only covers installed distributions. Run Node and [API checks](API.md#read-only-smoke-test) separately. For release verification record the commit, interpreter versions, available originals and reasons for skips.
