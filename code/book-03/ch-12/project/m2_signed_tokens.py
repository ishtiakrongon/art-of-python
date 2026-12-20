"""Milestone 2: Signed HMAC-SHA256 bearer tokens with expiry & revocation."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass


class AuthenticationError(Exception):
    """Raised when a bearer token is invalid, expired, or revoked."""


@dataclass(frozen=True)
class TokenClaims:
    """Verified identity claims extracted from a signed bearer token."""

    subject: str
    role: str
    token_id: str
    issued_at: int
    expires_at: int


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


class SignedTokenService:
    """Issue, verify, and revoke HMAC-SHA256 bearer tokens."""

    def __init__(
        self,
        signing_secret: bytes,
        *,
        default_ttl_s: int = 900,
        clock: Callable[[], int] | None = None,
    ) -> None:
        if len(signing_secret) < 16:
            raise ValueError("Signing secret must be at least 16 bytes.")
        self._secret = signing_secret
        self._default_ttl_s = default_ttl_s
        self._clock = clock or (lambda: int(time.time()))
        self._revoked_ids: set[str] = set()

    def issue(
        self,
        subject: str,
        role: str,
        *,
        ttl_s: int | None = None,
    ) -> str:
        """Create a compact 'header.payload.signature' token."""
        now = self._clock()
        lifetime = self._default_ttl_s if ttl_s is None else ttl_s
        if lifetime <= 0:
            raise ValueError("Token TTL must be positive.")

        header = {"alg": "HS256", "typ": "B3T"}
        payload = {
            "sub": subject,
            "role": role,
            "jti": secrets.token_hex(8),
            "iat": now,
            "exp": now + lifetime,
        }
        head_b64 = _b64url_encode(
            json.dumps(header, separators=(",", ":"), sort_keys=True).encode()
        )
        body_b64 = _b64url_encode(
            json.dumps(
                payload, separators=(",", ":"), sort_keys=True
            ).encode()
        )
        sig_input = f"{head_b64}.{body_b64}".encode("ascii")
        sig = hmac.new(self._secret, sig_input, hashlib.sha256).digest()
        return f"{head_b64}.{body_b64}.{_b64url_encode(sig)}"

    def revoke(self, token_id: str) -> None:
        """Record a token ID (jti) in the revocation denylist."""
        self._revoked_ids.add(token_id)

    def verify(self, token: str) -> TokenClaims:
        """Validate structure, HMAC signature, expiry, and revocation."""
        parts = token.split(".")
        if len(parts) != 3:
            raise AuthenticationError("Malformed bearer token.")

        head_b64, body_b64, sig_b64 = parts
        try:
            header = json.loads(_b64url_decode(head_b64).decode("utf-8"))
            provided_sig = _b64url_decode(sig_b64)
        except (ValueError, UnicodeDecodeError) as exc:
            raise AuthenticationError("Corrupted token encoding.") from exc

        if not isinstance(header, dict) or header.get("alg") != "HS256":
            raise AuthenticationError("Unsupported token algorithm.")

        sig_input = f"{head_b64}.{body_b64}".encode("ascii")
        expected_sig = hmac.new(
            self._secret, sig_input, hashlib.sha256
        ).digest()
        if not hmac.compare_digest(provided_sig, expected_sig):
            raise AuthenticationError("Token signature verification failed.")

        try:
            payload = json.loads(_b64url_decode(body_b64).decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise AuthenticationError("Corrupted token payload.") from exc

        if not isinstance(payload, dict):
            raise AuthenticationError("Invalid payload object.")

        sub = payload.get("sub")
        role = payload.get("role")
        jti = payload.get("jti")
        iat = payload.get("iat")
        exp = payload.get("exp")
        if not (
            isinstance(sub, str)
            and isinstance(role, str)
            and isinstance(jti, str)
            and isinstance(iat, int)
            and isinstance(exp, int)
        ):
            raise AuthenticationError("Missing required token claims.")

        if self._clock() >= exp:
            raise AuthenticationError("Token has expired.")
        if jti in self._revoked_ids:
            raise AuthenticationError("Token has been revoked.")

        return TokenClaims(
            subject=sub,
            role=role,
            token_id=jti,
            issued_at=iat,
            expires_at=exp,
        )
