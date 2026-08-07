"""Train the cap-rate regressor on CLOSED comps, evaluate, and register the run.

Run:  python -m ml.train --data data/deals.csv
Outputs:
  ml/artifacts/caprate_model.joblib
  ml/artifacts/model_run.json         (metrics + feature list + version)
  data/predictions.csv                (listings scored for mispricing)
"""
from __future__ import annotations
import argparse, json, hashlib
from datetime import datetime, timezone
import numpy as np, pandas as pd, joblib
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.ensemble import (GradientBoostingRegressor, IsolationForest,
                              HistGradientBoostingRegressor)
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score

from etl.config import DATA, ARTIFACTS
from ml.features import CATEGORICAL, NUMERIC, TARGET, FEATURES, prepare


def _estimator(kind: str):
    if kind == "xgb":
        from xgboost import XGBRegressor          # optional dep
        return XGBRegressor(n_estimators=600, max_depth=4, learning_rate=0.05,
                            subsample=0.9, colsample_bytree=0.9, random_state=42,
                            n_jobs=4)
    if kind == "hgb":
        return HistGradientBoostingRegressor(max_iter=500, learning_rate=0.05,
                                             random_state=42)
    return GradientBoostingRegressor(n_estimators=400, max_depth=3,
                                     learning_rate=0.05, subsample=0.9,
                                     random_state=42)


def build_model(kind: str = "gbr"):
    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ("num", "passthrough", NUMERIC),
    ])
    return Pipeline([("pre", pre), ("est", _estimator(kind))])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(DATA / "deals.csv"))
    ap.add_argument("--model", choices=["gbr", "hgb", "xgb"], default="gbr")
    a = ap.parse_args()

    df = prepare(pd.read_csv(a.data))
    comps = df[df.status == "closed"].copy()
    X, y = comps[FEATURES], comps[TARGET]
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=42)

    model = build_model(a.model).fit(Xtr, ytr)
    pred = model.predict(Xte)
    mae_bps = float(mean_absolute_error(yte, pred) * 100)
    r2 = float(r2_score(yte, pred))

    # Irreducible noise floor: the synthetic true-cap function carries a
    # Normal(0, 0.25%) shock (~20 bps MAE). With tenant_id in the feature set the
    # model can now recover the per-tenant brand premium, so it should approach
    # this floor. A model near it has learned the real signal.
    noise_floor_bps = 20.0

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, ARTIFACTS / "caprate_model.joblib")

    # ---- snapshot training distribution for production drift monitoring ----
    try:
        from ml.monitoring import save_baseline
        save_baseline(Xtr)
    except Exception:
        pass

    # ---- global explainability (permutation importance; SHAP if installed) ----
    try:
        from ml.explain import global_importances, save_importances
        imp = global_importances(model, Xte, yte)
        save_importances(imp)
        top = ", ".join(f"{n}({v:.2f})" for n, v in imp[:5])
    except Exception as e:
        top = f"(importances skipped: {type(e).__name__})"

    version = hashlib.sha1(
        (datetime.now(timezone.utc).isoformat()).encode()).hexdigest()[:8]
    MODEL_NAMES = {"gbr": "GradientBoostingRegressor",
                   "hgb": "HistGradientBoostingRegressor", "xgb": "XGBRegressor"}
    run = dict(
        model_version=version,
        trained_at=datetime.now(timezone.utc).isoformat(),
        model=MODEL_NAMES[a.model],
        n_train=len(Xtr), n_test=len(Xte),
        mae_bps=round(mae_bps, 1), r2=round(r2, 3),
        noise_floor_bps=noise_floor_bps,
        top_features=top,
        features=FEATURES,
    )
    (ARTIFACTS / "model_run.json").write_text(json.dumps(run, indent=2))

    # ---- score listings for mispricing ----
    listings = df[df.status == "listing"].copy()
    if len(listings):
        listings["predicted_cap"] = model.predict(listings[FEATURES])
        listings["residual_bps"] = ((listings[TARGET] - listings["predicted_cap"]) * 100).round(1)
        # positive residual => asking cap richer than model => higher yield / underpriced
        listings["signal"] = np.where(listings.residual_bps >= 25, "UNDERPRICED",
                             np.where(listings.residual_bps <= -25, "RICH", "FAIR"))
        listings["mispricing_rank"] = listings.residual_bps.rank(ascending=False).astype(int)
        iso = IsolationForest(contamination=0.05, random_state=42)
        num = listings[NUMERIC].fillna(0)
        listings["anomaly_score"] = iso.fit_predict(num)  # -1 = outlier
        cols = ["deal_id", "tenant_id", "tenant_name", "sector", "credit_tier",
                "remaining_term_years", "cap_rate", "predicted_cap",
                "residual_bps", "signal", "mispricing_rank", "anomaly_score",
                "price", "metro", "state", "lat", "lng"]
        listings[cols].sort_values("mispricing_rank").to_csv(
            DATA / "predictions.csv", index=False)

    print(json.dumps(run, indent=2))
    print(f"\nModel MAE {mae_bps:.1f} bps vs ~{noise_floor_bps:.0f} bps noise floor "
          f"(R2={r2:.3f}). Scored {len(listings)} listings -> data/predictions.csv")
    if len(listings):
        print("\nTop 5 UNDERPRICED signals:")
        top = listings.sort_values("residual_bps", ascending=False).head(5)
        print(top[["tenant_name", "sector", "cap_rate", "predicted_cap",
                   "residual_bps", "metro"]].to_string(index=False))


if __name__ == "__main__":
    main()
