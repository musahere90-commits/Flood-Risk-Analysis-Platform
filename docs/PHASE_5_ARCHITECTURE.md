# PHASE 5 ARCHITECTURE

Run from the repository with the existing GIS and ML environment activated.

```powershell
python -m gis.api.app --host 127.0.0.1 --port 8050
Start-Process 'http://127.0.0.1:8050/#monitor'
```

The web client uses the existing API client. Tornado delegates snapshot work to its reader and queues manual or timed checks through Manager. gis/api/monitor.py joins existing analytics, verified map products, the active ML registry reference and the optional reviewed feed. gis/monitoring.py contains the pure evidence rules. Reports Center uses the existing digest-verified export store for monitoring, hydrology, forecast inventory, alert history and geographic findings.

Under /api/v1/monitor, GET overview, observations, providers, rainfall, hydrology, forecasts, forecasts/{id}, impact, insights, alerts, jobs, notifications and checks. Only overview, rainfall, observations, impact and insights accept the existing start and end rainfall months. Other evidence retains its own dates. POST JSON {} to check, jobs/{check-id}/cancel or alerts/{id}/acknowledge or alerts/{id}/resolve. Read execution status at /api/v1/jobs/{id}. POST forecast refuses generation with 409. POST assistant accepts question and optional context topic. The standard data or error envelope includes a request ID.

Keep a single loopback process per working tree. No public authentication or multi-process write coordination. Do not expose this service directly to a network.
