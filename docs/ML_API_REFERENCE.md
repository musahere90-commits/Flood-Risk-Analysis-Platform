# ML API REFERENCE

All resources are relative to http://127.0.0.1:8000/api/v1. Use the same loopback policy as [the GIS API](API.md). No query strings or user file paths are accepted. JSON responses include data and request_id. All POST jobs require application/json. A 202 response means accepted. Poll the returned job ID. Executable code, arbitrary URLs, credentials and estimator uploads are never accepted.

| GET | Result |
|---|---|
| /ml/health | Estimator library version, local label pin and active ID |
| /ml/overview, /ml/predictors | Current products, registry summary or predictor requirements |
| /ml/datasets, /ml/models, /ml/maps, /ml/events | Version inventories |
| /ml/jobs/{id} | Execution, outcome, failure or cancellation |
| /ml/{datasets,models,maps}/{id} | Checked metadata and records |
| /ml/{datasets,models,maps}/{id}/verify | Stored byte integrity only |
| /ml/models/{id}/evaluation, /explanation, /compare | Diagnostics, contributions and matching experiments |
| /ml/models/{id}/artifact | Data-only model JSON |
| /ml/maps/{id}/score, /class | Authorized research GeoTIFF attachments |

## Submit

~~~powershell
$api = 'http://127.0.0.1:8000/api/v1'
$overview = (Invoke-RestMethod "$api/ml/overview").data
$overview.products
$body = @{products=@('swat-rain-202208-p210.rainfall.2022-08')} | ConvertTo-Json
$job = (Invoke-RestMethod "$api/ml/build" -Method Post -ContentType application/json -Body $body).data.job
(Invoke-RestMethod "$api/ml/jobs/$job").data
~~~

Build generates a new record. Use only IDs from your catalog. POST /ml/train accepts dataset, family and parameters (defaults via overview). Options are split, holdout, folds, block, C, seed, trees and depth. POST /ml/activate and /ml/predict accept model. POST /ml/deactivate and /ml/jobs/{id}/cancel accept an empty object. Cancellation applies only to queued jobs. IDs identify the resulting resources. 404 means missing, 409 means ineligible or integrity failure, 422 means invalid parameters, 429 indicates capacity and 503 indicates unavailable infrastructure.

## Exports

POST /exports accepts type and id. Use ml_dataset with a dataset ID, ml_experiment, ml_comparison, ml_evaluation or ml_explanation with a model ID, and ml_map with a map ID. Open a resource in ML Research to create its report, then use Reports Center for checked PDF, CSV or JSON. JSON preserves full structured metadata. A matrix report cannot have a fitted model or scores before training. See [formats](EXPORT_FORMATS.md).
