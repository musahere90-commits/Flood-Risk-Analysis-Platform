# ALERT ENGINE

Default checks flag absent or invalid required inputs. Measurement rules default to empty. Each entry in rules requires variable, sensor, numeric threshold in native units, basis (a source identifier or illustrative), forecast (boolean), hours (1–168), and severity REVIEW or ATTENTION. Up to 20 distinct sensor, variable and forecast combinations. Only reviewed daily rain, gauge levels, discharge and inundation are eligible. Monthly CHIRPS cannot trigger these rules.

A check compares the latest eligible record against an inclusive lower bound. The flag expires after the configured lifetime from issue or observation and no later than forecast valid time. Acknowledge once or resolve directly. Expiration is evaluated when reading state. Quality flags require manual review and resolution. Identical triggers are suppressed even after resolution. Back up and review history before reaching 300 flags. This local research ledger has no emergency authority.
