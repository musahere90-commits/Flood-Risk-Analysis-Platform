"""PostgreSQL access for a dedicated project database."""
import os
from pathlib import Path

from sqlalchemy import MetaData, create_engine, text
from sqlalchemy.engine import make_url

SCHEMA = Path(__file__).with_name("001_initial.sql")
SPATIAL = {"administrative_areas": "MULTIPOLYGON", "flood_events": "POINT",
           "rainfall_observations": "POINT", "river_networks": "MULTILINESTRING",
           "elevation_metadata": "POLYGON"}
EXPECTED = set(SPATIAL) | {"data_sources", "dataset_versions", "processing_runs"}


def database_url():
    value = os.environ.get("DATABASE_URL")
    if not value:
        raise ValueError("Set DATABASE_URL for a dedicated project database")
    url = make_url(value)
    if url.drivername != "postgresql+psycopg" or not url.database:
        raise ValueError("Use postgresql+psycopg and specify a database")
    return url


def engine():
    return create_engine(database_url(), pool_pre_ping=True, hide_parameters=True,
                         connect_args={"connect_timeout": 8})


def tables(connection) -> MetaData:
    """GeoAlchemy registers geometry reflection with the PostgreSQL dialect."""
    from geoalchemy2 import Geometry

    metadata = MetaData(schema="flood")
    metadata.reflect(bind=connection)
    missing = {f"flood.{name}" for name in EXPECTED} - set(metadata.tables)
    if missing:
        raise ValueError(f"missing project tables: {sorted(missing)}")
    for name, kind in SPATIAL.items():
        column = metadata.tables[f"flood.{name}"].c.geom
        if (not isinstance(column.type, Geometry) or column.type.srid != 4326
                or column.type.geometry_type.upper() != kind):
            raise ValueError(f"unexpected geometry type for {name}")
    indexed = set(connection.scalars(text("""
        SELECT t.relname FROM pg_index i
        JOIN pg_class t ON t.oid=i.indrelid
        JOIN pg_namespace n ON n.oid=t.relnamespace
        JOIN pg_class idx ON idx.oid=i.indexrelid
        JOIN pg_am am ON am.oid=idx.relam
        JOIN pg_attribute a ON a.attrelid=t.oid AND a.attnum=i.indkey[0]
        WHERE n.nspname='flood' AND am.amname='gist' AND a.attname='geom'
          AND i.indisvalid AND i.indisready AND i.indpred IS NULL
    """)))
    if set(SPATIAL) - indexed:
        raise ValueError(f"missing GiST indexes: {sorted(set(SPATIAL) - indexed)}")
    return metadata


def project_only(connection):
    if connection.scalar(text("SELECT current_database()")) != "flood_risk_db":
        raise ValueError("refusing to operate outside flood_risk_db")


def setup(initialize=False, enable_postgis=False) -> None:
    db = engine()
    try:
        with db.begin() as connection:
            project_only(connection)
            if enable_postgis:
                connection.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
            connection.execute(text("SELECT postgis_version()"))
            if initialize:
                connection.exec_driver_sql(SCHEMA.read_text(encoding="utf8"))
            print(sorted(tables(connection).tables))
    finally:
        db.dispose()
