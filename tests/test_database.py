"""Offline DDL contract tests. No server credentials needed."""
import re

import pytest

from backend.app.database import SCHEMA, database_url


def test_config(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ValueError):
        database_url()
    monkeypatch.setenv("DATABASE_URL", "sqlite:///test")
    with pytest.raises(ValueError):
        database_url()
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost/test")
    assert database_url().database == "test"


def test_ddl():
    sql = SCHEMA.read_text()
    tables = dict(re.findall(r"CREATE TABLE flood\.(\w+) \((.*?)\n\);", sql, re.S))
    spatial = {"administrative_areas", "flood_events", "rainfall_observations",
               "elevation_metadata", "river_networks"}
    assert set(tables) == spatial | {"data_sources", "dataset_versions", "processing_runs"}
    for name, body in tables.items():
        assert "PRIMARY KEY" in body and "created_at" in body and "updated_at" in body
        assert f"BEFORE UPDATE ON flood.{name}" in sql
        if name in spatial:
            assert f"ON flood.{name} USING gist (geom)" in sql
            assert ",4326)" in body and "REFERENCES flood.processing_runs" in body
    assert "REFERENCES flood.dataset_versions" in tables["processing_runs"]
    assert "REFERENCES flood.data_sources" in tables["dataset_versions"]
    assert "DROP " not in sql
