"""Additive API evolution alongside Deprecation and Sunset headers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class BookingV2:
    booking_id: str
    room_id: str
    guest_name: str
    total_yen: int
    loyalty_tier: str = (
        "standard"  # Additive optional field with safe default
    )

    def to_v1_dict(self) -> dict[str, Any]:
        """Legacy v1 shape preserved for older mobile clients."""
        return {
            "id": self.booking_id,
            "room_id": self.room_id,
            "guest_name": self.guest_name,
            "total_yen": self.total_yen,
        }

    def to_v2_dict(self) -> dict[str, Any]:
        """Evolved v2 shape adds optional fields without breaking keys."""
        return {
            **self.to_v1_dict(),
            "currency": "JPY",
            "loyalty_tier": self.loyalty_tier,
        }


def deprecation_headers(
    sunset_http_date: str, successor_path: str
) -> list[tuple[str, str]]:
    """Standard RFC 8594 Sunset + Deprecation + Link response headers."""
    return [
        ("Deprecation", "true"),
        ("Sunset", sunset_http_date),
        ("Link", f'<{successor_path}>; rel="successor-version"'),
    ]


if __name__ == "__main__":
    hdrs = deprecation_headers(
        "Wed, 31 Dec 2026 23:59:59 GMT", "/v2/bookings"
    )
    for k, v in hdrs:
        print(f"{k}: {v}")
