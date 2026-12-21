# FloodScope changelog

## FloodScope v1.0.0

Unpublished. No release date has been assigned. Verification took place on 2026-12-21.

This local research build combines provisional Swat GIS processing, monthly rainfall summaries, historical evidence, report exports, ML dataset and registry tools, and monitoring checks. See the [overview](README.md) and [guides](docs/README.md).

Install the GIS prerequisites and requirements.txt following [installation](docs/INSTALLATION.md). Register the pinned boundary, run **python -m gis.api.app --host 127.0.0.1 --port 8000** and open http://127.0.0.1:8000/. Originals are separate.

Local regression passed 402 Python and 45 Node tests with 15 Python skips and 16 warnings. See the [verification report](docs/FLOODSCOPE_V1_FINAL_REPORT.md). Only August 2022 rainfall was available. No validated predictions, live warnings or complete risk estimates are available. Exports expire with the session. Use only on a trusted workstation.


## 1.0.0-rc.1

- Added native rainfall distributions, AOI comparisons and traceable publication review.
- Introduced seven session report categories with checked PDF, CSV and JSON attachments.
- Bounded API writes, marker reads and response sizes. Moved serialization off the HTTP event loop for worker responses.
- Added isolated checkout tests, a GitHub Actions quality workflow and a local release guide.

The application now uses a release version in /api/v1/info. The former 2.7.0 value represented the backend milestone. The v1 HTTP route prefix is unchanged.
