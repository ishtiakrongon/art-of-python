"""Intentional security bugs: IDOR (BOLA) and timing-unsafe comparison."""

from __future__ import annotations

import hashlib
import hmac

BOOKINGS: dict[str, dict[str, str]] = {
    "bk_101": {
        "owner_id": "guest_hana",
        "room": "301",
        "status": "confirmed",
    },
    "bk_102": {
        "owner_id": "guest_kenji",
        "room": "402",
        "status": "confirmed",
    },
}


def buggy_cancel_booking(
    authenticated_user_id: str,
    authenticated_role: str,
    booking_id: str,
) -> dict[str, str]:
    """BUG 1: Checks only authentication & role, never resource ownership."""
    if authenticated_role not in {"guest", "staff", "admin"}:
        raise PermissionError("Invalid role.")
    # Missing check: a 'guest' must ONLY cancel bookings they own!
    booking = BOOKINGS[booking_id]
    booking["status"] = "cancelled"
    return booking


def buggy_verify_signature(
    payload: bytes,
    provided_sig_hex: str,
    secret: bytes,
) -> bool:
    """BUG 2: Uses Python '==' which short-circuits on first mismatch byte."""
    expected_hex = hmac.new(secret, payload, hashlib.sha256).hexdigest()
    # Timing side-channel: '==' leaks how many leading bytes matched!
    return provided_sig_hex == expected_hex


def trigger_idor_bug() -> None:
    """Reproduce guest_hana illegally cancelling guest_kenji's booking."""
    BOOKINGS["bk_102"]["status"] = "confirmed"
    result = buggy_cancel_booking("guest_hana", "guest", "bk_102")
    if result["status"] == "cancelled" and result["owner_id"] != "guest_hana":
        raise AssertionError(
            "IDOR vulnerability! guest_hana cancelled guest_kenji's booking "
            "bk_102 because ownership was never verified."
        )


def trigger_unsafe_compare_bug() -> None:
    """Verify why raw '==' must be flagged in favor of hmac.compare_digest."""
    secret = b"signing-key"
    payload = b'{"sub":"guest_hana"}'
    valid_sig = hmac.new(secret, payload, hashlib.sha256).hexdigest()
    assert buggy_verify_signature(payload, valid_sig, secret) is True
    # Audit check: confirm the buggy implementation failed to use
    # constant-time hmac.compare_digest.
    import inspect

    source = inspect.getsource(buggy_verify_signature)
    if "compare_digest" not in source:
        raise AssertionError(
            "Timing side-channel bug! buggy_verify_signature uses '==' "
            "instead of hmac.compare_digest."
        )
