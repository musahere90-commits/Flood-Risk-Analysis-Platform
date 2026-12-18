# Phase 1 collection and validation

## Start with the evidence for labels

1. Confirm intended use and redistribution rights for the [inventory](../data/README.md). Keep unclear or incompatible sources on hold. Obtain dated district reports and a district list with effective dates first.
2. Build a coverage register by district and year. Record reporting periods, source pages, event dates, location precision, confidence and reasons for gaps. Distinguish confirmed events, adequately observed periods without a recorded event and unknown coverage. Link revisions to avoid double counting.
3. Use districts for historical summaries initially. Never assign a district mention to every grid cell. Consider grid labels only with sufficiently precise event footprints and observation coverage. If evidence is sparse, narrow the scope or defer modeling.
4. The proposed historical frequency is distinct documented flood years divided by adequately covered years for the same unit and period. Count only events within those years. Leave zero denominators unknown. Agree on minimum coverage and thresholds before training. Keep post-event information out of predictors.

## Intake record for each original file

Record name, publisher, exact source URL, version, license and terms URL, permitted uses, attribution, category, coverage start/end, geographic extent, spatial and temporal resolution, units, CRS and datum where applicable, retrieval time in UTC, relative path, SHA-256, notes and review status. Record unknowns explicitly. Keep these fields for the blueprint's future data_sources table.

Compute the digest with `Get-FileHash -Algorithm SHA256 -LiteralPath <file>` in PowerShell. Compare with the publisher digest when available. A local hash alone establishes a baseline for later change detection. Preserve originals and log failed checks.

## Acceptance checks before analysis

- Verify source identity, rights, readable format, expected files and KPK overlap. Document missing tiles, dates and districts.
- Boundaries and rivers need declared coordinates, valid geometry and stable identifiers. Check district overlaps, historical name changes and river continuity near borders.
- Check DEM units, NoData, tile seams and vertical reference. Preserve native coordinates. Later PostGIS storage uses EPSG:4326. Measure distances with geography or a suitable local metric projection.
- Verify rainfall units, calendar, duplicate dates, negative values and gaps. Distinguish missing observations from measured zero.
- Verify event dates and locations against original reports. Review conflicting accounts and satellite visibility before accepting labels.

Record pass, hold or reject with reasons for each file. Resolve gaps or document an alternative for each category. Review the spatial unit, common period and label feasibility with the project owner before Phase 2. No preprocessing is included here.
