"""Demonstrate hashlib.scrypt password hashing with per-user salts."""

from __future__ import annotations

import hashlib
import hmac
import secrets

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
KEY_LEN = 32


def hash_password(password: str, salt: bytes | None = None) -> str:
    """Derive a salted scrypt digest encoded as 'salt_hex$key_hex'."""
    if not password:
        raise ValueError("Password cannot be empty.")
    actual_salt = salt if salt is not None else secrets.token_bytes(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=actual_salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=KEY_LEN,
    )
    return f"{actual_salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password in constant time against stored_hash."""
    try:
        salt_hex, expected_hex = stored_hash.split("$", maxsplit=1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(expected_hex)
    except ValueError:
        return False

    candidate = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=len(expected),
    )
    return hmac.compare_digest(candidate, expected)


if __name__ == "__main__":
    first = hash_password("KyotoNight!2026")
    second = hash_password("KyotoNight!2026")
    print("Same password produces distinct salted hashes:", first != second)
    print("Verify valid password:", verify_password("KyotoNight!2026", first))
    print("Verify wrong password:", verify_password("WrongPass", first))
