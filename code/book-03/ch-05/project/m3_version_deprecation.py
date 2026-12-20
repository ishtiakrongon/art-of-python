"""Milestone 3: API version lifecycle with Deprecation & Sunset headers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class VersionLifecycle:
    prefix: str
    deprecated: bool
    sunset_http_date: str | None = None
    successor_prefix: str | None = None

    def response_headers(self, resource_path: str) -> list[tuple[str, str]]:
        """Emit Sunset, Deprecation, and Link headers when deprecated."""
        if not self.deprecated:
            return []
        headers: list[tuple[str, str]] = [("Deprecation", "true")]
        if self.sunset_http_date:
            headers.append(("Sunset", self.sunset_http_date))
        if self.successor_prefix:
            successor = f"{self.successor_prefix}{resource_path}"
            headers.append(
                ("Link", f'<{successor}>; rel="successor-version"')
            )
        return headers


V1_LIFECYCLE = VersionLifecycle(
    prefix="/v1",
    deprecated=True,
    sunset_http_date="Wed, 31 Dec 2026 23:59:59 GMT",
    successor_prefix="/v2",
)

V2_LIFECYCLE = VersionLifecycle(prefix="/v2", deprecated=False)


def serialize_booking_for_version(
    version: str, record: dict[str, Any]
) -> dict[str, Any]:
    """Keep v1 response shape stable while evolving v2 additively."""
    base = {
        "id": record["id"],
        "room_id": record["room_id"],
        "guest_name": record["guest_name"],
        "check_in": record["check_in"],
        "check_out": record["check_out"],
        "guests": record["guests"],
        "total_yen": record["total_yen"],
    }
    if version == "v1":
        return base
    return {
        **base,
        "currency": "JPY",
        "loyalty_tier": record["loyalty_tier"],
        "discount_yen": record["discount_yen"],
    }
