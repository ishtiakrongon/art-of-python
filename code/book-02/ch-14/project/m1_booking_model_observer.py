"""Milestone 1: Pure BookingModel emitting frozen Observer snapshots."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RoomOffer:
    room_code: str
    nightly_rate: int


@dataclass(frozen=True, slots=True)
class BookingRecord:
    room_code: str
    guest_name: str
    nights: int
    total_yen: int


@dataclass(frozen=True, slots=True)
class BookingSnapshot:
    available_rooms: tuple[RoomOffer, ...]
    bookings: tuple[BookingRecord, ...]
    total_revenue_yen: int


SnapshotObserver = Callable[[BookingSnapshot], None]


class BookingModel:
    """Pure domain model with zero print()/input() dependencies."""

    def __init__(self, rooms: list[RoomOffer]) -> None:
        self._rooms: dict[str, RoomOffer] = {
            room.room_code: room for room in rooms
        }
        self._bookings: dict[str, BookingRecord] = {}
        self._observers: list[SnapshotObserver] = []

    def subscribe(self, observer: SnapshotObserver) -> None:
        self._observers.append(observer)

    def room_offer(self, room_code: str) -> RoomOffer:
        offer = self._rooms.get(room_code)
        if offer is None:
            raise KeyError(f"Unknown room: '{room_code}'")
        return offer

    def snapshot(self) -> BookingSnapshot:
        available = tuple(
            offer
            for code, offer in sorted(self._rooms.items())
            if code not in self._bookings
        )
        booked = tuple(
            self._bookings[code] for code in sorted(self._bookings)
        )
        revenue = sum(rec.total_yen for rec in booked)
        return BookingSnapshot(
            available_rooms=available,
            bookings=booked,
            total_revenue_yen=revenue,
        )

    def _notify(self) -> None:
        snap = self.snapshot()
        for observer in self._observers:
            observer(snap)

    def create_booking(
        self,
        room_code: str,
        guest_name: str,
        nights: int,
        total_yen: int,
    ) -> BookingRecord:
        if room_code not in self._rooms:
            raise KeyError(f"Unknown room: '{room_code}'")
        if room_code in self._bookings:
            raise ValueError(f"Room '{room_code}' is already booked.")
        cleaned_guest = guest_name.strip()
        if not cleaned_guest:
            raise ValueError("Guest name must not be blank.")
        if nights <= 0:
            raise ValueError("nights must be positive.")
        if total_yen < 0:
            raise ValueError("total_yen must be non-negative.")

        record = BookingRecord(room_code, cleaned_guest, nights, total_yen)
        self._bookings[room_code] = record
        self._notify()
        return record

    def cancel_booking(self, room_code: str) -> BookingRecord:
        record = self._bookings.pop(room_code, None)
        if record is None:
            raise ValueError(f"No active booking for room '{room_code}'.")
        self._notify()
        return record


def main() -> None:
    model = BookingModel([RoomOffer("201", 12_000), RoomOffer("305", 20_000)])
    model.subscribe(
        lambda snap: print(
            f"Update -> {len(snap.available_rooms)} free, "
            f"revenue ¥{snap.total_revenue_yen:,}"
        )
    )
    model.create_booking("201", "Hana Sato", nights=2, total_yen=24_000)


if __name__ == "__main__":
    main()
