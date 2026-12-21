"""Synthetic fixtures and isolated SQLAlchemy tests. No live PostgreSQL claims."""
import json
from unittest.mock import Mock

import geopandas as gpd
import pytest
from shapely.geometry import Polygon, LineString
from sqlalchemy import create_engine, text

from backend.app.database import project_only, ingest
from gis import pipeline
from gis.acquire import digest, register_tile


def test_target_guard():
    connection = Mock()
    connection.scalar.return_value = "other"
    with pytest.raises(ValueError, match="outside"):
        project_only(connection)


def test_registration_no_signed_url(tmp_path):
    with pytest.raises(ValueError, match="unsigned"):
        register_tile(tmp_path, "2025-01-01", "https://example.org/?signature=x", "0"*64)


def test_inventory_checksum(tmp_path):
    file = tmp_path / "test.csv"
    file.write_text("fixture")
    file.with_suffix(".json").write_text(json.dumps({"sha256": digest(file)}))
    file.write_text("changed")
    with pytest.raises(ValueError, match="checksum"):
        pipeline.observations(file)


def test_exact_intersection():
    areas = gpd.GeoDataFrame({"shapeID": [pipeline.SWAT], "shapeName": ["Swat"]},
                             geometry=[Polygon([(0, 0), (2, 0), (0, 2)])], crs=4326)
    lines = [LineString([(-1, 1), (1, 1)]), LineString([(1.5, 1.5), (1.6, 1.6)])]
    rivers = gpd.GeoDataFrame(dict(HYRIV_ID=[1, 2], NEXT_DOWN=[0, 0], ORD_STRA=[1, 1],
                                   UPLAND_SKM=[10, 11], LENGTH_KM=[2, 3]), geometry=lines, crs=4326)
    rows = pipeline.reaches(rivers, areas)
    assert len(rows) == 1 and rows[0]["reach_code"] == "1"
    assert "-1 1" in rows[0]["geom"]


def test_offline_transaction(monkeypatch):
    """Exercise the loader against a throwaway relational subset, without GIS."""
    from sqlalchemy import MetaData
    db = create_engine("sqlite://")
    with db.begin() as conn:
        conn.exec_driver_sql("ATTACH DATABASE ':memory:' AS flood")
        for name, fields in {
            "data_sources": "source_url TEXT UNIQUE",
            "dataset_versions": "source_id INT, version TEXT, sha256 TEXT, UNIQUE(source_id,version,sha256)",
            "processing_runs": ("command TEXT, code_revision TEXT, version_id INT, parameters JSON, "
                                "qa JSON, status TEXT, finished_at TEXT"),
            "flood_events": "run_id INT, report_key TEXT, UNIQUE(run_id,report_key)",
        }.items():
            conn.exec_driver_sql(f"CREATE TABLE flood.{name}(id INTEGER PRIMARY KEY, {fields})")
        for function, arity in [("pg_advisory_xact_lock", 1), ("clock_timestamp", 0)]:
            conn.connection.driver_connection.create_function(function, arity, lambda *args: 1)
        metadata = MetaData(schema="flood")
        metadata.reflect(bind=conn)
    monkeypatch.setattr(ingest, "tables", lambda _: metadata)
    monkeypatch.setattr(ingest, "project_only", lambda _: None)
    fixture = dict(source={"source_url": "https://example.org"}, asset={"version": "1", "sha256": "a"*64},
                   parameters={"scope": "fixture"}, rows=[{"report_key": "fixture"}])
    with db.begin() as conn:
        first = ingest.write(conn, "events", [fixture], "a", {})
        again = ingest.write(conn, "events", [fixture], "a", {})
        assert not first[0]["reused"] and again[0]["reused"]
    with pytest.raises(ValueError, match="empty batch"):
        with db.begin() as conn:
            ingest.write(conn, "events", [fixture, dict(fixture, rows=[])], "b", {})
    with db.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM flood.flood_events")) == 1
        assert conn.scalar(text("SELECT count(*) FROM flood.processing_runs")) == 1
    db.dispose()
