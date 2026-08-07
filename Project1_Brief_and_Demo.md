# Net-Lease Cap-Rate Intelligence Platform — Brief & Demo
**For the SRS Real Estate Partners — Client Technology role**

## One-paragraph summary

A full-stack, spatially-aware platform that ingests single-tenant net-lease listings,
**predicts a fair cap rate** from tenant credit, remaining lease term, sector, and
location, **flags mispriced deals**, and serves it through a REST API and a national
ArcGIS map — the same class of tool SRS Capital Markets ($3.5B in 2025) builds for its
net-lease investor clients. It runs on the exact stack the job names (relational/PostGIS
databases + Esri/ArcGIS + Python), reads real Census geocoding/ACS demographics with
drive-time trade areas, and is production-shaped (hashed users, Prometheus metrics,
drift monitoring, Docker deploy). 27 tests, 6 ADRs, offline-safe.

## What it does

- Learns cap-rate pricing from comps (GradientBoosting, **~23 bps MAE, R² 0.91**) and
  ranks live listings by residual (asking vs. fair) — the deal-screening deliverable.
- Enriches each property with **Census geocoding + ACS demographics + drive-time trade
  areas** (the GIS half of the role).
- Explains every prediction (credit tier + sector + term + tenant drive it) and runs a
  **1031 exchange matcher** (45/180-day rules, equal-or-up value, diversification).
- Ships with RBAC (5 roles), PostGIS serving, `/metrics`, `/ready`, and PSI drift.

## Maps directly to the job description

| SRS job requirement | Where it shows up in this project |
|---|---|
| Relational database design (tables, links, rollups) | PostGIS schema: tenants→leases→comps→predictions; chunked `ON CONFLICT` upserts |
| Data integrity & platform reliability | ETL validation gate, CI schema check, PSI drift monitoring, provenance columns |
| ArcGIS Online web maps, thematic/demographic layers, drive-time, trade areas | `web/` ArcGIS map + `etl/trade_area.py` isochrones + ACS join |
| Extract data from Esri / CoStar / Placer.AI | Census/ACS clients now; documented CoStar/Placer swap for prod |
| Retail, Capital Markets, Industrial service lines | Retail net-lease focus; sectors span QSR, pharmacy, grocery, industrial |
| Deal types, what clients track, why timelines/data accuracy matter | Cap-rate/residual model, 1031 deadlines, drift + validation gates |
| Formulas, automations, interface configs | ML pipeline, automations, FastAPI + RBAC serving layer |
| AI applied to data-management workflows (preferred) | ML scoring + drift; extensible to the M1 lease-abstraction idea |

## 4–5 minute live demo script

Terminal 1 (API):
```bash
cd net-lease-caprate-platform
pip install -r requirements.txt
python -m etl.pipeline        # "generates + validates a Boulder-calibrated dataset"
python -m ml.train            # "trains the cap-rate model, ~23 bps MAE, R² 0.91"
uvicorn api.main:app --reload # http://localhost:8000/docs
```
Terminal 2 (frontend):
```bash
python -m http.server 8080 --directory web   # open http://localhost:8080
```

Talking track (map on screen):
1. **The map** — "Every dot is a live net-lease listing; green = underpriced (asking cap
   above my model's fair cap), red = rich. Click one and it shows tenant, credit, asking
   vs. predicted cap, and the residual in bps."
2. **Swagger `/docs`** — log in as `analyst`. Hit `POST /predict` with a McDonald's-like
   IG QSR at an 18-yr term → ~4.3%; a Dollar-General-like IG → ~7.5% — "both inside the
   Boulder Group bands, so the model learned real pricing, not noise."
3. **`GET /model/explain`** — "credit tier and sector drive ~65% of the cap rate — exactly
   how a broker thinks. That's the trust layer."
4. **`POST /exchange/1031/match`** — sell a $5.5M Walgreens → returns diversified,
   higher-yield replacements with the 45-day identify / 180-day close deadlines.
5. **The honest bit** — "Offline it flags demographics as `unavailable` rather than faking
   them; with a free Census key it enriches for real. Production swaps in CoStar."

## Résumé bullets (pick 2–3)

- Built a full-stack net-lease cap-rate intelligence platform (PostGIS + GeoPandas ETL +
  scikit-learn + FastAPI + React/ArcGIS) that predicts fair cap rates at **~23 bps MAE
  (R² 0.91)** and ranks live listings by mispricing.
- Engineered a real ingestion pipeline — **Census geocoding, ACS demographics, and
  drive-time trade areas** — with graceful offline fallbacks and honest data provenance.
- Added model explainability (permutation/SHAP), a **1031 exchange matcher** enforcing
  IRS 45/180-day and equal-or-up value rules, and PSI-based drift monitoring.
- Productionized with hashed users-table auth (5-role RBAC), PostGIS-backed serving,
  Prometheus `/metrics`, readiness probes, and a Dockerized gunicorn/nginx deploy; **27
  tests, CI with a live PostGIS schema check**.

## Soundbite

"I already build the GIS and relational-database systems this role runs on — I built this
to prove I speak the retail and net-lease *business* as fluently as I speak the tech."
