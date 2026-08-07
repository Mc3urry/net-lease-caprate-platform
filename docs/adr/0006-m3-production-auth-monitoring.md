# ADR 0006 — M3: production deploy, DB auth, monitoring
**Status:** accepted (M3)
## Context
M0–M2 served from CSV with in-memory demo users. Production needs real user
management, DB-backed serving, health/readiness probes, metrics, and drift
detection — without breaking the offline/dev experience.
## Decisions
1. **Users & auth:** a `users` table (hashed passwords via passlib
   **pbkdf2_sha256** — no native build; bcrypt accepted on verify). `authenticate`
   hits the DB when `DATABASE_URL` is set, else falls back to demo users. Manage
   with `etl/create_user.py` (`--seed-demo` or `--username/--role/--password`).
2. **DB-backed serving:** `api/repo` reads `scored_listings` / `model_runs` from
   PostGIS when reachable (`db_ready()`), else CSV/artifacts. `etl/load_to_db.py`
   upserts seeds, the model run, and the denormalized `scored_listings` (+PostGIS
   points) for fast map/deal serving.
3. **Health & readiness:** `/health` (liveness + model info), `/ready` (DB
   reachable or model artifact present) for k8s/ALB probes.
4. **Metrics:** Prometheus `/metrics` — request counts, latency histogram,
   prediction & 1031 counters — via ASGI middleware.
5. **Drift:** training snapshots the feature distribution (`baseline.json`);
   `ml/monitoring.py` scores new batches with **PSI** (>0.10 minor, >0.25
   significant) to trigger retrain/investigation.
6. **Deploy:** `docker-compose.prod.yml` runs gunicorn (uvicorn workers) behind
   nginx with healthchecks, restart policies, and secrets via `.env.prod`.
## Consequences
+ Same codebase runs offline (CSV + demo users) and in prod (PostGIS + hashed
  users + workers + metrics). Probes and drift make it operable.
− Full observability stack (Prometheus/Grafana scraping, alerting) is external;
  we expose the endpoint and the signals, not the dashboards.
