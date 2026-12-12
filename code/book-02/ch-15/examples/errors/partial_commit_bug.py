"""Debugging Lab: Partial-commit corruption without a Unit of Work."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RoomInventory:
    room_type: str
    available_units: int


@dataclass(frozen=True)
class ReservationRecord:
    reservation_id: str
    guest_name: str
    room_type: str


def book_room_without_uow(
    rooms: dict[str, RoomInventory],
    reservations: dict[str, ReservationRecord],
    reservation_id: str,
    guest_name: str,
    room_type: str,
) -> ReservationRecord:
    """BUG: Saves reservation BEFORE validating/decrementing room stock."""
    record = ReservationRecord(
        reservation_id=reservation_id,
        guest_name=guest_name,
        room_type=room_type,
    )
    # Write #1 succeeds immediately in the reservations store:
    reservations[reservation_id] = record

    # Write #2 fails because the room is already sold out!
    room = rooms[room_type]
    if room.available_units <= 0:
        raise ValueError(f"Room type {room_type!r} is sold out!")
    room.available_units -= 1
    return record


def trigger_partial_commit_bug() -> None:
    """Reproduce the orphan-reservation bug caused by missing rollback."""
    rooms = {"suite": RoomInventory("suite", available_units=0)}
    reservations: dict[str, ReservationRecord] = {}

    try:
        book_room_without_uow(
            rooms, reservations, "RES-404", "Aoi Ito", "suite"
        )
    except ValueError:
        pass

    # Invariant violated: booking failed, yet RES-404 leaked into storage!
    if "RES-404" in reservations:
        raise AssertionError(
            "Partial commit detected: RES-404 saved despite sold-out room!"
        )


if __name__ == "__main__":
    trigger_partial_commit_bug()
