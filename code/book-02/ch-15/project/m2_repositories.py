"""Milestone 2: Domain models and collection-like Repository Protocols."""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Protocol


class BookingError(ValueError):
    """Base domain error preserving ValueError compatibility for legacy."""


class RoomNotFoundError(BookingError):
    """Raised when a requested room code does not exist."""


class RoomSoldOutError(BookingError):
    """Raised when zero rooms remain for the requested room code."""


class DuplicateReservationError(BookingError):
    """Raised when a reservation ID already exists."""


@dataclass(slots=True)
class Room:
    """Mutable room-type inventory aggregate."""

    room_code: str
    nightly_rate_yen: int
    available_units: int

    def quote_stay(self, nights: int) -> int:
        if nights <= 0:
            raise BookingError("Nights must be positive")
        subtotal = self.nightly_rate_yen * nights
        return (subtotal * 90) // 100 if nights >= 3 else subtotal

    def reserve_unit(self) -> None:
        if self.available_units <= 0:
            raise RoomSoldOutError(f"No rooms available for {self.room_code}")
        self.available_units -= 1

    def release_unit(self) -> None:
        self.available_units += 1


@dataclass(frozen=True, slots=True)
class Reservation:
    """Immutable booking record value/entity."""

    reservation_id: str
    guest_name: str
    room_code: str
    nights: int
    total_yen: int
    status: str = "CONFIRMED"


class RoomRepository(Protocol):
    """Collection-like port for Room aggregates."""

    def get(self, room_code: str) -> Room | None: ...

    def save(self, room: Room) -> None: ...

    def list_all(self) -> list[Room]: ...


class ReservationRepository(Protocol):
    """Collection-like port for Reservation records."""

    def get(self, reservation_id: str) -> Reservation | None: ...

    def add(self, reservation: Reservation) -> None: ...

    def save(self, reservation: Reservation) -> None: ...

    def list_all(self) -> list[Reservation]: ...


class InMemoryRoomRepository:
    """In-memory RoomRepository with snapshot hooks for Unit of Work."""

    def __init__(self, initial: list[Room] | None = None) -> None:
        self._rooms: dict[str, Room] = {}
        for room in initial or []:
            self._rooms[room.room_code] = copy.deepcopy(room)

    def get(self, room_code: str) -> Room | None:
        return self._rooms.get(room_code)

    def save(self, room: Room) -> None:
        self._rooms[room.room_code] = room

    def list_all(self) -> list[Room]:
        return [self._rooms[k] for k in sorted(self._rooms)]

    def snapshot(self) -> dict[str, Room]:
        return copy.deepcopy(self._rooms)

    def restore(self, state: dict[str, Room]) -> None:
        self._rooms.clear()
        self._rooms.update(copy.deepcopy(state))


class InMemoryReservationRepository:
    """In-memory ReservationRepository with snapshot hooks for UoW."""

    def __init__(self) -> None:
        self._records: dict[str, Reservation] = {}

    def get(self, reservation_id: str) -> Reservation | None:
        return self._records.get(reservation_id)

    def add(self, reservation: Reservation) -> None:
        if reservation.reservation_id in self._records:
            raise DuplicateReservationError(
                f"Duplicate reservation: {reservation.reservation_id}"
            )
        self._records[reservation.reservation_id] = reservation

    def save(self, reservation: Reservation) -> None:
        self._records[reservation.reservation_id] = reservation

    def list_all(self) -> list[Reservation]:
        return [self._records[k] for k in sorted(self._records)]

    def snapshot(self) -> dict[str, Reservation]:
        return copy.deepcopy(self._records)

    def restore(self, state: dict[str, Reservation]) -> None:
        self._records.clear()
        self._records.update(copy.deepcopy(state))


if __name__ == "__main__":
    rooms = InMemoryRoomRepository([Room("STD", 12_000, 2)])
    room = rooms.get("STD")
    assert room is not None
    print(f"Quoted 3 nights STD: ¥{room.quote_stay(3):,}")
