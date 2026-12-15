import hashlib
import hmac
import json
import secrets
import time
from threading import Lock

from cryptography.fernet import Fernet
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import STATE
from .database import LoginSession, User, get_db


def digest(value: str):
    return hashlib.sha256(value.encode()).hexdigest()


def password_hash(password: str):
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=64*1024*1024)
    return f"scrypt${salt.hex()}${key.hex()}"


def password_valid(password: str, encoded: str):
    try:
        _, salt, expected = encoded.split("$")
        result = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**15, r=8, p=1, maxmem=64*1024*1024)
        return hmac.compare_digest(result.hex(), expected)
    except (ValueError, TypeError):
        return False


def cipher():
    path = STATE / "credential.key"
    if not path.exists():
        try:
            with path.open("xb") as file:
                file.write(Fernet.generate_key())
            path.chmod(0o600)
        except FileExistsError:
            pass
    return Fernet(path.read_bytes())


def encrypt(value: dict):
    return cipher().encrypt(json.dumps(value).encode()).decode()


def decrypt(value: str):
    return json.loads(cipher().decrypt(value.encode()))


def current_user(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("umex_session", "")
    session = db.get(LoginSession, digest(token))
    user = db.get(User, session.user_id) if session and session.expires_at > time.time() else None
    if not user or not user.active:
        raise HTTPException(401, "Please sign in to your workspace.")
    return user


def writer(user: User = Depends(current_user)):
    if user.role == "readonly":
        raise HTTPException(403, "Your account has read-only access.")
    return user


def admin(user: User = Depends(current_user)):
    if user.role != "super_admin":
        raise HTTPException(403, "Administrator access required.")
    return user


class RateLimiter:
    def __init__(self):
        self.events = {}
        self.lock = Lock()

    def check(self, key, limit=10, seconds=60):
        clock = time.monotonic()
        with self.lock:
            # Bound memory even when source addresses vary.
            self.events = {k: [t for t in v if t > clock-seconds] for k, v in self.events.items() if v and v[-1] > clock-seconds}
            values = self.events.setdefault(key, [])
            if len(values) >= limit:
                raise HTTPException(429, "Too many requests. Please try again shortly.", headers={"Retry-After": str(seconds)})
            values.append(clock)


limiter = RateLimiter()
