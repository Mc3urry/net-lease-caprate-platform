"""Generic ingest adapter for external property/listing exports.

Real assessor or CoStar/Crexi exports vary column-by-column; pass a `mapping`
from source columns -> our normalized schema. Ships with an identity mapping
matching data/samples/listings_sample.csv.
"""
from __future__ import annotations
from typing import Optional
import pandas as pd

NORMALIZED = [
    "external_ref", "address", "city", "state", "zip", "sector",
    "building_sf", "lot_sf", "year_built", "lease_type", "tenant_id",
    "remaining_term_years", "escalation_pct", "noi", "price", "cap_rate",
    "status", "lat", "lng",
]


def load_listings(path, mapping: Optional[dict] = None) -> pd.DataFrame:
    df = pd.read_csv(path)
    if mapping:
        df = df.rename(columns=mapping)
    missing = [c for c in ("external_ref", "sector", "price") if c not in df.columns]
    if missing:
        raise ValueError(f"listings missing required columns: {missing}")
    for c in NORMALIZED:
        if c not in df.columns:
            df[c] = pd.NA
    num = ["building_sf", "lot_sf", "year_built", "remaining_term_years",
           "escalation_pct", "noi", "price", "cap_rate", "lat", "lng"]
    for c in num:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df[NORMALIZED]
