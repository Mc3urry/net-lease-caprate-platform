"""Database engine + readiness check. PostGIS when DATABASE_URL is set."""
from __future__ import annotations
import os
import functools
from typing import Optional


@functools.lru_cache(maxsize=1)
def get_engine():
    url = os.environ.get("DATABASE_URL")
    if not url:
        return None
    from sqlalchemy import create_engine
    return create_engine(url, pool_pre_ping=True, pool_size=5, max_overflow=5)


def db_ready() -> bool:
    eng = get_engine()
    if eng is None:
        return False
    try:
        from sqlalchemy import text
        with eng.connect() as c:
            c.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
