"""Decoupled Booking Console (MVP) — Chapter 14 Complete Reference."""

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


SnapshotObserver = Callable[[BookingSnapshot], None]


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


class RecordingTestView:
    """Zero-I/O passive view recording calls for fast, deterministic tests."""

    def __init__(self) -> None:
        self.snapshots: list[BookingSnapshot] = []
        self.messages: list[str] = []
        self.errors: list[str] = []

    def render_board(self, snapshot: BookingSnapshot) -> None:
        self.snapshots.append(snapshot)

    def show_message(self, text: str) -> None:
        self.messages.append(text)

    def show_error(self, text: str) -> None:
        self.errors.append(text)


class TextConsoleView:
    """Passive terminal view—formatting only, zero business rules."""

    def render_board(self, snapshot: BookingSnapshot) -> None:
        free = ", ".join(
            f"{r.room_code}(¥{r.nightly_rate:,})"
            for r in snapshot.available_rooms
        )
        print(f"[BOARD] Free: {free or 'none'}")
        for rec in snapshot.bookings:
            print(
                f"  Booked {rec.room_code}: {rec.guest_name} "
                f"({rec.nights}n, ¥{rec.total_yen:,})"
            )
        print(f"  Revenue: ¥{snapshot.total_revenue_yen:,}")

    def show_message(self, text: str) -> None:
        print(f"[OK] {text}")

    def show_error(self, text: str) -> None:
        print(f"[ERR] {text}")


class BookingModel:
    """Pure domain model emitting immutable snapshots to Observers."""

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
        return BookingSnapshot(
            available_rooms=available,
            bookings=booked,
            total_revenue_yen=sum(r.total_yen for r in booked),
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
        cleaned = guest_name.strip()
        if not cleaned:
            raise ValueError("Guest name must not be blank.")
        if nights <= 0:
            raise ValueError("nights must be positive.")
        if total_yen < 0:
            raise ValueError("total_yen must be non-negative.")

        rec = BookingRecord(room_code, cleaned, nights, total_yen)
        self._bookings[room_code] = rec
        self._notify()
        return rec

    def cancel_booking(self, room_code: str) -> BookingRecord:
        rec = self._bookings.pop(room_code, None)
        if rec is None:
            raise ValueError(f"No active booking for room '{room_code}'.")
        self._notify()
        return rec


class BookingPresenter:
    """Coordinates user commands, PricingPolicy Strategy, Model, and View."""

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

    def on_refresh(self) -> None:
        self._view.render_board(self._model.snapshot())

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

    def on_cancel(self, room_code: str) -> None:
        try:
            rec = self._model.cancel_booking(room_code)
        except ValueError as exc:
            self._view.show_error(str(exc))
            return
        self._view.show_message(
            f"Cancelled {rec.room_code} ({rec.guest_name})."
        )


def main() -> None:
    model = BookingModel(
        [
            RoomOffer("201", 12_000),
            RoomOffer("305", 20_000),
        ]
    )
    view = TextConsoleView()
    presenter = BookingPresenter(
        model, view, pricing=WeekendSurchargePricing(surcharge_percent=15)
    )

    presenter.on_refresh()
    presenter.on_book("201", "Hana Sato", nights=2)
    presenter.on_book("201", "Kenji Mori", nights=1)
    presenter.on_cancel("201")


if __name__ == "__main__":
    main()
