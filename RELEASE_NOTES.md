# FloodScope v1.0.0

Local release candidate. No tagged release date has been assigned. Verification took place on 2026-12-21.

This local research build combines provisional Swat GIS processing, monthly rainfall summaries, historical evidence, report exports, ML dataset and registry tools, and monitoring checks. See the [overview](README.md) and [guides](docs/README.md).

Install the GIS prerequisites and requirements.txt following [installation](docs/INSTALLATION.md). Register the pinned boundary, run **python -m gis.api.app --host 127.0.0.1 --port 8000** and open http://127.0.0.1:8000/. Originals are separate.

The clean public-source candidate with a pinned boundary passed 398 Python tests (23 prerequisite-dependent skips, 36 warnings) and 45 Node tests; no failures. Dependencies installed successfully, local startup, 30 API routes and all 11 pages on desktop and mobile were exercised, and five available clean-checkout export file digests and six historical report manifests were verified. Git attributes preserve checksum-sensitive line endings. See the [release verification](docs/FLOWSCOPE_GITHUB_FINAL_REPORT.md) for the exact checks and limitations. Hosted GitHub Actions are not verified.

An earlier workstation run passed 402 Python and 45 Node tests with 15 Python skips and 16 warnings. See the [verification report](docs/FLOODSCOPE_V1_FINAL_REPORT.md). Only August 2022 rainfall was available. No validated predictions, live warnings or complete risk estimates are available. Exports expire with the session. Use only on a trusted workstation.
