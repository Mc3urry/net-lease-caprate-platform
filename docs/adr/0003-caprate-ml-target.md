# ADR 0003 — Cap rate as ML target; residual as the product
**Status:** accepted
## Context
The business question is "is this deal priced right?" Cap rate = NOI / Price
(Linneman Ch. 9). Its drivers are tenant credit, remaining lease term, sector,
escalations, location and interest rates (Fruitman Ch. 2; Hunter).
## Decision
Regress cap rate on those features (GradientBoosting). Deliberately exclude
`price` (leaks target via NOI/cap) and latent `brand_strength`. The **residual**
(asking − predicted) is the surfaced signal: positive = higher yield / underpriced.
IsolationForest flags data-quality outliers.
## Consequences
+ Interpretable (SHAP shows credit tier + term dominate) — good for broker trust.
+ Residual ranking is the deal-screening deliverable clients actually use.
− Model is only as good as credit + demographic inputs (data-accuracy matters).
