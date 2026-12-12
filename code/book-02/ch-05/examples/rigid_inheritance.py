"""Anti-pattern: branching or subclassing for every sorting rule."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Booking:
    booking_id: str
    checkin_hour: int
    total_yen: int


def export_sorted_bookings(
    bookings: list[Booking],
    mode: str,
) -> list[Booking]:
    """Rigid monolith that must be edited for every new algorithm."""
    items = list(bookings)
    if mode == "insertion_by_hour":
        for i in range(1, len(items)):
            current = items[i]
            j = i - 1
            while j >= 0 and items[j].checkin_hour > current.checkin_hour:
                items[j + 1] = items[j]
                j -= 1
            items[j + 1] = current
        return items
    if mode == "builtin_by_yen":
        return sorted(items, key=lambda b: b.total_yen)
    raise ValueError(f"Unsupported export mode: {mode!r}")


if __name__ == "__main__":
    sample = [
        Booking("BK-103", 15, 24_000),
        Booking("BK-101", 14, 18_000),
        Booking("BK-102", 14, 31_000),
    ]
    for row in export_sorted_bookings(sample, "insertion_by_hour"):
        print(
            f"{row.booking_id} | {row.checkin_hour}:00 | ¥{row.total_yen:,}"
        )
