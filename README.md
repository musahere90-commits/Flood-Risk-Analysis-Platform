# FloodScope · Flood Risk Analysis Platform

**v1.0.0 | Local research build** · [Release notes](RELEASE_NOTES.md) · [Release verification](docs/FLOWSCOPE_GITHUB_FINAL_REPORT.md)

FloodScope is a local geospatial research workspace for Khyber Pakhtunkhwa, Pakistan. It brings environmental measurements, published flood observations and processing evidence into one interface. The first study area is Swat.

**Independent portfolio research.** FloodScope describes historical evidence. It does not produce operational forecasts, issue official government warnings or send operational alerts. Consult PDMA or NDMA for official guidance.

![FloodScope overview with the August 2022 rainfall map and native-cell distribution](docs/screenshots/rc-overview.png)

[Run locally](#quick-start) · [Dashboard gallery](#dashboard-gallery) · [API](docs/API.md) · [Tests](#regression-checks) · [Data sources](docs/DATA_SOURCES.md)

## System and documentation

| Layer | Implementation |
|---|---|
| Browser | Native JavaScript modules, hash navigation, CSS and SVG maps. Pages request JSON from the same origin. |
| Backend | Python and Tornado serve static assets and the versioned API. A bounded worker handles local jobs. |
| GIS | GeoPandas, Shapely and PyProj handle geometries. NumPy, Rasterio and GDAL support raster analysis. |
| Research | Pandas and scikit-learn support matrix preparation and evaluation when labels are available. |
| Storage | Local files and SHA-256 manifests. PostgreSQL with PostGIS is optional for database ingestion. |

~~~mermaid
flowchart LR
  Browser[Native ES modules] --> API[Tornado on loopback]
  API --> Reader[Analytics and report snapshots]
  API --> Queue[Local jobs]
  Queue --> GIS[GDAL and Python GIS]
  Queue --> ML[Scikit-learn research]
  GIS --> Products[Verified local products]
  Products --> Reader
  Products --> ML
  API --> Monitor[Observation checks and research alerts]
~~~

[Developer and user guides](docs/README.md) | [Security](SECURITY.md) | [Data rights](docs/DATA_PUBLICATION_POLICY.md)

The five planned stages are closed for this release assessment. The [inventory](docs/IMPLEMENTATION_INVENTORY.md) distinguishes delivered software from blocked scientific outputs. The Command Center reviews historical coverage and data gaps. It has no verified live feed.

## The research problem

Rainfall, terrain, river networks and incident reports have different spatial precision and time coverage. A map alone can hide missing inputs. FloodScope links each supported layer to a processing job, source metadata and checksums, and explains why other layers are unavailable.

### Objectives and example uses

- **Reproduce a result.** Trace the August 2022 rainfall mean from a source receipt to native raster cells and a checksummed report.
- **Investigate a historical event.** Compare district citations and flag possible overlaps before interpreting counts.
- **Evaluate model readiness.** Inspect predictors and missing targets before attempting spatial validation.

## Explore the workspace

| Page | What to inspect |
|---|---|
| Overview | Required input counts, published products, verified rainfall, jobs and readiness |
| Command Center | Historical observations, research flags, decision notes and the local evidence assistant |
| Geospatial Map | Swat and the development window, layer visibility, opacity, source details and units |
| Dataset Center | Monthly completeness, acquisition, registration, validation, quality and blockers |
| Historical Evidence | Search and filter citations by date or district and inspect overlapping publications |
| Analysis Center | Native rainfall distribution, district citation counts, processing and stage reports |
| Assessment Center | Source integrity, feature eligibility and provisional indicator weights |
| ML Research | Build predictor matrices, review label support and inspect eligible spatial experiments |
| Workflow Monitor | Job status, scientific outcomes, execution dates and linked records |
| Reports Center | Inspect job reports, generate research snapshots and verify PDF, CSV and JSON downloads |
| About Project | Research scope, methodology, providers and limitations |

## Research workflow

Start with the [installation guide](docs/INSTALLATION.md) and [dataset onboarding](docs/DATA_SOURCES.md). Inspect the provisional AOI, check source registration, compare samples, then create a [research report](docs/REPORTING_ENGINE.md). Follow the [export contract](docs/EXPORT_FORMATS.md) to verify downloaded bytes. Report integrity and scientific completeness are evaluated separately.

Before sharing a change run the [regression suites](docs/TESTING.md). The [GitHub Actions workflow](docs/CI_CD.md) checks the repository on push and pull request. Its hosted run is pending. Review [deployment limits](docs/DEPLOYMENT.md), the [release checklist](docs/RELEASE_CHECKLIST.md) and [roadmap](docs/ROADMAP.md).

## ML research

[Workspace and architecture](docs/PHASE_4_AI_ML_ARCHITECTURE.md) | [Dataset and label requirements](docs/FLOOD_GROUND_TRUTH_AND_LABELS.md)

A historical local matrix contained 193 August rainfall measurements and no independently validated flood labels. Generated matrices are not included in the repository. Training and susceptibility mapping remain blocked. Synthetic fixtures exercise software behavior only.

## Analysis examples

In **Analysis Center**, choose a study interval, compare Swat with the development window and inspect native-cell distributions, footprint, missing months and source checks. **Historical Evidence** links publication and district summaries back to reviewed observations. The review queue retains possible overlaps for manual investigation.

[Research walkthrough and methods](docs/phase-2-13.md) · [Analytics API](docs/API.md#phase-213-read-only-analytics)

### What the Swat data supports

The earlier verified workstation contained one CHIRPS v3 monthly original for August 2022; the supplied project snapshot does not contain that original. The [rainfall job](reports/analysis/swat-rain-202208-p210/report.md) used 193 valid native centres in the provisional 2019 district, with a mean of **180.83 mm**. No annual total or rainfall trend is supported. The two required SRTM tiles and HydroRIVERS Asia remain outstanding. Combined analysis and susceptibility remain blocked.

A clean checkout will lack ignored provider files and private processing outputs. The compact historical reports remain readable in GitHub but are not listed as usable local jobs until their matching product directories exist. Current availability comes from the local inventory and registry. Historical phase reports describe the state when they were written.

## Quick start

From the repository root, use the commands for your platform. For a new Python 3.11 environment, follow the [GIS prerequisites and boundary download](docs/INSTALLATION.md). With an existing environment, skip creation and activation.

**Windows (PowerShell)**

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
~~~

**Linux / macOS (shell)**

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
~~~

Install GDAL command-line tools separately (for example, `gdal-bin` on Ubuntu). Follow the platform-neutral [boundary onboarding](docs/INSTALLATION.md#supply-the-public-aoi-before-tests) before testing.

Leave database and provider credentials unset for local exploration. [Configuration](docs/CONFIGURATION.md) uses process variables. The [.env.example](.env.example) file is a reference. Without originals, expect gaps in the dashboard.

### Start the backend and frontend together

~~~powershell
python -m gis.api.app --host 127.0.0.1 --port 8000
~~~

Open [FloodScope](http://127.0.0.1:8000/). Tornado serves the native JavaScript modules, SVG maps, CSS and local API. There is no frontend dependency installation or build step. The Python CLI shares the NumPy, Pandas, GDAL, GeoPandas, Shapely and PyProj processing engines. Local jobs use files and a bounded worker. PostGIS is optional.

- [Installation, environment and troubleshooting](docs/INSTALLATION.md)
- [Architecture and processing diagram](docs/ARCHITECTURE.md)
- [API reference](docs/API.md) · Check /api/v1/health, /api/v1/environment/layers and /api/v1/readiness separately.
- [Provider acquisition and provenance](docs/DATA_SOURCES.md) · [Registration commands](docs/phase-2-9.md)
- [Scientific limitations](docs/SCIENTIFIC_LIMITATIONS.md) · [Analysis methods](docs/phase-2-4.md)

### Check the API

In a second PowerShell terminal, compare server health with scientific readiness. A healthy process can still have missing data.

~~~powershell
$api = 'http://127.0.0.1:8000/api/v1'
Invoke-RestMethod "$api/health"
Invoke-RestMethod "$api/datasets"
Invoke-RestMethod "$api/readiness"
~~~

## Dashboard gallery

Historical local captures show the source data available at capture time; the August 2022 original is not bundled. Select an image for the full view. See [screenshot provenance](docs/assets/screenshots/README.md) and attribution below.

| Swat map | Rainfall analysis |
|---|---|
| [![Swat map with layer controls](docs/screenshots/rc-map.png)](docs/screenshots/rc-map.png) | [![Analysis Center rainfall distribution](docs/screenshots/rc-analysis.png)](docs/screenshots/rc-analysis.png) |
| **Dataset inventory** | **Report inspection** |
| [![Dataset Center availability](docs/screenshots/rc-datasets.png)](docs/screenshots/rc-datasets.png) | [![Reports Center](docs/screenshots/rc-reports.png)](docs/screenshots/rc-reports.png) |

[Historical evidence](docs/screenshots/rc-evidence.png) · [ML label checks](docs/screenshots/ml-research.png) · [Workflow monitor](docs/screenshots/rc-jobs.png)

**Rainfall maps and summaries.** UCSB Climate Hazards Center, [CHIRPS v3](https://doi.org/10.15780/G2JQ0P), August 2022 monthly global GeoTIFF, retrieved 2026-12-19. See the [provider terms](https://www.chc.ucsb.edu/data/chirps3) and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). FloodScope selected 193 valid native 0.05-degree cell centres inside the provisional 2019 Swat boundary. Their unweighted mean was 180.83 mm. The maps render the selected cells, and the charts summarize their distribution. District context comes from geoBoundaries / Wikipedia (2019), including the [public-domain underlying map by Rarelibra](https://commons.wikimedia.org/wiki/File:Districts_and_tehsils_of_Pakistan.png). See the [August 2022 rainfall report](reports/analysis/swat-rain-202208-p210/report.md) and [source notes](docs/DATA_SOURCES.md).

[Rainfall map · laptop](docs/screenshots/map-1280x800.png) · [Reports · tablet](docs/screenshots/reports-820x1180.png) · [Overview · mobile](docs/screenshots/overview-390x844.png)

**Fresh source-checkout screenshots.** With only the pinned 2019 boundary installed, the application renders the Swat map and explicitly shows missing rainfall and terrain data rather than inventing a result.

| Research overview | Map and layer controls |
|---|---|
| [![Clean checkout overview](docs/screenshots/clean-overview.png)](docs/screenshots/clean-overview.png) | [![Clean checkout map](docs/screenshots/clean-map.png)](docs/screenshots/clean-map.png) |

[Fresh mobile view](docs/screenshots/clean-mobile.png) · [Release verification](docs/FLOWSCOPE_GITHUB_FINAL_REPORT.md)

## Scientific limitations

The rainfall grid records a historical monthly estimate. Its district mean is a derived statistic. Susceptibility would describe relative spatial propensity for flooding. Full risk assessment also needs hazard probability, exposure and vulnerability. Operational forecasting requires time-specific predictions and independent validation. None of these follows from one month of rain or a count of publications.

## Roadmap and licensing

The five-phase implementation review is closed. Terrain and drainage analysis still require the two NASA tiles and licensed HydroRIVERS data. Longer rainfall records and independent labels are needed for scientific evaluation. See the [publication checklist](docs/RELEASE_CHECKLIST.md).

No root software license file is present. Public visibility alone does not grant permission to redistribute the code or data. Consult the [source register](docs/data-source-register.md) for third-party conditions and [CONTRIBUTING.md](CONTRIBUTING.md) for contributions.

<details>
<summary>Historical implementation notes and earlier data availability</summary>


The [Phase 2.8 guide](docs/phase-2-8.md) describes the original frontend. The [Phase 2.9 verification report](docs/phase-2-9-genuine-data-verification.md) documents the earlier failed network attempt. The subsequent registration and rainfall job supersede its CHIRPS availability finding. [Live map layer status](http://127.0.0.1:8000/api/v1/environment/layers) is available after startup.

**Phase 2.1, 18 December 2026.** Local checks passed for eight historical report observations from five publications and the original national polygons. Two Swat accounts may describe the same flooding. At that checkpoint, CHIRPS, SRTM and HydroRIVERS downloads had not succeeded. PostGIS integration remains unverified. No database objects were created.

The [integration runbook](docs/phase-2-data-engineering-report.md#phase-21-integration-review) covers optional inputs, local QA reports and transaction checks. After installation, use `python -m gis.pipeline --help`. Runs write only local reports and acquisition receipts by default. `--database` opts into loading a configured, initialized `flood_risk_db`. Private research notes and original provider datasets are excluded from Git. The tracked screenshots and compact derived reports were reviewed for release; originals, private notes and local processing products remain excluded.

- Phase 1 documented the [35 census districts](docs/phase-1-pbs-2023-district-reference.md). The available 2019 polygons are provisional development inputs. No census geometry has been selected.
- Phase 2 provides a Python CLI for bounded acquisition, Pandas report checks, GeoPandas/Shapely/PyProj vector validation, Rasterio/NumPy grid analysis and a PostgreSQL/PostGIS initialization script with SQLAlchemy and GeoAlchemy2. Terrain, river and live database checks remain open. See the [engineering report](docs/phase-2-data-engineering-report.md).
- Public source links are cataloged in the [licensing register](docs/data-source-register.md). Original downloads and working products stay local. See [storage policy](data/README.md). Do not infer flood absence from reporting gaps or assign census geography by spelling.

</details>

## Regression checks

Complete [installation and boundary onboarding](docs/INSTALLATION.md) first. From the repository root with the GIS environment active and Node 20 or newer installed, run the following commands.

~~~powershell
python -m pip check
python -m pytest -q -rs
npm.cmd test
python tests/check_docs.py
~~~

Use npm test on Linux or macOS. The [test report](docs/TESTING.md) records the local results and prerequisites for skipped cases. The [release verification](docs/FLOWSCOPE_GITHUB_FINAL_REPORT.md) records the clean-checkout checks and remaining limitations. The [earlier assessment](docs/FLOODSCOPE_V1_FINAL_REPORT.md) is historical.

## Project structure

| Directory | Role |
|---|---|
| gis/api/ | Tornado server, browser assets routing, analysis jobs and session exports |
| gis/ | Acquisition, registration, raster and vector processing, monitoring and assessment |
| ml/ | Predictor matrices, spatial evaluation, model registry and susceptibility mapping |
| frontend/src/ | Native JavaScript modules, SVG maps and workspace controls |
| backend/app/database/ | Optional PostgreSQL and PostGIS ingestion |
| data/ and reports/ | Provider configuration, local storage conventions and selected research records |
| tests/ and .github/workflows/ | Python and Node regression suites, documentation checks and CI |

The [local assistant](docs/FLOODSCOPE_AI_ASSISTANT.md) matches questions to evidence topics and retains one follow-up topic. The [decision-support guide](docs/GEOGRAPHIC_DECISION_SUPPORT.md) explains how to interpret its limitations.

## Contribute

Read [CONTRIBUTING.md](CONTRIBUTING.md) to propose data with license evidence, report errors, or submit code, documentation and tests through pull requests. The original [collection checklist](docs/data-sources.md) remains available.

### Phase 2.3 environmental intake

Follow the [manual workflow](docs/manual-data-acquisition.md) or [provider transfer guide](docs/phase-2-3.md). The [Swat inventory](docs/data-inventory-report.md) uses the provisional 2019 boundary. All three environmental products were pending in that snapshot. The August 2022 example covers one month only.

Run `python -m gis data status` for an offline check. The [data command center](docs/data-management.md) explains acquisition, quality and [readiness](docs/data-readiness-report.md).

### Phase 2.4 geospatial analysis

Use `python -m gis analysis status` to inspect inputs and `python -m gis analysis run` to process eligible stages offline. The [processing guide](docs/phase-2-4.md) covers methods, configuration and verification. The [Swat job](reports/analysis/swat-2-4/report.md) summarized citation evidence only. The later rainfall job is linked above. Combined feature verification remains pending.

### Phase 2.5 exploratory susceptibility

Run `python -m gis assessment readiness`. The [methodology](docs/phase-2-5.md) explains the provisional MCDA scenarios. The [Swat assessment](reports/analysis/swat-2-5/report.md) records missing inputs and blocked risk assessment. No genuine susceptibility map or prediction is available.

### Phase 2.6 linked verification

The [intake and verification guide](docs/phase-2-6.md) covers `python -m gis data workflow`. The [Swat run](reports/analysis/swat-2-6/report.md) verified the report chain while all four environmental originals remained missing. No susceptibility map was generated.

### Phase 2.7 local API

Run `python -m gis.api.app --host 127.0.0.1 --port 8000` in the GIS environment. Check `/api/v1/health` for service availability and `/api/v1/readiness` for scientific input blockers. See the [backend guide and API contract](docs/phase-2-7.md) for job submission, verification and local security limits.

## Environmental Command Center

Open **Command Center** at `/#monitor` for historical rainfall, provider checks, reviewed evidence, local research flags and the source-linked question tool. [Setup and routes](docs/PHASE_5_ARCHITECTURE.md) · [Verification](docs/PHASE_5_FINAL_REPORT.md) · [Scientific limits](docs/PHASE_5_SCIENTIFIC_LIMITATIONS.md)

![FloodScope local research snapshot and rainfall reference](docs/screenshots/monitor.png)
