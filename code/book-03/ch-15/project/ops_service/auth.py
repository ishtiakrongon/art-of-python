"""Authentication (scrypt + HMAC-SHA256 tokens) and RBAC/IDOR guards."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from collections.abc import Callable

from .models import (
    Booking,
    ForbiddenError,
    Role,
    TokenClaims,
    UnauthorizedError,
    ValidationError,
)

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
DK_LEN = 32


class PasswordHasher:
    """Salted hashlib.scrypt password hashing with constant-time checks."""

    def hash_password(self, plaintext: str) -> str:
        if len(plaintext) < 8:
            raise ValidationError("Password must be at least 8 characters.")
        salt = secrets.token_bytes(16)
        derived = hashlib.scrypt(
            plaintext.encode("utf-8"),
            salt=salt,
            n=SCRYPT_N,
            r=SCRYPT_R,
            p=SCRYPT_P,
            dklen=DK_LEN,
        )
        return (
            f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}$"
            f"{salt.hex()}${derived.hex()}"
        )

    def verify_password(self, plaintext: str, stored_hash: str) -> bool:
        parts = stored_hash.split("$")
        if len(parts) != 6 or parts[0] != "scrypt":
            return False
        try:
            n, r, p = int(parts[1]), int(parts[2]), int(parts[3])
            salt = bytes.fromhex(parts[4])
            expected = bytes.fromhex(parts[5])
        except ValueError:
            return False
        candidate = hashlib.scrypt(
            plaintext.encode("utf-8"),
            salt=salt,
            n=n,
            r=r,
            p=p,
            dklen=len(expected),
        )
        return hmac.compare_digest(candidate, expected)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


class SignedTokenService:
    """Issue, verify, and revoke HMAC-SHA256 bearer tokens."""

    def __init__(
        self,
        secret: bytes,
        *,
        ttl_s: int = 900,
        clock: Callable[[], int] | None = None,
    ) -> None:
        self._secret = secret
        self._ttl_s = ttl_s
        self._clock = clock or (lambda: int(time.time()))
        self._revoked: set[str] = set()

    def issue(self, subject: str, role: Role) -> str:
        now = self._clock()
        header = {"alg": "HS256", "typ": "B3T"}
        payload = {
            "sub": subject,
            "role": role.value,
            "jti": secrets.token_hex(8),
            "iat": now,
            "exp": now + self._ttl_s,
        }
        head_b64 = _b64url_encode(
            json.dumps(header, separators=(",", ":"), sort_keys=True).encode()
        )
        body_b64 = _b64url_encode(
            json.dumps(
                payload, separators=(",", ":"), sort_keys=True
            ).encode()
        )
        sig = hmac.new(
            self._secret,
            f"{head_b64}.{body_b64}".encode("ascii"),
            hashlib.sha256,
        ).digest()
        return f"{head_b64}.{body_b64}.{_b64url_encode(sig)}"

    def revoke(self, token_id: str) -> None:
        self._revoked.add(token_id)

    def verify(self, token: str) -> TokenClaims:
        parts = token.split(".")
        if len(parts) != 3:
            raise UnauthorizedError("Malformed bearer token.")
        head_b64, body_b64, sig_b64 = parts
        try:
            header = json.loads(_b64url_decode(head_b64).decode("utf-8"))
            provided = _b64url_decode(sig_b64)
        except (ValueError, UnicodeDecodeError) as exc:
            raise UnauthorizedError("Corrupted bearer token.") from exc

        if not isinstance(header, dict) or header.get("alg") != "HS256":
            raise UnauthorizedError("Unsupported token algorithm.")
        expected = hmac.new(
            self._secret,
            f"{head_b64}.{body_b64}".encode("ascii"),
            hashlib.sha256,
        ).digest()
        if not hmac.compare_digest(provided, expected):
            raise UnauthorizedError("Invalid token signature.")

        try:
            payload = json.loads(_b64url_decode(body_b64).decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise UnauthorizedError("Corrupted token payload.") from exc
        if not isinstance(payload, dict):
            raise UnauthorizedError("Invalid token claims.")

        sub = payload.get("sub")
        role_raw = payload.get("role")
        jti = payload.get("jti")
        iat = payload.get("iat")
        exp = payload.get("exp")
        if not (
            isinstance(sub, str)
            and isinstance(role_raw, str)
            and isinstance(jti, str)
            and isinstance(iat, int)
            and isinstance(exp, int)
        ):
            raise UnauthorizedError("Incomplete token claims.")
        try:
            role = Role(role_raw)
        except ValueError as exc:
            raise UnauthorizedError("Invalid role claim.") from exc
        if self._clock() >= exp:
            raise UnauthorizedError("Token has expired.")
        if jti in self._revoked:
            raise UnauthorizedError("Token has been revoked.")

        return TokenClaims(
            subject=sub,
            role=role,
            token_id=jti,
            issued_at=iat,
            expires_at=exp,
        )


def require_booking_access(claims: TokenClaims, booking: Booking) -> None:
    """Allow staff/admin unconditionally; restrict guests to own bookings."""
    if claims.role in {Role.STAFF, Role.ADMIN}:
        return
    if booking.owner_id != claims.subject:
        raise ForbiddenError(
            f"User '{claims.subject}' cannot access booking "
            f"'{booking.booking_id}'."
        )


def require_staff_or_admin(claims: TokenClaims) -> None:
    """Restrict room pricing updates to hotel staff or administrators."""
    if claims.role not in {Role.STAFF, Role.ADMIN}:
        raise ForbiddenError(
            f"Role '{claims.role}' is not allowed to modify room rates."
        )
