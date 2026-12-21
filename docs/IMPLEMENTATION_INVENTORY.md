# Implementation inventory

See the [module and phase index](SOURCE_INDEX.md). Verification refers to local software checks within the named scope.

| Feature | Files | Implementation | Verification | Issue | Final action |
|---|---|---|---|---|---|
| 1 District investigation | gis/coverage.py, gis/vector.py | COMPLETE | COMPLETE | Provisional geometry | Retain caveat |
| 2 Acquisition and registry | gis/acquire.py, gis/intake.py, gis/registry.py | COMPLETE | PARTIALLY COMPLETE | Offline provider access | Recheck downloads |
| Raster and vector analysis | gis/raster.py, gis/analysis/terrain.py, vectors.py | COMPLETE | PARTIALLY COMPLETE | DEM and rivers unavailable | Register licensed originals |
| Monthly rain | gis/analysis/rainfall.py, tests/test_products.py | COMPLETE | COMPLETE | Single month | Limit inference |
| Combined screening | gis/assessment/model.py | COMPLETE | BLOCKED | Missing alignment inputs | Verify common support |
| Database ingest | backend/app/database/ingest.py | COMPLETE | BLOCKED | No test DSN | Run rollback integration |
| Jobs, downloads and reporting | gis/api/app.py, service.py, exports.py, paper.py | COMPLETE | COMPLETE | Session lifetime | Save exports locally |
| Browser workspaces | frontend/src/app.mjs, ui.mjs, map.mjs | COMPLETE | PARTIALLY COMPLETE | No fresh visual pass | Inspect all eleven routes and mobile layouts |
| 3 Historical and spatial intelligence | gis/analysis/intelligence.py, gis/api/analytics.py | PARTIALLY COMPLETE | PARTIALLY COMPLETE | Sparse evidence, no standalone Phase 3 acceptance report | Check coverage before comparison |
| 4 Matrix, evaluation and model registry | ml/samples.py, learning.py, registry.py | COMPLETE | PARTIALLY COMPLETE | Synthetic evaluation | Review independent labels |
| Prediction and mapping | ml/mapping.py, ml/worker.py | COMPLETE | BLOCKED | No validated model | Withhold genuine maps |
| 5 Monitoring and alerts | gis/monitoring.py, gis/api/monitor.py | PARTIALLY COMPLETE | PARTIALLY COMPLETE | Offline records only | Check timestamps and thresholds |
| Decision support | frontend/src/monitor.mjs, gis/api/monitor.py | PARTIALLY COMPLETE | PARTIALLY COMPLETE | Limited local context | Keep research labels |
| Operational forecasting | gis/api/monitor.py | NOT IMPLEMENTED | BLOCKED | Readiness gate only | Withhold predictions |
| Official warnings | No official integration | NOT IMPLEMENTED | NOT APPLICABLE | Outside project | Refer to authorities |
| CI | .github/workflows/tests.yml | COMPLETE | BLOCKED | Hosted run unavailable | Verify on GitHub |

| Decision-support service | Files | Implementation | Verification | Issue | Final action |
|---|---|---|---|---|---|
| Cited decision notes and geographic context | gis/monitoring.py, gis/api/monitor.py | COMPLETE | COMPLETE | Historical support only | Preserve dates and caveats |
| Local question answering | gis/api/monitor.py, frontend/src/monitor.mjs | COMPLETE | PARTIALLY COMPLETE | Topic rules, browser interaction unverified | Check follow-ups visually |
| Geographic exports | gis/api/exports.py, gis/api/monitor.py | COMPLETE | COMPLETE | Session-only downloads | Save reports before restart |
| Quantitative impact estimates | gis/api/monitor.py | NOT IMPLEMENTED | BLOCKED | No validated hazard or exposure and vulnerability inputs | Withhold estimates |

See [decision-support checks](GEOGRAPHIC_DECISION_SUPPORT.md).
