"""User registration and login helpers."""

import hashlib
import hmac
import os
import re
import secrets

from modules.database import create_user, user_by_email

_ITERATIONS = 310_000


def _hash_password(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), _ITERATIONS
    ).hex()


def register(name: str, email: str, password: str):
    name = name.strip()
    email = email.strip().lower()
    if len(name) < 2 or len(name) > 80:
        return None, "Enter a name between 2 and 80 characters."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(email) > 254:
        return None, "Enter a valid email address."
    if len(password) < 10 or len(password) > 128:
        return None, "Use a password between 10 and 128 characters."
    if user_by_email(email):
        return None, "An account with that email already exists."

    salt = secrets.token_bytes(16).hex()
    role = "moderator" if email == os.getenv("CIVORA_MODERATOR_EMAIL", "").strip().lower() and os.getenv("CIVORA_MODERATOR_EMAIL") else "user"
    try:
        user_id = create_user(name, email, _hash_password(password, salt), salt, role)
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            return None, "An account with that email already exists."
        raise
    return {"id": user_id, "name": name, "email": email, "role": role, "language": "English"}, None


def authenticate(email: str, password: str):
    user = user_by_email(email)
    if user is None:
        return None
    candidate = _hash_password(password, user["password_salt"])
    if not hmac.compare_digest(candidate, user["password_hash"]):
        return None
    return {key: user[key] for key in ("id", "name", "email", "role", "language")}
