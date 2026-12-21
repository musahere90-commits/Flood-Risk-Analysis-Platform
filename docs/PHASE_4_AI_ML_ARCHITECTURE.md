# PHASE 4 AI ML ARCHITECTURE

FloodScope adds ML Research to the existing loopback Tornado dashboard. Start the updated checkout with `python -m gis.api.app --host 127.0.0.1 --port 8000` and visit [ML Research](http://127.0.0.1:8000/#ml). Existing processes must load the new code. See [installation](INSTALLATION.md) for GDAL and [API](ML_API_REFERENCE.md) for requests.

~~~mermaid
flowchart LR
  R[Registered originals] --> G[Verified GIS products]
  G --> B[Native support builder]
  L[Independent reviewed observations] --> B
  B --> D[Immutable dataset]
  D --> F[Spatial folds and isolated estimator]
  F --> V[Versioned experiment]
  V --> E[Diagnostics and session reports]
  V --> A[Independent review pin]
  A --> M[Research GeoTIFFs]
  M --> T[Tornado and ML Research]
  E --> T
~~~

gis/api/modelling.py orchestrates existing products, registration rechecks and the bounded job manager. ml/samples.py handles spatial support, learning.py handles partitions, estimation and numeric inference, worker.py restricts fit duration, registry.py handles atomic directories and mapping.py uses the existing GDAL Grid. Exports share the existing session lifecycle. [Scientific limits](PHASE_4_SCIENTIFIC_LIMITATIONS.md) govern all results.

The pre-existing AOI-month features cannot be broadcast as cell-level ground truth. No Phase 3 implementation report was found in this checkout.
