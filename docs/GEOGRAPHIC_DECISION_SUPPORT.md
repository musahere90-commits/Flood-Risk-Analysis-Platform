# GEOGRAPHIC DECISION SUPPORT

Inspect Decision notes for cited observational findings, inventory gaps and suggested evidence collection. The geographic response includes the comparison area, available products, district citation counts, ML activation and reviewed exposure context. A district citation does not identify an inundated pixel. Settlement, population, road, facility and agriculture summaries are context only. No affected population or losses are calculated. Quantitative risk needs validated hazard, exposure and vulnerability plus independent validation.

## Decision-support verification on 2026-12-21

The local Tornado server returned five findings from GET /api/v1/monitor/insights. Rainfall, history, coverage, input quality and risk each supplied sources and limitations. GET /api/v1/monitor/impact returned RISK_ASSESSMENT_BLOCKED, unverified hazard, unavailable vulnerability and zero exposure records. An empty inventory does not mean zero exposure.

POST /api/v1/monitor/assistant identified August 2022 as the observation period for 180.83 mm/month across 193 native centres. Asking about rainfall today returned no verified live conditions. The risk response requested independent inundation, dry-area, hazard, exposure and vulnerability evidence.

POST /api/v1/exports with {"type":"geographic"} produced downloadable JSON (5,979 bytes), PDF (6,623 bytes) and CSV (1,183 bytes). Each download matched its advertised SHA-256 digest. This verifies transfer integrity only. The Command Center rendering path in frontend/src/monitor.mjs was inspected in source. Fresh visual interaction remains unverified.
