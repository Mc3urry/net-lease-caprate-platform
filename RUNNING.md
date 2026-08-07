# Running the platform

## Option A — Docker (recommended)
Requires Docker Desktop.

```bash
docker compose up --build
```
That's it. Compose will:
1. start PostGIS, 2. generate + validate the dataset, 3. train the model,
4. load PostGIS + seed users, then 5. start the API and the map.

Open:
- **Map:** http://localhost:8080
- **API docs (Swagger):** http://localhost:8000/docs
- **Metrics:** http://localhost:8000/metrics

Demo logins (password = username): `analyst`, `broker`, `client`, `readonly`, `admin`.
The map auto-logs-in as `analyst`. First build takes a few minutes; the API waits
for data to load, so the map is populated on first open.

Stop / reset:
```bash
docker compose down          # stop
docker compose down -v        # stop + wipe the database volume
```

## Option B — Local Python (no Docker)
Requires Python 3.11+.

```bash
python -m venv .venv
# Windows:  .\.venv\Scripts\Activate.ps1     macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt

python -m etl.pipeline        # generate + validate data
python -m ml.train            # train + score
uvicorn api.main:app --reload # API on http://localhost:8000
```
In a second terminal, serve the map (don't open index.html via file://):
```bash
python -m http.server 8080 --directory web    # open http://localhost:8080
```
Runs on CSV + demo users (no database needed). If `geopandas` won't install on
Windows, it's only used for the real-ingest tract join — the demo runs without it.

## Real ingest & production
See `README.md` (M1 real ingest, M3 production deploy) and `docs/runbook.md`.
