"""Create/seed users in the PostGIS users table (M3).

  python -m etl.create_user --username jmcculley --role analyst --password ...
  python -m etl.create_user --seed-demo        # seed the 5 demo roles (hashed)
"""
from __future__ import annotations
import argparse, os, sys
from api.db import get_engine
from api.security import hash_password

DEMO = [("admin", "admin"), ("analyst", "analyst"), ("broker", "broker"),
        ("client", "client"), ("readonly", "readonly")]


def _upsert_user(conn, username, role, password, email=None):
    from sqlalchemy import text
    conn.execute(text(
        "INSERT INTO users (username, email, hashed_password, role) "
        "VALUES (:u,:e,:h,:r) "
        "ON CONFLICT (username) DO UPDATE SET "
        "hashed_password=EXCLUDED.hashed_password, role=EXCLUDED.role, "
        "email=EXCLUDED.email, is_active=TRUE"),
        {"u": username, "e": email, "h": hash_password(password), "r": role})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--username"); ap.add_argument("--role", default="readonly")
    ap.add_argument("--password"); ap.add_argument("--email")
    ap.add_argument("--seed-demo", action="store_true")
    a = ap.parse_args()
    eng = get_engine()
    if eng is None:
        sys.exit("DATABASE_URL not set — cannot create users without a DB.")
    with eng.begin() as conn:
        if a.seed_demo:
            for u, p in DEMO:
                _upsert_user(conn, u, u, p)
            print(f"seeded {len(DEMO)} demo users (hashed)")
        else:
            if not (a.username and a.password):
                sys.exit("--username and --password required")
            _upsert_user(conn, a.username, a.role, a.password, a.email)
            print(f"user '{a.username}' ({a.role}) created/updated")


if __name__ == "__main__":
    main()
