# Script and command reference

Run commands from the repository root after [installation](INSTALLATION.md). Use the GIS environment for Python commands. The CLI reads [process configuration](CONFIGURATION.md).

## Read-only checks

~~~powershell
python -m gis --help
python -m gis data status
python -m gis data verify-checksums
python -m gis analysis status
python -m gis rain-series data/sample/synthetic-monthly-mm.csv --frequency MS
python -m gis.reporting --help
python tests/check_docs.py
~~~

The CSV is synthetic. Omitting --run prints the rainfall summary without publishing it. Status can succeed while evidence remains incomplete. For verify-checksums, inspect each row. Code 1 indicates an unverified environmental input, including an absent file. Code 2 can indicate an invalid request or failed inspection.

## Commands with side effects

| Entry point | Behavior and precautions |
|---|---|
| python -m gis.inventory | Inspect subcommand help before fetching, registering, extracting or publishing inventory reports. Follow [acquisition instructions](manual-data-acquisition.md). |
| python -m gis intake | Registration shortcut. Use the original source and retrieval time. The older gis register command only checks structure. |
| python -m gis data | The inventory and report actions publish files. Workflow actions can create linked jobs. |
| python -m gis.pipeline | Requires a run name. The optional --database flag enables database writes. |
| python -m gis analysis and python -m gis assessment | Use --help for job and evidence options. Use fresh job identifiers for new outputs. |
| python -m gis.reporting | With no arguments, regenerates docs/geographic-validation-report.md and reports/geographic-validation/coverage.json. Review existing evidence before running. |
| python -m backend.app.database | Checks the dedicated flood_risk_db schema. --initialize and --enable-postgis change the database. Review backend/app/database/001_initial.sql first. |
| python -m gis.api.app | Starts the [loopback server](API.md). Job submissions can write local artifacts. |
| ml/worker.py | Internal training subprocess using standard input. Use the [ML API](ML_API_REFERENCE.md) for managed jobs. |

Use npm test and python -m pytest -q -rs for the [regression suites](TESTING.md). No frontend build script is required.

## Verification on 2026-12-21

Help checks passed for GIS, data, analysis, assessment, intake, inventory, pipeline, reporting and the API. The optional database help command failed in ml_env because SQLAlchemy was absent and succeeded in base Anaconda. No database action was run. Data and analysis status and the synthetic monthly example succeeded. Checksum verification returned 1 with valid geo2019 and August 2022 CHIRPS entries and missing SRTM tiles and HydroRIVERS archive.

After the reporting CLI fix, 103 tests passed across reporting, pipeline, data, registration and inventory. Tests replaced the report generator with a guard for help and unknown arguments and verified the default invocation separately. No provider download, research report replacement or database initialization was requested during these checks.
