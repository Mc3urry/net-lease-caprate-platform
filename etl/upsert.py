"""Chunked idempotent upserts into PostGIS (INSERT ... ON CONFLICT DO UPDATE)."""
from __future__ import annotations
from typing import Sequence
import pandas as pd


def build_upsert_sql(table: str, columns: Sequence[str],
                     conflict_cols: Sequence[str]) -> str:
    cols = ", ".join(columns)
    placeholders = ", ".join(f":{c}" for c in columns)
    updates = ", ".join(f"{c}=EXCLUDED.{c}"
                        for c in columns if c not in conflict_cols)
    conflict = ", ".join(conflict_cols)
    tail = f"DO UPDATE SET {updates}" if updates else "DO NOTHING"
    return (f"INSERT INTO {table} ({cols}) VALUES ({placeholders}) "
            f"ON CONFLICT ({conflict}) {tail}")


def upsert_dataframe(engine, table: str, df: pd.DataFrame,
                     conflict_cols: Sequence[str], chunksize: int = 1000,
                     dry_run: bool = False):
    columns = list(df.columns)
    sql = build_upsert_sql(table, columns, conflict_cols)
    if dry_run or engine is None:
        return {"sql": sql, "rows": len(df), "chunks": (len(df) + chunksize - 1) // chunksize}
    from sqlalchemy import text
    n = 0
    with engine.begin() as conn:
        for start in range(0, len(df), chunksize):
            chunk = df.iloc[start:start + chunksize]
            conn.execute(text(sql), chunk.to_dict(orient="records"))
            n += len(chunk)
    return {"sql": sql, "rows": n}
