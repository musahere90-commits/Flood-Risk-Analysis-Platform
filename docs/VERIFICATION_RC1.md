# FloodScope 1.0.0-rc.1 · Verification report

**Recommendation — retain the local release candidate.** The research and report features worked on the Windows GIS workstation. Hosted CI and distribution review remain open. There is no public deployment, Git tag or release.

## Phase gates

| Milestone | Status | Evidence |
|---|---|---|
| [2.13 Analytics](PHASE_2_13_REPORT.md) | COMPLETE | Eight live routes, verified native observations, evidence grouping, descriptive comparisons and quality checks |
| [2.14 Reporting](PHASE_2_14_REPORT.md) | COMPLETE | Seven snapshot categories, 21 verified attachments and live Reports Center |
| [2.15 Reliability](PHASE_2_15_REPORT.md) | COMPLETE | Local-only scope, marker checks, pressure limits and failure tests |
| [2.16 CI](PHASE_2_16_REPORT.md) | PARTIALLY COMPLETE | Workflow parsed, Windows clone simulation passed, no hosted Ubuntu run |
| [2.17 Release](PHASE_2_17_REPORT.md) | PARTIALLY COMPLETE | Candidate, onboarding, changelog, screenshots and deployment guide prepared. Independent installation and owner review pending |

## Architecture and API inventory

[Architecture](ARCHITECTURE.md) traces provider intake through the inventory, AOI windows, analytical services, checksummed jobs, product catalog, Tornado and native ES modules. One GIS worker serializes job execution. A separate bounded reader handles report snapshots and API reads. Local processed data stays separate from public API representations.

See [API](API.md) and [exports](EXPORT_FORMATS.md) for requests. Under /api/v1 the service exposes health, info, capabilities, readiness, aois, datasets, evidence, environment layers and readiness, products, jobs, analysis and assessment, reports and exports. Analytics views are summary, rainfall, history, districts, spatial, comparisons, quality and insights. All eight returned 200. POST submits analysis, assessment or workflow jobs and creates in-memory exports. GET reads and verifies results. No general filesystem or URL proxy exists.

## Local verification

| Check | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Python GIS and service tests | 351 | 0 | 15 |
| Node setup and frontend | 41 | 0 | 0 |
| Total | 392 | 0 | 15 |

Python skips include eleven missing environmental or combined cases, two missing Rasterio cases and two database cases. The GDAL path worked. A separate Git-visible Windows copy with only the public boundary supplied passed 344 Python tests and skipped 22. No coverage percentage measured. The workstation used Python 3.10 in ml_env with pytest loaded from the existing Anaconda site-packages fallback. See [testing](TESTING.md), [QA](QUALITY_ASSURANCE.md) and [CI](CI_CD.md). GitHub's dependency resolver, remote AOI availability and hosted execution still require verification.

A new loopback instance on port 8017 returned health OK, version 1.0.0-rc.1 and risk RISK_ASSESSMENT_BLOCKED. The verified product preview contained 193 cells. Export row counts were rainfall 1, history 5 district summaries, spatial 2 areas, quality 4 sources, workflow 6 records, research 8 insights and readiness 4 sources. A client independently computed all returned digests. Windows.Data.Pdf opened every generated PDF, with one or two pages each. Automated browser printing timed out earlier. Server PDF download works independently. Inspect page layout before distribution.

WebView2 navigated nine pages at 1440×900, 1280×800, 820×1180 and 390×844 with no document overflow detected. Map legend, visibility and mobile menu were exercised. [Screenshots](../README.md#screenshots) show local evidence, not promised clone contents. These checks do not certify assistive technology support or other browsers.

## Evidence and limits

[Data register](DATA_SOURCES.md) records the original, receipt qualifications and pinned boundary. Provisional Swat, August 2022 CHIRPS v3, EPSG:4326 at 0.05 degrees yielded 193 valid centres and zero missing. Mean 180.83, median 165.30, standard deviation 65.96, range 63.05–303.67 mm/month. Published job swat-rain-202208-p210 and product swat-rain-202208-p210.rainfall.2022-08 verified. Native product SHA-256 1dcc38727343d9559d5143d17dc09ad46afbadb3fd3482550512891ac345227f.

One month cannot establish storm intensity, annual or seasonal totals, trends or baseline anomalies. Eight citations across five districts and five publications may overlap and lack verified coordinates and affected counts. Missing SRTM N34E072, N35E072 and HydroRIVERS Asia block combined environmental analysis. Susceptibility remains uncalibrated and cannot imply probability or forecast. Independent validation, hazard, exposure and vulnerability are required. See [methods](ADVANCED_ANALYTICS.md), [history](HISTORICAL_FLOOD_INTELLIGENCE.md), [spatial support](SPATIAL_INTELLIGENCE.md), [quality](DATA_QUALITY.md), [insights](RESEARCH_INSIGHTS.md) and [limitations](SCIENTIFIC_LIMITATIONS.md).

## Release controls

[Reporting](REPORTING_ENGINE.md), [security](SECURITY.md), [operations](BACKEND_RELIABILITY.md) and [performance](PERFORMANCE.md) describe the 12-snapshot limit, response and write ceilings, checked marker paths, sanitized diagnostics and worker serialization. The measured summary fell from 13,130 to 12,291 bytes. This is a single response-size comparison.

Git remained on master at 9c334f4c13181153c107ca2fb5796301a2f57b40. Initial state was five modified tracked files and 136 untracked, with nothing staged or deleted. Phase checks compared file hashes against a 193-file baseline excluding Git and caches. Protected rainfall, receipt, boundary and published artifacts were preserved. No packages installed, no database changes and no Git publication.

Follow [installation](INSTALLATION.md), [deployment](DEPLOYMENT.md), [checklist](RELEASE_CHECKLIST.md), [roadmap](ROADMAP.md) and [release notes](../RELEASE_NOTES.md). Review all pending files and provider rights, decide licensing, run hosted CI and repeat setup independently before publishing. Keep the unauthenticated application on loopback.
