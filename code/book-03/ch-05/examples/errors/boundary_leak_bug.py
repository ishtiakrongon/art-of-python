"""Intentional bug: bool-as-int bypass and raw Python traceback leak."""

from __future__ import annotations

import traceback
from typing import Any


def buggy_booking_handler(
    payload: dict[str, Any],
) -> tuple[int, dict[str, Any]]:
    """Demonstrates two severe boundary failures in one endpoint."""
    try:
        nights = payload["nights"]
        # BUG 1: In Python, bool subclasses int, so isinstance(True, int) is True!
        if not isinstance(nights, int) or nights < 1:
            return 422, {"error": "nights must be a positive int"}

        rate_yen = payload["rate_yen"]
        # Triggers ZeroDivisionError if discount_divisor == 0
        total = (nights * rate_yen) // payload["discount_divisor"]
        return 201, {"nights": nights, "total_yen": total}
    except Exception:
        # BUG 2: Returning traceback.format_exc() leaks file paths & internals!
        return 500, {
            "error": "Server error",
            "traceback": traceback.format_exc(),
        }


def trigger_bug() -> None:
    """Reproduce both the bool-as-int acceptance and the traceback leak."""
    # Failure A: JSON {"nights": true} slips past isinstance(nights, int)!
    status_a, body_a = buggy_booking_handler(
        {"nights": True, "rate_yen": 14000, "discount_divisor": 1}
    )
    if status_a == 201 and body_a["nights"] is True:
        # Failure B: unexpected error leaks local paths in HTTP 500 body
        status_b, body_b = buggy_booking_handler(
            {"nights": 2, "rate_yen": 14000, "discount_divisor": 0}
        )
        if (
            status_b == 500
            and "Traceback (most recent call last)" in body_b["traceback"]
        ):
            raise AssertionError(
                "Boundary breach! Accepted nights=True as int(1) AND "
                "leaked raw Python traceback in 500 response."
            )


if __name__ == "__main__":
    trigger_bug()
