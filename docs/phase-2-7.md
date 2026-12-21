# Phase 2.7 local backend

The API serves a single trusted Windows workstation. It uses Tornado 6.5 (tested with 6.5.8), the existing GIS Python environment, GDAL tools and project raw directory. No separate database or web server is required. Tornado does not generate an OpenAPI contract automatically. This document and tests/test_api.py describe the v1 contract.

## Start and check

Use an Anaconda PowerShell prompt with the existing environment.

~~~powershell
# Run from the repository root (.) with your GIS Python environment active.
python -m gis.api.app --host 127.0.0.1 --port 8000
~~~

In another PowerShell window, run

~~~powershell
$api = 'http://127.0.0.1:8000/api/v1'
Invoke-RestMethod "$api/health"
(Invoke-RestMethod "$api/readiness").data
(Invoke-RestMethod "$api/datasets/rainfall/completeness?start=2022-07&end=2022-08").data
(Invoke-RestMethod "$api/reports/swat-2-6/verify").data
~~~

Use Ctrl+C to stop. Allow running jobs to finish. Run only one server per repository. Avoid concurrent CLI publication or intake while processing. Keep the report, marker and source directories writable only by trusted users.

## HTTP contract

GET returns 200 and accepted JSON POST returns 202. Success has data (an object) and request_id (a unique string also in X-Request-ID). For example

~~~json
{"data":{"status":"OK"},"request_id":"54c71099e49b4643b500abc99c5f7408"}
~~~

Errors have the following form

~~~json
{"error":{"code":"UNKNOWN_JOB"},"request_id":"example"}
~~~

Application errors include 400 INVALID_JSON, 403 HOST_DENIED or ORIGIN_DENIED, 404 UNKNOWN_JOB, UNKNOWN_AOI, UNKNOWN_DATASET or REPORT_UNAVAILABLE, 405 METHOD_NOT_ALLOWED, 409 DUPLICATE_JOB or INTEGRITY_FAILURE, 413 BODY_TOO_LARGE, 415 JSON_REQUIRED, 422 INVALID_FIELDS, INVALID_CONFIGURATION, INVALID_ID, INVALID_INTERVAL, INVALID_MONTH, INVALID_SOURCE or UNSUPPORTED_PROCESSING_AOI, 429 JOB_CAPACITY or SERVICE_BUSY and 500 SERVICE_FAILURE. Malformed HTTP or oversized transfers can be rejected by Tornado before JSON handling.

All routes below are relative to /api/v1. Dataset and readiness GET requests accept start and end as inclusive YYYY-MM values in the CHIRPS era, at most 120 months. August 2022 is a demonstration default. An omitted end equals start. Use the same interval for detail queries.

| GET | Returned data |
|---|---|
| /health, /info, /capabilities | Process health, backend and API versions, supported submissions, stages and worker load |
| /readiness, /datasets/readiness, /analysis/readiness, /assessment/readiness | Shared input gate, scope and blockers. Assessment additionally requires an intact source job and passes through the engine's own checks |
| /aois, /aois/{id}, /aois/{id}/coverage | Read-only configuration, boundary reference or bbox, nominal and observed elevation evidence |
| /datasets | Live inventory with files, boundary, source attribution, verification milestones and coverage |
| /datasets/{dataset_id} | One inventory record. Use the entire dataset_id including its slash, for example /datasets/chirps/chirps-v3.0.2022.08.tif |
| /datasets/quality, /datasets/compatibility, /datasets/missing | Quality checks, alignment evidence, absent IDs and blockers |
| /datasets/rainfall/completeness, /datasets/elevation/coverage, /datasets/rivers/validation | Monthly counts and gaps, terrain evidence and river validation records |
| /assessment/configuration | Default weights, normalized weights, thresholds and coverage policy |
| /jobs, /reports | ids array of recorded jobs or published report candidates |
| /jobs/{id}, /jobs/{id}/status | Execution state, type, interval, timestamps, outcome or safe error category |
| /jobs/{id}/report, /reports/{id} | Verified JSON report projection including context, stages and limitations |
| /jobs/{id}/verify, /reports/{id}/verify | Deep integrity check including recorded inputs and linked sources |
| /analysis/jobs/{id}, /assessment/jobs/{id} | Type-specific status. Append /results for stage summaries or /report for report detail |

