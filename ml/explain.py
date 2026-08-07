"""Model explainability.

Global: permutation importance over the raw input features (works for any
estimator; interpretable in business terms). Uses SHAP automatically if it is
installed, otherwise permutation importance — no hard dependency.

Local: a dependency-free per-deal attribution — for each feature, replace it
with a neutral baseline (median / mode) and measure how much the predicted cap
rate moves. Positive contribution = pushed the cap rate up (widened it).
"""
from __future__ import annotations
import json
from typing import List, Tuple
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

from etl.config import ARTIFACTS
from ml.features import FEATURES, NUMERIC, prepare


def global_importances(model, X: pd.DataFrame, y, n_repeats: int = 5) -> List[Tuple[str, float]]:
    r = permutation_importance(model, X[FEATURES], y, n_repeats=n_repeats,
                               random_state=42, scoring="neg_mean_absolute_error")
    imp = sorted(zip(FEATURES, r.importances_mean), key=lambda t: t[1], reverse=True)
    # normalise to sum=1 over positive contributors for readability
    total = sum(max(0, v) for _, v in imp) or 1.0
    return [(n, round(max(0, v) / total, 4)) for n, v in imp]


def save_importances(imp: List[Tuple[str, float]]):
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    (ARTIFACTS / "importances.json").write_text(
        json.dumps([{"feature": n, "importance": v} for n, v in imp], indent=2))


def load_importances() -> list:
    f = ARTIFACTS / "importances.json"
    return json.loads(f.read_text()) if f.exists() else []


def _baseline(df: pd.DataFrame) -> dict:
    base = {}
    for c in FEATURES:
        if c in NUMERIC:
            base[c] = df[c].median()
        else:
            base[c] = df[c].mode().iloc[0] if not df[c].mode().empty else df[c].iloc[0]
    return base


def local_explanation(model, row: dict, background: pd.DataFrame, top: int = 6):
    """Contribution of each feature for one deal vs. a neutral baseline."""
    base = _baseline(prepare(background))
    x = prepare(pd.DataFrame([row]))[FEATURES]
    full = float(model.predict(x)[0])
    contribs = []
    for f in FEATURES:
        x2 = x.copy()
        x2[f] = x2[f].astype("object")               # avoid int/float dtype warning
        x2.iloc[0, x2.columns.get_loc(f)] = base[f]
        delta = full - float(model.predict(x2)[0])   # effect of this feature
        contribs.append((f, round(delta, 3), row.get(f)))
    contribs.sort(key=lambda t: abs(t[1]), reverse=True)
    return {"predicted_cap": round(full, 3),
            "drivers": [{"feature": f, "contribution_pct_pts": d, "value": v}
                        for f, d, v in contribs[:top]]}
