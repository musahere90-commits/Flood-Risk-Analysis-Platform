# Local API reference

The dashboard uses the same origin as Tornado by default. All routes below are relative to http://127.0.0.1:8000/api/v1. Keep the service on loopback. There is no public authentication layer.

| GET route | Evidence |
|---|---|
| /health, /info, /capabilities | API state, version and supported operations |
| /readiness, /environment/readiness | Input blockers and combined eligibility |
| /aois, /aois/{key}/geometry, /aois/{key}/coverage | Study areas, display geometry and coverage |
| /datasets, /datasets/quality, /datasets/compatibility, /datasets/missing | Inventory and validation evidence |
| /datasets/rainfall/completeness, /datasets/elevation/coverage, /datasets/rivers/validation | Provider-specific evidence |
| /evidence | Historical citation records |
| /assessment/configuration | Provisional indicators, weights and thresholds |
| /jobs, /jobs/{id} | Job identifiers, timing, status and scientific outcome |
| /reports, /reports/{id}, /reports/{id}/verify | Published records and linked verification |
| /products, /environment/layers | Verified spatial catalog, unavailable layers and issues |
| /products/{id}, /products/{id}/metadata, /products/{id}/verify, /products/{id}/preview | Metadata, integrity and bounded spatial data |

Inventory queries accept start and end months in YYYY-MM format, up to 120 months. Product requests reject query parameters. No arbitrary paths or source URLs are accepted.

~~~powershell
$api = 'http://127.0.0.1:8000/api/v1'
(Invoke-RestMethod "$api/health").data
(Invoke-RestMethod "$api/datasets?start=2022-08&end=2022-08").data.rainfall
$products = (Invoke-RestMethod "$api/products").data.products
$products | ForEach-Object { (Invoke-RestMethod "$api/products/$($_.id)/verify").data }
~~~

Success returns data and request_id. Failures expose a safe error code. A missing product returns 404. Integrity failures can return 409, invalid fields 422 and capacity errors 429. A checked report may still describe a scientifically incomplete job.

## Submission

Use application/json with POST /jobs/analysis, /jobs/workflow or /jobs/assessment. Processing supports Swat. A job ID is optional. An accepted request returns HTTP 202. Review current inputs before submission. Submitting creates local records.

~~~json
{"aoi":"swat","start":"2022-08","end":"2022-08"}
~~~

The example applies to analysis or workflow. A workflow can also specify month within the interval. Assessment requires source_job and accepts month and configuration. Keep all positive-weight inputs available. The UI checks source integrity and the feature stage before submitting.

Compact historical reports checked into Git are documentation. They are excluded from the runtime report and published-job indexes when the matching private processing directory is missing. Direct report verification still checks both the report digests and required products and returns an integrity failure when products are absent.

Poll the returned job identifier while queued or running. After an uncertain POST failure inspect jobs before retrying. A report export contains the API's sanitized JSON representation. Use the server verification endpoint for original file integrity. Print / PDF invokes the browser's print dialog. No PDF server is required.

See [Phase 2.7](phase-2-7.md) and [spatial product controls](phase-2-9.md).

## Phase 2.13 read-only analytics

Use GET under /api/v1/analytics. The standard data and request_id envelope and public field redaction apply. None of these routes submits jobs, downloads sources or writes reports.

| Suffix | Response in data |
|---|---|
| /summary | interval, rainfall, comparisons, quality, history, insights and boundary in one snapshot |
| /rainfall | Monthly statistics, source pins, class counts, completeness, annual and seasonal rows |
| /spatial | Swat AOI metadata and monthly footprint, sampled coverage and statistics |
| /comparisons | Both AOI definitions, per-month samples and Swat minus window means when complete |
| /quality | Required inputs and their checks, missing IDs, compatibility, readiness and risk status |
| /insights | Structured findings with text, source IDs or inventory checksum and an allowlisted navigation target |
| /history | Reviewed citation records, inventory digest, status and summary with record-level links |
| /districts | District names mapped to lists of observation IDs, inventory digest and status |

History and districts accept no query parameters. Other routes take optional start and end in YYYY-MM, inclusive, defaulting to August 2022. A start alone requests that month. End alone, reversed intervals, invalid months, repeated keys, unsupported keys or more than 24 months return HTTP 422. Examples in PowerShell follow.

~~~powershell
$root = 'http://127.0.0.1:8013/api/v1/analytics'
$study = (Invoke-RestMethod "$root/summary?start=2022-01&end=2022-12").data
$study.rainfall.annual
$study.comparisons.monthly
(Invoke-RestMethod "$root/history").data.summary.overlaps
~~~

Use your running instance's port. HTTP 200 can contain DATA_UNAVAILABLE. Missing or invalid inputs are listed in quality. Ambiguous or inconsistent research evidence can produce HTTP 409 ANALYTICS_UNVERIFIED. Unknown routes return 404. A response over the shared 1,000,000-byte data limit, an oversized citation source or more than 1,000 citation records returns 413. The API also checks directory sizes before scanning for duplicates. The limits are 248 rainfall, 32 elevation and 16 river directory entries, including receipts and unrelated entries. Use the offline CLI to inspect larger collections.

See [research methods and examples](phase-2-13.md).

## Session exports

POST /exports creates a session snapshot. GET /exports lists snapshots and GET /exports/{id} opens one. Append /verify, /json, /pdf or /csv. See [request and response formats](EXPORT_FORMATS.md). [Local service limits](SECURITY.md) apply to all routes.

## ML research

See [ML API contracts](ML_API_REFERENCE.md) for the local /ml routes, queued operations and six additional export categories. A finished matrix job can still report LABELS_REQUIRED.

## Monitoring

See the [monitor routes, job lifecycle and JSON requests](PHASE_5_ARCHITECTURE.md). The existing exports endpoint also accepts monitoring, hydrology, forecast, alert_history and geographic. Report dates describe the rainfall selection only. Other records retain their own timestamps. Empty inventories omit CSV.

## Backend verification on 2026-12-21

A temporary loopback server returned successful JSON data for 46 GET requests. Coverage included health, version, capabilities, readiness, Swat geometry and coverage, dataset checks, historical evidence, assessment configuration, job and report listings, environment layers, exports, ML inventories, monitoring views, all eight analytics views and the local product with metadata, verification and preview.

Invalid query and interval requests returned 422. Unknown products and endpoints returned 404. POST rejected an invalid job ID, unsupported export and empty assistant question with 422. A forecast request returned 409 FORECAST_MODEL_UNAVAILABLE. These checks used local files and did not submit new research jobs.

The targeted pytest run covered test_api.py, test_monitor.py, test_products.py and test_reporting.py. It passed 69 tests with two skips for unavailable Swat SRTM and HydroRIVERS inputs and one GDAL data configuration warning. Temporary job tests covered queue transitions, incomplete outcomes, duplicate IDs and damaged report rejection. These counts overlap the earlier regression suite. Public deployment and authentication remain outside the verified scope.

## Read-only smoke test

Start the [local server](INSTALLATION.md), then run these requests from another PowerShell terminal.

~~~powershell
$base = 'http://127.0.0.1:8000/api/v1'
Invoke-RestMethod "$base/info"
Invoke-RestMethod "$base/health"
Invoke-RestMethod "$base/readiness"
Invoke-RestMethod "$base/environment/layers"
curl.exe -i "$base/unknown-route"
~~~

Check the version and process status separately from missing inputs. The unknown API route should return a client error. Inspect the HTTP status before interpreting the body.
