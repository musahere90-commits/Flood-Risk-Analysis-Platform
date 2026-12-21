# FLOOD GROUND TRUTH AND LABELS

## Review before fitting

Eight local observations lack verified coordinates. Publications may overlap and do not survey dry areas. None qualifies. The supported research target is **Independently surveyed inundation in the following calendar month**. This is a proposed lagged study design, not an established forecast horizon. August 2022 predictors require September 2022 evidence. August flooding must not be substituted. A different target requires a separate temporal design and schema.

Obtain an independent surveyed or satellite-derived inundation inventory with reliable acquisition dates, externally reviewed geolocation, detection limits, cloud and permanent-water exclusions, documented inundation threshold, survey completeness, duplicate resolution, spatial support and sampling frame. Delineate surveyed non-inundated areas separately. Exclude ambiguous cells. Independently review static predictor vintages too. Tests of the software are insufficient for approval.

## Offline contract

Use data/interim/ml-labels.json with schema floodscope.labels.v1, target exactly as above, period YYYY-MM, boundary set to the AOI source SHA-256, crs EPSG:4326, resolution 0.05, classification OBSERVED, reviewed and independent true, reviewer, source, source_sha256, protocol, uncertainty, accuracy_m and observations. Each observation needs a unique non-identifying id, an exact cell ID from the dataset, a geographic group, observed true and integer target 1 or 0. Do not include names or secrets. Only include records meeting the approved protocol. Duplicate cells, mismatched months and locations, nonbinary labels and positional uncertainty above 1000 m are rejected. The positional limit is an engineering guard, not a calibrated accuracy criterion.

After independent review, configure FLOOD_ML_LABELS_SHA256 with the independently checked SHA-256 of that exact file and restart. Rebuild the matrix. The server requires the digest to match, checks for source reuse and rechecks the matrix before fitting. An operator pin establishes trust in a local document. It does not independently prove provenance, temporal availability, geographic accuracy or sampling validity.
