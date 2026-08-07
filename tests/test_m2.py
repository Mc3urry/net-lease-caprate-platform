"""M2 tests: tenant enrichment, explainability, 1031 matcher, new API routes."""
import subprocess, sys, pathlib
from datetime import date
import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_tenant_id_is_a_feature():
    from ml.features import CATEGORICAL, FEATURES
    assert "tenant_id" in CATEGORICAL and "tenant_id" in FEATURES


def test_global_importances_rank_credit_and_sector_top():
    from etl import synthetic
    from ml.train import build_model
    from ml.explain import global_importances
    from ml.features import FEATURES, TARGET, prepare
    df = prepare(synthetic.generate(1200, seed=7))
    c = df[df.status == "closed"]
    model = build_model("gbr").fit(c[FEATURES], c[TARGET])
    imp = global_importances(model, c[FEATURES], c[TARGET], n_repeats=3)
    names = [n for n, _ in imp]
    assert set(names[:3]) & {"credit_tier", "sector"}          # credit + sector dominate
    assert abs(sum(v for _, v in imp) - 1.0) < 0.01            # normalised (rounded)


def test_local_explanation_shape():
    from etl import synthetic
    from ml.train import build_model
    from ml.explain import local_explanation
    from ml.features import FEATURES, TARGET, prepare
    df = prepare(synthetic.generate(800, seed=8))
    c = df[df.status == "closed"]
    model = build_model("gbr").fit(c[FEATURES], c[TARGET])
    out = local_explanation(model, c.iloc[0].to_dict(), c.sample(200, random_state=1))
    assert "predicted_cap" in out and len(out["drivers"]) == 6


def test_1031_deadlines_are_45_and_180_days():
    from ml.exchange_1031 import deadlines
    d = deadlines(date(2026, 7, 1))
    assert d["identify_by"] == "2026-08-15"   # +45
    assert d["close_by"] == "2026-12-28"      # +180


def test_1031_match_enforces_value_and_ranks():
    from ml.exchange_1031 import match
    cand = pd.DataFrame({
        "deal_id": ["a", "b", "c"],
        "tenant_name": ["Kroger", "Walgreens", "Aldi"],
        "tenant_id": ["kroger", "walgreens", "aldi"],
        "sector": ["grocery", "pharmacy", "grocery"],
        "state": ["NC", "TX", "UT"],
        "price": [6_000_000, 4_000_000, 7_000_000],   # b is below value -> excluded
        "cap_rate": [7.0, 6.9, 7.4], "predicted_cap": [6.5, 7.1, 6.6],
        "residual_bps": [50, -20, 80], "remaining_term_years": [12, 10, 14],
    })
    rel = {"price": 5_500_000, "tenant_id": "walgreens", "sector": "pharmacy", "state": "TX"}
    res = match(rel, cand, date(2026, 7, 1), top=5)
    ids = [c["deal_id"] for c in res["candidates"]]
    assert "b" not in ids                       # fails equal-or-up value rule
    assert res["n_eligible"] == 2
    assert res["candidates"][0]["deal_id"] == "c"   # best yield + full diversification


@pytest.fixture(scope="module", autouse=True)
def artifacts():
    if not (ROOT / "data" / "predictions.csv").exists():
        subprocess.run([sys.executable, "-m", "etl.pipeline"], cwd=ROOT, check=True)
        subprocess.run([sys.executable, "-m", "ml.train"], cwd=ROOT, check=True)


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from api.main import app
    return TestClient(app)


def _h(client, who="broker"):
    t = client.post("/auth/token", data={"username": who, "password": who}).json()["access_token"]
    return {"Authorization": f"Bearer {t}"}


def test_api_model_explain(client):
    imp = client.get("/model/explain", headers=_h(client)).json()["global_importances"]
    assert len(imp) >= 5 and "feature" in imp[0]


def test_api_1031_match_and_rbac(client):
    r = client.post("/exchange/1031/match", headers=_h(client),
                    json={"price": 5_000_000, "sector": "pharmacy", "state": "TX",
                          "tenant_id": "walgreens", "top": 3})
    body = r.json()
    assert "deadlines" in body and body["deadlines"]["identify_by"]
    # readonly may run 1031 read? require excludes it -> 403
    r2 = client.post("/exchange/1031/match", headers=_h(client, "readonly"),
                     json={"price": 1, "sector": "qsr", "state": "TX"})
    assert r2.status_code == 403
