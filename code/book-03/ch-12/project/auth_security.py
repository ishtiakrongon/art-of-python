"""Complete Chapter 12 Reference: scrypt Store, Signed Tokens & RBAC."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
DK_LEN = 32
SALT_BYTES = 16


class AuthenticationError(Exception):
    """Raised on bad credentials or invalid/expired/revoked tokens (401)."""


class AuthorizationError(Exception):
    """Raised when role or resource ownership denies access (403)."""


class Role(StrEnum):
    GUEST = "guest"
    STAFF = "staff"
    ADMIN = "admin"


class Action(StrEnum):
    READ_BOOKING = "booking:read"
    CANCEL_BOOKING = "booking:cancel"
    LIST_ALL_BOOKINGS = "booking:list_all"
    PURGE_BOOKING = "booking:purge"


@dataclass(frozen=True)
class CredentialRecord:
    user_id: str
    email: str
    role: Role
    password_hash: str


@dataclass(frozen=True)
class TokenClaims:
    subject: str
    role: Role
    token_id: str
    issued_at: int
    expires_at: int


@dataclass(frozen=True)
class BookingResource:
    booking_id: str
    owner_id: str
    room_number: str
    status: str = "confirmed"


class PasswordHasher:
    """Derive and verify salted scrypt password digests."""

    def __init__(
        self,
        *,
        n: int = SCRYPT_N,
        r: int = SCRYPT_R,
        p: int = SCRYPT_P,
    ) -> None:
        self._n = n
        self._r = r
        self._p = p

    def hash_password(self, plaintext: str) -> str:
        if len(plaintext) < 8:
            raise ValueError("Password must be at least 8 characters.")
        salt = secrets.token_bytes(SALT_BYTES)
        derived = hashlib.scrypt(
            plaintext.encode("utf-8"),
            salt=salt,
            n=self._n,
            r=self._r,
            p=self._p,
            dklen=DK_LEN,
        )
        return (
            f"scrypt${self._n}${self._r}${self._p}$"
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


class CredentialStore:
    """User account store holding salted scrypt digests (never plaintext)."""

    def __init__(self, hasher: PasswordHasher | None = None) -> None:
        self._hasher = hasher or PasswordHasher()
        self._by_email: dict[str, CredentialRecord] = {}

    def register(
        self,
        user_id: str,
        email: str,
        role: Role,
        plaintext_password: str,
    ) -> CredentialRecord:
        normalized = email.strip().lower()
        if normalized in self._by_email:
            raise ValueError(f"Account already exists for '{normalized}'.")
        record = CredentialRecord(
            user_id=user_id,
            email=normalized,
            role=role,
            password_hash=self._hasher.hash_password(plaintext_password),
        )
        self._by_email[normalized] = record
        return record

    def authenticate(
        self, email: str, plaintext_password: str
    ) -> CredentialRecord:
        record = self._by_email.get(email.strip().lower())
        if record is None or not self._hasher.verify_password(
            plaintext_password, record.password_hash
        ):
            raise AuthenticationError("Invalid email or password.")
        return record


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
        self, subject: str, role: Role, *, ttl_s: int | None = None
    ) -> str:
        now = self._clock()
        lifetime = self._default_ttl_s if ttl_s is None else ttl_s
        if lifetime <= 0:
            raise ValueError("Token TTL must be positive.")
        header = {"alg": "HS256", "typ": "B3T"}
        payload = {
            "sub": subject,
            "role": role.value,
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
        self._revoked_ids.add(token_id)

    def verify(self, token: str) -> TokenClaims:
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
            raise AuthenticationError("Missing required token claims.")
        try:
            role = Role(role_raw)
        except ValueError as exc:
            raise AuthenticationError("Unknown role claim.") from exc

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


ROLE_CAPABILITIES: dict[Role, frozenset[Action]] = {
    Role.GUEST: frozenset({Action.READ_BOOKING, Action.CANCEL_BOOKING}),
    Role.STAFF: frozenset(
        {
            Action.READ_BOOKING,
            Action.CANCEL_BOOKING,
            Action.LIST_ALL_BOOKINGS,
        }
    ),
    Role.ADMIN: frozenset(
        {
            Action.READ_BOOKING,
            Action.CANCEL_BOOKING,
            Action.LIST_ALL_BOOKINGS,
            Action.PURGE_BOOKING,
        }
    ),
}


class AuthorizationPolicy:
    """Enforce RBAC capabilities plus object-level ownership (anti-IDOR)."""

    def authorize(
        self,
        claims: TokenClaims,
        action: Action,
        resource: BookingResource | None = None,
    ) -> None:
        allowed = ROLE_CAPABILITIES.get(claims.role, frozenset())
        if action not in allowed:
            raise AuthorizationError(
                f"Role '{claims.role}' cannot perform '{action}'."
            )
        if (
            claims.role is Role.GUEST
            and resource is not None
            and resource.owner_id != claims.subject
        ):
            raise AuthorizationError(
                f"User '{claims.subject}' does not own booking "
                f"'{resource.booking_id}'."
            )


class AuthGateway:
    """Facade enforcing AuthN (login/tokens) and AuthZ (RBAC/ownership)."""

    def __init__(
        self,
        credentials: CredentialStore,
        tokens: SignedTokenService,
        policy: AuthorizationPolicy | None = None,
    ) -> None:
        self._credentials = credentials
        self._tokens = tokens
        self._policy = policy or AuthorizationPolicy()

    def login(self, email: str, password: str) -> str:
        account = self._credentials.authenticate(email, password)
        return self._tokens.issue(account.user_id, account.role)

    def logout(self, token: str) -> None:
        claims = self._tokens.verify(token)
        self._tokens.revoke(claims.token_id)

    def authorize_request(
        self,
        bearer_token: str,
        action: Action,
        resource: BookingResource | None = None,
    ) -> TokenClaims:
        claims = self._tokens.verify(bearer_token)
        self._policy.authorize(claims, action, resource)
        return claims


def run_demo() -> None:
    now = [1_750_000_000]
    creds = CredentialStore()
    creds.register("guest_hana", "hana@hotel.jp", Role.GUEST, "Sakura2026!")
    creds.register("guest_kenji", "kenji@hotel.jp", Role.GUEST, "Bamboo2026!")
    creds.register("staff_mei", "mei@hotel.jp", Role.STAFF, "FrontDesk#9")

    tokens = SignedTokenService(
        b"hotel-ops-master-signing-key-32b",
        default_ttl_s=600,
        clock=lambda: now[0],
    )
    gateway = AuthGateway(creds, tokens)

    hana_token = gateway.login("hana@hotel.jp", "Sakura2026!")
    staff_token = gateway.login("mei@hotel.jp", "FrontDesk#9")

    bk_hana = BookingResource("bk_101", "guest_hana", "301")
    bk_kenji = BookingResource("bk_102", "guest_kenji", "402")

    claims = gateway.authorize_request(
        hana_token, Action.READ_BOOKING, bk_hana
    )
    print(
        f"ALLOW: {claims.subject} ({claims.role}) read {bk_hana.booking_id}"
    )

    try:
        gateway.authorize_request(hana_token, Action.CANCEL_BOOKING, bk_kenji)
    except AuthorizationError as exc:
        print(f"DENY 403 (IDOR blocked): {exc}")

    staff_claims = gateway.authorize_request(
        staff_token, Action.CANCEL_BOOKING, bk_kenji
    )
    print(
        f"ALLOW: {staff_claims.subject} ({staff_claims.role}) "
        f"cancelled {bk_kenji.booking_id}"
    )

    gateway.logout(hana_token)
    try:
        gateway.authorize_request(hana_token, Action.READ_BOOKING, bk_hana)
    except AuthenticationError as exc:
        print(f"DENY 401 (Revoked): {exc}")


if __name__ == "__main__":
    run_demo()
