"""Feature definitions for the cap-rate model.

Deliberately EXCLUDES:
  - price            (price = noi / cap  -> would leak the target)
  - true_cap_rate    (oracle, eval only)
  - brand_strength   (latent -> creates realistic irreducible residual)
  - cap_rate         (the target itself)
"""
# tenant_id added in M2: lets the model learn tenant-specific pricing premia
# (e.g. Chick-fil-A trades tighter than its credit rating alone implies).
CATEGORICAL = ["tenant_id", "sector", "credit_tier", "lease_type", "state"]
NUMERIC = [
    "credit_rating_num", "is_public_int", "remaining_term_years",
    "escalation_pct", "building_sf", "lot_sf", "year_built", "rent_psf",
    "noi", "lat", "lng", "ta_population", "ta_median_income",
    "traffic_count", "treasury_10y",
]
TARGET = "cap_rate"
FEATURES = CATEGORICAL + NUMERIC


def prepare(df):
    df = df.copy()
    if "is_public_int" not in df.columns:
        df["is_public_int"] = df["is_public"].astype(int)
    return df
