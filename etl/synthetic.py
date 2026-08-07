"""
Synthetic net-lease deal generator.

Produces a realistic, *learnable* dataset of single-tenant net-lease (STNL)
properties, leases and comps, calibrated to The Boulder Group's Q2 2026
cap-rate benchmarks. A transparent "true cap rate" function of the deal's
features (tenant credit, remaining lease term, sector, escalations, rates,
location) + noise gives the ML model a real signal to recover, while a latent
`brand_strength` term (not exposed to the model) creates irreducible residual.

CLOSED comps are the ground-truth training set. LISTING deals get an asking
cap that may be deliberately mispriced -> the residual (asking - predicted)
is the buy/rich signal the platform surfaces.

Run:  python -m etl.synthetic --n 4000 --out data/deals.csv
"""
from __future__ import annotations
import argparse
import numpy as np
import pandas as pd
from datetime import date, timedelta

from etl.config import (
    SEEDS, DATA, US_LAND, RATING_NUM, METROS, SECTOR_SF, SECTOR_RENT_PSF,
    TREASURY_10Y_CURRENT,
)

_LAND = None
def _land():
    """Prepared US land polygon (bundled) so generated points never fall in water."""
    global _LAND
    if _LAND is None:
        import json
        from shapely.geometry import shape
        from shapely import prepared
        gj = json.load(open(US_LAND))
        poly = shape(gj["features"][0]["geometry"]).buffer(0)  # clean, no margin
        _LAND = prepared.prep(poly)
    return _LAND

RNG_DEFAULT = 42

# Rough historical 10-yr Treasury by year (seed; replace w/ FRED DGS10 in prod)
TREASURY_BY_YEAR = {2021: 1.45, 2022: 2.95, 2023: 3.96, 2024: 4.20,
                    2025: 4.35, 2026: TREASURY_10Y_CURRENT}


def _load_refs():
    tenants = pd.read_csv(SEEDS / "tenants.csv")
    bench = pd.read_csv(SEEDS / "cap_rate_benchmarks.csv")
    bench_key = {(r.sector, r.credit_tier): (r.cap_low, r.cap_high)
                 for r in bench.itertuples()}
    # sector fallback = mean of that sector's bands
    sector_mid = {}
    for s in bench.sector.unique():
        sub = bench[bench.sector == s]
        sector_mid[s] = ((sub.cap_low + sub.cap_high) / 2).mean()
    return tenants, bench_key, sector_mid


def _band(bench_key, sector_mid, sector, tier):
    if (sector, tier) in bench_key:
        return bench_key[(sector, tier)]
    mid = sector_mid.get(sector, 6.6)
    return (mid - 0.6, mid + 0.6)


