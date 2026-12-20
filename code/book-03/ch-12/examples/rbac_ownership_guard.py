"""Role-Based Access Control (RBAC) plus resource-ownership checks."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Role(StrEnum):
    GUEST = "guest"
    STAFF = "staff"
    ADMIN = "admin"


@dataclass(frozen=True)
class Principal:
    user_id: str
    role: Role


@dataclass(frozen=True)
class Booking:
    booking_id: str
    owner_id: str
    room_code: str


def can_access_booking(
    actor: Principal,
    action: str,
    booking: Booking,
) -> bool:
    """Enforce both role capability AND resource ownership (anti-IDOR)."""
    if actor.role is Role.ADMIN:
        return True
    if actor.role is Role.STAFF:
        return action in {"read", "cancel"}
    if actor.role is Role.GUEST:
        return (
            action in {"read", "cancel"} and actor.user_id == booking.owner_id
        )
    return False


if __name__ == "__main__":
    booking = Booking(
        booking_id="bk_204", owner_id="guest_hana", room_code="305"
    )
    hana = Principal(user_id="guest_hana", role=Role.GUEST)
    kenji = Principal(user_id="guest_kenji", role=Role.GUEST)
    desk = Principal(user_id="staff_mei", role=Role.STAFF)

    print(
        "Owner reads own booking:", can_access_booking(hana, "read", booking)
    )
    print(
        "Other guest reads booking:",
        can_access_booking(kenji, "read", booking),
    )
    print(
        "Front-desk cancels booking:",
        can_access_booking(desk, "cancel", booking),
    )
    print(
        "Front-desk purges booking:",
        can_access_booking(desk, "purge", booking),
    )
