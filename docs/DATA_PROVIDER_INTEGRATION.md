# DATA PROVIDER INTEGRATION

The provider table reads the existing download manifest and quality checks. Follow [data onboarding](DATA_SOURCES.md) for CHIRPS, SRTM and HydroRIVERS. Keep NASA authentication in the established acquisition workflow and review provider terms personally. No new provider credentials or arbitrary remote URLs are accepted.

The only optional connectivity request is an HTTPS HEAD to the fixed UCSB CHIRPS v3 monthly directory. No redirects, ambient authentication or downloads. Connect and read limits are 4 and 8 seconds. A 429 is recorded as RATE_LIMITED. No immediate retries. Checks reuse the last probe for 15 minutes. The existing acquisition CLI retains transfer and integrity checks. The reviewed feed adapter provides offline integration for new evidence. No live GPM, Copernicus or station connector is configured.
