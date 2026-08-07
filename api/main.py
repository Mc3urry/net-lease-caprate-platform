import os
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from api import repo
from api.auth import authenticate, make_token, current_user
from api.db import db_ready
from api.models import Token
from api.observability import metrics_middleware, metrics_endpoint
from api.routers import deals, model, exchange

app = FastAPI(
    title="National Net-Lease Cap-Rate Intelligence Platform",
    version="0.3.0",
    description="Predicts fair cap rates and flags mispriced single-tenant net-lease deals.",
)
app.middleware("http")(metrics_middleware)

# CORS so the static web/index.html (served on another port) can call the API.
# Dev default is permissive; set CORS_ORIGINS (comma-separated) to lock down prod.
_origins = os.environ.get("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware, allow_origins=_origins, allow_methods=["*"],
    allow_headers=["*"], allow_credentials=False,
)

@app.get("/health")
def health():
    mr = repo.model_run()
    return {"status": "ok", "backend": "postgis" if repo.using_postgis() else "csv",
            "model_version": mr.get("model_version"), "mae_bps": mr.get("mae_bps")}

@app.get("/ready")
def ready():
    """Readiness probe: DB reachable (prod) or model artifact present (dev)."""
    ok = db_ready() or bool(repo.model_run())
    return {"ready": ok, "db": db_ready()}

@app.get("/metrics")
def metrics():
    return metrics_endpoint()

@app.post("/auth/token", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends()):
    user = authenticate(form.username, form.password)
    if not user:
        raise HTTPException(401, "bad credentials")
    return Token(access_token=make_token(user))

@app.get("/auth/me")
def me(user=Depends(current_user)):
    return user

app.include_router(deals.router)
app.include_router(model.router)
app.include_router(exchange.router)
