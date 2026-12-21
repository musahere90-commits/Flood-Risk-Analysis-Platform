# DEPLOYMENT

## Supported profile

Use [installation](INSTALLATION.md) on a trusted single-user workstation. Serve the ES modules and API together on loopback. Use one process per writable repository. Keep provider data, signed links, local job markers and evidence reviews private. Defaults require no credentials. Avoid changing working roots during a run.

Check /api/v1/health for service response, /api/v1/info for version and /api/v1/readiness for scientific eligibility. Monitor request IDs, status, duration and job failures. Set storage alerts for data/processed, reports and temporary GIS space. Stop new jobs and wait for active jobs before upgrades. Back up originals and receipts together with AOI config, reviewed citations, reports and processed artifacts. Restore into a separate workspace and verify checksums before reuse. Download session exports before shutdown.

## Outside this release

No authenticated public deployment is supported. A reverse proxy alone is insufficient. Before external use design HTTPS termination, trusted host forwarding, identity, separate read and submit permissions, request quotas, log retention, filesystem isolation, persistent queues and backup recovery tests. A container would need pinned GIS binaries, writable staging and atomic publication on compatible volumes. No image is shipped.
