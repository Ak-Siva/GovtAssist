import base64
import hashlib
import hmac
import json
import time

from fastapi import Header, HTTPException

from app.config import settings

TOKEN_TTL_SECONDS = 30 * 60


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def issue_token(username: str) -> str:
    secret = settings.admin_token_secret.encode("utf-8")
    if len(secret) < 32:
        raise HTTPException(status_code=503, detail="Admin publishing is not configured.")
    payload = _b64(json.dumps({"sub": username, "exp": int(time.time()) + TOKEN_TTL_SECONDS}, separators=(",", ":")).encode())
    signature = _b64(hmac.new(secret, payload.encode(), hashlib.sha256).digest())
    return payload + "." + signature


def require_admin(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Admin sign-in required.")
    token = authorization[7:].strip()
    try:
        payload_part, signature_part = token.split(".", 1)
        secret = settings.admin_token_secret.encode("utf-8")
        expected = _b64(hmac.new(secret, payload_part.encode(), hashlib.sha256).digest())
        if len(secret) < 32 or not hmac.compare_digest(signature_part, expected):
            raise ValueError("invalid signature")
        payload = json.loads(base64.urlsafe_b64decode(payload_part + "=" * (-len(payload_part) % 4)))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise ValueError("expired token")
        username = str(payload.get("sub", ""))
        if not username or not hmac.compare_digest(username, settings.admin_username):
            raise ValueError("invalid subject")
        return username
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired admin session.") from exc
