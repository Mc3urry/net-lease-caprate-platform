"""End-to-end ETL orchestration.

Two modes:
  synthetic (default, M0): generate + validate a calibrated dataset offline.
  real      (M1):          ingest external listings -> geocode -> drive-time
                           trade area + ACS demographics -> join tenant credit
                           -> validate -> (optional) chunked upsert to PostGIS,
                           and score against the trained cap-rate model.

Real ingest uses live services (Census geocoder [no key], ACS [CENSUS_API_KEY],
OpenRouteService [ORS_API_KEY]) and degrades gracefully when they're
unavailable (e.g. offline CI), so the pipeline always completes.

Usage:
  python -m etl.pipeline                       # synthetic
  python -m etl.pipeline --mode real \
      --listings data/samples/listings_sample.csv
"""
from __future__ import annotations
import argparse
import os
import pandas as pd

from etl import synthetic, validation
from etl.config import DATA, SEEDS, RATING_NUM, TREASURY_10Y_CURRENT
from etl.sources import assessor
from etl import trade_area


# ---------------------------------------------------------------- synthetic
def run(n: int = 8000):
    df = synthetic.generate(n)
    DATA.mkdir(exist_ok=True)
    df.to_csv(DATA / "deals.csv", index=False)
    results, failed = validation.run(df)
    for name, count, ex in results:
        print(f"{'FAIL' if count else 'PASS'} {name}: bad={count}")
    if failed:
        raise SystemExit("ETL validation failed — load aborted.")
    print(f"ETL OK: {len(df):,} deals validated and written to data/deals.csv")


# ---------------------------------------------------------------- real (M1)
def _enrich_row(row) -> dict:
    """Geocode (if needed) + build a drive-time trade area for one listing."""
    lat, lng = row.get("lat"), row.get("lng")
    tract_geoid = ""
    if pd.isna(lat) or pd.isna(lng):
        from etl.sources.geocode import geocode
        g = geocode(f"{row['address']}, {row['city']}, {row['state']} {row.get('zip','')}")
        if g:
            lat, lng, tract_geoid = g.lat, g.lng, g.tract_geoid
    ta = trade_area.build(float(lat), float(lng), minutes=10) if pd.notna(lat) else {}
    return {"lat": lat, "lng": lng, "tract_geoid": tract_geoid,
            "ta_population": ta.get("population"),
            "ta_median_income": ta.get("median_hh_income"),
            "trade_area_method": ta.get("method"),
            "demographics_source": ta.get("demographics_source")}


def run_real(listings_path: str, upsert: bool = False, score: bool = True):
    tenants = pd.read_csv(SEEDS / "tenants.csv").set_index("tenant_id")
    df = assessor.load_listings(listings_path)
    print(f"ingested {len(df)} listings from {listings_path}")

    enrich = pd.DataFrame([_enrich_row(r) for _, r in df.iterrows()])
    for c in enrich.columns:
        df[c] = enrich[c].values

    # join tenant credit
    df = df.join(tenants[["is_public", "credit_rating", "credit_tier"]], on="tenant_id")
    df["credit_rating_num"] = df["credit_rating"].map(RATING_NUM).fillna(12).astype(int)
    df["is_public_int"] = df["is_public"].fillna(False).astype(bool).astype(int)
    df["treasury_10y"] = TREASURY_10Y_CURRENT
    # placeholders when demographics unavailable offline (flagged in provenance cols)
    df["ta_population"] = pd.to_numeric(df["ta_population"], errors="coerce").fillna(120000)
    df["ta_median_income"] = pd.to_numeric(df["ta_median_income"], errors="coerce").fillna(70000)
    df["traffic_count"] = 22000
    df["rent_psf"] = (df["noi"] / df["building_sf"]).round(2)
    df["deal_id"] = df["external_ref"]
    df["status"] = df["status"].fillna("listing")

    # validation (reuse the geo + cap checks)
    _, failed = validation.run(df)
    if failed:
        for name, count, ex in failed:
            print(f"FAIL {name}: bad={count} {ex}")
        raise SystemExit("Real ingest failed validation.")
    print("validation: PASS (cap ranges, term, price/NOI/cap, geo bounds)")

    DATA.mkdir(exist_ok=True)
    out = DATA / "deals_real.csv"
    df.to_csv(out, index=False)
    print(f"wrote {len(df)} enriched deals -> {out}")
    print("demographics source:",
          df["demographics_source"].value_counts(dropna=False).to_dict())

    if score:
        _score(df)
    if upsert:
        _upsert(df)
    return df


def _score(df: pd.DataFrame):
    from ml.predict import predict_one
    rows = []
    for _, r in df.iterrows():
        pred = predict_one(r.to_dict())
        resid = round((r["cap_rate"] - pred) * 100, 1)
        rows.append((r["tenant_id"], r["cap_rate"], round(pred, 2), resid,
                     "UNDERPRICED" if resid >= 25 else "RICH" if resid <= -25 else "FAIR"))
    res = pd.DataFrame(rows, columns=["tenant", "asking_cap", "model_cap",
                                      "residual_bps", "signal"])
    print("\nModel scoring of real listings:")
    print(res.sort_values("residual_bps", ascending=False).to_string(index=False))


def _upsert(df: pd.DataFrame):
    from sqlalchemy import create_engine
    from etl.upsert import upsert_dataframe
    url = os.environ.get("DATABASE_URL")
    engine = create_engine(url) if url else None
    cols = ["deal_id", "status", "price", "noi", "cap_rate"]
    info = upsert_dataframe(engine, "comps", df[cols], ["deal_id"], dry_run=engine is None)
    print("\nupsert:", "DRY-RUN (no DATABASE_URL) — " if engine is None else "",
          info.get("sql", "")[:90], "...")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["synthetic", "real"], default="synthetic")
    ap.add_argument("--listings", default=str(DATA / "samples" / "listings_sample.csv"))
    ap.add_argument("--upsert", action="store_true")
    ap.add_argument("--n", type=int, default=8000)
    a = ap.parse_args()
    if a.mode == "real":
        run_real(a.listings, upsert=a.upsert)
    else:
        run(a.n)


if __name__ == "__main__":
    main()
