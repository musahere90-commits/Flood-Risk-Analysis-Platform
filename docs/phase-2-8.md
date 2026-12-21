# Phase 2.8 · FloodScope local dashboard

FloodScope is the local dashboard for the Flood Risk Analysis Platform. Its scope is independent research in Khyber Pakhtunkhwa. For warnings use official disaster management channels. A green connection badge only confirms the API health check.

## Start on Windows

Open Anaconda PowerShell in the existing GIS environment.

~~~powershell
# Run from the repository root (.) with your GIS Python environment active.
python -m gis.api.app --host 127.0.0.1 --port 8000
~~~

Keep that terminal open. In a browser open [the dashboard](http://127.0.0.1:8000/) or use a second PowerShell window.

~~~powershell
Start-Process 'http://127.0.0.1:8000/'
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/health'
~~~

One Tornado process serves the frontend and API. There is no frontend package installation, build step, separate port or npm development server. Use Ctrl+C after active jobs finish. Do not expose the local unauthenticated server to a public network.

For a future fresh checkout only, provision Python 3.11 or 3.12 and GDAL command-line tools first. From the repository root the Python installation commands are

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m gis.api.app --host 127.0.0.1 --port 8000
~~~

Use a modern browser supporting ES modules, SVG, dialog, ResizeObserver and AbortSignal.timeout. Node 20+ is for tests. The raw boundary and private job artifacts can be absent from Git checkouts. Restore the pinned originals and matching artifacts before expecting geographic or historical reports to verify. See [acquisition](phase-2-6.md) and the [backend contract](phase-2-7.md).

## Architecture and configuration

The repository contained an empty frontend scaffold. React, TypeScript, Vite, Leaflet and chart libraries were unavailable. Browser-native JavaScript with JSDoc contracts, SVG and CSS uses the existing environment. The backend serves an explicit list of assets, with no general static directory, file upload, third-party tiles or URL proxy.

- frontend/src/index.html and app.mjs provide navigation, responsive shell, connection checks and route-scoped requests.
- api.mjs centralizes fetch, request types, error codes and a 30-second timeout. A failed transport or transient gateway error can retry once on reads. POST is never automatically retried.
- ui.mjs supplies icons, status badges, measurements, tables, charts, dialogs and notifications.
- pages.mjs handles overview, sources, evidence and project information. map.mjs renders interactive geography. jobs.mjs handles forms, source checks, jobs and reports. style.css contains the shared theme and breakpoints.

The default API uses the same origin at /api/v1. To override, set the following before starting the application.

~~~powershell
$env:FLOOD_API_BASE = 'http://127.0.0.1:8000/api/v1'
~~~

Only HTTP loopback bases or /api/v1 are supported. Prefer leaving the variable unset. If using a separate trusted origin, the API must explicitly allow the dashboard origin through --origin. Keep a single job writer per project. Use the same hostname in the browser and base setting.

## Workspace guide

| Page | How to use it |
|---|---|
| Overview | The default August 2022 demonstration counts required environmental originals. Inspect the map, operational status, latest assessment evidence, recent jobs and reports. Use refresh to reload. |
| Geospatial Map | Switch Swat and the configured development extent. Pan by dragging or using arrow keys, zoom with +/− and reset with Home. Toggle selected geometry and district context. |
| Dataset Center | Set an inclusive monthly interval of 1–120 months. Inspect source metadata, receipt state, SHA-256, quality, blockers, rainfall completeness and actual vs nominal elevation evidence. |
| Historical Evidence | Search citation records, filter district and observation dates, sort and open individual records. The bars count filtered observations by year and district. Pages contain at most 25 records. Publications may overlap. |
| Analysis Center | Choose the supported Swat AOI and date range. Review blockers before submitting. Open a report to inspect stage warnings, statistics and product checksums. |
| Assessment Center | Select a published analysis, verify its integrity, choose a source month, edit weights and thresholds, then review. Coverage and perturbation use fractions. Monthly accumulation and daily equivalent cannot both be active. |
| Workflow Monitor | Submit linked processing or inspect existing records. The monitor polls active jobs every four seconds and stops on terminal states or failures. Child jobs carry -24 and -25 suffixes. |
| Reports Center | Open a filtered report or verify the linked checksums. Verified integrity can coexist with an incomplete scientific outcome. |
| About Project | Read the project scope, methodology, sources, architecture and limitations. |

The readiness sidebar uses the August 2022 demonstration. Submission checks query the chosen interval or source job interval. The analysis and assessment engines enforce the full constraints. A confirmed submission can publish an incomplete job. Check existing jobs before retrying a timed-out POST.

## API integration

All paths below use /api/v1. The dashboard uses GET health, readiness, datasets, aois, aois/{id}/coverage, assessment/configuration, jobs, jobs/{id}, reports, reports/{id} and reports/{id}/verify. POST jobs/analysis, jobs/assessment and jobs/workflow use the existing schemas. Inventory already contains the quality, compatibility and missing-source fields.

Two new read-only routes fill gaps in the existing contract.

- GET aois/{id}/geometry returns the configured geometry, bounds, CRS, year, area and provenance. A checksum-checked 2019 national source provides nearby contextual districts with representative label positions. Only the display context is simplified (0.003 degrees). The selected polygon retains source vertices. SVG uses local equirectangular display with longitude scaled by the cosine of the midpoint latitude. Area and coverage come from the GIS service. The view is unsuitable for measuring distances.
- GET evidence uses the same reviewed citations and location/overlap rules as Phase 2.4. It returns records and source SHA-256. Source URLs are filtered. No district centroid substitutes for an observation.

Assessment configuration adds indicator definitions. Report responses add product basenames and checksums. Report detail uses the existing verification gate. Only filtered JSON is exposed.

## Interpretation and troubleshooting

The administrative boundary is provisional for 2019. The second AOI is a bounding box. Environmental overlays remain disabled because no verified tile or vector product service exists. Adding originals alone does not enable map overlays. SRTM footprint coverage cannot establish valid elevation coverage. Monthly rainfall does not establish storm intensity. Screening is provisional and uncalibrated. Risk requires hazard, exposure and vulnerability evidence.

- If disconnected, check the terminal, API health, hostname and port. Reload after a server restart. An incorrect path or an older server can return JSON in place of the dashboard.
- If the map or evidence is unavailable, check the pinned boundary and citation inventory. Never replace missing inputs with sample values.
- If verification fails, preserve the original job and investigate its report, artifacts and inputs. The CLI can verify the linked workflow. A fresh processing job needs a new identifier.
- If a job is interrupted, inspect its records before manually resubmitting. A busy queue returns HTTP 429.

## Verification and screenshots

~~~powershell
python -m pytest -q -rs
node --test tests/setup.test.cjs tests/frontend.test.mjs
~~~

For portfolio captures, open the overview, map and historical explorer. Use browser responsive mode at 1280, 820 and 390 CSS pixels. Refresh, wait for the live data and capture the viewport with Windows+Shift+S. Keep provenance, unavailable-data labels and the selected interval visible. Exclude private tabs and machine paths. Use the report verification action to capture integrity separately from the scientific result.
