"""Milestone 3: PricingPolicy Strategy & BookingPresenter coordinator."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol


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


class PricingPolicy(Protocol):
    def quote(self, nightly_rate: int, nights: int) -> int: ...


class StandardPricing:
    def quote(self, nightly_rate: int, nights: int) -> int:
        return nightly_rate * nights


class WeekendSurchargePricing:
    def __init__(self, surcharge_percent: int = 20) -> None:
        if surcharge_percent < 0:
            raise ValueError("surcharge_percent must be non-negative.")
        self._surcharge_percent = surcharge_percent

    def quote(self, nightly_rate: int, nights: int) -> int:
        base = nightly_rate * nights
        return base + (base * self._surcharge_percent) // 100


class BookingView(Protocol):
    def render_board(self, snapshot: BookingSnapshot) -> None: ...
    def show_message(self, text: str) -> None: ...
    def show_error(self, text: str) -> None: ...


class BookingModel:
    def __init__(self, rooms: list[RoomOffer]) -> None:
        self._rooms = {r.room_code: r for r in rooms}
        self._bookings: dict[str, BookingRecord] = {}
        self._observers: list[Callable[[BookingSnapshot], None]] = []

    def subscribe(self, observer: Callable[[BookingSnapshot], None]) -> None:
        self._observers.append(observer)

    def room_offer(self, room_code: str) -> RoomOffer:
        if room_code not in self._rooms:
            raise KeyError(f"Unknown room: '{room_code}'")
        return self._rooms[room_code]

    def snapshot(self) -> BookingSnapshot:
        available = tuple(
            offer
            for code, offer in sorted(self._rooms.items())
            if code not in self._bookings
        )
        booked = tuple(
            self._bookings[code] for code in sorted(self._bookings)
        )
        return BookingSnapshot(
            available_rooms=available,
            bookings=booked,
            total_revenue_yen=sum(r.total_yen for r in booked),
        )

    def create_booking(
        self, room_code: str, guest_name: str, nights: int, total_yen: int
    ) -> BookingRecord:
        if room_code not in self._rooms:
            raise KeyError(f"Unknown room: '{room_code}'")
        if room_code in self._bookings:
            raise ValueError(f"Room '{room_code}' is already booked.")
        if not guest_name.strip():
            raise ValueError("Guest name must not be blank.")
        if nights <= 0:
            raise ValueError("nights must be positive.")
        rec = BookingRecord(room_code, guest_name.strip(), nights, total_yen)
        self._bookings[room_code] = rec
        for obs in self._observers:
            obs(self.snapshot())
        return rec


class BookingPresenter:
    def __init__(
        self,
        model: BookingModel,
        view: BookingView,
        pricing: PricingPolicy,
    ) -> None:
        self._model = model
        self._view = view
        self._pricing = pricing
        self._model.subscribe(self._view.render_board)

    def on_book(self, room_code: str, guest_name: str, nights: int) -> None:
        try:
            offer = self._model.room_offer(room_code)
            total = self._pricing.quote(offer.nightly_rate, nights)
            rec = self._model.create_booking(
                room_code, guest_name, nights, total
            )
        except (KeyError, ValueError) as exc:
            self._view.show_error(str(exc))
            return
        self._view.show_message(
            f"Confirmed {rec.room_code} for {rec.guest_name}: "
            f"¥{rec.total_yen:,}"
        )


def main() -> None:
    print("Milestone 3 presenter module ready.")


if __name__ == "__main__":
    main()