The Swat polygon remains provisional (geoBoundaries 2019). The development window is available for inspection. Submission is restricted to Swat. Health can be OK while readiness reports environment DATA_UNAVAILABLE, analysis BLOCKED and assessment BLOCKED. Historical evidence may still be processed. Null coverage means unmeasured. A verified incomplete report remains incomplete. Re-run after intake to evaluate new evidence.

## Submitting jobs

Send Content-Type application/json. Unknown fields and duplicate JSON keys are rejected. All jobs accept optional aoi (swat) and job (1–60 ASCII letters, digits, underscores or hyphens, starting with a letter or digit, excluding reserved device names). Omit job for a generated identifier.

| POST | Additional JSON fields |
|---|---|
| /jobs/analysis or /analysis/run | Optional start and end |
| /jobs/workflow | Optional start, end and screening month within the interval. Uses default screening configuration |
| /jobs/assessment or /assessment/run | Required source_job from Phase 2.4, optional month and configuration |

Assessment configuration accepts a weights object keyed by existing indicator names, increasing thresholds inside (0,1), minimum_coverage in (0,1] and perturbation in (0,1). The existing model validates and normalizes weights. All positive-weight indicators must be available. Screening remains exploratory and uncalibrated. No probability or complete risk estimate is supported.

~~~powershell
$api = 'http://127.0.0.1:8000/api/v1'
$body = @{start='2022-08';end='2022-08'} | ConvertTo-Json
$run = (Invoke-RestMethod "$api/jobs/workflow" -Method Post -ContentType application/json -Body $body).data
$id = $run.job
do {
    Start-Sleep -Seconds 2
    $state = (Invoke-RestMethod "$api/jobs/$id/status").data
} while ($state.status -in 'QUEUED','RUNNING')
$state
if ($state.status -eq 'FINISHED') {
    (Invoke-RestMethod "$api/reports/$id/verify").data
    (Invoke-RestMethod "$api/analysis/jobs/$id-24/results").data
    (Invoke-RestMethod "$api/assessment/jobs/$id-25/results").data
}
~~~

A separate assessment request can use an existing verified analysis job.

~~~powershell
$body = @{source_job='swat-2-6-24';configuration=@{minimum_coverage=0.95}} | ConvertTo-Json -Depth 4
Invoke-RestMethod "$api/assessment/run" -Method Post -ContentType application/json -Body $body
~~~

## Operations and safeguards

The Tornado adapter validates HTTP policy, schemas.py checks inputs and filters responses, and service.py delegates to inventory.build, data.documents, analysis.pipeline, assessment.cli and workflow.main. The CLI remains responsible for registration, provider access, licensing and advanced settings. See [Phase 2.6](phase-2-6.md).

One worker accepts two outstanding jobs total. One separate reader handles up to eight outstanding service requests. Inventory and checksum requests can be expensive. Poll sparingly. Progress is stage-based (QUEUED, RUNNING, FINISHED or FAILED). Inspect outcome separately for PARTIALLY_COMPLETE, DATA_UNAVAILABLE, INCOMPLETE or SCREENED. PUBLISHED identifies existing disk reports. API markers in data/processed/api-jobs survive restart. A missing completion marker produces INTERRUPTED_OR_UNKNOWN. Verify any published report separately and use a fresh ID for retries. The service never resumes automatically. Workflow IDs reserve -24 and -25 children during execution. Reports stay under reports/analysis and outputs under data/processed/analysis. Preserve both for verification.

Use --origin http://localhost:3000 only for a trusted local browser client. Cross-origin access is disabled by default. --limit sets the application body limit in bytes (default 16384). Only loopback hostnames are allowed. Logs contain request IDs, route categories, timing and job outcomes. No upload, raw download, URL fetch, database, shell or arbitrary path interface is provided. Reports are filtered projections. Use the CLI for original artifacts. No authentication, TLS, distributed lock or tenant isolation is provided. Do not expose through a tunnel or proxy.

Run python -m pytest -q tests/test_api.py in the configured test environment. Tests use temporary publication directories and an empty environmental inventory. They exercise real offline engines without creating observations.
