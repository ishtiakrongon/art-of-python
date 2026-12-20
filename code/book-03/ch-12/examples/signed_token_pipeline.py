"""Sign and verify base64url HMAC-SHA256 bearer tokens with expiry."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


def issue_token(
    subject: str,
    role: str,
    secret: bytes,
    *,
    ttl_seconds: int = 900,
    now: int | None = None,
) -> str:
    """Create a compact 'header.payload.signature' HMAC-SHA256 token."""
    issued_at = int(time.time()) if now is None else now
    header = {"alg": "HS256", "typ": "B3T"}
    payload = {
        "sub": subject,
        "role": role,
        "iat": issued_at,
        "exp": issued_at + ttl_seconds,
    }
    head_b64 = _b64url_encode(
        json.dumps(header, separators=(",", ":"), sort_keys=True).encode()
    )
    body_b64 = _b64url_encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    )
    signing_input = f"{head_b64}.{body_b64}".encode("ascii")
    sig = hmac.new(secret, signing_input, hashlib.sha256).digest()
    return f"{head_b64}.{body_b64}.{_b64url_encode(sig)}"


def verify_token(
    token: str,
    secret: bytes,
    *,
    now: int | None = None,
) -> dict[str, object]:
    """Verify signature and expiration; raise ValueError on any failure."""
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed token structure.")
    head_b64, body_b64, sig_b64 = parts
    signing_input = f"{head_b64}.{body_b64}".encode("ascii")
    expected_sig = hmac.new(secret, signing_input, hashlib.sha256).digest()
    provided_sig = _b64url_decode(sig_b64)
    if not hmac.compare_digest(provided_sig, expected_sig):
        raise ValueError("Invalid token signature.")

    payload = json.loads(_b64url_decode(body_b64).decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Token payload must be a JSON object.")
    current = int(time.time()) if now is None else now
    exp = payload.get("exp")
    if not isinstance(exp, int) or current >= exp:
        raise ValueError("Token has expired.")
    return payload


if __name__ == "__main__":
    key = b"hotel-ops-signing-secret-v1"
    tok = issue_token("usr_guest_01", "guest", key, ttl_seconds=60, now=1000)
    claims = verify_token(tok, key, now=1030)
    print("Verified claims:", claims)
