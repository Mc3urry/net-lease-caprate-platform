"""QA/QC checks run in CI and after every ETL load (data-accuracy gate)."""
from __future__ import annotations
import pandas as pd


CHECKS = []
def check(fn):
    CHECKS.append(fn); return fn


@check
def cap_rate_in_range(df):
    bad = df[(df.cap_rate <= 2) | (df.cap_rate >= 15)]
    return "cap_rate_in_range", len(bad), bad.deal_id.head(5).tolist()

@check
def term_non_negative(df):
    bad = df[df.remaining_term_years < 0]
    return "term_non_negative", len(bad), bad.deal_id.head(5).tolist()

@check
def price_reconciles_noi_cap(df):
    implied = df.noi / (df.cap_rate / 100.0)
    bad = df[(implied - df.price).abs() / df.price > 0.02]  # >2% mismatch
    return "price_reconciles_noi_cap", len(bad), bad.deal_id.head(5).tolist()

@check
def geo_bounds(df):
    # Full US incl. Alaska & Hawaii (lat 18-72, lng -170 to -66).
    bad = df[(df.lat < 18) | (df.lat > 72) | (df.lng < -170) | (df.lng > -66)]
    return "geo_bounds_us", len(bad), bad.deal_id.head(5).tolist()


def run(df: pd.DataFrame):
    results = [fn(df) for fn in CHECKS]
    failed = [(n, c, ex) for (n, c, ex) in results if c > 0]
    return results, failed


if __name__ == "__main__":
    import sys
    from etl.config import DATA
    df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else DATA / "deals.csv")
    results, failed = run(df)
    for name, count, ex in results:
        print(f"{'FAIL' if count else 'PASS'} {name:26s} bad={count} {ex if count else ''}")
    raise SystemExit(1 if failed else 0)
