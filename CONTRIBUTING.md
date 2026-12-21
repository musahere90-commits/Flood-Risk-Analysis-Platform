# Contributing

This is an independent research project. Suggestions for public datasets, corrections to records, GIS improvements, tests and documentation are welcome.

1. Open an issue with reproducible details. For data, include the original publisher URL, file or API URL, edition, temporal and geographic coverage, resolution, units, CRS, provenance and an explicit license link. Describe attribution, redistribution and web-display restrictions. If unknown, label them unknown and submit links only.
2. For a correction include the report date, page or section, stable identifier, existing interpretation and evidence for the proposed change. Distinguish incident dates from publication dates. Redact names, addresses, sensitive coordinates and personal identifiers.
3. Work on a branch in your fork. Keep raw data immutable and code changes focused. Add small synthetic fixtures and run the [regression suites](docs/TESTING.md) after [boundary setup](docs/INSTALLATION.md). Use a new release path and record SHA-256 for any locally acquired asset.
4. Open a pull request describing behavior, commands, test results, remaining gaps and sources. Disclose transformations and any new dependencies. Include no passwords, tokens, signed URLs, private reports, large binaries or data without redistribution clearance.

Do not infer official approval from a public link. Keep restricted sources local. Identify unverified boundaries and missing observations explicitly. No unsolicited model training or production data changes.

## Dashboard changes

Run the Python suite and both Node suites using the [installation guide](docs/INSTALLATION.md). Include before and after screenshots for affected views at 1440 × 900 and 390 × 844. Check the 1280 × 800 laptop and 820 × 1180 tablet layouts, keyboard focus, disabled layers, missing-input states and report verification. Use temporary directories for isolated fixtures. Never replace a published job to update a screenshot.

Document API changes in [the route guide](docs/API.md). Identify units, spatial support, missing-value handling, provenance and independent checks for scientific changes. Keep visualization and calibration changes separate.
