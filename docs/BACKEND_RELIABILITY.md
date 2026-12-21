# BACKEND RELIABILITY

The API permits eight pending reader submissions, a single reader and a single job worker with two active or queued jobs. Processor failure and execution status are distinct from scientific outcome. Executor shutdown records FAILED and releases reservations. Missing terminal records after restart are INTERRUPTED_OR_UNKNOWN. Check logs for FINALIZATION_FAILED and inspect published checksums before a manual rerun with a fresh ID. No automatic retries of writes.

Malformed, wrongly associated or oversized job markers return 409. Marker paths must remain under the resolved root. Job records cap at 64 KiB. A 429 indicates pressure. Wait for capacity before submitting again. Health remains separate from the worker queue.
