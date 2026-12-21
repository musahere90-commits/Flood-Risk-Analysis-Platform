"""Step 3.2 configuration contract. No GIS, network or database access."""
import json
import math
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "data/areas-of-interest.json"
INVENTORY = ROOT / "docs/phase-1-pak-adm2-gis-validation.md"


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def load():
    return json.loads(CONFIG.read_text(encoding="utf8"), object_pairs_hook=unique)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"expected fields: {keys}")


def validate(config):
    fields(config, "schema_version default_aoi areas candidate_tiles")
    if type(config["schema_version"]) is not int or config["schema_version"] != 1:
        raise ValueError("unsupported schema")
    areas = config["areas"]
    if (not isinstance(areas, dict) or not isinstance(config["default_aoi"], str)
            or config["default_aoi"] not in areas):
        raise ValueError("unknown default AOI")
    inventory = re.findall(r"^\| \d+ \| ([^|]+) \| `(\w+)`",
                           INVENTORY.read_text(encoding="utf8"), re.M)
    for key, area in areas.items():
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key) or not isinstance(area, dict):
            raise ValueError("invalid AOI entry")
        if not isinstance(area.get("name"), str) or not area["name"].strip():
            raise ValueError("missing label")
        if area.get("type") == "district":
            fields(area, "name type dataset id_field id_value name_field expected_name reference_year provisional")
            if (area["dataset"] != "geo2019" or area["id_field"] != "shapeID"
                    or area["name_field"] != "shapeName" or area["provisional"] is not True
                    or type(area["reference_year"]) is not int or area["reference_year"] != 2019):
                raise ValueError("incorrect source metadata")
            if [name for name, ident in inventory if ident == area["id_value"]] != [area["expected_name"]]:
                raise ValueError("district reference does not match inventory")
        elif area.get("type") == "bbox":
            fields(area, "name type crs bounds purpose")
            b = area["bounds"]
            if (area["crs"] != "EPSG:4326" or area["purpose"] != "development"
                    or not isinstance(b, list) or len(b) != 4
                    or not all(type(v) in (int, float) and math.isfinite(v) for v in b)
                    or not -180 <= b[0] < b[2] <= 180 or not -90 <= b[1] < b[3] <= 90):
                raise ValueError("invalid development window")
        else:
            raise ValueError("unknown AOI type")
    fields(config["candidate_tiles"], "srtm")
    tiles = config["candidate_tiles"]["srtm"]
    if not isinstance(tiles, list) or not tiles:
        raise ValueError("missing tile candidates")
    for tile in tiles:
        m = re.fullmatch(r"([NS])([0-9]{2})([EW])([0-9]{3})", tile) if isinstance(tile, str) else None
        if (not m or int(m[2]) > (59 if m[1] == "N" else 56)
                or int(m[4]) > (179 if m[3] == "E" else 180)
                or tile.startswith("S00") or tile.endswith("W000")):
            raise ValueError("invalid tile identifier")
    if len(tiles) != len(set(tiles)):
        raise ValueError("duplicate tile identifier")


def test_project_defaults():
    config = load()
    validate(config)
    assert config["default_aoi"] == "swat"
    swat = config["areas"]["swat"]
    assert swat["id_value"] == "23200576B1823729187559"
    assert swat["name"] == swat["expected_name"] == "Swat"
    datasets = json.loads((ROOT / "data/datasets.json").read_text(encoding="utf8"))
    assert datasets[swat["dataset"]]["version"] == "PAK-ADM2-23200576"
    assert config["areas"]["development-window"]["bounds"] == [71.1, 34.1, 71.9, 34.9]
    assert config["candidate_tiles"]["srtm"] == ["N34E071", "N34E072", "N35E072"]


@pytest.mark.parametrize("path", ["schema_version", "default_aoi", "areas", "candidate_tiles",
                                  "areas.swat", "areas.swat.id_value", "areas.swat.provisional",
                                  "areas.development-window.bounds", "candidate_tiles.srtm"])
def test_missing(path):
    config = load()
    parent = config
    *parts, key = path.split(".")
    for part in parts:
        parent = parent[part]
    del parent[key]
    with pytest.raises(ValueError):
        validate(config)


@pytest.mark.parametrize("path,value", [
    ("schema_version", True), ("schema_version", 2), ("default_aoi", "missing"),
    ("areas.swat.type", "unsupported"), ("areas.swat.expected_name", "swat"),
    ("areas.swat.id_value", ""), ("areas.swat.dataset", None),
    ("areas.swat.provisional", False), ("areas.swat.reference_year", 2023),
    ("areas.development-window.crs", ""), ("areas.development-window.bounds", []),
    ("areas.development-window.bounds", [1, 1, 1, 1]),
    ("candidate_tiles.srtm", []), ("candidate_tiles.srtm", ["N34E071", "N34E071"]),
    ("candidate_tiles.srtm", ["N99E071"]), ("candidate_tiles.srtm", ["invalid"]),
])
def test_invalid(path, value):
    config = load()
    parent = config
    *parts, key = path.split(".")
    for part in parts:
        parent = parent[part]
    parent[key] = value
    with pytest.raises(ValueError):
        validate(config)


def test_another_inventoried_district_can_be_added_in_memory():
    config = load()
    config["areas"]["buner"] = dict(config["areas"]["swat"], name="Buner",
                                    expected_name="Buner", id_value="23200576B22387790384986")
    config["default_aoi"] = "buner"
    validate(config)


def test_duplicate_key():
    with pytest.raises(ValueError, match="duplicate"):
        json.loads('{"areas": {}, "areas": {}}', object_pairs_hook=unique)
