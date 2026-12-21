"""Atomic, repeatable loads into an already initialized project database."""
from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert

from . import engine, project_only, tables

TARGETS = {"events": "flood_events", "chirps": "rainfall_observations",
           "srtm": "elevation_metadata", "rivers": "river_networks",
           "geo2019": "administrative_areas"}


def resolve(connection, table, values, identity):
    """Return an existing key on conflict without updating the source record."""
    statement = insert(table).values(**values).on_conflict_do_nothing(
        index_elements=list(identity)).returning(table.c.id)
    key = connection.scalar(statement)
    if key is None:
        key = connection.execute(select(table.c.id).filter_by(
            **{name: values[name] for name in identity})).scalar_one()
    return key


def write(connection, kind, batches, revision, qa):
    project_only(connection)
    metadata = tables(connection)

    def table(name):
        return metadata.tables["flood." + name]

    runs, target = table("processing_runs"), table(TARGETS[kind])
    results = []
    # Serialize project imports to avoid duplicate runs during concurrent retries.
    connection.execute(text("SELECT pg_advisory_xact_lock(71620261)"))
    for batch in batches:
        if not batch["rows"]:
            raise ValueError("empty batch")
        source = resolve(connection, table("data_sources"), batch["source"], ["source_url"])
        version = resolve(connection, table("dataset_versions"),
                          dict(batch["asset"], source_id=source), ["source_id", "version", "sha256"])
        params = batch["parameters"]
        existing = connection.scalar(select(runs.c.id).where(
            runs.c.version_id == version, runs.c.command == kind,
            runs.c.parameters == params, runs.c.code_revision == revision,
            runs.c.status == "passed"))
        if existing is None:
            run_id = connection.scalar(runs.insert().values(
                command=kind, code_revision=revision, version_id=version,
                parameters=params, qa=qa, status="running").returning(runs.c.id))
            rows = batch["rows"]
            for start in range(0, len(rows), 500):
                connection.execute(target.insert(), [
                    dict(row, run_id=run_id) for row in rows[start:start + 500]])
            connection.execute(runs.update().where(runs.c.id == run_id).values(
                finished_at=func.clock_timestamp(), status="passed"))
        else:
            run_id = existing
        count = connection.scalar(select(func.count()).select_from(target).where(target.c.run_id == run_id))
        if count != len(batch["rows"]):
            raise ValueError("database row count mismatch")
        results.append({"run_id": run_id, "rows": count, "reused": existing is not None})
    return results


def ingest(kind, batches, revision, qa):
    db = engine()
    try:
        with db.begin() as connection:
            return write(connection, kind, batches, revision, qa)
    finally:
        db.dispose()
