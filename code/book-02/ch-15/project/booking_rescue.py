"""Chapter 15 Guided Project: Legacy Booking System Rescue.

Demonstrates evolutionary Strangler refactoring:
1. Messy legacy_book_room() baseline locked by characterization tests.
2. Clean domain models + RoomRepository / ReservationRepository Protocols.
3. InMemoryUnitOfWork with atomic deep-copy snapshot rollback.
4. ReservationService orchestrating bookings and cancellations safely.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from dataclasses import dataclass, replace
from types import TracebackType
from typing import Protocol, TypedDict

# ---------------------------------------------------------------------------
# 1. Legacy Baseline (kept temporarily for characterization parity testing)
# ---------------------------------------------------------------------------


class LegacyRoomData(TypedDict):
    rate_yen: int
    available: int


class LegacyReservationData(TypedDict):
    guest_name: str
    room_code: str
    nights: int
    total_yen: int
    status: str


class LegacyStore(TypedDict):
    rooms: dict[str, LegacyRoomData]
    reservations: dict[str, LegacyReservationData]
    audit: list[str]


def legacy_book_room(
    store: LegacyStore,
    reservation_id: str,
    guest_name: str,
    room_code: str,
    nights: int,
) -> int:
    """Legacy procedure mixing validation, discount math, and raw dicts."""
    clean_guest = guest_name.strip()
    if not clean_guest:
        raise ValueError("Guest name required")
    if nights <= 0:
        raise ValueError("Nights must be positive")
    if reservation_id in store["reservations"]:
        raise ValueError(f"Duplicate reservation: {reservation_id}")
    if room_code not in store["rooms"]:
        raise ValueError(f"Unknown room code: {room_code}")

    room = store["rooms"][room_code]
    if room["available"] <= 0:
        raise ValueError(f"No rooms available for {room_code}")

    subtotal = room["rate_yen"] * nights
    total_yen = (subtotal * 90) // 100 if nights >= 3 else subtotal

    room["available"] -= 1
    store["reservations"][reservation_id] = {
        "guest_name": clean_guest,
        "room_code": room_code,
        "nights": nights,
        "total_yen": total_yen,
        "status": "CONFIRMED",
    }
    store["audit"].append(f"BOOKED:{reservation_id}:{room_code}:{total_yen}")
    return total_yen


# ---------------------------------------------------------------------------
# 2. Refactored Domain Layer (Zero Persistence or Legacy Dict Leakage)
# ---------------------------------------------------------------------------


class BookingError(ValueError):
    """Domain error inheriting ValueError for Strangler compatibility."""


class RoomNotFoundError(BookingError):
    """Raised when a room code cannot be found."""


class RoomSoldOutError(BookingError):
    """Raised when a room type has zero available units."""


class DuplicateReservationError(BookingError):
    """Raised when adding an already-existing reservation ID."""


class ReservationNotFoundError(BookingError):
    """Raised when cancelling an unknown reservation ID."""


@dataclass(slots=True)
class Room:
    """Room inventory aggregate enforcing pricing and stock invariants."""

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
    """Immutable reservation record."""

    reservation_id: str
    guest_name: str
    room_code: str
    nights: int
    total_yen: int
    status: str = "CONFIRMED"

    def cancelled(self) -> Reservation:
        if self.status == "CANCELLED":
            raise BookingError(
                f"Reservation {self.reservation_id} already cancelled"
            )
        return replace(self, status="CANCELLED")


# ---------------------------------------------------------------------------
# 3. Repository & Unit of Work Ports + In-Memory Adapters
# ---------------------------------------------------------------------------


class RoomRepository(Protocol):
    """Collection-like abstraction for Room persistence."""

    def get(self, room_code: str) -> Room | None: ...

    def save(self, room: Room) -> None: ...

    def list_all(self) -> list[Room]: ...


class ReservationRepository(Protocol):
    """Collection-like abstraction for Reservation persistence."""

    def get(self, reservation_id: str) -> Reservation | None: ...

    def add(self, reservation: Reservation) -> None: ...

    def save(self, reservation: Reservation) -> None: ...

    def list_all(self) -> list[Reservation]: ...


class BookingUnitOfWork(Protocol):
    """Atomic transaction boundary coordinating booking repositories."""

    @property
    def rooms(self) -> RoomRepository: ...

    @property
    def reservations(self) -> ReservationRepository: ...

    @property
    def audit_log(self) -> list[str]: ...

    def __enter__(self) -> BookingUnitOfWork: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class InMemoryRoomRepository:
    """In-memory RoomRepository with snapshot/restore support."""

    def __init__(self, initial: list[Room] | None = None) -> None:
        self._rooms: dict[str, Room] = {
            r.room_code: copy.deepcopy(r) for r in (initial or [])
        }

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
    """In-memory ReservationRepository with snapshot/restore support."""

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


class InMemoryUnitOfWork:
    """In-memory UoW implementing full snapshot rollback on failure."""

    def __init__(
        self,
        rooms: InMemoryRoomRepository,
        reservations: InMemoryReservationRepository,
        audit_log: list[str] | None = None,
    ) -> None:
        self.rooms = rooms
        self.reservations = reservations
        self.audit_log: list[str] = audit_log if audit_log is not None else []
        self._committed = False
        self._rooms_snap: dict[str, Room] | None = None
        self._res_snap: dict[str, Reservation] | None = None
        self._audit_snap: list[str] | None = None

    def __enter__(self) -> InMemoryUnitOfWork:
        self._committed = False
        self._rooms_snap = self.rooms.snapshot()
        self._res_snap = self.reservations.snapshot()
        self._audit_snap = list(self.audit_log)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if exc_type is not None or not self._committed:
            self.rollback()

    def commit(self) -> None:
        self._committed = True

    def rollback(self) -> None:
        if self._rooms_snap is not None:
            self.rooms.restore(self._rooms_snap)
        if self._res_snap is not None:
            self.reservations.restore(self._res_snap)
        if self._audit_snap is not None:
            self.audit_log[:] = self._audit_snap


# ---------------------------------------------------------------------------
# 4. Application Service (Orchestrating Domain + Unit of Work)
# ---------------------------------------------------------------------------


class ReservationService:
    """Rescued booking service enforcing atomic multi-repository writes."""

    def __init__(
        self,
        uow: BookingUnitOfWork,
        on_after_reserve: Callable[[Reservation], None] | None = None,
    ) -> None:
        self._uow = uow
        self._on_after_reserve = on_after_reserve

    def book_room(
        self,
        reservation_id: str,
        guest_name: str,
        room_code: str,
        nights: int,
    ) -> Reservation:
        clean_guest = guest_name.strip()
        if not clean_guest:
            raise BookingError("Guest name required")
        if nights <= 0:
            raise BookingError("Nights must be positive")

        with self._uow as uow:
            room = uow.rooms.get(room_code)
            if room is None:
                raise RoomNotFoundError(f"Unknown room code: {room_code}")

            total_yen = room.quote_stay(nights)
            reservation = Reservation(
                reservation_id=reservation_id,
                guest_name=clean_guest,
                room_code=room_code,
                nights=nights,
                total_yen=total_yen,
            )
            # Write #1: persist reservation record
            uow.reservations.add(reservation)
            # Write #2: decrement room inventory (may fail if sold out!)
            room.reserve_unit()
            uow.rooms.save(room)
            # Write #3: append audit entry
            uow.audit_log.append(
                f"BOOKED:{reservation_id}:{room_code}:{total_yen}"
            )
            if self._on_after_reserve is not None:
                self._on_after_reserve(reservation)

            uow.commit()
            return reservation

    def cancel_reservation(self, reservation_id: str) -> Reservation:
        with self._uow as uow:
            existing = uow.reservations.get(reservation_id)
            if existing is None:
                raise ReservationNotFoundError(
                    f"Unknown reservation: {reservation_id}"
                )
            cancelled = existing.cancelled()
            room = uow.rooms.get(existing.room_code)
            if room is None:
                raise RoomNotFoundError(
                    f"Unknown room code: {existing.room_code}"
                )

            uow.reservations.save(cancelled)
            room.release_unit()
            uow.rooms.save(room)
            uow.audit_log.append(
                f"CANCELLED:{reservation_id}:{existing.room_code}"
            )
            uow.commit()
            return cancelled


def run_rescue_demo() -> str:
    """Run an end-to-end demonstration of the rescued booking system."""
    rooms = InMemoryRoomRepository(
        [Room("STD", 12_000, 2), Room("SUITE", 35_000, 1)]
    )
    reservations = InMemoryReservationRepository()
    uow = InMemoryUnitOfWork(rooms, reservations)
    service = ReservationService(uow)

    lines: list[str] = ["=== SAKURA INN — RESCUED BOOKING DEMO ==="]
    r1 = service.book_room("RES-101", "Hana Sato", "STD", 3)
    lines.append(
        f"Booked {r1.reservation_id}: {r1.guest_name} "
        f"({r1.room_code}, {r1.nights}n) -> ¥{r1.total_yen:,}"
    )

    r2 = service.book_room("RES-102", "Kenji Mori", "SUITE", 2)
    lines.append(
        f"Booked {r2.reservation_id}: {r2.guest_name} "
        f"({r2.room_code}, {r2.nights}n) -> ¥{r2.total_yen:,}"
    )

    # Attempt booking sold-out SUITE -> UoW must roll back RES-103 cleanly!
    try:
        service.book_room("RES-103", "Aoi Ito", "SUITE", 1)
    except RoomSoldOutError as exc:
        lines.append(f"Rejected RES-103 ({exc}) -> rolled back cleanly")

    # Cancel RES-102 -> restores SUITE stock atomically
    service.cancel_reservation("RES-102")
    suite = rooms.get("SUITE")
    std = rooms.get("STD")
    assert suite is not None and std is not None
    lines.append(
        f"Inventory -> STD: {std.available_units}, "
        f"SUITE: {suite.available_units}"
    )
    lines.append(f"Stored reservations: {len(reservations.list_all())}")
    lines.append(f"Audit entries: {len(uow.audit_log)}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(run_rescue_demo())
