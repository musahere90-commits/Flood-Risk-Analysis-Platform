# AI-Powered Flood Risk Analysis Platform for Khyber Pakhtunkhwa, Pakistan

Phase 1 setup only. Start with the [dataset inventory](data/README.md) and [collection checklist](docs/data-sources.md). The architecture blueprint is in this directory.

Historical analysis describes documented floods. Susceptibility describes long-term conditions. This is not an early-warning system. Consult PDMA or NDMA for official warnings.

## Planned architecture

- `backend/app/` will contain one FastAPI application with internal Python modules sharing PostgreSQL/PostGIS. The LLM assistant will cite database results and report missing evidence when queries return none.
- `frontend/src/` will use React, TypeScript, Tailwind CSS, Leaflet and Plotly.
- `gis/` and `ml/` reserve space for offline GeoPandas/Rasterio preparation and scikit-learn training, including Random Forest. Neither requires an additional API.
- `deploy/` is reserved for deployment configuration.

## Check the setup

Run `node --test tests/setup.test.cjs` from this folder with Node.js 20 or later. The test checks the scaffold and inventory, not dataset contents. No packages need installing. Add application dependencies when implementation begins.

Collection and validation remain pending. Phase 2 requires explicit approval.
