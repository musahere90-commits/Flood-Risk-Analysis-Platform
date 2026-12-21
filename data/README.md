# KPK dataset inventory

Reviewed 2026-12-18. The original 2019 national ADM2 file is local and two Swat report references were manually summarized for local QA. No records are approved for training. Dates below describe the sources, not a common analysis period. The [Phase 2 register](../docs/data-source-register.md) records current evidence and restrictions.

| Folder | Candidate and publisher | Geographic coverage and detail | Temporal coverage | License or access issue | Limitations and decision |
|---|---|---|---|---|---|
| boundaries | [geoBoundaries gbOpen](https://www.geoboundaries.org/api/current/gbOpen/PAK/ADM2/) | Pakistan, 126 ADM2 features, no province field | 2019 | Catalog says Public Domain. Preserve lineage and review underlying credits. | Development only. No automatic census joins. |
| flood_events | [KP PDMA, Summer Hazards Contingency Plan 2024, p. 12](https://www.pdma.gov.pk/public/storage/downloads/files/T9VZECMUfxe4Rur3uHyNqHPR87MbFGYC88RAt2xM.pdf#page=12) | KPK narrative with named districts | Selected historical references including 2010 and 2022 | Public report. Reuse rights unconfirmed. Seek clarification before extraction or redistribution. | Use as a lead for dated situation reports. Mentions of affected districts cannot establish flood footprints or complete years. |
| flood_events | [Global Flood Database v1, Cloud to Street and Dartmouth Flood Observatory](https://developers.google.com/earth-engine/datasets/catalog/GLOBAL_FLOOD_DB_MODIS_EVENTS_V1) | Selected global events, MODIS observations at 250 m. KPK intersections unknown. | 2000–2018, event windows only | CC BY-NC 4.0. Exclude from commercial use absent separate permission. | Possible cross-check only. Check clouds, permanent water and coverage. Small or brief floods can be missed. |
| rainfall | [UCSB Climate Hazards Center, CHIRPS v3](https://www.chc.ucsb.edu/data/chirps3) | Land from 60°S to 60°N, 0.05° grid including KPK | 1981 to near present. Check final release cutoff. | Publisher lists CC BY 4.0 and public-domain wording. Preserve attribution and verify release terms. | Prefer final data. Record daily variant (rnl or sat). Daily amounts disaggregate five-day totals. Compare mountain estimates with gauges if available. |
| dem | [NASA / USGS / JPL, SRTMGL1 v003](https://developers.google.com/earth-engine/datasets/catalog/USGS_SRTMGL1_003) | Near-global including KPK, 1 arc-second, roughly 30 m | February 2000 mission, static terrain | Catalog cites JPL image policy with exceptions. Verify granule terms before reuse. | Elevation in metres. Check void filling, vertical datum and steep terrain artifacts. Later channel changes are absent. |
| rivers | [HydroSHEDS, HydroRIVERS v1](https://www.hydrosheds.org/products/hydrorivers) | Global vector reaches from 15 arc-second grids. Use Asia coverage with a buffer around KPK. | Static version 1 network, no annual history | HydroSHEDS core license agreement. Review credit and redistribution clauses before sharing. | Inclusion requires catchment ≥10 km² or average flow ≥0.1 m³/s. Small seasonal streams may be absent. Check local mapping before distance analysis. |

## Storage

Keep original archives and sidecars untouched under `raw/<category>/<source>/<release>/`. Use separate release or retrieval folders for updates. Git ignores raw files, `interim/` (future working copies) and `processed/` (future validated outputs). Only reviewed, redistributable, non-sensitive subsets belong in the tracked `sample/` directory.

Follow the [collection and validation checklist](../docs/data-sources.md) before accepting any source.

## Local lifecycle

See the [download attempt log](download-manifest.json) for this review. Failed attempts have no local assets or digests. Preserve each successful receipt and check it before reusing the corresponding source file.

- `datasets.json` records version, HTTPS endpoint, relative destination, byte ceiling and access mode. `checksums.sha256` pins the pre-existing raw file from the repository root. Its original retrieval timestamp is unknown. New downloads get local `.download.json` receipts with UTC retrieval, bytes, source version, ETag and SHA-256. Local hashes detect change without authenticating publishers.
- `raw/` is immutable. Editing an archive destroys the ability to replay and compare releases. Do not rename individual Shapefile sidecars or strip CRS and nodata metadata. Keep privileged downloads and signed URLs out of Git.
- `interim/` holds citation notes and intermediate work. Use names like `source-product-YYYY-MM-DD.ext` with the date meaning documented. Keep report revisions distinct. Record page, observation date, publication date, location precision, agency and URL.
- `processed/<run>/` holds local QA reports, reviewed rows or derived indicators. Record all exclusions and transformations. Blank means unknown. Raw reports, cleaned rows and estimates are different products. No model-ready dataset exists.
- `sample/` is tracked. Include only small, explicitly redistributable, non-sensitive material with attribution. The project-authored `synthetic-monthly-mm.csv` is a test input with a missing March and a zero January. It represents no real place or observation. The two local citation notes are excluded.
