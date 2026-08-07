# ADR 0002 — Synthetic + public data (no scraping)
**Status:** accepted
## Context
Production net-lease data lives in CoStar / Crexi / Placer.AI (licensed).
Scraping listing sites violates ToS and is out of bounds. We still need a
realistic, *learnable* dataset for the portfolio build.
## Decision
Calibrate a transparent synthetic generator to The Boulder Group's Q2 2026
cap-rate benchmarks (free, public). A latent `brand_strength` term the model
never sees creates realistic irreducible residual (~20 bps noise floor).
Real public sources (county assessor sales, Census ACS, OSRM) wire in at M1.
## Consequences
+ Runnable end-to-end with zero paid data; unit-testable signal.
+ Honest story for interviews: "swap the ingest layer for CoStar in prod."
− Absolute price levels are illustrative, not market-quoted.
