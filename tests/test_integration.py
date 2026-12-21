"""Real input tests are local-only. No automatic external downloads or database writes."""
import os
from pathlib import Path

import pytest

from gis import pipeline
from gis.acquire import manifest

ROOT = Path(os.getenv("FLOOD_RAW", "data/raw"))


def test_real_notes():
    if not pipeline.NOTES.exists():
        pytest.skip("private inventory unavailable")
    batches, qa = pipeline.observations(pipeline.NOTES)
    assert qa["reports"] == sum(len(b["rows"]) for b in batches) == 8
    assert qa["missing_pairs"] == 8 and qa["missing_publication"] == 2
    assert qa["candidate_overlaps"] == [["ndma-3.1.3.5", "pdma-7416-swat"]]
    assert all(row["geom"] is None for b in batches for row in b["rows"])


def require_asset(name):
    path = ROOT / manifest()[name]["path"]
    if not path.is_file():
        pytest.skip(f"{name}: original file unavailable")


def test_real_boundary():
    require_asset("geo2019")
    batches, qa = pipeline.prepare("geo2019", ROOT)
    assert qa["features"] == 126 and qa["edge_coverage_valid"]
    assert all(row["provisional"] and row["reference_year"] == 2019
               for row in batches[0]["rows"])


@pytest.mark.parametrize("kind", ["chirps", "srtm"])
def test_real_raster(kind):
    require_asset(kind)
    pytest.importorskip("rasterio")
    batches, qa = pipeline.prepare(kind, ROOT)
    assert qa["valid"] > 0
    if kind == "chirps":
        assert qa["minimum"] >= 0
        assert len(batches[0]["rows"]) == qa["valid"] + qa["missing"]
    else:
        assert 0 <= qa["mean_slope_deg"] <= 90
        assert sum(qa["aspect_octants"]) <= qa["valid"]


def test_real_rivers():
    require_asset("rivers")
    require_asset("geo2019")
    if os.getenv("FLOOD_RIVER_TERMS") != "accepted":
        pytest.skip("requires local HydroSHEDS terms review")
    batches, qa = pipeline.prepare("rivers", ROOT, True)
    assert 0 < len(batches[0]["rows"]) == qa["intersections"] <= qa["inspected"]


def test_live_postgis():
    if not os.getenv("DATABASE_URL"):
        pytest.skip("no DATABASE_URL for flood_risk_db")
    from backend.app.database import engine, project_only, tables, EXPECTED
    from sqlalchemy import text
    db = engine()
    try:
        with db.connect() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            project_only(conn)
            assert conn.scalar(text("SELECT postgis_version()"))
            schema = tables(conn)
            assert {f"flood.{name}" for name in EXPECTED} <= set(schema.tables)
            assert conn.scalar(text("SELECT ST_SRID(ST_SetSRID(ST_MakePoint(71,34),4326))")) == 4326
    finally:
        db.dispose()


def test_live_rollback():
    """Explicit opt-in because PostgreSQL sequences can advance even on rollback."""
    if not os.getenv("DATABASE_URL") or os.getenv("FLOOD_TEST_WRITE") != "rollback":
        pytest.skip("requires project DATABASE_URL and FLOOD_TEST_WRITE=rollback")
    if not pipeline.NOTES.exists():
        pytest.skip("private inventory unavailable")
    from backend.app.database import engine
    from backend.app.database.ingest import write
    batches, qa = pipeline.observations(pipeline.NOTES)
    db = engine()
    try:
        with db.connect() as conn:
            transaction = conn.begin()
            try:
                first = write(conn, "events", batches, "rollback-check", qa)
                again = write(conn, "events", batches, "rollback-check", qa)
                assert sum(item["rows"] for item in first) == qa["reports"]
                assert all(item["reused"] for item in again)
            finally:
                transaction.rollback()
    finally:
        db.dispose()
