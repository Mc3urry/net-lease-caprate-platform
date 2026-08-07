"""Data access. Reads from PostGIS when reachable (M3), else CSV (M0/dev)."""
from __future__ import annotations
import functools, json
import pandas as pd
from etl.config import DATA, ARTIFACTS
from api.db import get_engine, db_ready


@functools.lru_cache(maxsize=1)
def _deals_csv():
    return pd.read_csv(DATA / "deals.csv")


def deals() -> pd.DataFrame:
    return _deals_csv()


def predictions() -> pd.DataFrame:
    if db_ready():
        try:
            return pd.read_sql("SELECT * FROM scored_listings", get_engine())
        except Exception:
            pass
    p = DATA / "predictions.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def model_run() -> dict:
    if db_ready():
        try:
            from sqlalchemy import text
            with get_engine().connect() as c:
                row = c.execute(text(
                    "SELECT model_version, model, mae_bps, r2 FROM model_runs "
                    "ORDER BY trained_at DESC LIMIT 1")).mappings().first()
            if row:
                return dict(row)
        except Exception:
            pass
    f = ARTIFACTS / "model_run.json"
    return json.loads(f.read_text()) if f.exists() else {}


def using_postgis() -> bool:
    return db_ready()
