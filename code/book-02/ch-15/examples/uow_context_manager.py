"""In-memory Unit of Work with deep-copy snapshot rollback on failure."""

from __future__ import annotations

import copy
from types import TracebackType


class InMemoryUnitOfWork:
    """Atomic boundary wrapping multiple in-memory dictionaries.

    Captures a deep-copy snapshot on __enter__ and restores it on __exit__
    whenever an exception escapes OR commit() was never called.
    """

    def __init__(
        self,
        rooms: dict[str, int],
        reservations: dict[str, str],
    ) -> None:
        self.rooms = rooms
        self.reservations = reservations
        self._committed = False
        self._rooms_snapshot: dict[str, int] | None = None
        self._res_snapshot: dict[str, str] | None = None

    def __enter__(self) -> InMemoryUnitOfWork:
        self._committed = False
        self._rooms_snapshot = copy.deepcopy(self.rooms)
        self._res_snapshot = copy.deepcopy(self.reservations)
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
        """Mark staged mutations as durable for this unit of work."""
        self._committed = True

    def rollback(self) -> None:
        """Restore every tracked store back to its entry snapshot."""
        if self._rooms_snapshot is not None:
            self.rooms.clear()
            self.rooms.update(self._rooms_snapshot)
        if self._res_snapshot is not None:
            self.reservations.clear()
            self.reservations.update(self._res_snapshot)


def demo_uow_rollback() -> tuple[dict[str, int], dict[str, str]]:
    """Verify that a mid-transaction crash leaves zero partial writes."""
    rooms = {"deluxe": 1}
    reservations: dict[str, str] = {}
    uow = InMemoryUnitOfWork(rooms, reservations)

    try:
        with uow:
            uow.reservations["RES-900"] = "Hana Sato (deluxe)"
            uow.rooms["deluxe"] -= 1
            raise RuntimeError("Simulated payment gateway timeout")
    except RuntimeError:
        pass

    return rooms, reservations


if __name__ == "__main__":
    final_rooms, final_res = demo_uow_rollback()
    print(f"Rooms after crash: {final_rooms}")
    print(f"Reservations after crash: {final_res}")
