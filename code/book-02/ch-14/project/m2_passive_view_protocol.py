"""Milestone 2: Passive BookingView Protocol, Console & Recording Views."""

from __future__ import annotations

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


class BookingView(Protocol):
    def render_board(self, snapshot: BookingSnapshot) -> None: ...
    def show_message(self, text: str) -> None: ...
    def show_error(self, text: str) -> None: ...


class RecordingTestView:
    """Zero-I/O passive view recording every call for deterministic tests."""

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
    """Passive terminal renderer—owns formatting only, zero business rules."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def _emit(self, text: str) -> None:
        self.lines.append(text)
        print(text)

    def render_board(self, snapshot: BookingSnapshot) -> None:
        free = ", ".join(
            f"{r.room_code}(¥{r.nightly_rate:,})"
            for r in snapshot.available_rooms
        )
        self._emit(f"[BOARD] Free: {free or 'none'}")
        for rec in snapshot.bookings:
            self._emit(
                f"  Booked {rec.room_code}: {rec.guest_name} "
                f"({rec.nights}n, ¥{rec.total_yen:,})"
            )
        self._emit(f"  Revenue: ¥{snapshot.total_revenue_yen:,}")

    def show_message(self, text: str) -> None:
        self._emit(f"[OK] {text}")

    def show_error(self, text: str) -> None:
        self._emit(f"[ERR] {text}")


def main() -> None:
    snap = BookingSnapshot(
        available_rooms=(RoomOffer("305", 20_000),),
        bookings=(BookingRecord("201", "Hana Sato", 2, 24_000),),
        total_revenue_yen=24_000,
    )
    TextConsoleView().render_board(snap)


if __name__ == "__main__":
    main()
