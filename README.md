# National Net-Lease Cap-Rate Intelligence Platform

[![CI](https://github.com/Mc3urry/net-lease-caprate-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Mc3urry/net-lease-caprate-platform/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11-blue)
![Stack](https://img.shields.io/badge/stack-PostGIS%20%C2%B7%20FastAPI%20%C2%B7%20scikit--learn%20%C2%B7%20ArcGIS-0b7285)
![License](https://img.shields.io/badge/license-MIT-green)

A full-stack, spatially-aware system that ingests single-tenant net-lease (STNL) property
listings and comps, **predicts a fair cap rate** from tenant credit, remaining lease term,
sector, escalations, location and interest rates, **flags mispriced deals**, and serves it
all through a REST API and a national ArcGIS deal map.

> Portfolio project mirroring the class of tool **SRS Capital Markets** ($3.5B in 2025)
> builds for its net-lease investor clients. Reuses a PostGIS + GeoPandas ETL +
> scikit-learn + FastAPI + React/ArcGIS architecture.

## Screenshots

<!-- Capture these from the running app (docker compose up -> http://localhost:8080) and drop
     the files in docs/screenshots/. A short GIF of filtering the map is the strongest asset. -->
| National deal map (clustered, signal-colored) | Role-based login & tools |
| --- | --- |
| ![Deal map](docs/screenshots/map.png) | ![Login](docs/screenshots/login.png) |

*Green = underpriced (asking cap above the model's fair cap), red = rich. Filter by signal,
sector, and mispricing; click a deal for its drivers.*

---

## Why it exists

Cap rate = NOI ÷ Price. Its drivers are **tenant credit tier**, **remaining lease term (WALT)**,
sector, rent escalations, location and the risk-free rate (Linneman Ch. 9; Fruitman Ch. 2;
Hunter — "a bond wrapped in real estate"). This platform learns that relationship from comps
and scores live listings: a positive residual (asking cap higher than the model's fair cap)
means a **higher-yield / potentially underpriced** deal.

## Documentation

- **[docs/USER_GUIDE.md](docs/USER_GUIDE.md)** — using the web app, by role
- **[docs/CRE_CONCEPTS.md](docs/CRE_CONCEPTS.md)** — the commercial-real-estate concepts the model encodes (with book references)
- **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** — architecture & workflow diagrams
- **[docs/runbook.md](docs/runbook.md)** — operations runbook · **[docs/adr/](docs/adr/)** — architecture decision records (0001–0006)

## Architecture

```mermaid
flowchart TD
  subgraph SRC["Data sources"]
    A1["County assessor sales"]
    A2["Boulder Group benchmarks"]
    A3["Census geocoder + ACS"]
    A4["OSRM drive-times"]
    A5["CoStar / Placer.AI (prod)"]
  end
  SRC --> ETL["ETL (GeoPandas)<br/>geocode → trade areas → validate → chunked upserts"]
  ETL --> DB[("PostGIS warehouse<br/>tenants · properties · leases · comps · trade_areas · predictions")]
  DB --> ML["ML (scikit-learn)<br/>cap-rate model + residual / anomaly"]
  DB --> API["FastAPI<br/>JWT RBAC · REST + GeoJSON"]
  ML --> API
  API --> WEB["React + ArcGIS JS SDK<br/>national deal map · filters · role-gated tools"]
```

> More diagrams (deal-scoring, real-ingest, auth/RBAC, 1031) in **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.

## Quick start (no Docker)

```bash
pip install -r requirements.txt
python -m etl.pipeline        # generate + validate the dataset (data-accuracy gate)
python -m ml.train            # train, register run, score live listings
uvicorn api.main:app --reload # API + Swagger at http://localhost:8000/docs
```
Then open `web/index.html` for the map. Demo logins (password = username):
`analyst`, `broker`, `client`, `readonly`, `admin`. See
**[docs/USER_GUIDE.md](docs/USER_GUIDE.md)** for what each role can do and how to use every tool.

## Full stack (Docker)

```bash
docker compose up --build     # PostGIS :5432 · API :8000 · web :8080
```

## Real ingest (M1)

Ingest external net-lease listings and enrich each with real location intelligence
— Census geocoding, ACS demographics, and a drive-time trade area:

```bash
python -m etl.pipeline --mode real --listings data/samples/listings_sample.csv
# add --upsert to write to PostGIS (needs DATABASE_URL)
```

Free API keys unlock full enrichment (the pipeline still completes without them):

```bash
export CENSUS_API_KEY=...   # https://api.census.gov/data/key_signup.html  (ACS demographics)
export ORS_API_KEY=...      # https://openrouteservice.org/dev/#/signup     (drive-time isochrones)
```

Without keys/network, geocoding falls back to provided lat/lng, the trade area
falls back to a speed-scaled buffer, and demographics are flagged
`unavailable` with placeholders — provenance is always recorded, never silently faked.

## Current results (M0, synthetic data calibrated to Boulder Group Q2 2026)

- Cap-rate model: **~24 bps MAE**, **R² 0.90** (against a ~20 bps injected noise floor).
- Sanity: McDonald's-like IG QSR @ 18-yr term → **~4.3%**; Dollar General-like IG @ 13-yr → **~7.5%** — both inside published bands.
- 8/8 tests passing; ETL validation gate green.

## Explainability & 1031 (M2)

```bash
python -m ml.train --model xgb        # or gbr (default) / hgb
curl -s localhost:8000/model/explain              # global feature importances
curl -s localhost:8000/deals/D00007/explain       # per-deal drivers
curl -s -XPOST localhost:8000/exchange/1031/match \
     -d '{"price":5500000,"sector":"pharmacy","state":"TX","tenant_id":"walgreens"}'
```
Adding `tenant_id` cut MAE to **22.8 bps** (R² 0.911) and fixed the elite-credit
miss: Chick-fil-A moved from a −88 bps blunder to −27 bps (a correct slight-premium read).
Top global drivers: **credit tier (35%), sector (30%), remaining term, tenant identity**.

## Repo layout

```
db/          schema.sql (PostGIS) + seeds (tenants, cap-rate benchmarks)
etl/         synthetic · pipeline (synthetic+real) · validation · trade_area · upsert · config
etl/sources/ geocode · census_acs · isochrone · tigerweb · assessor
ml/          features · train (GBR/HGB/XGB) · predict · explain · exchange_1031 · monitoring
api/         FastAPI · auth/security/db · observability · repo · routers (deals, model, exchange)
web/         zero-build ArcGIS map (index.html) + Vite/React path
deploy/      nginx reverse-proxy config (prod)
docs/        ADRs (0001-0006) + operations runbook
tests/       synthetic · validation · api · m1_ingest · m2 · m3
.github/     CI: data gate → PostGIS schema check → train → pytest
```

## Milestones

- **M0:** schema, seeds, synthetic engine, ML, API+RBAC, map, CI, docs. ✅
- **M1:** real ingest — Census geocoder, ACS demographics, drive-time trade areas, chunked PostGIS upserts, offline-safe fallbacks. ✅
- **M2:** tenant-identity enrichment, model explainability (permutation/SHAP), selectable GBR/HistGBR/XGBoost, and the 1031 exchange matcher. ✅
- **M3:** production PostGIS deploy, hashed users-table auth, `/metrics` + `/ready`, PSI drift monitoring. ✅

## Production deploy (M3)

```bash
cp .env.prod.example .env.prod           # set JWT_SECRET, DB password, keys
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
docker compose -f docker-compose.prod.yml --env-file .env.prod run --rm api python -m etl.load_to_db
docker compose -f docker-compose.prod.yml --env-file .env.prod run --rm api python -m etl.create_user --seed-demo
```
gunicorn (uvicorn workers) behind nginx; PostGIS-backed serving; **hashed** users
(pbkdf2_sha256). Ops surface:

- `GET /health` liveness · `GET /ready` readiness (DB or model artifact)
- `GET /metrics` Prometheus (request counts, latency histogram, prediction counters)
- `python -m ml.monitoring data/incoming.csv` PSI drift report (retrain trigger)
- create users: `python -m etl.create_user --username you --role analyst --password ...`

Auth degrades to demo users only when no `DATABASE_URL` is set (dev/CI).

## Data & licensing note

Production runs on licensed **CoStar / Crexi / Placer.AI**. This build uses only free/open
sources plus a transparent synthetic generator calibrated to public benchmarks — **no scraping**.
See `docs/adr/0002-synthetic-data-strategy.md`. Tenant credit ratings in `db/seeds/tenants.csv`
are illustrative; refresh from a licensed feed in production.
