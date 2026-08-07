"""Load the trained model and predict a fair cap rate for an ad-hoc property."""
from __future__ import annotations
import joblib, pandas as pd
from etl.config import ARTIFACTS
from ml.features import FEATURES, prepare

_MODEL = None

def load():
    global _MODEL
    if _MODEL is None:
        _MODEL = joblib.load(ARTIFACTS / "caprate_model.joblib")
    return _MODEL

def predict_one(prop: dict) -> float:
    df = prepare(pd.DataFrame([prop]))
    return float(load().predict(df[FEATURES])[0])
