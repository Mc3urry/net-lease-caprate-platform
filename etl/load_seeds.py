"""Load reference seeds (tenants, benchmarks) into PostGIS.
Run:  python -m etl.load_seeds     (requires DATABASE_URL to a live PostGIS)
"""
from __future__ import annotations
import os, pandas as pd
from sqlalchemy import create_engine
from etl.config import SEEDS


def main():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("Set DATABASE_URL (see .env.example) to a PostGIS instance.")
    eng = create_engine(url)
    for name in ("tenants", "cap_rate_benchmarks"):
        df = pd.read_csv(SEEDS / f"{name}.csv")
        df.to_sql(name, eng, if_exists="append", index=False)
        print(f"loaded {len(df):,} rows -> {name}")


if __name__ == "__main__":
    main()
