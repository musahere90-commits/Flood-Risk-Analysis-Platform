# Phase 4 · FloodScope modelling verification

**Overall — PARTIALLY COMPLETE.** The research software is integrated and the genuine matrix is verified. Scientific model training, external validation and map publication are BLOCKED. No genuine performance scores or susceptibility output exist.

## Implementation and architecture

The repository contained the Phase 1 boundary investigation and Phase 2 registration, jobs, MCDA, research analytics, products, API and export engine. No separate Phase 3 report was found. The ml directory previously contained a placeholder. We retained native ES modules, Tornado, registration checks, GDAL grid handling, verified job artifacts, source checksums and the existing bounded queue. No second web service or database was added.

- COMPLETE for current evidence — [native support and predictor registry](ML_DATASET_CONSTRUCTION.md), matrix publication, integrity checks, dataset export and explicit missing-label handling.
- COMPLETE as tested software — [seven estimators](ML_MODEL_DEVELOPMENT.md), [buffered geographic splitting](SPATIAL_CROSS_VALIDATION.md), [evaluation](MODEL_EVALUATION.md), [explanations](MODEL_EXPLAINABILITY.md), [model storage](ML_MODEL_REGISTRY.md) and [mapping mechanics](SUSCEPTIBILITY_MAPPING.md). Tests used private synthetic examples for labelled work.
- PARTIALLY COMPLETE — [UI and services](PHASE_4_AI_ML_ARCHITECTURE.md). Live dataset path verified. The full path from real labels through review, training, comparison, model exports, activation and mapping cannot be validated with the available inputs.
- BLOCKED — [ground truth](FLOOD_GROUND_TRUTH_AND_LABELS.md), scientific generalization, calibration, prediction and full risk assessment.

## Genuine inspection and output

The provisional geoBoundaries Swat polygon is from 2019. Original CHIRPS August 2022 SHA-256 77339dd0f65c186483650c1b2c9bc9db68f94a4d37d34e94dbcb3d810fd7b259. Registered product swat-rain-202208-p210.rainfall.2022-08 reverified as 1dcc38727343d9559d5143d17dc09ad46afbadb3fd3482550512891ac345227f. Mean 180.83 mm/month across 193 valid native centres, EPSG:4326, 0.05 degrees.

POST /api/v1/ml/build created ml-cc4a2a35ba0643018997f65ca162312e, FINISHED with LABELS_REQUIRED. Its 26,427-byte record at data/processed/ml/datasets/ml-cc4a2a35ba0643018997f65ca162312e/record.json has SHA-256 d5bd3998e8f699603a84c90927fef2279de27899928f56dd2cbe831eddcbff9b. Adjacent sha256 and two data/processed/api-jobs markers were generated. All 193 targets are null, zero usable supervised samples. No confirmed positive or negative population can be inferred. No model or map was created. Eight historical citations lack verified coordinates. The proposed next-month study design requires reviewed September 2022 inundation and surveyed dry areas. This lag is an assumption requiring study review.

SRTM N34E072 and N35E072, HydroRIVERS Asia, qualified historical rainfall and surface derivatives are missing. Elevation, slope, aspect components, proximity and line density have product adapters. Additional land surface, hydrology and baseline predictors require separately reviewed aligned derivative inputs. No unsupported extrapolation or storm intensity was calculated.

## Evaluation, registry and safeguards

Logistic regression, decision tree, random forest, Extra Trees, gradient boosting, histogram gradient boosting and RBF SVM passed synthetic numerical round trips. Fold-specific scaling, disjoint groups, spatial blocks, geographic holdout, one-cell exclusion and exact target-copy rejection reduce leakage. These checks cannot detect all target proxies. Diagnostics include confusion, precision, recall, F1, accuracy, balanced accuracy, specificity, ROC and PR areas, average precision, prevalence and applicable Brier and calibration plots. Permutation, impurity where supported, redundancy, correlation and local logistic contributions are descriptive.

The separate training process accepts bounded JSON, one numerical thread per library and 240 seconds. Numeric snapshots avoid pickle. Local operator pins, checksum verification and independent holdout review gate activation. Job cancellation covers queued ML work only. Approved retrospective maps would include training locations. A reviewed map would still require separate external validation. See [scientific limitations](PHASE_4_SCIENTIFIC_LIMITATIONS.md).

## HTTP, reporting and browser checks

[Endpoint inventory](ML_API_REFERENCE.md) covers health, predictors, datasets, jobs, models, verification, artifacts, comparison, evaluation, explanation, events, activation and maps. On port 8040 the genuine train request returned HTTP 409 VERIFIED_LABELS_REQUIRED. Model and map inventories were empty. ML dataset, experiment, comparison, evaluation, explanation and map reports use session exports. The live dataset report passed independent SHA-256 checks for PDF, CSV and JSON. Other report categories need corresponding reviewed artifacts for real-world verification.

WebView2 opened the existing dashboard and the ML page at 1440×900, 1280×800, 820×1180 and 390×844. No document overflow was observed. The verified rainfall layer remained available. The mobile dataset detail opened. An initially disconnected dataset report button was fixed, regression tested and rechecked through Reports Center. [Screenshot](screenshots/ml-research.png). No genuine fitted-model visual was available to test.

## Regression and preservation

- Python 3.10 with existing scikit-learn 1.7.2. Full pytest run 387 passed, 0 failed, 15 skipped, 14 warnings in 91.01 seconds. Eleven skips concern missing environmental or combined inputs, two require Rasterio and two database configuration. Direct test fits emitted threadpoolctl warnings about Intel and LLVM OpenMP coexistence. Worker isolation limits impact but does not establish Linux compatibility.
- Node setup and frontend tests 44 passed, 0 failed, 0 skipped. Combined 431 passed, 0 failed, 15 skipped. Synthetic success provides no empirical model accuracy.
- The workstation used the existing Anaconda pytest fallback described in the project. No installation, database operation, commit, push or branch change. Git master at 9c334f4c13181153c107ca2fb5796301a2f57b40. Before 5 modified tracked, 172 untracked. After 5 modified tracked, 194 untracked. Both 0 staged and 0 deleted. Protected originals, receipt, published reports, citation records and provisional boundary were preserved.

## File inventory

Created ml/__init__.py, ml/samples.py, ml/learning.py, ml/registry.py, ml/mapping.py, ml/worker.py, gis/api/modelling.py, frontend/src/ml.mjs, tests/test_ml.py, docs/screenshots/ml-research.png and the twelve Phase 4 documents linked here including this report. Four ignored local output files are described above.

Modified README.md, requirements.txt, docs/API.md, frontend/src/{api,app,exports,jobs,ui}.mjs, frontend/src/style.css, gis/api/{app,exports,paper,service}.py, tests/frontend.test.mjs and tests/test_api.py.

## Next decision

Select a scientifically justified target period and survey protocol. Obtain independent geolocated coverage including confirmed dry observations. Specify holdout geography, sampling controls and acceptance criteria before fitting. Reassess predictor vintage, spatial dependence and imbalance. Repeat the full approved workflow on genuine evidence before interpreting any score.
