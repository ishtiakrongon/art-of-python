"""Intentional bug: non-idempotent retry double-books + missing hash check."""

from __future__ import annotations

from typing import Any


class BuggyBookingApi:
    """Endpoint lacking idempotency AND a naive cache missing payload hash."""

    def __init__(self) -> None:
        self.bookings: list[dict[str, Any]] = []
        self.naive_cache: dict[str, dict[str, Any]] = {}

    def post_booking_no_idempotency(
        self, payload: dict[str, Any]
    ) -> dict[str, Any]:
        booking = {"id": f"bk-{len(self.bookings) + 1:04d}", **payload}
        self.bookings.append(booking)
        return booking

    def post_booking_missing_hash_check(
        self, key: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        # BUG: Reuses key blindly even if the guest changed room_id or nights!
        if key in self.naive_cache:
            return self.naive_cache[key]
        booking = {"id": f"bk-{len(self.bookings) + 1:04d}", **payload}
        self.bookings.append(booking)
        self.naive_cache[key] = booking
        return booking


def trigger_bug() -> None:
    """Reproduce both duplicate bookings on retry AND silent hash-mismatch bug."""
    api = BuggyBookingApi()
    req = {"room_id": "rm-301", "guest_name": "Aoi", "total_yen": 28000}

    # Client sends POST, response drops on the wire, client retries!
    first = api.post_booking_no_idempotency(req)
    retry = api.post_booking_no_idempotency(req)

    # Second bug: reusing same Idempotency-Key with a DIFFERENT booking body
    api.post_booking_missing_hash_check("idem-1", req)
    wrong_replay = api.post_booking_missing_hash_check(
        "idem-1",
        {"room_id": "rm-401", "guest_name": "Aoi", "total_yen": 99000},
    )

    if first["id"] != retry["id"] and wrong_replay["room_id"] == "rm-301":
        raise AssertionError(
            f"Retry double-booked ({first['id']} & {retry['id']}) AND "
            "reused key silently returned rm-301 for an rm-401 request!"
        )


if __name__ == "__main__":
    trigger_bug()
