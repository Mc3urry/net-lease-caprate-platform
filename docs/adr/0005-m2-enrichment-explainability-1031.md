# ADR 0005 — M2: tenant enrichment, explainability, model choice, 1031 matcher
**Status:** accepted (M2)
## Context
M1 scoring flagged elite private credits (e.g. Chick-fil-A) as badly "rich" —
the model had no tenant identity and the synthetic training band priced unrated
QSR too wide. Clients also need to know *why* a cap rate was predicted, and net-
lease investors operate under 1031 exchange rules.
## Decisions
1. **Tenant enrichment:** add `tenant_id` to the feature set so the model learns
   tenant-specific pricing premia. MAE 23.6 -> 22.8 bps, R2 0.900 -> 0.911.
2. **Calibration:** marquee unrated brands (Chick-fil-A, Wawa, QuikTrip, Aldi)
   get an elite-credit tightening in the generator so training reflects the real
   sub-5% market. Chick-fil-A scoring moved from -88 bps (wrong) to -27 bps.
3. **Explainability:** permutation importance (global) + a dependency-free
   baseline-swap local attribution; SHAP used automatically if installed.
   Exposed at `/model/explain` and `/deals/{id}/explain`.
4. **Model choice:** selectable GBR (default) / HistGBR / XGBoost via `--model`.
   XGBoost is comparable; GBR kept default for zero extra deps.
5. **1031 matcher:** enforces 45-day identify / 180-day close, equal-or-greater
   value for full deferral, and scores candidates by yield + diversification +
   term + value fit. Exposed at `/exchange/1031/match`.
## Consequences
+ Predictions are now defensible to a broker ("credit tier + sector + term drive it").
+ The 1031 tool maps directly to how net-lease investor clients actually transact.
- Elite-credit calibration is a synthetic approximation; a licensed comp feed
  (the M1 CoStar swap) would replace it with observed pricing.
