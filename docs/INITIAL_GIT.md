# Initial Git snapshot

~~~~
master
9c334f4c13181153c107ca2fb5796301a2f57b40
origin	https://github.com/musahere90-commits/Flood-Risk-Analysis-Platform.git (fetch)
origin	https://github.com/musahere90-commits/Flood-Risk-Analysis-Platform.git (push)
## master...origin/master
 M .gitignore
 M README.md
 M data/README.md
 M docs/phase-1-authoritative-boundary-source-investigation.md
 M package.json
?? .env.example
?? .github/ISSUE_TEMPLATE/correction.md
?? .github/ISSUE_TEMPLATE/dataset.md
?? .github/workflows/quality.yml
?? CHANGELOG.md
?? CONTRIBUTING.md
?? RELEASE_NOTES.md
?? backend/app/database/001_initial.sql
?? backend/app/database/__init__.py
?? backend/app/database/__main__.py
?? backend/app/database/ingest.py
?? data/areas-of-interest.json
?? data/checksums.sha256
?? data/datasets.json
?? data/download-manifest.json
?? data/sample/synthetic-monthly-mm.csv
?? docs/ADVANCED_ANALYTICS.md
?? docs/ALERT_ENGINE.md
?? docs/API.md
?? docs/ARCHITECTURE.md
?? docs/BACKEND_RELIABILITY.md
?? docs/CI_CD.md
?? docs/DATA_PROVIDER_INTEGRATION.md
?? docs/DATA_QUALITY.md
?? docs/DATA_SOURCES.md
?? docs/DEPLOYMENT.md
?? docs/ENVIRONMENTAL_MONITORING.md
?? docs/EXPORT_FORMATS.md
?? docs/FLOODSCOPE_AI_ASSISTANT.md
?? docs/FLOODSCOPE_V1_FINAL_REPORT.md
?? docs/FLOOD_FORECASTING.md
?? docs/FLOOD_GROUND_TRUTH_AND_LABELS.md
?? docs/GEOGRAPHIC_DECISION_SUPPORT.md
?? docs/HISTORICAL_FLOOD_INTELLIGENCE.md
?? docs/HYDROLOGICAL_MONITORING.md
?? docs/INSTALLATION.md
?? docs/ML_API_REFERENCE.md
?? docs/ML_DATASET_CONSTRUCTION.md
?? docs/ML_MODEL_DEVELOPMENT.md
?? docs/ML_MODEL_REGISTRY.md
?? docs/MODEL_EVALUATION.md
?? docs/MODEL_EXPLAINABILITY.md
?? docs/MONITORING_SCHEDULER.md
?? docs/NOTIFICATION_ARCHITECTURE.md
?? docs/PERFORMANCE.md
?? docs/PHASE_2_13_REPORT.md
?? docs/PHASE_2_14_REPORT.md
?? docs/PHASE_2_15_REPORT.md
?? docs/PHASE_2_16_REPORT.md
?? docs/PHASE_2_17_REPORT.md
?? docs/PHASE_4_AI_ML_ARCHITECTURE.md
?? docs/PHASE_4_FINAL_REPORT.md
?? docs/PHASE_4_SCIENTIFIC_LIMITATIONS.md
?? docs/PHASE_5_ARCHITECTURE.md
?? docs/PHASE_5_FINAL_REPORT.md
?? docs/PHASE_5_SCIENTIFIC_LIMITATIONS.md
?? docs/QUALITY_ASSURANCE.md
?? docs/RAINFALL_MONITORING.md
?? docs/RELEASE_CHECKLIST.md
?? docs/REPORTING_ENGINE.md
?? docs/RESEARCH_INSIGHTS.md
?? docs/ROADMAP.md
?? docs/SCIENTIFIC_LIMITATIONS.md
?? docs/SECURITY.md
?? docs/SPATIAL_CROSS_VALIDATION.md
?? docs/SPATIAL_INTELLIGENCE.md
?? docs/SUSCEPTIBILITY_MAPPING.md
?? docs/TESTING.md
?? docs/areas-of-interest.md
?? docs/data-compatibility-report.md
?? docs/data-inventory-report.md
?? docs/data-management.md
?? docs/data-quality-report.md
?? docs/data-rainfall-report.md
?? docs/data-readiness-report.md
?? docs/data-source-register.md
?? docs/geographic-validation-report.md
?? docs/geospatial-data-validation.md
?? docs/manual-data-acquisition.md
?? docs/phase-2-13.md
?? docs/phase-2-3.md
?? docs/phase-2-4.md
?? docs/phase-2-5.md
?? docs/phase-2-6.md
?? docs/phase-2-7.md
?? docs/phase-2-8.md
?? docs/phase-2-9-genuine-data-verification.md
?? docs/phase-2-9.md
?? docs/phase-2-data-engineering-report.md
?? docs/screenshots/map-1280x800.png
?? docs/screenshots/ml-research.png
?? docs/screenshots/monitor.png
?? docs/screenshots/overview-1440x900.png
?? docs/screenshots/overview-390x844.png
?? docs/screenshots/rc-analysis.png
?? docs/screenshots/rc-datasets.png
?? docs/screenshots/rc-evidence.png
?? docs/screenshots/rc-jobs.png
?? docs/screenshots/rc-map.png
?? docs/screenshots/rc-overview.png
?? docs/screenshots/rc-reports.png
?? docs/screenshots/reports-820x1180.png
?? docs/screenshots/research-analysis-1440x900.png
?? docs/screenshots/research-comparison-mobile.png
?? docs/screenshots/research-evidence-1280x800.png
?? frontend/src/analytics.mjs
?? frontend/src/api.mjs
?? frontend/src/app.mjs
?? frontend/src/exports.mjs
?? frontend/src/index.html
?? frontend/src/jobs.mjs
?? frontend/src/layers.mjs
?? frontend/src/map.mjs
?? frontend/src/ml.mjs
?? frontend/src/monitor.mjs
?? frontend/src/pages.mjs
?? frontend/src/style.css
?? frontend/src/ui.mjs
?? gis/__init__.py
?? gis/__main__.py
?? gis/acquire.py
?? gis/alignment.py
?? gis/analysis/__init__.py
?? gis/analysis/features.py
?? gis/analysis/intelligence.py
?? gis/analysis/jobs.py
?? gis/analysis/pipeline.py
?? gis/analysis/rainfall.py
?? gis/analysis/spatial.py
?? gis/analysis/terrain.py
?? gis/analysis/vectors.py
?? gis/api/__init__.py
?? gis/api/analytics.py
?? gis/api/app.py
?? gis/api/exports.py
?? gis/api/modelling.py
?? gis/api/monitor.py
?? gis/api/paper.py
?? gis/api/products.py
?? gis/api/schemas.py
?? gis/api/service.py
?? gis/assessment/__init__.py
?? gis/assessment/cli.py
?? gis/assessment/model.py
?? gis/assessment/spatial.py
?? gis/coverage.py
?? gis/data.py
?? gis/environment.py
?? gis/events.py
?? gis/intake.py
?? gis/inventory.py
?? gis/monitoring.py
?? gis/pipeline.py
?? gis/quality.py
?? gis/raster.py
?? gis/registry.py
?? gis/reporting.py
?? gis/vector.py
?? gis/workflow.py
?? ml/__init__.py
?? ml/learning.py
?? ml/mapping.py
?? ml/registry.py
?? ml/samples.py
?? ml/worker.py
?? reports/analysis/swat-2-4/checksums.sha256
?? reports/analysis/swat-2-4/report.json
?? reports/analysis/swat-2-4/report.md
?? reports/analysis/swat-2-5/checksums.sha256
?? reports/analysis/swat-2-5/report.json
?? reports/analysis/swat-2-5/report.md
?? reports/analysis/swat-2-6-24/checksums.sha256
?? reports/analysis/swat-2-6-24/report.json
?? reports/analysis/swat-2-6-24/report.md
?? reports/analysis/swat-2-6-25/checksums.sha256
?? reports/analysis/swat-2-6-25/report.json
?? reports/analysis/swat-2-6-25/report.md
?? reports/analysis/swat-2-6/checksums.sha256
?? reports/analysis/swat-2-6/report.json
?? reports/analysis/swat-2-6/report.md
?? reports/analysis/swat-rain-202208-p210/checksums.sha256
?? reports/analysis/swat-rain-202208-p210/report.json
?? reports/analysis/swat-rain-202208-p210/report.md
?? reports/data-compatibility/compatibility.json
?? reports/data-inventory/inventory.json
?? reports/data-quality/quality.json
?? reports/data-rainfall/rainfall.json
?? reports/data-readiness/readiness.json
?? reports/geographic-validation/coverage.json
?? requirements.txt
?? tests/check_docs.py
?? tests/frontend.test.mjs
?? tests/test_acquire.py
?? tests/test_alignment.py
?? tests/test_analysis.py
?? tests/test_aoi_config.py
?? tests/test_api.py
?? tests/test_assessment.py
?? tests/test_coverage.py
?? tests/test_data.py
?? tests/test_database.py
?? tests/test_gis.py
?? tests/test_integration.py
?? tests/test_intelligence.py
?? tests/test_inventory.py
?? tests/test_ml.py
?? tests/test_monitor.py
?? tests/test_pipeline.py
?? tests/test_products.py
?? tests/test_registration.py
?? tests/test_reporting.py
?? tests/test_workflow.py
History
9c334f4 Complete Phase 1 flood risk project setup and boundary investigation
Tags
Ignore
/data/raw/**
!/data/raw/**/
!/data/raw/**/.gitkeep
/data/interim/**
!/data/interim/.gitkeep
/data/processed/**
!/data/processed/.gitkeep
/gis/rasters/
/ml/models/
.env
.venv/
node_modules/
__pycache__/
.env.*
!.env.example
.pytest_cache/
*.py[cod]
*.part
*.tif
*.tiff
*.hgt
*.nc
*.gpkg
*.shp
*.zip
*.pem
*.key
Workflow
name: FloodScope quality
on: [push, pull_request, workflow_dispatch]
permissions:
  contents: read
jobs:
  regression:
    runs-on: ubuntu-24.04
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v6.0.3
        with:
          persist-credentials: false
      - uses: actions/setup-python@v6.2.0
        with:
          python-version: '3.11'
      - uses: actions/setup-node@v6.4.0
        with:
          node-version: '22'
          package-manager-cache: false
      - name: Install GIS tools and check dependencies
        run: |
          sudo apt-get update
          sudo apt-get install -y --no-install-recommends gdal-bin
          python -m pip install -r requirements.txt
          python -m pip check
          gdalinfo --version
      - name: Syntax and documentation
        run: |
          python -m compileall -q backend gis tests
          for module in frontend/src/*.mjs; do node --check "$module"; done
          python tests/check_docs.py
      - name: Public provisional AOI only
        run: |
          python - <<'PY'
          import hashlib, json, pathlib, subprocess
          entry = json.loads(pathlib.Path("data/datasets.json").read_text())["geo2019"]
          url = entry["url"]
          if not url.startswith("https://www.geoboundaries.org/data/snapshots/"):
              raise ValueError("unexpected provider")
          body = subprocess.check_output(["curl","--proto","=https","--fail","--silent","--show-error","--max-time","60","--max-filesize","2000000",url])
          if hashlib.sha256(body).hexdigest() != "fb910d85daf6eef60cc67fb32a1a568174067dcf6cc5654629c8a06b7328bbb0":
              raise ValueError("boundary mismatch")
          with open("data/raw/boundaries/geoBoundaries-PAK-ADM2.geojson","xb") as out:
              out.write(body)
          PY
      - run: npm test
      - run: python -m pytest -q -rs --junitxml=pytest.xml
~~~~
