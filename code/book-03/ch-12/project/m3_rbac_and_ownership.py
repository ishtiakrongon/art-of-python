"""Milestone 3: RBAC policy matrix and resource-ownership enforcement."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class AuthorizationError(Exception):
    """Raised when an authenticated principal lacks permission (HTTP 403)."""


class Role(StrEnum):
    GUEST = "guest"
    STAFF = "staff"
    ADMIN = "admin"


class Action(StrEnum):
    READ_BOOKING = "booking:read"
    CANCEL_BOOKING = "booking:cancel"
    LIST_ALL_BOOKINGS = "booking:list_all"
    PURGE_BOOKING = "booking:purge"


@dataclass(frozen=True)
class BookingResource:
    """Domain resource carrying its owner_id for BOLA/IDOR checks."""

    booking_id: str
    owner_id: str
    room_number: str
    status: str = "confirmed"


@dataclass(frozen=True)
class Actor:
    """Authenticated caller identity passed across the AuthZ boundary."""

    user_id: str
    role: Role


ROLE_CAPABILITIES: dict[Role, frozenset[Action]] = {
    Role.GUEST: frozenset({Action.READ_BOOKING, Action.CANCEL_BOOKING}),
    Role.STAFF: frozenset(
        {
            Action.READ_BOOKING,
            Action.CANCEL_BOOKING,
            Action.LIST_ALL_BOOKINGS,
        }
    ),
    Role.ADMIN: frozenset(
        {
            Action.READ_BOOKING,
            Action.CANCEL_BOOKING,
            Action.LIST_ALL_BOOKINGS,
            Action.PURGE_BOOKING,
        }
    ),
}


class AuthorizationPolicy:
    """Evaluate role permissions plus object-level ownership invariants."""

    def authorize(
        self,
        actor: Actor,
        action: Action,
        resource: BookingResource | None = None,
    ) -> None:
        allowed = ROLE_CAPABILITIES.get(actor.role, frozenset())
        if action not in allowed:
            raise AuthorizationError(
                f"Role '{actor.role}' cannot perform '{action}'."
            )

        if (
            actor.role is Role.GUEST
            and resource is not None
            and resource.owner_id != actor.user_id
        ):
            raise AuthorizationError(
                f"User '{actor.user_id}' does not own booking "
                f"'{resource.booking_id}'."
            )
