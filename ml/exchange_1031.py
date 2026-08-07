"""1031 like-kind exchange replacement-property matcher.

Encodes the IRS §1031 mechanics an investor client actually operates under
(Fruitman Ch.; Hunter "The 1031 Exchange"):
  - Timeline: 45 days to IDENTIFY, 180 days to CLOSE from the relinquished sale.
  - Full tax deferral: replacement value >= relinquished value (buy equal/up).
  - Diversification: spreading across tenant / sector / geography reduces risk.

Ranks candidate listings by a blended fit score (yield vs. model, diversification,
remaining term, and value fit). Pure/deterministic -> unit-tested.
"""
from __future__ import annotations
from datetime import date, timedelta
import pandas as pd


def deadlines(sale_date: date) -> dict:
    return {
        "sale_date": sale_date.isoformat(),
        "identify_by": (sale_date + timedelta(days=45)).isoformat(),
        "close_by": (sale_date + timedelta(days=180)).isoformat(),
    }


def _minmax(s: pd.Series) -> pd.Series:
    lo, hi = s.min(), s.max()
    return (s - lo) / (hi - lo) if hi > lo else pd.Series(0.5, index=s.index)


def match(relinquished: dict, candidates: pd.DataFrame, sale_date: date,
          top: int = 10, full_deferral: bool = True) -> dict:
    """relinquished: {price, tenant_id, sector, state}. candidates: scored listings."""
    df = candidates.copy()
    rel_price = float(relinquished["price"])

    df["meets_value"] = df["price"] >= rel_price          # buy equal-or-up
    df["diff_tenant"] = df.get("tenant_id", df.get("tenant_name")) != \
        relinquished.get("tenant_id", relinquished.get("tenant_name"))
    df["diff_sector"] = df["sector"] != relinquished.get("sector")
    df["diff_state"] = df["state"] != relinquished.get("state")
    df["diversification"] = (df[["diff_tenant", "diff_sector", "diff_state"]]
                             .sum(axis=1) / 3.0)

    df["yield_score"] = _minmax(df["residual_bps"])       # higher cap vs model = better
    df["term_score"] = _minmax(df["remaining_term_years"])
    df["value_fit"] = _minmax(-(df["price"] - rel_price).abs())  # closest up-value
    df["fit_score"] = (0.40 * df["yield_score"] + 0.30 * df["diversification"]
                       + 0.20 * df["term_score"] + 0.10 * df["value_fit"]).round(3)

    pool = df[df["meets_value"]] if full_deferral else df
    ranked = pool.sort_values("fit_score", ascending=False).head(top)
    keep = ["deal_id", "tenant_name", "sector", "state", "price", "cap_rate",
            "predicted_cap", "residual_bps", "remaining_term_years",
            "diversification", "fit_score"]
    keep = [c for c in keep if c in ranked.columns]
    return {
        "deadlines": deadlines(sale_date),
        "min_replacement_value": rel_price,
        "n_eligible": int(df["meets_value"].sum()),
        "candidates": ranked[keep].to_dict(orient="records"),
    }
