import os, subprocess, sys, pathlib, pytest
ROOT = pathlib.Path(__file__).resolve().parents[1]

@pytest.fixture(scope="module", autouse=True)
def artifacts():
    # ensure data + model exist for the API to serve
    if not (ROOT/"data"/"deals.csv").exists():
        subprocess.run([sys.executable,"-m","etl.pipeline"], cwd=ROOT, check=True)
    if not (ROOT/"ml"/"artifacts"/"caprate_model.joblib").exists():
        subprocess.run([sys.executable,"-m","ml.train"], cwd=ROOT, check=True)

@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from api.main import app
    return TestClient(app)

def auth(client, who="analyst"):
    t = client.post("/auth/token", data={"username":who,"password":who}).json()["access_token"]
    return {"Authorization": f"Bearer {t}"}

def test_health(client):
    assert client.get("/health").json()["status"] == "ok"

def test_requires_auth(client):
    assert client.get("/deals").status_code == 401

def test_predict_reasonable(client):
    r = client.post("/predict", headers=auth(client),
        json={"sector":"qsr","credit_tier":"IG","state":"TX","credit_rating_num":8,
              "remaining_term_years":18,"rent_psf":55,"noi":121000,"building_sf":2200})
    cap = r.json()["predicted_cap"]
    assert 3.8 <= cap <= 5.2   # IG QSR long-term should be tight

def test_rbac_client_cannot_predict(client):
    r = client.post("/predict", headers=auth(client,"client"),
        json={"sector":"qsr","credit_tier":"IG","state":"TX"})
    assert r.status_code == 403
