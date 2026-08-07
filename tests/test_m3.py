"""M3 tests: hashed auth, drift monitoring, readiness/metrics endpoints."""
import subprocess, sys, pathlib
import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_password_hash_roundtrip():
    from api.security import hash_password, verify_password
    h = hash_password("S3cret!")
    assert h.startswith("$pbkdf2-sha256$")
    assert verify_password("S3cret!", h) and not verify_password("nope", h)


def test_demo_auth_fallback_offline():
    from api.auth import authenticate           # no DATABASE_URL in CI
    assert authenticate("analyst", "analyst")["role"] == "analyst"
    assert authenticate("analyst", "bad") is None


def test_create_user_module_and_demo_roles():
    from etl import create_user
    assert len(create_user.DEMO) == 5
    from api.auth import ROLES
    assert {r for r, _ in create_user.DEMO} == set(ROLES)


def test_drift_ok_and_significant():
    from etl import synthetic
    from ml.features import prepare
    from ml.monitoring import save_baseline, drift_report
    from ml.features import FEATURES
    df = prepare(synthetic.generate(3000, seed=11))
    comps = df[df.status == "closed"]
    save_baseline(comps[FEATURES])
    same = drift_report(comps)
    assert same["status"] == "OK" and same["worst_psi"] < 0.10
    shifted = drift_report(comps[comps.sector == "pharmacy"])
    assert shifted["status"] == "SIGNIFICANT_DRIFT"


@pytest.fixture(scope="module", autouse=True)
def artifacts():
    if not (ROOT / "ml" / "artifacts" / "model_run.json").exists():
        subprocess.run([sys.executable, "-m", "etl.pipeline"], cwd=ROOT, check=True)
        subprocess.run([sys.executable, "-m", "ml.train"], cwd=ROOT, check=True)


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from api.main import app
    return TestClient(app)


def test_ready_probe(client):
    j = client.get("/ready").json()
    assert j["ready"] is True and j["db"] is False   # dev: artifact present, no DB


def test_metrics_exposed(client):
    client.get("/health")                            # generate a metric
    body = client.get("/metrics").text
    assert "http_requests_total" in body
    assert "http_request_duration_seconds" in body