def generate(n: int = 4000, seed: int = RNG_DEFAULT) -> pd.DataFrame:
    from shapely.geometry import Point
    rng = np.random.default_rng(seed)
    tenants, bench_key, sector_mid = _load_refs()
    LAND = _land()
    # Sample locations weighted by sqrt(population): big metros are a bit denser
    # but secondary/tertiary and small-town markets still show up nationwide.
    metro_w = np.array([m[4] for m in METROS], dtype=float) ** 0.5
    metro_w = metro_w / metro_w.sum()
    rows = []
    for i in range(n):
        t = tenants.iloc[rng.integers(len(tenants))]
        sector = t.sector
        tier = t.credit_tier
        brand = float(t.brand_strength)

        low, high = _band(bench_key, sector_mid, sector, tier)
        mid = (low + high) / 2.0

        # --- lease economics ---
        remaining_term = float(np.clip(rng.normal(11, 4.5), 1.5, 25))
        escalation = float(np.clip(rng.normal(1.6, 0.7), 0.0, 3.0))  # % per yr
        lease_type = rng.choice(
            ["NNN", "NN", "absolute", "ground"], p=[0.62, 0.15, 0.15, 0.08])

        # --- building / rent ---
        sf_mu, sf_sd = SECTOR_SF[sector]
        building_sf = float(max(800, rng.normal(sf_mu, sf_sd)))
        lot_sf = float(building_sf * rng.uniform(2.0, 5.0))
        year_built = int(np.clip(rng.normal(2008, 12), 1975, 2026))
        rpsf_mu, rpsf_sd = SECTOR_RENT_PSF[sector]
        rent_psf = float(max(4, rng.normal(rpsf_mu, rpsf_sd)))
        noi = round(rent_psf * building_sf, 0)

        # --- geography ---
        m = METROS[int(rng.choice(len(METROS), p=metro_w))]
        metro, state, base_lat, base_lng, pop_k, mhi, traffic = m
        # scatter into suburbs/exurbs, but resample until the point is on land
        # (fall back to the on-land city center after a few tries)
        lat, lng = base_lat, base_lng
        for _ in range(12):
            jlat = base_lat + float(rng.normal(0, 0.16))
            jlng = base_lng + float(rng.normal(0, 0.20))
            if LAND.contains(Point(jlng, jlat)):
                lat, lng = jlat, jlng
                break
        ta_pop = int(max(3000, rng.normal(pop_k * 40, pop_k * 12)))   # ~10-min drive pop
        ta_income = int(max(35000, rng.normal(mhi, 9000)))
        traffic_cnt = int(max(4000, rng.normal(22000 * traffic, 7000)))
        metro_size_adj = -0.10 * (np.log(pop_k) - np.log(2500)) / np.log(3)

        # --- deal date + rates ---
        yr = int(rng.choice([2023, 2024, 2025, 2026], p=[0.15, 0.25, 0.3, 0.3]))
        deal_date = date(yr, int(rng.integers(1, 13)), int(rng.integers(1, 28)))
        treas = TREASURY_BY_YEAR[yr]

        # --- TRUE cap rate (the signal to recover) ---
        # Marquee private credits (Chick-fil-A, Wawa, QuikTrip, Aldi) trade near
        # investment-grade despite being unrated -> extra tightening for elite
        # unrated brands so the training distribution reflects the real market.
        marquee = -3.0 * max(0.0, brand - 0.80) if tier == "unrated" else 0.0
        true_cap = (
            mid
            - 0.045 * (remaining_term - 10)      # longer term -> tighter
            - 0.80 * (brand - 0.70)              # stronger brand -> tighter (latent)
            + marquee                            # elite private-credit premium
            - 0.15 * (escalation - 1.5)          # bigger bumps -> tighter
            + 0.55 * (treas - TREASURY_10Y_CURRENT)  # higher rates -> wider
            + metro_size_adj
            + {"NNN": 0.0, "NN": 0.10, "absolute": -0.08, "ground": -0.20}[lease_type]
            + rng.normal(0, 0.25)
        )
        true_cap = float(np.clip(true_cap, 3.5, 10.5))

        # --- listing vs closed ---
        status = rng.choice(["closed", "listing"], p=[0.72, 0.28])
        if status == "listing":
            # inject mispricing: mostly small, occasionally large
            mis = rng.normal(0, 0.35) + (rng.normal(0, 0.9) if rng.random() < 0.15 else 0)
            cap = float(np.clip(true_cap + mis, 3.0, 12.0))
        else:
            cap = true_cap
        price = round(noi / (cap / 100.0), -3)

        rows.append(dict(
            deal_id=f"D{i:05d}",
            status=status,
            tenant_id=t.tenant_id, tenant_name=t["name"], sector=sector,
            is_public=bool(t.is_public), credit_rating=t.credit_rating,
            credit_tier=tier, credit_rating_num=RATING_NUM.get(t.credit_rating, 12),
            brand_strength=brand,                 # latent; drop before modeling
            remaining_term_years=round(remaining_term, 2),
            escalation_pct=round(escalation, 2), lease_type=lease_type,
            building_sf=round(building_sf), lot_sf=round(lot_sf),
            year_built=year_built, rent_psf=round(rent_psf, 2), noi=noi,
            metro=metro, state=state, lat=round(lat, 5), lng=round(lng, 5),
            ta_population=ta_pop, ta_median_income=ta_income,
            traffic_count=traffic_cnt, treasury_10y=treas,
            deal_date=deal_date.isoformat(),
            price=price, cap_rate=round(cap, 3),
            true_cap_rate=round(true_cap, 3),     # oracle; for eval only
        ))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=8000)
    ap.add_argument("--seed", type=int, default=RNG_DEFAULT)
    ap.add_argument("--out", default=str(DATA / "deals.csv"))
    a = ap.parse_args()
    df = generate(a.n, a.seed)
    DATA.mkdir(exist_ok=True)
    df.to_csv(a.out, index=False)
    print(f"Wrote {len(df):,} deals -> {a.out}")
    print(df.groupby(['status']).size().to_string())
    print("\nMean cap by sector/tier (closed comps):")
    c = df[df.status == 'closed']
    print(c.groupby(['sector', 'credit_tier']).cap_rate.mean().round(2).to_string())


if __name__ == "__main__":
    main()
