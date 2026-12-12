"""Demonstrating why sorting stability matters on tied keys."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RoomBooking:
    booking_id: str
    checkin_hour: int
    guest: str


def stable_merge_sort_by_hour(
    items: list[RoomBooking],
) -> list[RoomBooking]:
    """Stable merge sort preserves relative order of equal keys (<=)."""
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left = stable_merge_sort_by_hour(items[:mid])
    right = stable_merge_sort_by_hour(items[mid:])

    merged: list[RoomBooking] = []
    i = j = 0
    while i < len(left) and j < len(right):
        # Using <= guarantees left's item wins on a tie (stable!).
        if left[i].checkin_hour <= right[j].checkin_hour:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


if __name__ == "__main__":
    bookings = [
        RoomBooking("BK-01", 15, "Hana"),
        RoomBooking("BK-02", 14, "Kenji"),
        RoomBooking("BK-03", 15, "Yuki"),
        RoomBooking("BK-04", 14, "Sora"),
    ]
    for b in stable_merge_sort_by_hour(bookings):
        print(f"{b.checkin_hour}:00 -> {b.booking_id} ({b.guest})")
