# Areas of interest · schema version 1

[areas-of-interest.json](../data/areas-of-interest.json) declares named areas for future alignment. Swat is the configuration default. Existing commands still use their original settings. The configuration contains no district coordinates or copied polygons.

## Field reference

All fields are required for the indicated object. Use UTF-8 JSON with unique keys.

| Field | Meaning and validation |
|---|---|
| `schema_version` | Integer format revision. Version 1 is the only supported revision. |
| `default_aoi` | Key of an entry in `areas`. The pilot is `swat`. |
| `areas` | Object keyed by unique lowercase identifiers using letters, digits and single hyphens between words. |
| `areas.<key>.name` | Nonempty display label. |
| `areas.<key>.type` | `district` for a feature reference or `bbox` for a development rectangle. |
| `candidate_tiles` | Object listing candidate identifiers by product. |
| `candidate_tiles.srtm` | Nonempty array of unique, uppercase SRTM tile identifiers in hemisphere, two-digit latitude, hemisphere, three-digit longitude order. N34E071 preserves the original selection. N34E072 and N35E072 are pilot candidates. No file availability or coverage is implied. |

### District fields

| Field | Meaning and validation |
|---|---|
| `dataset` | Key `geo2019` in [datasets.json](../data/datasets.json), identifying the provisional 2019 geoBoundaries Pakistan ADM2 source. |
| `id_field` | Original identifier property, `shapeID`. |
| `id_value` | Exact source identifier as a string. Preserve case and all digits. |
| `name_field` | Original district label property, `shapeName`. |
| `expected_name` | Exact source label paired with the identifier. Independent of the display label. |
| `reference_year` | Integer 2019, the represented geography year. |
| `provisional` | Boolean true. This source cannot establish Census 2023 geography. |

### Rectangle fields

| Field | Meaning and validation |
|---|---|
| `crs` | `EPSG:4326`, WGS84 geographic coordinates. |
| `bounds` | Four finite numbers in west, south, east, north order, longitude then latitude in degrees. West must precede east and south must precede north. |
| `purpose` | `development` identifies a test window without administrative status. |

## Add a district

1. Check the [Phase 1 feature inventory](phase-1-pak-adm2-gis-validation.md) for the exact name and identifier. Verify its provincial relevance independently because the source lacks a province field.
2. Copy the Swat object under a new key inside `areas`. Update `name`, `id_value` and `expected_name` together. Retain the 2019 source fields and provisional flag. Keep the pilot and development window entries intact.
3. Run `python -m pytest -q tests/test_aoi_config.py` from the repository root. The tests compare district references with the checked-in inventory without loading the GeoJSON. No Python edits are needed for another inventoried district.

The tests check configuration structure and project defaults only. They do not validate spatial coverage or perform geographic calculations.
