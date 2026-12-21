# Local configuration

Set process variables in PowerShell before startup. The example file is a reference. Keep FLOOD_API_BASE at /api/v1 for same-origin requests. Leave FLOOD_MONITOR_CONFIG as an empty JSON object for defaults. Keep DATABASE_URL unset unless using the optional database loader. Never put a DSN into browser settings or logs.

Use --host 127.0.0.1 --port 8000. Tornado serves frontend and API together. Keep local job storage writable and private. Check /api/v1/health for transport and /api/v1/datasets for input readiness. If a layer is missing inspect registration and time coverage before recomputing. See [deployment](DEPLOYMENT.md) and [installation troubleshooting](INSTALLATION.md).

## Running with defaults

The Python entry points read process variables directly. Copying .env.example does not load it. For a local PowerShell session use the following from the repository root with the GIS environment active.

~~~powershell
$env:FLOOD_API_BASE = '/api/v1'
$env:FLOOD_MONITOR_CONFIG = '{}'
python -m gis.api.app --host 127.0.0.1 --port 8000 --limit 16384
~~~

Port range is 1 through 65535. The body limit is in bytes, from 1 through 1048576. For separate local servers the dashboard accepts an absolute HTTP API base ending in /api/v1 on localhost or 127.0.0.1 with an explicit port. On the API server set --origin to the exact browser origin, for example http://127.0.0.1:3000. Leave it omitted for same-origin use. Invalid API bases cause INVALID_API_BASE on the dashboard request even when health succeeds.

## Inputs and optional services

| Variable | Default and scope |
|---|---|
| FLOOD_RAW | data/raw for CLI commands that support a raw root. This does not relocate every API or job path. |
| FLOOD_LOG | INFO for GIS CLI and pipeline logging. The API configures INFO independently. |
| FLOOD_CONNECT_TIMEOUT, FLOOD_READ_TIMEOUT | 8 and 45 seconds in gis/acquire.py. Each must be positive and at most 300. |
| FLOOD_ATTEMPTS | 3 attempts, integer from 1 through 5 for acquisition. |
| EARTHDATA_TOKEN | Optional private NASA credential for intake. Supply only to the acquiring process. |
| DATABASE_URL | Optional postgresql+psycopg URL with a database name. Use an isolated project database. |
| FLOOD_MONITOR_CONFIG | JSON object. Defaults are interval_minutes 0, probe false, notifications false and rules empty. Zero disables scheduling. Enabled intervals are integer minutes from 15 through 10080. |
| FLOOD_MONITOR_FEED_SHA256 | Reviewed data/interim/monitor-feed.json |
| FLOOD_ML_LABELS_SHA256, FLOOD_ML_REVIEW_SHA256 | Reviewed data/interim/ml-labels.json and ml-review.json respectively |
| FLOOD_ML_&lt;PREDICTOR&gt;_SHA256 | Uppercase a key from ml/samples.py EXTRA for data/interim/ml-&lt;lowercase_key&gt;.json. Keep underscores. |

Digest settings default to unset. Use 64 lowercase hexadecimal characters from an independently reviewed file. Matching bytes alone do not validate scientific claims. Keep private inputs outside Git.

## Test-only settings

Leave FLOOD_TEST_WRITE unset for ordinary testing. The database write test requires rollback mode and a dedicated DATABASE_URL. FLOOD_RIVER_TERMS must only be set to accepted after actual terms review. FLOOD_TEST_START and FLOOD_TEST_END select the combined workflow test months, defaulting to 2022-08 and 2022-09.
