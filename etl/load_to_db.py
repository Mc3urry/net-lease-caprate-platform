"""Load artifacts into PostGIS for production serving (M3).

Pushes reference seeds, the model-run record, and the denormalized
scored_listings table (with PostGIS points). Idempotent upserts.

  python -m etl.load_to_db      # requires DATABASE_URL
"""
from __future__ import annotations
import json, os, sys
import pandas as pd
from etl.config import SEEDS, DATA, ARTIFACTS
from etl.upsert import upsert_dataframe
from api.db import get_engine


def main():
    eng = get_engine()
    if eng is None:
        sys.exit("DATABASE_URL not set.")
    from sqlalchemy import text

    # reference seeds
    for name, conflict in [("tenants", ["tenant_id"]),
                           ("cap_rate_benchmarks", ["sector", "credit_tier"])]:
        df = pd.read_csv(SEEDS / f"{name}.csv")
        info = upsert_dataframe(eng, name, df, conflict)
        print(f"{name}: upserted {info['rows']} rows")

    # model run
    mr = json.loads((ARTIFACTS / "model_run.json").read_text())
    with eng.begin() as c:
        c.execute(text(
            "INSERT INTO model_runs (run_id, model_version, trained_at, model, "
            "mae_bps, r2, feature_list) VALUES (:rid,:v,:t,:m,:mae,:r2,:fl) "
            "ON CONFLICT (run_id) DO UPDATE SET mae_bps=EXCLUDED.mae_bps, r2=EXCLUDED.r2"),
            {"rid": mr["model_version"], "v": mr["model_version"], "t": mr["trained_at"],
             "m": mr["model"], "mae": mr["mae_bps"], "r2": mr["r2"],
             "fl": json.dumps(mr["features"])})
    print(f"model_run {mr['model_version']} loaded")

    # scored listings (denormalized) — full refresh so re-scores don't leave stale rows
    with eng.begin() as c:
        c.execute(text("TRUNCATE scored_listings"))
    sl = pd.read_csv(DATA / "predictions.csv")
    cols = [c for c in ["deal_id", "tenant_id", "tenant_name", "sector", "credit_tier",
            "remaining_term_years", "cap_rate", "predicted_cap", "residual_bps",
            "signal", "mispricing_rank", "anomaly_score", "price", "metro",
            "state", "lat", "lng"] if c in sl.columns]
    info = upsert_dataframe(eng, "scored_listings", sl[cols], ["deal_id"])
    with eng.begin() as c:  # populate geometry from lat/lng
        c.execute(text("UPDATE scored_listings SET geom="
                       "ST_SetSRID(ST_MakePoint(lng,lat),4326) WHERE geom IS NULL"))
    print(f"scored_listings: upserted {info['rows']} rows (+ geom)")


if __name__ == "__main__":
    main()
