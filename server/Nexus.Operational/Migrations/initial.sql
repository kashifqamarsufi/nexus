CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA ops;

-- Validate numeric input before PostGIS can normalize an out-of-range coordinate.
CREATE FUNCTION ops.point(lon double precision, lat double precision)
RETURNS geography IMMUTABLE LANGUAGE plpgsql AS $$
BEGIN
    IF lon IS NULL AND lat IS NULL THEN RETURN NULL; END IF;
    IF lon IS NULL OR lat IS NULL OR lon NOT BETWEEN -180 AND 180 OR lat NOT BETWEEN -90 AND 90 THEN
        RAISE EXCEPTION 'invalid coordinate pair' USING ERRCODE='22023';
    END IF;
    RETURN ST_SetSRID(ST_MakePoint(lon,lat),4326)::geography;
END $$;

-- One physical database per operator and data class. Set identity once at initialization.
CREATE TABLE ops.deployment (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    operator_id text NOT NULL CHECK (operator_id <> ''),
    data_class text NOT NULL CHECK (data_class IN ('synthetic','operational')),
    timezone text NOT NULL, writable boolean NOT NULL DEFAULT true
);
CREATE TABLE ops.warehouse (
    id text PRIMARY KEY, name text NOT NULL, city text, active boolean NOT NULL,
    point geography(Point,4326) NOT NULL, created_at timestamptz NOT NULL, updated_at timestamptz NOT NULL
);
CREATE TABLE ops.driver (
    id text PRIMARY KEY, code text UNIQUE NOT NULL, name text NOT NULL, vehicle text NOT NULL,
    active boolean NOT NULL, status text NOT NULL CHECK(status IN ('offline','idle','at_pickup','delivering')),
    warehouse_id text REFERENCES ops.warehouse, point geography(Point,4326), last_ping timestamptz,
    speed double precision CHECK(speed BETWEEN 0 AND 300), heading double precision CHECK(heading BETWEEN 0 AND 360),
    total integer NOT NULL DEFAULT 0 CHECK(total >= 0), successful integer NOT NULL DEFAULT 0 CHECK(successful BETWEEN 0 AND total),
    created_at timestamptz NOT NULL, updated_at timestamptz NOT NULL
);
CREATE INDEX driver_point_gist ON ops.driver USING gist(point);
CREATE INDEX warehouse_point_gist ON ops.warehouse USING gist(point);
CREATE TABLE ops.delivery (
    id text PRIMARY KEY, code text NOT NULL, vendor text NOT NULL, address text NOT NULL,
    warehouse_id text NOT NULL REFERENCES ops.warehouse, driver_id text REFERENCES ops.driver,
    destination geography(Point,4326), priority text NOT NULL DEFAULT 'normal',
    status text NOT NULL CHECK(status IN ('pending','offered','assigned','picked_up','delivered','cancelled','failed')),
    eta_minutes integer CHECK(eta_minutes >= 0), assigned_at timestamptz, picked_up_at timestamptz, delivered_at timestamptz,
    created_at timestamptz NOT NULL, updated_at timestamptz NOT NULL, UNIQUE(vendor,code),
    CHECK(status NOT IN ('offered','assigned','picked_up') OR driver_id IS NOT NULL)
);
CREATE UNIQUE INDEX driver_reservation ON ops.delivery(driver_id) WHERE status IN ('offered','assigned','picked_up');
CREATE TABLE ops.alert (
    id text PRIMARY KEY, type text NOT NULL, severity text NOT NULL, message text NOT NULL, action text,
    order_id text REFERENCES ops.delivery, driver_id text REFERENCES ops.driver, resolved boolean NOT NULL,
    created_at timestamptz NOT NULL, updated_at timestamptz NOT NULL
);
CREATE TABLE ops.receipt (
    actor text NOT NULL, operation text NOT NULL, request_id uuid NOT NULL, fingerprint bytea NOT NULL,
    response jsonb NOT NULL, PRIMARY KEY(actor,operation,request_id)
);
CREATE TABLE ops.decision (
    id uuid PRIMARY KEY, order_id text NOT NULL REFERENCES ops.delivery, driver_id text NOT NULL REFERENCES ops.driver,
    actor text NOT NULL, candidates jsonb NOT NULL, policy text NOT NULL, eta_minutes integer NOT NULL CHECK(eta_minutes >= 0),
    occurred_at timestamptz NOT NULL
);
CREATE TABLE ops.offer (
    id uuid PRIMARY KEY REFERENCES ops.decision, expires_at timestamptz NOT NULL,
    state text NOT NULL CHECK(state IN ('open','accepted','rejected','expired','cancelled'))
);
-- The append-only event table is also the transactional outbox. Consumers retain a cursor.
CREATE TABLE ops.event (
    cursor bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, event_id uuid NOT NULL UNIQUE,
    schema_version integer NOT NULL DEFAULT 1 CHECK(schema_version=1), operator_id text NOT NULL, entity_type text NOT NULL,
    entity_id text NOT NULL, version bigint NOT NULL, kind text NOT NULL, actor text NOT NULL, source text NOT NULL,
    occurred_at timestamptz NOT NULL, received_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    trace_id uuid NOT NULL, payload jsonb NOT NULL, UNIQUE(entity_type,entity_id,version)
);
CREATE FUNCTION ops.immutable_event() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'immutable event'; END $$;
CREATE TRIGGER event_immutable BEFORE UPDATE OR DELETE ON ops.event FOR EACH ROW EXECUTE FUNCTION ops.immutable_event();
CREATE TABLE ops.outcome (
    order_id text PRIMARY KEY REFERENCES ops.delivery, event_id uuid UNIQUE NOT NULL REFERENCES ops.event(event_id),
    actor text NOT NULL, delivered_at timestamptz NOT NULL
);
CREATE TABLE ops.location_observation (
    id uuid PRIMARY KEY, event_id uuid NOT NULL REFERENCES ops.event(event_id), point geography(Point,4326) NOT NULL,
    kind text NOT NULL, duration_seconds integer CHECK(duration_seconds >= 0), quality text NOT NULL,
    occurred_at timestamptz NOT NULL
);
CREATE INDEX observation_point_gist ON ops.location_observation USING gist(point);
-- Preserve unmapped legacy fields and reference-only tables during import for reconciliation.
CREATE TABLE ops.import_record (
    source_table text NOT NULL, source_id text NOT NULL, original jsonb NOT NULL,
    PRIMARY KEY(source_table,source_id)
);

CREATE TABLE ops.import_baseline(singleton boolean PRIMARY KEY CHECK(singleton));
