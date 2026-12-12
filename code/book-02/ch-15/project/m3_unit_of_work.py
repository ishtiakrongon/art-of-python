"""Milestone 3: Unit of Work context manager with atomic snapshot rollback."""

from __future__ import annotations

import copy
from dataclasses import dataclass
from types import TracebackType
from typing import Protocol


@dataclass(slots=True)
class Room:
    room_code: str
    nightly_rate_yen: int
    available_units: int


@dataclass(frozen=True, slots=True)
class Reservation:
    reservation_id: str
    guest_name: str
    room_code: str
    nights: int
    total_yen: int
    status: str = "CONFIRMED"


class InMemoryRoomRepository:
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
    def __init__(self) -> None:
        self._records: dict[str, Reservation] = {}

    def get(self, reservation_id: str) -> Reservation | None:
        return self._records.get(reservation_id)

    def add(self, reservation: Reservation) -> None:
        if reservation.reservation_id in self._records:
            raise ValueError(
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


class BookingUnitOfWork(Protocol):
    """Atomic transaction boundary coordinating multiple repositories."""

    @property
    def rooms(self) -> InMemoryRoomRepository: ...

    @property
    def reservations(self) -> InMemoryReservationRepository: ...

    def __enter__(self) -> BookingUnitOfWork: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class InMemoryUnitOfWork:
    """In-memory UoW restoring deep-copy snapshots on failure or no commit."""

    def __init__(
        self,
        rooms: InMemoryRoomRepository,
        reservations: InMemoryReservationRepository,
    ) -> None:
        self.rooms = rooms
        self.reservations = reservations
        self._committed = False
        self._rooms_snap: dict[str, Room] | None = None
        self._res_snap: dict[str, Reservation] | None = None

    def __enter__(self) -> InMemoryUnitOfWork:
        self._committed = False
        self._rooms_snap = self.rooms.snapshot()
        self._res_snap = self.reservations.snapshot()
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


if __name__ == "__main__":
    rooms_repo = InMemoryRoomRepository([Room("DLX", 20_000, 1)])
    res_repo = InMemoryReservationRepository()
    uow = InMemoryUnitOfWork(rooms_repo, res_repo)

    try:
        with uow:
            res_repo.add(
                Reservation("RES-777", "Kenji Mori", "DLX", 2, 40_000)
            )
            raise RuntimeError("Downstream confirmation service crashed")
    except RuntimeError:
        pass

    dlx = rooms_repo.get("DLX")
    assert dlx is not None
    print(f"After rollback -> DLX units: {dlx.available_units}")
    print(f"After rollback -> reservations: {len(res_repo.list_all())}")
