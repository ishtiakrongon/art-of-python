"""Consistent JSON representation rules for timestamps, money, and IDs."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, date, datetime


@dataclass(frozen=True)
class BookingRepresentation:
    booking_id: str
    room_id: str
    guest_name: str
    check_in: date
    check_out: date
    total_yen: int
    created_at: datetime
    status: str = "confirmed"

    def to_json_dict(self) -> dict[str, object]:
        """Serialize using ISO-8601 UTC timestamps and integer minor units."""
        utc_ts = self.created_at.astimezone(UTC)
        iso_utc = utc_ts.strftime("%Y-%m-%dT%H:%M:%SZ")
        return {
            "id": self.booking_id,
            "room_id": self.room_id,
            "guest_name": self.guest_name,
            "check_in": self.check_in.isoformat(),
            "check_out": self.check_out.isoformat(),
            "total_yen": self.total_yen,
            "currency": "JPY",
            "status": self.status,
            "created_at": iso_utc,
        }


if __name__ == "__main__":
    rep = BookingRepresentation(
        booking_id="bk-9001",
        room_id="rm-301",
        guest_name="Aoi Tanaka",
        check_in=date(2026, 5, 10),
        check_out=date(2026, 5, 13),
        total_yen=42000,
        created_at=datetime(2026, 5, 1, 9, 30, 0, tzinfo=UTC),
    )
    print(json.dumps(rep.to_json_dict(), indent=2))
