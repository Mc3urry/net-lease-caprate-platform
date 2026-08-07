"""Model monitoring: feature-drift detection via Population Stability Index (PSI).

At train time we snapshot the training feature distribution (`baseline.json`).
In production, score a new batch of incoming listings against it: PSI > 0.10 =
minor shift, > 0.25 = significant drift (retrain / investigate data source).
"""
from __future__ import annotations
import json
import numpy as np
import pandas as pd
from etl.config import ARTIFACTS
from ml.features import NUMERIC, CATEGORICAL

_EPS = 1e-6


def _num_bins(s: pd.Series, q: int = 10):
    edges = np.unique(np.quantile(s.dropna(), np.linspace(0, 1, q + 1)))
    if len(edges) < 3:
        edges = np.array([s.min() - 1, s.max() + 1])
    props = np.histogram(s.dropna(), bins=edges)[0] / max(1, s.notna().sum())
    return edges.tolist(), props.tolist()


def save_baseline(X: pd.DataFrame):
    base = {"numeric": {}, "categorical": {}}
    for c in NUMERIC:
        if c in X:
            edges, props = _num_bins(X[c])
            base["numeric"][c] = {"edges": edges, "props": props}
    for c in CATEGORICAL:
        if c in X:
            vc = X[c].value_counts(normalize=True)
            base["categorical"][c] = vc.to_dict()
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    (ARTIFACTS / "baseline.json").write_text(json.dumps(base))
    return base


def _psi(expected: np.ndarray, actual: np.ndarray) -> float:
    e = np.clip(expected, _EPS, None); a = np.clip(actual, _EPS, None)
    return float(np.sum((a - e) * np.log(a / e)))


def drift_report(new: pd.DataFrame) -> dict:
    f = ARTIFACTS / "baseline.json"
    if not f.exists():
        return {"error": "no baseline; train first"}
    base = json.loads(f.read_text())
    out = {}
    for c, spec in base["numeric"].items():
        if c not in new:
            continue
        edges = np.array(spec["edges"])
        props = np.histogram(new[c].dropna(), bins=edges)[0] / max(1, new[c].notna().sum())
        out[c] = round(_psi(np.array(spec["props"]), props), 4)
    for c, freqs in base["categorical"].items():
        if c not in new:
            continue
        cats = list(freqs.keys())
        exp = np.array([freqs[k] for k in cats])
        act = new[c].value_counts(normalize=True)
        act = np.array([act.get(k, 0.0) for k in cats])
        out[c] = round(_psi(exp, act), 4)
    worst = max(out.items(), key=lambda kv: kv[1]) if out else (None, 0)
    status = ("OK" if worst[1] < 0.10 else "MINOR_DRIFT" if worst[1] < 0.25
              else "SIGNIFICANT_DRIFT")
    return {"status": status, "worst_feature": worst[0],
            "worst_psi": worst[1], "psi": out}


if __name__ == "__main__":
    import sys
    from etl.config import DATA
    df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else DATA / "predictions.csv")
    print(json.dumps(drift_report(df), indent=2))
