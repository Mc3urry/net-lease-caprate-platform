# Operations Runbook

## Local demo (no Docker)
```bash
pip install -r requirements.txt
python -m etl.pipeline      # generate + validate data
python -m ml.train          # train, register run, score listings
uvicorn api.main:app --reload   # http://localhost:8000/docs
```
Open `web/index.html` (or serve it) for the ArcGIS deal map.
Demo logins (password = username): `analyst`, `broker`, `client`, `readonly`, `admin`.

## Full stack (Docker)
```bash
docker compose up --build
# db:5432 (PostGIS)  api:8000  web:8080
```

## Common incidents
| Symptom | Likely cause | Action |
|---|---|---|
| `/health` shows `backend: csv` unexpectedly | `DATABASE_URL` unset | export it / check compose env |
| ETL aborts "validation failed" | bad ingest row | inspect `python -m etl.validation data/deals.csv` output |
| `/predict` 403 | role lacks permission | use analyst/broker token |
| Map shows "API offline" | api not running / CORS | `make up`; confirm api on :8000 |

## Real ingest (M1)
```bash
# optional free keys for full enrichment
export CENSUS_API_KEY=...    # ACS demographics
export ORS_API_KEY=...       # drive-time isochrones
python -m etl.pipeline --mode real --listings data/samples/listings_sample.csv --upsert
```
Provenance columns to check on every load: `trade_area_method`
(`ors_drivetime` vs `buffer_approx`) and `demographics_source`
(`acs` vs `unavailable:*`). If many rows show `unavailable`, a key is missing
or the service is unreachable — enrichment degraded but the load still completed.

## Data refresh (prod)
1. Pull latest comps (assessor / CoStar) → `etl/pipeline.py` ingest step.
2. Refresh `TREASURY_10Y` from FRED series DGS10.
3. Re-run ETL (validation gate) → retrain (`ml.train`) → new `model_run`.

## M2: explainability & 1031
```bash
python -m ml.train --model xgb          # gbr(default)/hgb/xgb; writes ml/artifacts/importances.json
GET  /model/explain                     # global permutation importances
GET  /deals/{deal_id}/explain           # per-deal baseline-swap drivers
POST /exchange/1031/match               # 45/180-day deadlines + ranked replacements
```
If `/model/explain` is empty, retrain (importances are written at train time).

## M3: production ops
```bash
# deploy
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
# one-time: load data + seed users
... run --rm api python -m etl.load_to_db
... run --rm api python -m etl.create_user --seed-demo
```
Probes: `/health` (liveness), `/ready` (readiness). Scrape `/metrics` with Prometheus.
Weekly: `python -m ml.monitoring data/<new_batch>.csv` — if status is
SIGNIFICANT_DRIFT, refresh comps and retrain. Rotate `JWT_SECRET` via `.env.prod`.

## High-resolution coastlines (land mask)
Generated points are constrained to land via `etl/us_land.geojson`. The committed
file is a coarse 110m fallback (the scaffolding tool caps fetch size). For crisp
coastlines, on any machine with internet run:
```bash
python -m etl.fetch_land      # downloads + decodes the 10m US polygon, overwrites us_land.geojson
python -m etl.pipeline        # regenerate; the generator uses whatever polygon is present
```
The Docker `init` step runs `fetch_land` automatically (best-effort); if the
container is offline it logs a notice and keeps the bundled fallback.
