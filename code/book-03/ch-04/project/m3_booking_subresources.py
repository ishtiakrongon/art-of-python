"""Milestone 3: Sub-resource bookings and 409 Conflict state transitions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

ALLOWED_BOOKING_TRANSITIONS: dict[str, set[str]] = {
    "confirmed": {"checked_in", "cancelled"},
    "checked_in": {"checked_out"},
    "checked_out": set(),
    "cancelled": set(),
}


@dataclass(frozen=True)
class Booking:
    booking_id: str
    room_id: str
    guest_name: str
    check_in: date
    check_out: date
    total_yen: int
    status: str
    created_at: datetime

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.booking_id,
            "room_id": self.room_id,
            "guest_name": self.guest_name,
            "check_in": self.check_in.isoformat(),
            "check_out": self.check_out.isoformat(),
            "total_yen": self.total_yen,
            "status": self.status,
            "created_at": self.created_at.astimezone(UTC).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            ),
        }


@dataclass(frozen=True)
class HttpResponse:
    status: int
    body: dict[str, Any] | list[dict[str, Any]] | None = None
    headers: tuple[tuple[str, str], ...] = ()


def dates_overlap(
    start_a: date, end_a: date, start_b: date, end_b: date
) -> bool:
    """Half-open date-range overlap: [check_in, check_out)."""
    return start_a < end_b and start_b < end_a


class BookingSubresourceService:
    """Handles /rooms/{room_id}/bookings with 409 Conflict guards."""

    def __init__(self, room_rates: dict[str, tuple[int, str]]) -> None:
        # room_id -> (nightly_rate_yen, status)
        self._room_rates = dict(room_rates)
        self._bookings: dict[str, Booking] = {}
        self._seq = 0

    def create_booking(
        self, room_id: str, payload: dict[str, Any]
    ) -> HttpResponse:
        room_info = self._room_rates.get(room_id)
        if room_info is None:
            return HttpResponse(
                404, {"error": f"Room '{room_id}' not found."}
            )
        rate_yen, room_status = room_info
        if room_status != "available":
            return HttpResponse(
                409,
                {
                    "error": (
                        f"Room '{room_id}' is '{room_status}' "
                        "and cannot accept bookings."
                    )
                },
            )

        check_in = date.fromisoformat(str(payload["check_in"]))
        check_out = date.fromisoformat(str(payload["check_out"]))
        if check_out <= check_in:
            return HttpResponse(
                422, {"error": "check_out must be after check_in."}
            )

        for existing in self._bookings.values():
            if (
                existing.room_id == room_id
                and existing.status != "cancelled"
                and dates_overlap(
                    check_in, check_out, existing.check_in, existing.check_out
                )
            ):
                return HttpResponse(
                    409,
                    {
                        "error": (
                            f"Room '{room_id}' already booked "
                            f"{existing.check_in}..{existing.check_out}."
                        )
                    },
                )

        self._seq += 1
        nights = (check_out - check_in).days
        booking_id = f"bk-{self._seq:04d}"
        booking = Booking(
            booking_id=booking_id,
            room_id=room_id,
            guest_name=str(payload["guest_name"]).strip(),
            check_in=check_in,
            check_out=check_out,
            total_yen=nights * rate_yen,
            status="confirmed",
            created_at=datetime(2026, 5, 1, 10, 0, 0, tzinfo=UTC),
        )
        self._bookings[booking_id] = booking
        return HttpResponse(
            status=201,
            body=booking.to_dict(),
            headers=(
                ("Location", f"/rooms/{room_id}/bookings/{booking_id}"),
            ),
        )

    def transition_booking(
        self, room_id: str, booking_id: str, target_status: str
    ) -> HttpResponse:
        existing = self._bookings.get(booking_id)
        if existing is None or existing.room_id != room_id:
            return HttpResponse(
                404, {"error": f"Booking '{booking_id}' not found."}
            )
        allowed = ALLOWED_BOOKING_TRANSITIONS.get(existing.status, set())
        if target_status not in allowed:
            return HttpResponse(
                409,
                {
                    "error": (
                        f"Invalid transition: '{existing.status}' -> "
                        f"'{target_status}'."
                    )
                },
            )
        updated = Booking(
            booking_id=existing.booking_id,
            room_id=existing.room_id,
            guest_name=existing.guest_name,
            check_in=existing.check_in,
            check_out=existing.check_out,
            total_yen=existing.total_yen,
            status=target_status,
            created_at=existing.created_at,
        )
        self._bookings[booking_id] = updated
        return HttpResponse(200, updated.to_dict())
