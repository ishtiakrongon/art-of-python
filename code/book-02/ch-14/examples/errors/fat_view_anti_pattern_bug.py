"""Intentional Debugging Lab: business logic trapped inside a Smart View."""

from __future__ import annotations

import io
from contextlib import redirect_stdout


class SmartConsoleBookingView:
    """ANTI-PATTERN: mixes inventory, pricing math, and print() in one class."""

    def __init__(self) -> None:
        self.booked_rooms: set[str] = set()

    def handle_book_click(self, room: str, nights: int, rate: int) -> None:
        # Business logic trapped inside UI printing method—returns None!
        if room in self.booked_rooms:
            print(f"[ERR] Room {room} unavailable")
            return
        total = nights * rate
        if nights >= 3:
            total -= total // 10  # Hidden 10% long-stay discount
        self.booked_rooms.add(room)
        # Suppose a designer tweaks the UI copy from "Total:" to "Amount Due:"
        print(f"Confirmed room {room} | Amount Due: ¥{total:,}")


def trigger_bug() -> None:
    # A fragile test forced to scrape printed stdout breaks on a UI copy edit!
    view = SmartConsoleBookingView()
    buf = io.StringIO()
    with redirect_stdout(buf):
        view.handle_book_click("301", nights=3, rate=10_000)

    output = buf.getvalue().strip()
    expected_old_copy = "Confirmed room 301 | Total: ¥27,000"
    if output != expected_old_copy:
        raise AssertionError(
            "Brittle stdout-scraping test broke after harmless UI edit! "
            f"Expected {expected_old_copy!r}, got {output!r}"
        )
