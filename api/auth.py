"""JWT auth + role-based access control (5 roles): admin, analyst, broker,
client, readonly.

M3: authenticates against the PostGIS `users` table (bcrypt/pbkdf2 hashes) when
DATABASE_URL is configured; otherwise falls back to in-memory demo users so the
app still runs offline / in CI.
"""
from __future__ import annotations
import os
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError

from api.db import get_engine
from api.security import verify_password

SECRET = os.environ.get("JWT_SECRET", "change-me-in-prod")
ALGO = os.environ.get("JWT_ALGORITHM", "HS256")
EXPIRE_MIN = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

ROLES = ["admin", "analyst", "broker", "client", "readonly"]
# demo credentials (password == username); used only when no users DB present
DEMO_USERS = {
    "admin": "admin", "analyst": "analyst", "broker": "broker",
    "client": "client", "readonly": "readonly",
}
oauth2 = OAuth2PasswordBearer(tokenUrl="auth/token")


def _authenticate_db(username: str, password: str):
    eng = get_engine()
    if eng is None:
        return None
    from sqlalchemy import text
    with eng.connect() as c:
        row = c.execute(text(
            "SELECT username, role, hashed_password, is_active "
            "FROM users WHERE username=:u"), {"u": username}).mappings().first()
    if row and row["is_active"] and verify_password(password, row["hashed_password"]):
        return {"sub": row["username"], "role": row["role"]}
    return None


def authenticate(username: str, password: str):
    db_user = _authenticate_db(username, password)
    if db_user:
        return db_user
    if get_engine() is None and DEMO_USERS.get(username) == password:
        return {"sub": username, "role": username}   # demo fallback (no users DB)
    return None


def make_token(user: dict) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=EXPIRE_MIN)
    return jwt.encode({**user, "exp": exp}, SECRET, algorithm=ALGO)


def current_user(token: str = Depends(oauth2)) -> dict:
    try:
        payload = jwt.decode(token, SECRET, algorithms=[ALGO])
    except JWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")
    return {"username": payload.get("sub"), "role": payload.get("role")}


def require(*allowed: str):
    def dep(user: dict = Depends(current_user)):
        if user["role"] not in allowed and user["role"] != "admin":
            raise HTTPException(status.HTTP_403_FORBIDDEN,
                                f"role '{user['role']}' not permitted")
        return user
    return dep
