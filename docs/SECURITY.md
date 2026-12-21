# SECURITY

Bind a single instance to 127.0.0.1. Example `python -m gis.api.app --host 127.0.0.1 --port 8000 --limit 16384`. Leave FLOOD_API_BASE unset for same-origin use. An optional --origin http://localhost:3000 permits one trusted local development origin. Host and origin restrictions do not authenticate local processes. No public exposure or tunneling.

GET reads approved resources. POST jobs can write artifacts and markers. POST exports consumes session memory. Requests accept JSON for POST with a 16 KiB default limit. The shared rolling window admits 30 POST attempts per minute. Do not supply credentials. Logs use request IDs and route categories. Report downloads use opaque IDs, allowlisted formats and fixed names. Keep local files writable only by trusted users. Report sensitive issues privately to the repository owner without including data or credentials.
