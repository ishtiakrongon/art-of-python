"""Milestone 1: Salted scrypt password hashing and credential store."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
DK_LEN = 32
SALT_BYTES = 16


@dataclass(frozen=True)
class CredentialRecord:
    """Stored user identity with salted scrypt password digest."""

    user_id: str
    email: str
    role: str
    password_hash: str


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
        """Hash plaintext using a fresh 16-byte random salt."""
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
        """Compare candidate digest in constant time."""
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
    """In-memory user credential repository keyed by normalized email."""

    def __init__(self, hasher: PasswordHasher | None = None) -> None:
        self._hasher = hasher or PasswordHasher()
        self._by_email: dict[str, CredentialRecord] = {}

    def register(
        self,
        user_id: str,
        email: str,
        role: str,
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
    ) -> CredentialRecord | None:
        record = self._by_email.get(email.strip().lower())
        if record is None:
            return None
        if not self._hasher.verify_password(
            plaintext_password, record.password_hash
        ):
            return None
        return record


if __name__ == "__main__":
    store = CredentialStore()
    rec = store.register("u_hana", "hana@example.jp", "guest", "Sakura2026!")
    print("Registered:", rec.user_id, "prefix:", rec.password_hash[:18])
    print(
        "Valid login:",
        store.authenticate("hana@example.jp", "Sakura2026!") is not None,
    )
    print("Bad login:", store.authenticate("hana@example.jp", "WrongPass!"))
