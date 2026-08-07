-- Net-Lease Cap-Rate Intelligence Platform — PostGIS schema (M0)
-- Requires PostGIS: CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis;

-- ---------- reference: tenants & credit ----------
CREATE TABLE IF NOT EXISTS tenants (
    tenant_id        TEXT PRIMARY KEY,
    name             TEXT NOT NULL,
    ticker           TEXT,
    is_public        BOOLEAN NOT NULL DEFAULT FALSE,
    sector           TEXT NOT NULL,
    credit_rating    TEXT,
    credit_tier      TEXT CHECK (credit_tier IN ('IG','sub-IG','unrated')),
    brand_strength   NUMERIC(4,3)
);

CREATE TABLE IF NOT EXISTS cap_rate_benchmarks (
    sector       TEXT NOT NULL,
    credit_tier  TEXT NOT NULL,
    cap_low      NUMERIC(5,2) NOT NULL,
    cap_high     NUMERIC(5,2) NOT NULL,
    source       TEXT,
    PRIMARY KEY (sector, credit_tier)
);

-- ---------- properties (spatial) ----------
CREATE TABLE IF NOT EXISTS properties (
    property_id       BIGSERIAL PRIMARY KEY,
    external_ref      TEXT UNIQUE,
    address           TEXT, city TEXT, state TEXT, zip TEXT,
    sector            TEXT NOT NULL,
    building_sf       INTEGER CHECK (building_sf > 0),
    lot_sf            INTEGER,
    year_built        INTEGER CHECK (year_built BETWEEN 1900 AND 2100),
    lease_type        TEXT CHECK (lease_type IN ('NNN','NN','absolute','ground')),
    current_tenant_id TEXT REFERENCES tenants(tenant_id),
    geom              geometry(Point, 4326)
);
CREATE INDEX IF NOT EXISTS ix_properties_geom ON properties USING GIST (geom);

-- ---------- leases ----------
CREATE TABLE IF NOT EXISTS leases (
    lease_id             BIGSERIAL PRIMARY KEY,
    property_id          BIGINT REFERENCES properties(property_id),
    tenant_id            TEXT REFERENCES tenants(tenant_id),
    commence_date        DATE,
    expire_date          DATE,
    remaining_term_years NUMERIC(5,2) CHECK (remaining_term_years >= 0),
    base_annual_rent     NUMERIC(14,2),
    escalation_pct       NUMERIC(5,2),
    escalation_freq      TEXT DEFAULT 'annual',
    options_json         JSONB
);

-- ---------- comps / listings ----------
CREATE TABLE IF NOT EXISTS comps (
    deal_id      TEXT PRIMARY KEY,
    property_id  BIGINT REFERENCES properties(property_id),
    status       TEXT CHECK (status IN ('listing','closed')),
    price        NUMERIC(14,2),
    noi          NUMERIC(14,2),
    cap_rate     NUMERIC(6,3) CHECK (cap_rate > 0 AND cap_rate < 20),
    source       TEXT,
    list_date    DATE,
    close_date   DATE
);

-- ---------- trade areas (spatial) ----------
CREATE TABLE IF NOT EXISTS trade_areas (
    property_id     BIGINT REFERENCES properties(property_id),
    drive_minutes   INTEGER,
    population       INTEGER,
    daytime_pop      INTEGER,
    median_hh_income INTEGER,
    traffic_count    INTEGER,
    geom             geometry(Polygon, 4326),
    PRIMARY KEY (property_id, drive_minutes)
);
CREATE INDEX IF NOT EXISTS ix_trade_areas_geom ON trade_areas USING GIST (geom);

-- ---------- model registry + predictions ----------
CREATE TABLE IF NOT EXISTS model_runs (
    run_id          TEXT PRIMARY KEY,
    model_version   TEXT,
    trained_at      TIMESTAMPTZ,
    model           TEXT,
    mae_bps         NUMERIC(6,1),
    r2              NUMERIC(5,3),
    feature_list    JSONB
);

CREATE TABLE IF NOT EXISTS predictions (
    deal_id         TEXT REFERENCES comps(deal_id),
    run_id          TEXT REFERENCES model_runs(run_id),
    predicted_cap   NUMERIC(6,3),
    residual_bps    NUMERIC(7,1),
    signal          TEXT,
    mispricing_rank INTEGER,
    anomaly_score   INTEGER,
    PRIMARY KEY (deal_id, run_id)
);

-- ---------- auth: users (M3) ----------
CREATE TABLE IF NOT EXISTS users (
    id              BIGSERIAL PRIMARY KEY,
    username        TEXT UNIQUE NOT NULL,
    email           TEXT,
    hashed_password TEXT NOT NULL,
    role            TEXT NOT NULL CHECK (role IN ('admin','analyst','broker','client','readonly')),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_users_username ON users(username);

-- ---------- serving: denormalized scored listings (M3) ----------
CREATE TABLE IF NOT EXISTS scored_listings (
    deal_id         TEXT PRIMARY KEY,
    tenant_id       TEXT,
    tenant_name     TEXT,
    sector          TEXT,
    credit_tier     TEXT,
    remaining_term_years NUMERIC(5,2),
    cap_rate        NUMERIC(6,3),
    predicted_cap   NUMERIC(6,3),
    residual_bps    NUMERIC(7,1),
    signal          TEXT,
    mispricing_rank INTEGER,
    anomaly_score   INTEGER,
    price           NUMERIC(14,2),
    metro           TEXT,
    state           TEXT,
    lat             DOUBLE PRECISION,
    lng             DOUBLE PRECISION,
    geom            geometry(Point, 4326),
    scored_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_scored_geom ON scored_listings USING GIST (geom);
CREATE INDEX IF NOT EXISTS ix_scored_signal ON scored_listings(signal);
