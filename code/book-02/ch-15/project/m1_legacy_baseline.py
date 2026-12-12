"""Milestone 1: Legacy booking baseline locked by characterization tests."""

from __future__ import annotations

from typing import TypedDict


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
    """Messy legacy booking script mixing rules, pricing, and raw dicts."""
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

    # Raw in-place mutations scattered across three nested collections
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


if __name__ == "__main__":
    store: LegacyStore = {
        "rooms": {"STD": {"rate_yen": 12_000, "available": 2}},
        "reservations": {},
        "audit": [],
    }
    charged = legacy_book_room(store, "RES-001", " Hana Sato ", "STD", 3)
    print(f"Legacy charged: ¥{charged:,}")
    print(f"Rooms left: {store['rooms']['STD']['available']}")
    print(f"Audit log: {store['audit']}")
