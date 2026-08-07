"""Password hashing (passlib). pbkdf2_sha256 = pure-python, no native build,
production-acceptable; bcrypt accepted for verification if present."""
from __future__ import annotations
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["pbkdf2_sha256", "bcrypt"], deprecated="auto")


def hash_password(pw: str) -> str:
    return pwd_context.hash(pw)


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return pwd_context.verify(pw, hashed)
    except Exception:
        return False
