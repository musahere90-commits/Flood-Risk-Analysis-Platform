# MONITORING SCHEDULER

Checks are manual by default. In PowerShell before startup, optionally set

```powershell
$env:FLOOD_MONITOR_CONFIG='{"interval_minutes":60,"probe":false,"notifications":false,"rules":[]}'
```

Use 0 to disable or 15–10080 whole minutes. The first timed run occurs after one interval. Enabling probe explicitly authorizes the public directory connectivity check only. One check may be pending at a time. The shared job queue limits concurrency and supports queued cancellation. Failures stay in job history. Retry on the next scheduled interval or manually. No automatic replay of interrupted jobs. The last 40 successful snapshots are retained as check summaries. The ledger in data/processed/monitor/state.json uses SHA-256 and atomic replacement with a 2 MB ceiling. Back up this directory with local job markers. Checksums detect accidental changes and cannot authenticate malicious edits.
