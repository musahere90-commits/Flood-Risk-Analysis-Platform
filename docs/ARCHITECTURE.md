# FloodScope architecture

FloodScope is a local research application. A single Tornado process serves the dashboard and JSON API on loopback. The CLI and HTTP jobs share the same processing code. Neither the dashboard nor the analysis worker requires a database.

~~~mermaid
flowchart LR
  A[Provider originals] --> B[CLI intake and receipts]
  B --> C[Inventory and quality]
  C --> D[Analysis stages]
  D --> E[Eligible feature screening]
  D --> F[Checksummed jobs]
  E --> F
  F --> G[Verified product registry]
  G --> H[Tornado API]
  C --> K[Analytics and reviewed citations]
  K --> L[Session report snapshots]
  F --> L
  L --> M[PDF CSV JSON]
  M --> H
  C --> H
  F --> H
  H --> I[ES modules and SVG]
  I -->|Reviewed job submission| J[Bounded worker]
  J --> D
~~~

## From bytes to map

1. The CLI checks the product, origin, timestamps, file structure and geographic metadata. Keep originals and receipts together in data/raw. The inventory rechecks the original digest. A boundary pin has a different role from a provider receipt.
2. The configured study area comes from data/areas-of-interest.json. Analysis stages in gis/analysis operate independently. Features and screening require additional evidence. A rainfall job can complete while combined analysis stays blocked.
3. Jobs publish to data/processed/analysis/JOB and reports/analysis/JOB. A checksums.sha256 marker identifies a published report. Verification checks the report pair and artifacts. Use a fresh job ID for each run.
4. The product service in gis/api/products.py only exposes supported products backed by verified stages and provenance. The server checks the source, AOI and output digest before returning bounded JSON. Raw files and local paths remain private.
5. The UI matches the preview identifier, layer, AOI, validation flag and digest to the catalog. A mismatch withholds the layer. The SVG map uses the AOI clip path, a local geographic display projection and a separate transparent NoData treatment. Do metric calculations in the GIS engine.

## Application boundaries

| Module | Responsibility |
|---|---|
| gis/api/app.py and schemas.py | Local routes, request validation, resource limits and redaction |
| gis/api/service.py | Inventory access, job capacity, persistent status and report integrity |
| gis/workflow.py | Linked analysis and assessment jobs |
| frontend/src/app.mjs and api.mjs | Navigation, page reads, version guards, deduplicated in-flight GETs and timeouts |
| ui.mjs and style.css | Shared controls, status labels, keyboard focus, responsive and print rules |
| map.mjs and layers.mjs | AOI interaction, verified previews, rainfall statistics and distribution |
| pages.mjs and jobs.mjs | Evidence, source cards, forms, filtering, reports and JSON download |

The catalog and inventory can require local disk scans. The browser shares identical pending reads, discards superseded views and polls active jobs only on job lists. The overview refreshes while work remains active. Job detail reads are batched three at a time. History renders 15 entries per page and citations render 25. Job discovery still fetches every job summary.

## Deployment scope

Keep this service on loopback. It has no internet-facing authentication or multi-user authorization. Separate the local report store from untrusted uploads. A process restart can leave interrupted jobs. Inspect their published markers before resubmission. See [API contracts](API.md) and [scientific limits](SCIENTIFIC_LIMITATIONS.md).

## Research analytics

The Analysis Center requests one summary for its selected interval. The Historical Evidence page requests a separate inventory-wide review. Both use frontend/src/analytics.mjs for presentation and gis/api/analytics.py for query validation, size limits and composition. gis/analysis/intelligence.py groups citation IDs, streams native raster samples, checks projections and produces deterministic findings. It reuses the registration inventory, Samples statistics, rainfall calendar and extent checks.

Analytics reads current validated originals. The existing product registry independently verifies published job outputs. Research queries do not replace published jobs. Existing reports are opened through the usual report dialog. Chart display changes and monthly selection within the loaded interval do not trigger further source scans. No scientific results are cached across requests.

## Snapshot lifetime

The API reader serializes snapshot creation and access. The report service retains twelve snapshots in memory. Session reports reflect the inventory or recorded job metadata at generation time. Published job files remain separately verified. [Download contracts](EXPORT_FORMATS.md).

## Request and evidence flows

~~~mermaid
flowchart LR
  UI[frontend/src] -->|HTTP| App[gis.api.app]
  App --> Read[Read handlers]
  Read --> Snapshot[Reports and exports]
  App --> Jobs[Job manager]
  Jobs --> Work[GIS and ML workers]
  Work --> Files[Local artifacts]
  Files --> Read
  UI -->|Poll job ID| App
~~~

~~~mermaid
flowchart TD
  Source[Provider download] --> Receipt[Receipt and checksum]
  Receipt --> Registry[Registration and readiness]
  Registry --> Window[AOI and native grid checks]
  Window --> Analysis[Rainfall or eligible terrain and vector analysis]
  Analysis --> Matrix[Predictor matrix]
  Matrix --> Labels{Reviewed labels available}
  Labels -->|No| Block[Training blocked]
  Labels -->|Yes| CV[Spatial evaluation]
  CV --> Models[Model registry]
  Models --> Maps[Eligible susceptibility maps]
  Registry --> Checks[Monitoring checks]
  Checks --> Alerts[Local alert history]
  Checks --> Notes[Geographic decision notes]
~~~

## Follow a dashboard request

Start in [the browser entry module](../frontend/src/app.mjs). Hash navigation selects the workspace view. The browser requests JSON from [Tornado](../gis/api/app.py), where the route determines whether a lightweight status response or a service call is needed. Compare the fast health response with the [inventory](../gis/inventory.py) behind dataset views. Use the [API smoke test](API.md#read-only-smoke-test) to inspect both paths.
