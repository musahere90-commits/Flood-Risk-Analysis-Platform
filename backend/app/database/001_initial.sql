-- Run once in a transaction with PostGIS pre-enabled. Fail on existing schema.
CREATE SCHEMA flood;

CREATE TABLE flood.data_sources (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL,
    organization text NOT NULL,
    source_url text NOT NULL UNIQUE,
    terms_url text,
    rights text NOT NULL,
    attribution text,
    public_release_reviewed boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE flood.dataset_versions (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_id bigint NOT NULL REFERENCES flood.data_sources(id),
    version text NOT NULL,
    asset_uri text NOT NULL,
    sha256 text NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    published date,
    acquired_at timestamptz NOT NULL,
    source_crs text,
    metadata jsonb NOT NULL DEFAULT '{}',
    UNIQUE (source_id, version, sha256),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE flood.processing_runs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    version_id bigint NOT NULL REFERENCES flood.dataset_versions(id),
    command text NOT NULL,
    code_revision text NOT NULL,
    parameters jsonb NOT NULL DEFAULT '{}',
    qa jsonb,
    status text NOT NULL CHECK (status IN ('running','failed','held','passed')),
    finished_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (finished_at >= created_at)
);
CREATE INDEX runs_version ON flood.processing_runs(version_id);

CREATE TABLE flood.administrative_areas (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id bigint NOT NULL REFERENCES flood.processing_runs(id),
    source_code text NOT NULL,
    name text NOT NULL,
    reference_year smallint NOT NULL CHECK (reference_year BETWEEN 1800 AND 2200),
    provisional boolean NOT NULL DEFAULT true,
    geom geometry(MultiPolygon,4326) NOT NULL,
    UNIQUE (run_id, source_code),
    CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom)),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE flood.flood_events (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id bigint NOT NULL REFERENCES flood.processing_runs(id),
    report_key text NOT NULL,
    source_locator text NOT NULL,
    event_year smallint NOT NULL CHECK (event_year BETWEEN 1800 AND 2200),
    event_date date CHECK (extract(year FROM event_date) = event_year),
    reported_location text NOT NULL,
    flood_type text,
    description text NOT NULL,
    impacts jsonb,
    affected bigint CHECK (affected >= 0),
    area_id bigint REFERENCES flood.administrative_areas(id),
    geom geometry(Point,4326),
    CHECK (geom IS NULL OR (NOT ST_IsEmpty(geom) AND ST_X(geom) BETWEEN -180 AND 180
           AND ST_Y(geom) BETWEEN -90 AND 90)),
    UNIQUE (run_id, report_key),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX events_date ON flood.flood_events(event_year, event_date);
CREATE INDEX events_area ON flood.flood_events(area_id);

CREATE TABLE flood.rainfall_observations (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id bigint NOT NULL REFERENCES flood.processing_runs(id),
    cell_id text NOT NULL,
    period_start date NOT NULL,
    cadence text NOT NULL CHECK (cadence IN ('day','month')),
    CHECK (cadence <> 'month' OR extract(day FROM period_start) = 1),
    amount_mm double precision CHECK (amount_mm >= 0 AND amount_mm < 'Infinity'::float8),
    geom geometry(Point,4326) NOT NULL,
    CHECK (NOT ST_IsEmpty(geom) AND ST_X(geom) BETWEEN -180 AND 180 AND ST_Y(geom) BETWEEN -90 AND 90),
    UNIQUE (run_id, cell_id, cadence, period_start),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX rain_date ON flood.rainfall_observations(period_start);

CREATE TABLE flood.elevation_metadata (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id bigint NOT NULL REFERENCES flood.processing_runs(id),
    tile_id text NOT NULL,
    vertical_datum text NOT NULL,
    step_degrees double precision NOT NULL CHECK (step_degrees > 0 AND step_degrees <= 1),
    nodata double precision,
    geom geometry(Polygon,4326) NOT NULL CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom)),
    UNIQUE (run_id, tile_id),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE flood.river_networks (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id bigint NOT NULL REFERENCES flood.processing_runs(id),
    reach_code text NOT NULL,
    downstream_code text,
    strahler smallint CHECK (strahler >= 1),
    upstream_km2 numeric(15,4) CHECK (upstream_km2 >= 0),
    length_km numeric(15,4) CHECK (length_km > 0),
    geom geometry(MultiLineString,4326) NOT NULL CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom)),
    UNIQUE (run_id, reach_code),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX areas_geom ON flood.administrative_areas USING gist (geom);
CREATE INDEX events_geom ON flood.flood_events USING gist (geom);
CREATE INDEX rain_geom ON flood.rainfall_observations USING gist (geom);
CREATE INDEX dem_geom ON flood.elevation_metadata USING gist (geom);
CREATE INDEX rivers_geom ON flood.river_networks USING gist (geom);

CREATE FUNCTION flood.touch_updated() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at := clock_timestamp();
    RETURN NEW;
END;
$$;

CREATE TRIGGER stamp BEFORE UPDATE ON flood.data_sources
    FOR EACH ROW EXECUTE FUNCTION flood.touch_updated();
CREATE TRIGGER stamp BEFORE UPDATE ON flood.dataset_versions
    FOR EACH ROW EXECUTE FUNCTION flood.touch_updated();
CREATE TRIGGER stamp BEFORE UPDATE ON flood.processing_runs
    FOR EACH ROW EXECUTE FUNCTION flood.touch_updated();
CREATE TRIGGER stamp BEFORE UPDATE ON flood.administrative_areas
    FOR EACH ROW EXECUTE FUNCTION flood.touch_updated();
CREATE TRIGGER stamp BEFORE UPDATE ON flood.flood_events
    FOR EACH ROW EXECUTE FUNCTION flood.touch_updated();
CREATE TRIGGER stamp BEFORE UPDATE ON flood.rainfall_observations
    FOR EACH ROW EXECUTE FUNCTION flood.touch_updated();
CREATE TRIGGER stamp BEFORE UPDATE ON flood.elevation_metadata
    FOR EACH ROW EXECUTE FUNCTION flood.touch_updated();
CREATE TRIGGER stamp BEFORE UPDATE ON flood.river_networks
    FOR EACH ROW EXECUTE FUNCTION flood.touch_updated();
